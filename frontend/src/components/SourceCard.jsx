import { useState } from 'react';
import { ChevronDown, ChevronRight, FileText, Folder } from 'lucide-react';

export default function SourceCard({ sourceName, chunk }) {
  const [expanded, setExpanded] = useState(false);
  const displayName = chunk?.file_name || sourceName;
  const folder = chunk?.folder;
  const snippet = chunk?.text;
  const score = typeof chunk?.score === 'number' ? chunk.score : null;
  const hasDetails = Boolean(snippet || folder || score !== null);

  return (
    <div className="rounded-xl border border-line bg-paper transition-colors hover:border-sage-border overflow-hidden">
      <button
        type="button"
        onClick={() => hasDetails && setExpanded((prev) => !prev)}
        className={`flex w-full items-center justify-between gap-2 px-3 py-2 text-left ${
          hasDetails ? 'cursor-pointer' : 'cursor-default'
        }`}
        aria-expanded={hasDetails ? expanded : undefined}
      >
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="h-3.5 w-3.5 shrink-0 text-forest" strokeWidth={1.8} />
          <span className="text-xs font-medium text-bark truncate">{displayName}</span>
          {folder && (
            <span className="hidden sm:inline-flex items-center gap-1 rounded-full bg-beige px-2 py-0.5 text-[10px] font-medium text-bark-muted shrink-0">
              <Folder className="h-2.5 w-2.5" />
              {folder}
            </span>
          )}
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {score !== null && (
            <span className="rounded-full bg-sage-soft px-2 py-0.5 text-[10px] font-medium text-forest tabular-nums">
              {Math.round(score * 100)}% match
            </span>
          )}
          {hasDetails && (
            expanded ? (
              <ChevronDown className="h-3.5 w-3.5 text-bark-soft" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5 text-bark-soft" />
            )
          )}
        </div>
      </button>

      {expanded && hasDetails && (
        <div className="border-t border-line/80 bg-cream px-3 py-2.5 space-y-1.5 animate-soft-rise">
          {folder && (
            <p className="text-[11px] font-medium text-bark-muted">
              Folder: <span className="text-bark">{folder}</span>
              {chunk?.source ? ` · Source: ${chunk.source}` : ''}
            </p>
          )}
          {snippet && (
            <blockquote className="text-xs text-bark/90 leading-relaxed border-l-2 border-sage pl-2.5 italic">
              “{snippet}”
            </blockquote>
          )}
        </div>
      )}
    </div>
  );
}
