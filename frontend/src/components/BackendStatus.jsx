import { RefreshCw } from 'lucide-react';

export default function BackendStatus({ connected, checking, docCount, chunkCount, onRetry }) {
  return (
    <div className="flex items-center justify-between gap-2 rounded-xl bg-beige/80 px-3 py-2.5 border border-line">
      <div className="flex items-center gap-2.5 min-w-0">
        <span
          className={`h-2.5 w-2.5 rounded-full shrink-0 transition-colors ${
            checking
              ? 'bg-amber-500 animate-pulse'
              : connected
                ? 'bg-forest'
                : 'bg-clay-ink'
          }`}
          aria-hidden="true"
        />
        <div className="min-w-0">
          <p className="text-xs font-medium text-bark truncate">
            {checking
              ? 'Checking connection…'
              : connected
                ? 'Backend connected'
                : 'Backend offline'}
          </p>
          <p className="text-[11px] text-bark-muted truncate">
            {connected
              ? `${docCount ?? 0} docs · ${chunkCount ?? 0} chunks`
              : 'Start FastAPI on :8000'}
          </p>
        </div>
      </div>

      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          disabled={checking}
          title="Refresh connection status"
          className="rounded-lg p-1.5 text-bark-muted hover:bg-sand/70 hover:text-bark transition-colors disabled:opacity-40"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${checking ? 'animate-spin' : ''}`} />
        </button>
      )}
    </div>
  );
}
