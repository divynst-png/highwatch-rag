import { Leaf } from 'lucide-react';
import SourceCard from './SourceCard';

const bold = (t) => t.split('**').map((part, i) => (i % 2 ? <strong key={i}>{part}</strong> : part));

function renderFormattedText(text) {
  const blocks = (text || '').split(/\n{2,}/).filter(Boolean);

  return blocks.map((block, blockIdx) => {
    const lines = block.split('\n').filter((line) => line.trim().length > 0);
    const isBulletList =
      lines.length > 0 && lines.every((line) => /^\s*[-*•]\s+/.test(line));

    if (isBulletList) {
      return (
        <ul key={blockIdx} className="list-disc pl-5 space-y-1 my-1.5">
          {lines.map((line, i) => (
            <li key={i} className="text-[15px] leading-relaxed text-bark">
              {bold(line.replace(/^\s*[-*•]\s+/, ''))}
            </li>
          ))}
        </ul>
      );
    }

    return (
      <p
        key={blockIdx}
        className="text-[15px] leading-relaxed text-bark whitespace-pre-wrap"
      >
        {bold(block)}
      </p>
    );
  });
}

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="flex justify-end animate-soft-rise">
        <div className="max-w-[82%] sm:max-w-[70%] rounded-2xl rounded-br-md bg-forest px-4 py-3 text-paper shadow-sm">
          <p className="text-[15px] leading-relaxed whitespace-pre-wrap">
            {message.content}
          </p>
        </div>
      </div>
    );
  }

  // Pair unique source names with their best matching chunk if the API returned chunks
  const chunks = Array.isArray(message.chunks) ? message.chunks.filter((c) => (message.sources || []).includes(c.file_name)) : [];
  const sourceNames = Array.isArray(message.sources) ? message.sources : [];
  const citationItems =
    chunks.length > 0
      ? chunks.map((chunk, idx) => ({
          key: chunk.chunk_id || `${chunk.file_name}-${idx}`,
          sourceName: chunk.file_name,
          chunk,
        }))
      : sourceNames.map((name, idx) => ({
          key: `${name}-${idx}`,
          sourceName: name,
          chunk: null,
        }));

  return (
    <div className="flex items-start gap-3 animate-soft-rise">
      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-sage-soft border border-sage-border text-forest">
        <Leaf className="h-4 w-4" strokeWidth={1.8} />
      </div>

      <div className="flex-1 min-w-0 max-w-[88%] sm:max-w-[80%] space-y-2.5">
        <div
          className={`rounded-2xl rounded-tl-md border px-4 py-3.5 shadow-[0_1px_2px_rgba(44,42,38,0.04)] ${
            message.isError
              ? 'border-clay-ink/25 bg-clay-soft text-clay-ink'
              : 'border-line bg-paper text-bark'
          }`}
        >
          {message.loading ? (
            <div className="flex items-center gap-1.5 py-1.5" aria-label="Thinking">
              <span className="h-2 w-2 rounded-full bg-sage typing-dot" />
              <span className="h-2 w-2 rounded-full bg-sage typing-dot" />
              <span className="h-2 w-2 rounded-full bg-sage typing-dot" />
              <span className="ml-2 text-xs text-bark-muted">
                Searching your documents…
              </span>
            </div>
          ) : (
            <div className="space-y-2">{renderFormattedText(message.content)}</div>
          )}
        </div>

        {/* Metadata line */}
        {!message.loading && !message.isError && (
          <div className="flex flex-wrap items-center gap-2 px-1 text-[11px] text-bark-soft">
            {message.providerUsed && <span>Model: {message.providerUsed}</span>}
            {typeof message.latencyMs === 'number' && (
              <span>· {message.latencyMs} ms</span>
            )}
            {message.cached && (
              <span className="rounded-full bg-amber-soft px-2 py-0.5 text-[10px] font-medium text-amber-ink">
                Cached
              </span>
            )}
          </div>
        )}

        {/* Sources & Citations */}
        {!message.loading && citationItems.length > 0 && (
          <div className="space-y-1.5 pt-0.5">
            <p className="px-1 text-[11px] font-semibold uppercase tracking-wider text-bark-soft">
              Sources ({citationItems.length})
            </p>
            <div className="space-y-1.5">
              {citationItems.map((item) => (
                <SourceCard
                  key={item.key}
                  sourceName={item.sourceName}
                  chunk={item.chunk}
                />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
