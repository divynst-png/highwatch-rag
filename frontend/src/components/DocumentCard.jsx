import { CheckCircle2, FileText, Folder } from 'lucide-react';

export default function DocumentCard({ doc }) {
  const typeLabel = (doc.file_type || '').replace(/^\./, '').toUpperCase() || 'DOC';

  return (
    <article className="flex flex-col justify-between gap-3 rounded-2xl border border-line bg-paper p-4 shadow-[0_1px_2px_rgba(44,42,38,0.04)] transition-all hover:border-sage-border hover:shadow-[0_4px_12px_rgba(47,82,65,0.05)]">
      <div className="flex items-start gap-3 min-w-0">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-beige text-forest">
          <FileText className="h-5 w-5" strokeWidth={1.7} />
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-semibold text-bark break-words leading-snug">
            {doc.file_name}
          </h3>
          <div className="mt-1 flex flex-wrap items-center gap-1.5 text-xs text-bark-muted">
            <span className="inline-flex items-center gap-1">
              <Folder className="h-3 w-3" />
              {doc.folder || 'Root'}
            </span>
            <span>·</span>
            <span>{typeLabel}</span>
            {doc.source && (
              <>
                <span>·</span>
                <span className="capitalize">{doc.source === 'gdrive' ? 'Google Drive' : doc.source}</span>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between pt-2 border-t border-line/70 text-xs">
        <span className="text-bark-muted tabular-nums">
          {doc.chunk_count} chunk{doc.chunk_count === 1 ? '' : 's'}
        </span>
        <span className="inline-flex items-center gap-1 rounded-full bg-sage-soft px-2.5 py-0.5 text-[11px] font-medium text-forest">
          <CheckCircle2 className="h-3 w-3" />
          Indexed
        </span>
      </div>
    </article>
  );
}
