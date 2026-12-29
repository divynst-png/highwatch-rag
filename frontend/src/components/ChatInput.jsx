import { useRef } from 'react';
import { ArrowUp } from 'lucide-react';

export default function ChatInput({ value, onChange, onSend, disabled }) {
  const textareaRef = useRef(null);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!value.trim() || disabled) return;
    onSend(value);
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleInput = (e) => {
    onChange(e.target.value);
    const el = e.target;
    el.style.height = 'auto';
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`;
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      <div className="flex items-end gap-2 rounded-2xl border border-line bg-paper p-2 pl-4 shadow-[0_4px_16px_rgba(44,42,38,0.06)] transition-colors focus-within:border-sage">
        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your documents..."
          aria-label="Ask anything about your documents"
          className="flex-1 resize-none bg-transparent py-2 text-[15px] text-bark placeholder:text-bark-soft focus:outline-none max-h-40"
        />
        <button
          type="submit"
          disabled={disabled || !value.trim()}
          aria-label="Send message"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-forest text-paper transition-all hover:bg-forest-hover disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
        >
          <ArrowUp className="h-5 w-5" strokeWidth={2} />
        </button>
      </div>
      <p className="mt-2 text-center text-[11px] text-bark-soft">
        Press Enter to send · Shift + Enter for a new line · Answers are grounded in your synced documents.
      </p>
    </form>
  );
}
