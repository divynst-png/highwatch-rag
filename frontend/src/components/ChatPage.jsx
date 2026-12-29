import { useEffect, useRef, useState } from 'react';
import { AlertCircle, CheckCircle2, Leaf, UploadCloud, X } from 'lucide-react';
import ChatInput from './ChatInput';
import ChatMessage from './ChatMessage';
import SuggestedQuestions from './SuggestedQuestions';

export default function ChatPage({
  messages,
  inputValue,
  onInputChange,
  onSend,
  onUploadFiles,
  uploading,
  uploadNotice,
  onDismissUploadNotice,
  sending,
  backendConnected,
  totalDocuments,
  onOpenKnowledgeBase,
}) {
  const scrollEndRef = useRef(null);
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleDragOver = (e) => {
    e.preventDefault();
    if (!dragging) setDragging(true);
  };

  const handleDragLeave = (e) => {
    if (e.currentTarget.contains(e.relatedTarget)) return;
    setDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    const files = Array.from(e.dataTransfer?.files || []);
    if (files.length > 0) {
      onUploadFiles?.(files);
    }
  };

  const isEmpty = messages.length === 0;

  return (
    <div
      className="relative flex flex-1 flex-col min-h-0"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      {/* Full-chat drag & drop overlay */}
      {dragging && (
        <div className="pointer-events-none absolute inset-3 z-20 flex flex-col items-center justify-center rounded-3xl border-2 border-dashed border-forest bg-sage-soft/90 backdrop-blur-[2px] text-center animate-soft-rise">
          <UploadCloud className="h-10 w-10 text-forest mb-2" strokeWidth={1.6} />
          <p className="font-serif text-xl font-semibold text-forest">
            Drop documents to add them
          </p>
          <p className="text-sm text-bark-muted mt-1">
            Supports PDF, DOCX, TXT, and MD files
          </p>
        </div>
      )}

      {/* Scrollable conversation area */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mx-auto max-w-3xl space-y-5">
          {!backendConnected && (
            <div className="flex items-start gap-2.5 rounded-2xl border border-clay-ink/25 bg-clay-soft px-4 py-3 text-sm text-clay-ink">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-medium">Backend is currently offline</p>
                <p className="text-xs opacity-90 mt-0.5">
                  Start your FastAPI server at <code className="font-mono">http://localhost:8000</code> to ask questions and upload documents.
                </p>
              </div>
            </div>
          )}

          {isEmpty ? (
            <div className="flex flex-col items-center justify-center text-center pt-8 sm:pt-14 pb-6 space-y-7 animate-soft-rise">
              <div className="flex h-14 w-14 items-center justify-center rounded-3xl bg-sage-soft border border-sage-border text-forest shadow-sm">
                <Leaf className="h-7 w-7" strokeWidth={1.6} />
              </div>

              <div className="space-y-2 max-w-xl">
                <h2 className="font-serif text-3xl sm:text-4xl font-semibold tracking-tight text-bark">
                  Your knowledge, within reach.
                </h2>
                <p className="text-base text-bark-muted leading-relaxed">
                  Ask questions. Explore your documents. Find answers backed by sources.
                </p>
              </div>

              <SuggestedQuestions onSelect={onSend} disabled={sending} />

              {backendConnected && totalDocuments === 0 && (
                <div className="rounded-2xl border border-line bg-beige/70 px-4 py-3 text-sm text-bark-muted">
                  Click the paperclip below or drag &amp; drop a file here to get started — or{' '}
                  <button
                    type="button"
                    onClick={onOpenKnowledgeBase}
                    className="font-medium text-forest underline underline-offset-2 hover:text-forest-hover cursor-pointer"
                  >
                    open Knowledge Base
                  </button>
                  .
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-5 pb-4">
              {messages.map((msg) => (
                <ChatMessage key={msg.id} message={msg} />
              ))}
              <div ref={scrollEndRef} />
            </div>
          )}
        </div>
      </div>

      {/* Upload feedback toast above input */}
      {uploadNotice && (
        <div className="px-4 sm:px-6 lg:px-8 pb-2">
          <div
            className={`mx-auto max-w-3xl flex items-start justify-between gap-2 rounded-xl border px-3.5 py-2.5 text-xs animate-soft-rise ${
              uploadNotice.type === 'error'
                ? 'border-clay-ink/25 bg-clay-soft text-clay-ink'
                : 'border-sage-border bg-sage-soft text-forest'
            }`}
          >
            <div className="flex items-start gap-2">
              {uploadNotice.type === 'error' ? (
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              ) : (
                <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              )}
              <span>{uploadNotice.message}</span>
            </div>
            <button
              type="button"
              onClick={onDismissUploadNotice}
              aria-label="Dismiss notification"
              className="rounded p-0.5 opacity-70 hover:opacity-100 cursor-pointer"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Sticky composer */}
      <div className="border-t border-line/80 bg-cream/95 px-4 sm:px-6 lg:px-8 pt-3 pb-4 backdrop-blur-sm">
        <ChatInput
          value={inputValue}
          onChange={onInputChange}
          onSend={onSend}
          onUploadFiles={onUploadFiles}
          uploading={uploading}
          disabled={sending}
        />
      </div>
    </div>
  );
}
