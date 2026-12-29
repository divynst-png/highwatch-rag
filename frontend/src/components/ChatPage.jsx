import { useEffect, useRef } from 'react';
import { AlertCircle, Leaf } from 'lucide-react';
import ChatInput from './ChatInput';
import ChatMessage from './ChatMessage';
import SuggestedQuestions from './SuggestedQuestions';

export default function ChatPage({
  messages,
  inputValue,
  onInputChange,
  onSend,
  sending,
  backendConnected,
  totalDocuments,
  onOpenKnowledgeBase,
}) {
  const scrollEndRef = useRef(null);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-1 flex-col min-h-0">
      {/* Scrollable conversation area */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="mx-auto max-w-3xl space-y-5">
          {!backendConnected && (
            <div className="flex items-start gap-2.5 rounded-2xl border border-clay-ink/25 bg-clay-soft px-4 py-3 text-sm text-clay-ink">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <p className="font-medium">Backend is currently offline</p>
                <p className="text-xs opacity-90 mt-0.5">
                  Start your FastAPI server at <code className="font-mono">http://localhost:8000</code> to ask questions and sync documents.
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
                  No documents are indexed yet.{' '}
                  <button
                    type="button"
                    onClick={onOpenKnowledgeBase}
                    className="font-medium text-forest underline underline-offset-2 hover:text-forest-hover cursor-pointer"
                  >
                    Open Knowledge Base to sync your files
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

      {/* Sticky composer */}
      <div className="border-t border-line/80 bg-cream/95 px-4 sm:px-6 lg:px-8 pt-3 pb-4 backdrop-blur-sm">
        <ChatInput
          value={inputValue}
          onChange={onInputChange}
          onSend={onSend}
          disabled={sending}
        />
      </div>
    </div>
  );
}
