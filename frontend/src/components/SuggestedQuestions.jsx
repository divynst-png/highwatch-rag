import { BookText, Compass, FileSearch, ShieldCheck } from 'lucide-react';

const SUGGESTIONS = [
  {
    text: 'What is our refund policy?',
    icon: BookText,
  },
  {
    text: 'What is the hotel limit for grade G7 in a Tier 2 city?',
    icon: Compass,
  },
  {
    text: 'What are our company policies on compliance?',
    icon: ShieldCheck,
  },
  {
    text: 'What should I do if I lose my laptop?',
    icon: FileSearch,
  },
];

export default function SuggestedQuestions({ onSelect, disabled }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-2xl mx-auto">
      {SUGGESTIONS.map(({ text, icon: Icon }) => (
        <button
          key={text}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(text)}
          className="group flex items-start gap-3 rounded-2xl border border-line bg-paper px-4 py-3.5 text-left shadow-[0_1px_2px_rgba(44,42,38,0.04)] transition-all duration-150 hover:border-sage-border hover:bg-sage-soft/50 hover:shadow-[0_4px_12px_rgba(47,82,65,0.06)] disabled:opacity-50 cursor-pointer"
        >
          <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-beige text-forest transition-colors group-hover:bg-paper">
            <Icon className="h-4 w-4" strokeWidth={1.8} />
          </span>
          <span className="text-sm font-medium text-bark leading-snug pt-1">
            {text}
          </span>
        </button>
      ))}
    </div>
  );
}
