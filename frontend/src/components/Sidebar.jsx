import {
  BookOpen,
  FileText,
  Leaf,
  MessageSquare,
  Plus,
  Settings,
  Trash2,
  User,
  X,
} from 'lucide-react';
import BackendStatus from './BackendStatus';

export default function Sidebar({
  activePage,
  onNavigate,
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewChat,
  onDeleteConversation,
  health,
  isOpen,
  onClose,
}) {
  const navItems = [
    { id: 'knowledge', label: 'Knowledge Base', icon: BookOpen },
    { id: 'documents', label: 'Documents', icon: FileText },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  const handleNav = (page) => {
    onNavigate(page);
    onClose?.();
  };

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-bark/20 backdrop-blur-[1px] lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col bg-paper border-r border-line transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Sidebar navigation"
      >
        {/* Brand header */}
        <div className="flex items-start justify-between gap-2 px-5 pt-5 pb-4">
          <button
            type="button"
            onClick={() => handleNav('chat')}
            className="flex items-center gap-3 text-left group"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-forest text-paper shadow-sm transition-transform duration-200 group-hover:scale-[1.03]">
              <Leaf className="h-5 w-5" strokeWidth={1.8} />
            </div>
            <div>
              <h1 className="font-serif text-lg font-semibold leading-tight text-bark">
                Highwatch
              </h1>
              <p className="text-[11px] text-bark-muted leading-snug">
                Your knowledge, thoughtfully connected.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close sidebar"
            className="rounded-lg p-1.5 text-bark-muted hover:bg-beige lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* New Chat button */}
        <div className="px-4 pb-3">
          <button
            type="button"
            onClick={() => {
              onNewChat();
              onClose?.();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-forest px-4 py-2.5 text-sm font-medium text-paper shadow-sm transition-colors hover:bg-forest-hover cursor-pointer"
          >
            <Plus className="h-4 w-4" />
            New Chat
          </button>
        </div>

        {/* Scrollable middle section */}
        <div className="flex-1 overflow-y-auto px-3 py-2 space-y-5">
          {/* Primary pages */}
          <nav className="space-y-1">
            {navItems.map(({ id, label, icon: Icon }) => {
              const isActive = activePage === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => handleNav(id)}
                  className={`flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium transition-colors cursor-pointer ${
                    isActive
                      ? 'bg-sage-soft text-forest border border-sage-border'
                      : 'text-bark-muted hover:bg-beige hover:text-bark border border-transparent'
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" strokeWidth={1.8} />
                  {label}
                </button>
              );
            })}
          </nav>

          {/* Recent conversations */}
          <div>
            <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-bark-soft">
              Recent chats
            </p>
            {conversations.length === 0 ? (
              <p className="px-3 py-2 text-xs text-bark-soft italic">
                Your conversations will appear here.
              </p>
            ) : (
              <div className="space-y-0.5">
                {conversations.map((conv) => {
                  const isActive =
                    activePage === 'chat' && conv.id === activeConversationId;
                  return (
                    <div
                      key={conv.id}
                      className={`group flex items-center gap-1 rounded-xl px-2 py-1.5 transition-colors ${
                        isActive
                          ? 'bg-beige text-bark'
                          : 'text-bark-muted hover:bg-beige/60 hover:text-bark'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => {
                          onSelectConversation(conv.id);
                          onClose?.();
                        }}
                        className="flex flex-1 items-center gap-2 min-w-0 text-left text-sm cursor-pointer px-1"
                      >
                        <MessageSquare
                          className="h-3.5 w-3.5 shrink-0 opacity-70"
                          strokeWidth={1.8}
                        />
                        <span className="truncate">{conv.title}</span>
                      </button>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onDeleteConversation(conv.id);
                        }}
                        title="Delete conversation"
                        aria-label={`Delete ${conv.title}`}
                        className="rounded-lg p-1 text-bark-soft opacity-0 group-hover:opacity-100 hover:bg-sand hover:text-clay-ink transition-all cursor-pointer"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Bottom status & profile */}
        <div className="border-t border-line p-3 space-y-2.5">
          <BackendStatus
            connected={health.connected}
            checking={health.checking}
            docCount={health.totalDocuments}
            chunkCount={health.totalChunks}
            onRetry={health.refresh}
          />
          <div className="flex items-center gap-2.5 px-2 py-1">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-sand text-bark-muted">
              <User className="h-4 w-4" strokeWidth={1.8} />
            </div>
            <div className="min-w-0">
              <p className="text-xs font-medium text-bark truncate">Local Workspace</p>
              <p className="text-[11px] text-bark-soft truncate">Research Assistant</p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
