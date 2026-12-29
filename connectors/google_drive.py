"""Google Drive connector with Service Account / OAuth2 auth and incremental sync."""

from dataclasses import dataclass, field
import io
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

logger = logging.getLogger(__name__)

DRIVE_READONLY_SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

GOOGLE_FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_DOC_MIME = "application/vnd.google-apps.document"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

SUPPORTED_DRIVE_MIMES = {
    "application/pdf": ".pdf",
    DOCX_MIME: ".docx",
    "text/plain": ".txt",
    "text/markdown": ".md",
    GOOGLE_DOC_MIME: ".docx",  # Exported as DOCX to preserve tables & formatting
}


@dataclass
class RemoteDriveFile:
    file_id: str
    name: str
    mime_type: str
    folder: str
    modified_time: str
    md5_checksum: str = ""
    size: int = 0

    @property
    def target_extension(self) -> Optional[str]:
        return SUPPORTED_DRIVE_MIMES.get(self.mime_type)

    @property
    def local_filename(self) -> str:
        ext = self.target_extension or ""
        if ext and not self.name.lower().endswith(ext):
            return f"{self.file_id}_{self.name}{ext}"
        return f"{self.file_id}_{self.name}"


@dataclass
class SyncState:
    """Persisted metadata about synced files for incremental sync."""

    files: Dict[str, Dict] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> "SyncState":
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("files"), dict):
                return cls(files=data["files"])
        except Exception as exc:
            logger.warning("Failed to load sync state from %s: %s", path, exc)
        return cls()

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"files": self.files}, indent=2), encoding="utf-8")


class GoogleDriveConnector:
    """Connects to Google Drive and downloads supported documents recursively."""

    def __init__(
        self,
        *,
        auth_mode: str = "service_account",
        service_account_file: str = "credentials/service_account.json",
        oauth_client_secrets_file: str = "credentials/client_secret.json",
        oauth_token_file: str = "credentials/token.json",
        download_dir: Path = Path("storage/drive_files"),
    ) -> None:
        self.auth_mode = auth_mode.lower().strip()
        self.service_account_file = Path(service_account_file)
        self.oauth_client_secrets_file = Path(oauth_client_secrets_file)
        self.oauth_token_file = Path(oauth_token_file)
        self.download_dir = Path(download_dir)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self._service = None

    def _build_credentials(self):
        if self.auth_mode == "service_account":
            if not self.service_account_file.exists():
                raise FileNotFoundError(
                    f"Google service account key not found at '{self.service_account_file}'. "
                    "Set GOOGLE_SERVICE_ACCOUNT_FILE or switch GOOGLE_AUTH_MODE=oauth."
                )
            return service_account.Credentials.from_service_account_file(
                str(self.service_account_file),
                scopes=DRIVE_READONLY_SCOPES,
            )

        if self.auth_mode == "oauth":
            creds: Optional[Credentials] = None
            if self.oauth_token_file.exists():
                creds = Credentials.from_authorized_user_file(
                    str(self.oauth_token_file), DRIVE_READONLY_SCOPES
                )
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.oauth_client_secrets_file.exists():
                        raise FileNotFoundError(
                            f"OAuth client secrets not found at '{self.oauth_client_secrets_file}'. "
                            "Download it from Google Cloud Console and set GOOGLE_OAUTH_CLIENT_SECRETS_FILE."
                        )
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.oauth_client_secrets_file), DRIVE_READONLY_SCOPES
                    )
                    creds = flow.run_local_server(port=0)
                self.oauth_token_file.parent.mkdir(parents=True, exist_ok=True)
                self.oauth_token_file.write_text(creds.to_json(), encoding="utf-8")
            return creds

        raise ValueError(f"Unsupported GOOGLE_AUTH_MODE '{self.auth_mode}'. Use 'service_account' or 'oauth'.")

    @property
    def service(self):
        if self._service is None:
            creds = self._build_credentials()
            self._service = build("drive", "v3", credentials=creds, cache_discovery=False)
        return self._service

    def list_files_recursive(self, folder_id: str, prefix: str = "") -> List[RemoteDriveFile]:
        """Recursively list all non-trashed files inside a Google Drive folder."""
        if not folder_id:
            raise ValueError("GOOGLE_DRIVE_FOLDER_ID is required to sync from Google Drive.")

        results: List[RemoteDriveFile] = []
        page_token: Optional[str] = None
        query = f"'{folder_id}' in parents and trashed = false"

        while True:
            response = (
                self.service.files()
                .list(
                    q=query,
                    pageSize=100,
                    fields=(
                        "nextPageToken, files("
                        "id, name, mimeType, modifiedTime, md5Checksum, size"
                        ")"
                    ),
                    pageToken=page_token,
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )

            for item in response.get("files", []):
                mime_type = item.get("mimeType", "")
                name = item.get("name", "")
                if mime_type == GOOGLE_FOLDER_MIME:
                    sub_prefix = f"{prefix}/{name}".strip("/") if prefix else name
                    results.extend(self.list_files_recursive(item["id"], prefix=sub_prefix))
                    continue

                results.append(
                    RemoteDriveFile(
                        file_id=item["id"],
                        name=name,
                        mime_type=mime_type,
                        folder=prefix,
                        modified_time=item.get("modifiedTime", ""),
                        md5_checksum=item.get("md5Checksum", ""),
                        size=int(item["size"]) if item.get("size") else 0,
                    )
                )

            page_token = response.get("nextPageToken")
            if not page_token:
                break

        return results

    def download_file(self, remote_file: RemoteDriveFile) -> Path:
        """Download a regular Drive file or export a Google Doc to local storage."""
        if remote_file.target_extension is None:
            raise ValueError(f"Unsupported MIME type: {remote_file.mime_type}")

        dest_path = self.download_dir / remote_file.local_filename
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        if remote_file.mime_type == GOOGLE_DOC_MIME:
            request = self.service.files().export_media(
                fileId=remote_file.file_id,
                mimeType=DOCX_MIME,
            )
        else:
            request = self.service.files().get_media(
                fileId=remote_file.file_id,
                supportsAllDrives=True,
            )

        with io.FileIO(str(dest_path), "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()

        return dest_path

    def compute_diff(
        self,
        remote_files: List[RemoteDriveFile],
        state: SyncState,
    ) -> Tuple[List[RemoteDriveFile], List[RemoteDriveFile], List[RemoteDriveFile], List[str], List[str]]:
        """Compare remote Drive listing with previous sync state.

        Returns:
            (added, modified, renamed, unchanged_ids, deleted_ids)
        """
        added: List[RemoteDriveFile] = []
        modified: List[RemoteDriveFile] = []
        renamed: List[RemoteDriveFile] = []
        unchanged_ids: List[str] = []

        remote_ids = set()
        for rf in remote_files:
            if rf.target_extension is None:
                continue
            remote_ids.add(rf.file_id)
            prev = state.files.get(rf.file_id)
            if prev is None:
                added.append(rf)
                continue

            content_changed = (
                (rf.md5_checksum and prev.get("md5_checksum") and rf.md5_checksum != prev.get("md5_checksum"))
                or rf.modified_time != prev.get("modified_time")
            )
            name_changed = rf.name != prev.get("file_name") or rf.folder != prev.get("folder")

            if content_changed:
                modified.append(rf)
            elif name_changed:
                renamed.append(rf)
            else:
                unchanged_ids.append(rf.file_id)

        deleted_ids = [
            fid for fid, meta in state.files.items()
            if meta.get("source") == "gdrive" and fid not in remote_ids
        ]
        return added, modified, renamed, unchanged_ids, deleted_ids
