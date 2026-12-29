import { useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  FolderOpen,
  HardDrive,
  Loader2,
  Search,
  UploadCloud,
} from 'lucide-react';
import { syncDrive, syncLocal, uploadDocuments } from '../api/client';
import DocumentCard from './DocumentCard';
import SyncButton from './SyncButton';

const ACCEPTED_TYPES = '.pdf,.docx,.txt,.md';

export default function KnowledgeBasePage({
  documents,
  loadingDocs,
  docsError,
  backendConnected,
  onAfterSync,
  mode = 'knowledge',
}) {
  const fileInputRef = useRef(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [folderFilter, setFolderFilter] = useState('');

  // Easy drag-and-drop upload state
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [uploadFolder, setUploadFolder] = useState('Uploads');

  // Optional Drive / Local folder sync state
  const [syncingLocal, setSyncingLocal] = useState(false);
  const [syncingDrive, setSyncingDrive] = useState(false);
  const [folderPath, setFolderPath] = useState('data/nimbus_sample_data/drive_upload');
  const [driveFolderId, setDriveFolderId] = useState('');
  const [syncResult, setSyncResult] = useState(null);
  const [syncError, setSyncError] = useState(null);

  const folders = useMemo(() => {
    const set = new Set();
    for (const d of documents) {
      if (d.folder) set.add(d.folder);
    }
    return Array.from(set).sort();
  }, [documents]);

  const filteredDocs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return documents.filter((doc) => {
      const matchesFolder = !folderFilter || doc.folder === folderFilter;
      const matchesQuery =
        !q ||
        doc.file_name?.toLowerCase().includes(q) ||
        doc.folder?.toLowerCase().includes(q) ||
        doc.file_type?.toLowerCase().includes(q);
      return matchesFolder && matchesQuery;
    });
  }, [documents, searchQuery, folderFilter]);

  const handleUpload = async (fileList) => {
    const files = Array.from(fileList || []);
    if (!files.length) return;
    setUploading(true);
    setUploadError(null);
    setUploadResult(null);
    try {
      const res = await uploadDocuments(files, uploadFolder.trim() || 'Uploads');
      setUploadResult(res);
      await onAfterSync?.();
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    handleUpload(e.dataTransfer?.files);
  };

  const handleSyncLocal = async () => {
    setSyncingLocal(true);
    setSyncError(null);
    setSyncResult(null);
    try {
      const result = await syncLocal({ folderPath: folderPath.trim() || undefined });
      setSyncResult(result);
      await onAfterSync?.();
    } catch (err) {
      setSyncError(err.message);
    } finally {
      setSyncingLocal(false);
    }
  };

  const handleSyncDrive = async () => {
    setSyncingDrive(true);
    setSyncError(null);
    setSyncResult(null);
    try {
      const result = await syncDrive({ folderId: driveFolderId.trim() || null });
      setSyncResult(result);
      await onAfterSync?.();
    } catch (err) {
      setSyncError(err.message);
    } finally {
      setSyncingDrive(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-7">
      <div className="mx-auto max-w-5xl space-y-6 animate-soft-rise">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div className="space-y-1">
            <h2 className="font-serif text-3xl font-semibold text-bark">
              {mode === 'documents' ? 'Documents' : 'Knowledge Base'}
            </h2>
            <p className="text-sm text-bark-muted">
              Drag and drop documents to index them right away, or sync from Google Drive.
            </p>
          </div>
          <SyncButton
            label="Load Sample Docs"
            variant="secondary"
            loading={syncingLocal}
            disabled={!backendConnected || syncingDrive || uploading}
            onClick={handleSyncLocal}
          />
        </div>

        {/* Summary cards (real backend counts only) */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-line bg-paper p-5 flex items-center gap-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-sage-soft text-forest">
              <BookOpen className="h-5 w-5" strokeWidth={1.8} />
            </div>
            <div>
              <p className="text-xs font-medium text-bark-muted">Total Documents</p>
              <p className="font-serif text-2xl font-semibold text-bark tabular-nums">
                {documents.length}
              </p>
            </div>
          </div>

          <div className="rounded-2xl border border-line bg-paper p-5 flex items-center gap-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-beige text-forest">
              <CheckCircle2 className="h-5 w-5" strokeWidth={1.8} />
            </div>
            <div>
              <p className="text-xs font-medium text-bark-muted">Indexed Documents</p>
              <p className="font-serif text-2xl font-semibold text-bark tabular-nums">
                {documents.length}
              </p>
            </div>
          </div>
        </div>

        {/* Primary Easy Drag & Drop Upload Area */}
        <section className="rounded-2xl border border-line bg-paper p-5 space-y-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => !uploading && backendConnected && fileInputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                fileInputRef.current?.click();
              }
            }}
            className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-8 text-center transition-all cursor-pointer ${
              dragging
                ? 'border-forest bg-sage-soft'
                : 'border-sage-border bg-cream/70 hover:bg-sage-soft/40 hover:border-forest/60'
            } ${!backendConnected ? 'opacity-60 pointer-events-none' : ''}`}
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept={ACCEPTED_TYPES}
              onChange={(e) => {
                handleUpload(e.target.files);
                e.target.value = '';
              }}
              className="hidden"
            />
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-sage-soft text-forest mb-3">
              {uploading ? (
                <Loader2 className="h-6 w-6 animate-spin" />
              ) : (
                <UploadCloud className="h-6 w-6" strokeWidth={1.7} />
              )}
            </div>
            <p className="text-sm font-semibold text-bark">
              {uploading
                ? 'Uploading and indexing your documents…'
                : 'Click to choose files or drag & drop them here'}
            </p>
            <p className="mt-1 text-xs text-bark-muted">
              Supports PDF, DOCX, TXT, and MD — no file paths needed
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs text-bark-muted">
            <label htmlFor="uploadFolder" className="font-medium text-bark">
              Save to folder label:
            </label>
            <input
              id="uploadFolder"
              type="text"
              value={uploadFolder}
              onChange={(e) => setUploadFolder(e.target.value)}
              placeholder="Uploads"
              className="w-40 rounded-lg border border-line bg-cream px-2.5 py-1 text-xs text-bark focus:border-sage focus:outline-none"
            />
          </div>

          {uploadError && (
            <div className="flex items-start gap-2 rounded-xl border border-clay-ink/25 bg-clay-soft px-3.5 py-2.5 text-sm text-clay-ink">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{uploadError}</span>
            </div>
          )}

          {uploadResult && (
            <div className="rounded-xl border border-sage-border bg-sage-soft px-4 py-3 text-sm text-forest space-y-1">
              <p className="font-medium">
                Uploaded {uploadResult.uploaded?.length || 0} file(s) in {uploadResult.duration_seconds}s.
              </p>
              {uploadResult.failed?.length > 0 && (
                <ul className="list-disc pl-5 text-xs text-amber-ink space-y-0.5">
                  {uploadResult.failed.map((f) => (
                    <li key={f.doc_id}>
                      <span className="font-medium">{f.file_name}</span>: {f.reason}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>

        {/* Secondary: Google Drive & Local Folder Sync */}
        <details className="group rounded-2xl border border-line bg-paper p-5 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
          <summary className="flex items-center justify-between cursor-pointer text-sm font-semibold text-bark list-none">
            <span className="inline-flex items-center gap-2">
              <HardDrive className="h-4 w-4 text-forest" />
              Sync from Google Drive or Local Folder
            </span>
            <ChevronDown className="h-4 w-4 text-bark-soft transition-transform group-open:rotate-180" />
          </summary>

          <div className="mt-4 pt-4 border-t border-line/70 space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="flex items-center gap-1.5 text-xs font-semibold text-bark">
                  <HardDrive className="h-3.5 w-3.5 text-forest" />
                  Google Drive Folder ID (<code className="font-mono font-normal">POST /sync-drive</code>)
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={driveFolderId}
                    onChange={(e) => setDriveFolderId(e.target.value)}
                    placeholder="Optional if set in .env"
                    className="flex-1 min-w-0 rounded-xl border border-line bg-cream px-3 py-2 text-sm text-bark focus:border-sage focus:outline-none"
                  />
                  <SyncButton
                    label="Sync Drive"
                    loading={syncingDrive}
                    disabled={!backendConnected || syncingLocal || uploading}
                    onClick={handleSyncDrive}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <label className="flex items-center gap-1.5 text-xs font-semibold text-bark">
                  <FolderOpen className="h-3.5 w-3.5 text-forest" />
                  Local Folder Path (<code className="font-mono font-normal">POST /sync-local</code>)
                </label>
                <div className="flex gap-2">
                  <input
                    type="text"
                    value={folderPath}
                    onChange={(e) => setFolderPath(e.target.value)}
                    placeholder="data/nimbus_sample_data/drive_upload"
                    className="flex-1 min-w-0 rounded-xl border border-line bg-cream px-3 py-2 text-sm text-bark focus:border-sage focus:outline-none"
                  />
                  <SyncButton
                    label="Sync"
                    variant="secondary"
                    loading={syncingLocal}
                    disabled={!backendConnected || syncingDrive || uploading}
                    onClick={handleSyncLocal}
                  />
                </div>
              </div>
            </div>

            {syncError && (
              <div className="flex items-start gap-2 rounded-xl border border-clay-ink/25 bg-clay-soft px-3.5 py-2.5 text-sm text-clay-ink">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{syncError}</span>
              </div>
            )}

            {syncResult && (
              <div className="rounded-xl border border-sage-border bg-sage-soft px-4 py-3 text-sm text-forest space-y-1.5">
                <p className="font-medium">
                  Sync completed in {syncResult.duration_seconds}s: +{syncResult.added} added, ~{syncResult.modified} modified, {syncResult.renamed} renamed, -{syncResult.deleted} deleted, {syncResult.skipped_unchanged} unchanged
                  {syncResult.unsupported ? `, ${syncResult.unsupported} unsupported` : ''}.
                </p>
                {syncResult.failed?.length > 0 && (
                  <details className="text-xs text-bark pt-1">
                    <summary className="cursor-pointer font-medium text-amber-ink">
                      {syncResult.failed.length} skipped/unreadable file(s)
                    </summary>
                    <ul className="mt-1.5 list-disc pl-5 space-y-0.5 text-bark-muted">
                      {syncResult.failed.map((item) => (
                        <li key={item.doc_id}>
                          <span className="font-medium text-bark">{item.file_name}</span>: {item.reason}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            )}
          </div>
        </details>

        {/* Search & filter bar */}
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-bark-soft" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search documents by name, folder, or type…"
              className="w-full rounded-xl border border-line bg-paper py-2.5 pl-10 pr-4 text-sm text-bark placeholder:text-bark-soft focus:border-sage focus:outline-none"
            />
          </div>

          <select
            value={folderFilter}
            onChange={(e) => setFolderFilter(e.target.value)}
            aria-label="Filter by folder"
            className="rounded-xl border border-line bg-paper px-3.5 py-2.5 text-sm text-bark focus:border-sage focus:outline-none"
          >
            <option value="">All folders</option>
            {folders.map((folder) => (
              <option key={folder} value={folder}>
                {folder}
              </option>
            ))}
          </select>
        </div>

        {/* Document list */}
        {docsError ? (
          <div className="flex items-start gap-2.5 rounded-2xl border border-clay-ink/25 bg-clay-soft px-4 py-3 text-sm text-clay-ink">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{docsError}</span>
          </div>
        ) : loadingDocs ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-28 rounded-2xl border border-line bg-beige/60 animate-pulse"
              />
            ))}
          </div>
        ) : filteredDocs.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-line bg-paper/70 px-6 py-12 text-center space-y-2">
            <BookOpen className="h-7 w-7 mx-auto text-bark-soft" strokeWidth={1.6} />
            <p className="text-sm font-medium text-bark">
              {documents.length === 0
                ? 'No documents indexed yet'
                : 'No documents match your search'}
            </p>
            <p className="text-xs text-bark-muted">
              {documents.length === 0
                ? 'Drag and drop files above, or click “Load Sample Docs”.'
                : 'Try clearing your search or selecting a different folder.'}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredDocs.map((doc) => (
              <DocumentCard key={doc.doc_id} doc={doc} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
