"""Application configuration loaded from environment variables / .env."""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return int(raw)


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return float(raw)


@dataclass
class Settings:
    # Application
    app_name: str = field(default_factory=lambda: os.getenv("APP_NAME", "Highwatch RAG over Google Drive"))
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))

    # Storage paths
    storage_dir: Path = field(default_factory=lambda: Path(os.getenv("STORAGE_DIR", "storage")))
    drive_download_dir: Path = field(
        default_factory=lambda: Path(os.getenv("DRIVE_DOWNLOAD_DIR", "storage/drive_files"))
    )
    index_dir: Path = field(default_factory=lambda: Path(os.getenv("INDEX_DIR", "storage/index")))
    sync_state_path: Path = field(
        default_factory=lambda: Path(os.getenv("SYNC_STATE_PATH", "storage/sync_state.json"))
    )

    # Google Drive integration
    google_drive_folder_id: str = field(default_factory=lambda: os.getenv("GOOGLE_DRIVE_FOLDER_ID", ""))
    google_auth_mode: str = field(
        default_factory=lambda: os.getenv("GOOGLE_AUTH_MODE", "service_account")  # service_account | oauth
    )
    google_service_account_file: str = field(
        default_factory=lambda: os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "credentials/service_account.json")
    )
    google_oauth_client_secrets_file: str = field(
        default_factory=lambda: os.getenv("GOOGLE_OAUTH_CLIENT_SECRETS_FILE", "credentials/client_secret.json")
    )
    google_oauth_token_file: str = field(
        default_factory=lambda: os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "credentials/token.json")
    )

    # Document processing & chunking
    chunk_size_words: int = field(default_factory=lambda: _get_int("CHUNK_SIZE_WORDS", 220))
    chunk_overlap_words: int = field(default_factory=lambda: _get_int("CHUNK_OVERLAP_WORDS", 40))

    # Embedding layer
    embedding_provider: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_PROVIDER", "sentence_transformers")
        # sentence_transformers | openai | local_hash
    )
    embedding_model: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    )
    embedding_batch_size: int = field(default_factory=lambda: _get_int("EMBEDDING_BATCH_SIZE", 32))

    # Folders that are never indexed (any level, not case sensitive)
    exclude_folders: str = field(default_factory=lambda: os.getenv("EXCLUDE_FOLDERS", "Restricted,Archive"))

    # Retrieval & caching
    default_top_k: int = field(default_factory=lambda: _get_int("DEFAULT_TOP_K", 5))
    min_similarity_score: float = field(default_factory=lambda: _get_float("MIN_SIMILARITY_SCORE", 0.15))
    cache_enabled: bool = field(default_factory=lambda: _get_bool("CACHE_ENABLED", True))
    cache_max_size: int = field(default_factory=lambda: _get_int("CACHE_MAX_SIZE", 128))
    cache_ttl_seconds: int = field(default_factory=lambda: _get_int("CACHE_TTL_SECONDS", 300))

    # LLM answer layer
    llm_provider: str = field(
        default_factory=lambda: os.getenv("LLM_PROVIDER", "auto")
        # auto | openai | gemini | ollama | extractive
    )
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", ""))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    gemini_backup_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_BACKUP_MODEL", "gemini-3.1-flash-lite")
    )
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.2"))
    llm_timeout_seconds: int = field(default_factory=lambda: _get_int("LLM_TIMEOUT_SECONDS", 30))

    def ensure_dirs(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.drive_download_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.sync_state_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
