import { useMemo, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  FolderOpen,
  HardDrive,
  Search,
} from 'lucide-react';
import { syncDrive, syncLocal } from '../api/client';
import DocumentCard from './DocumentCard';
import SyncButton from './SyncButton';

export default function KnowledgeBasePage({
  documents,
  loadingDocs,
  docsError,
  backendConnected,
  onAfterSync,
  mode = 'knowledge',
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [folderFilter, setFolderFilter] = useState('');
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
              Browse every document currently indexed by Highwatch and sync updates from your folders.
            </p>
          </div>
          <SyncButton
            label="Sync Documents"
            loading={syncingLocal}
            disabled={!backendConnected || syncingDrive}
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

        {/* Sync controls */}
        <div className="rounded-2xl border border-line bg-paper p-5 space-y-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="flex items-center gap-1.5 text-xs font-semibold text-bark">
                <FolderOpen className="h-3.5 w-3.5 text-forest" />
                Local Folder Path (<code className="font-mono font-normal">POST /sync-local</code>)
              </label>
              <input
                type="text"
                value={folderPath}
                onChange={(e) => setFolderPath(e.target.value)}
                placeholder="data/nimbus_sample_data/drive_upload"
                className="w-full rounded-xl border border-line bg-cream px-3 py-2 text-sm text-bark focus:border-sage focus:outline-none"
              />
            </div>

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
                  variant="secondary"
                  loading={syncingDrive}
                  disabled={!backendConnected || syncingLocal}
                  onClick={handleSyncDrive}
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
                ? 'Click “Sync Documents” above to index your local sample folder or sync from Google Drive.'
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
