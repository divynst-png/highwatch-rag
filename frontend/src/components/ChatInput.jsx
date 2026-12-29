import { useRef } from 'react';
import { ArrowUp, Loader2, Paperclip } from 'lucide-react';

const ACCEPTED_TYPES = '.pdf,.docx,.txt,.md';

export default function ChatInput({
  value,
  onChange,
  onSend,
  onUploadFiles,
  uploading = false,
  disabled,
}) {
  const textareaRef = useRef(null);
  const fileInputRef = useRef(null);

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

  const handleFileChange = (e) => {
    const files = Array.from(e.target.files || []);
    if (files.length > 0) {
      onUploadFiles?.(files);
    }
    e.target.value = '';
  };

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl mx-auto">
      <div className="flex items-end gap-2 rounded-2xl border border-line bg-paper p-2 shadow-[0_4px_16px_rgba(44,42,38,0.06)] transition-colors focus-within:border-sage">
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={ACCEPTED_TYPES}
          onChange={handleFileChange}
          className="hidden"
          aria-hidden="true"
        />

        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading}
          title="Attach documents (PDF, DOCX, TXT, MD)"
          aria-label="Attach documents"
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-bark-muted transition-colors hover:bg-beige hover:text-forest disabled:opacity-50 cursor-pointer"
        >
          {uploading ? (
            <Loader2 className="h-5 w-5 animate-spin text-forest" />
          ) : (
            <Paperclip className="h-5 w-5" strokeWidth={1.8} />
          )}
        </button>

        <textarea
          ref={textareaRef}
          rows={1}
          value={value}
          onChange={handleInput}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything about your documents, or drop files here..."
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
        Attach or drag &amp; drop PDF, DOCX, TXT, MD files · Enter to send · Shift + Enter for new line
      </p>
    </form>
  );
}
