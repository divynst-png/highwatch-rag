import { useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Database,
  Eraser,
  Server,
  Sparkles,
} from 'lucide-react';
import { API_BASE_URL, clearCache } from '../api/client';

export default function SettingsPage({ status, statusError, onRefreshStatus }) {
  const [clearing, setClearing] = useState(false);
  const [cacheMessage, setCacheMessage] = useState('');

  const handleClearCache = async () => {
    setClearing(true);
    setCacheMessage('');
    try {
      await clearCache();
      setCacheMessage('Query cache cleared.');
      await onRefreshStatus?.();
    } catch (err) {
      setCacheMessage(`Could not clear cache: ${err.message}`);
    } finally {
      setClearing(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-7">
      <div className="mx-auto max-w-3xl space-y-6 animate-soft-rise">
        <div className="space-y-1">
          <h2 className="font-serif text-3xl font-semibold text-bark">Settings</h2>
          <p className="text-sm text-bark-muted">
            Live status and configuration reported by your Highwatch FastAPI backend.
          </p>
        </div>

        {/* Connection card */}
        <section className="rounded-2xl border border-line bg-paper p-5 space-y-3 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
          <div className="flex items-center gap-2 text-sm font-semibold text-bark">
            <Server className="h-4 w-4 text-forest" />
            Backend Connection
          </div>
          <p className="text-sm text-bark-muted">
            API Base URL:{' '}
            <code className="rounded-md bg-beige px-2 py-0.5 font-mono text-xs text-bark">
              {API_BASE_URL}
            </code>
          </p>
          <p className="text-xs text-bark-soft">
            Configure this value via <code className="font-mono">VITE_API_BASE_URL</code> in{' '}
            <code className="font-mono">frontend/.env</code>.
          </p>
        </section>

        {/* Live Status */}
        {statusError ? (
          <div className="flex items-start gap-2.5 rounded-2xl border border-clay-ink/25 bg-clay-soft px-4 py-3 text-sm text-clay-ink">
            <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
            <span>{statusError}</span>
          </div>
        ) : status ? (
          <>
            <section className="rounded-2xl border border-line bg-paper p-5 space-y-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
              <div className="flex items-center gap-2 text-sm font-semibold text-bark">
                <Sparkles className="h-4 w-4 text-forest" />
                Active Models & Providers
              </div>
              <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                <div className="rounded-xl bg-beige/70 p-3.5">
                  <dt className="text-xs text-bark-muted">Embedding Provider</dt>
                  <dd className="mt-0.5 font-medium text-bark">{status.embedding_provider}</dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3.5">
                  <dt className="text-xs text-bark-muted">Embedding Model</dt>
                  <dd className="mt-0.5 font-medium text-bark break-all">{status.embedding_model}</dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3.5">
                  <dt className="text-xs text-bark-muted">LLM Answer Provider</dt>
                  <dd className="mt-0.5 font-medium text-bark">{status.llm_provider}</dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3.5">
                  <dt className="text-xs text-bark-muted">Application</dt>
                  <dd className="mt-0.5 font-medium text-bark">{status.app_name}</dd>
                </div>
              </dl>
            </section>

            <section className="rounded-2xl border border-line bg-paper p-5 space-y-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)]">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-sm font-semibold text-bark">
                  <Database className="h-4 w-4 text-forest" />
                  Index & Query Cache
                </div>
                <button
                  type="button"
                  onClick={handleClearCache}
                  disabled={clearing}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-line bg-cream px-3 py-1.5 text-xs font-medium text-bark hover:bg-beige transition-colors disabled:opacity-50 cursor-pointer"
                >
                  <Eraser className="h-3.5 w-3.5" />
                  {clearing ? 'Clearing…' : 'Clear Cache'}
                </button>
              </div>

              <dl className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                <div className="rounded-xl bg-beige/70 p-3">
                  <dt className="text-xs text-bark-muted">Documents</dt>
                  <dd className="mt-0.5 font-semibold text-bark tabular-nums">
                    {status.total_documents}
                  </dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3">
                  <dt className="text-xs text-bark-muted">Chunks</dt>
                  <dd className="mt-0.5 font-semibold text-bark tabular-nums">
                    {status.total_chunks}
                  </dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3">
                  <dt className="text-xs text-bark-muted">Cache Entries</dt>
                  <dd className="mt-0.5 font-semibold text-bark tabular-nums">
                    {status.cache_stats?.size ?? 0} / {status.cache_stats?.max_size ?? 0}
                  </dd>
                </div>
                <div className="rounded-xl bg-beige/70 p-3">
                  <dt className="text-xs text-bark-muted">Cache Hits</dt>
                  <dd className="mt-0.5 font-semibold text-bark tabular-nums">
                    {status.cache_stats?.hits ?? 0}
                  </dd>
                </div>
              </dl>

              {cacheMessage && (
                <p className="inline-flex items-center gap-1.5 text-xs text-forest">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {cacheMessage}
                </p>
              )}
            </section>
          </>
        ) : (
          <div className="rounded-2xl border border-line bg-paper p-5 text-sm text-bark-muted">
            Loading backend status…
          </div>
        )}

        {/* Feature availability notice */}
        <section className="rounded-2xl border border-line bg-beige/60 p-5 space-y-2.5 text-sm">
          <h3 className="font-semibold text-bark">Backend Endpoint Support</h3>
          <ul className="space-y-1.5 text-xs text-bark-muted">
            <li className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-forest" />
              Connected: <code className="font-mono">GET /health</code>,{' '}
              <code className="font-mono">GET /status</code>,{' '}
              <code className="font-mono">GET /documents</code>,{' '}
              <code className="font-mono">POST /ask</code>,{' '}
              <code className="font-mono">POST /sync-local</code>,{' '}
              <code className="font-mono">POST /sync-drive</code>,{' '}
              <code className="font-mono">DELETE /cache</code>
            </li>
            <li className="flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-amber-500" />
              Not yet in backend: Direct browser file upload (<code className="font-mono">POST /upload</code>), so the upload button is intentionally omitted.
            </li>
          </ul>
        </section>
      </div>
    </div>
  );
}
