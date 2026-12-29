import { RefreshCw } from 'lucide-react';

export default function SyncButton({
  label = 'Sync Documents',
  loading = false,
  disabled = false,
  variant = 'primary',
  onClick,
}) {
  const styles =
    variant === 'primary'
      ? 'bg-forest text-paper hover:bg-forest-hover border-forest'
      : 'bg-paper text-bark hover:bg-beige border-line';

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-medium shadow-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer ${styles}`}
    >
      <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
      {loading ? 'Syncing…' : label}
    </button>
  );
}
