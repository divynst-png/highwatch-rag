import { useCallback, useEffect, useState } from 'react';
import { Menu } from 'lucide-react';
import {
  askQuestion,
  checkHealth,
  getDocuments,
  getStatus,
  uploadDocuments,
} from './api/client';
import ChatPage from './components/ChatPage';
import KnowledgeBasePage from './components/KnowledgeBasePage';
import SettingsPage from './components/SettingsPage';
import Sidebar from './components/Sidebar';

const STORAGE_KEY = 'highwatch_conversations_v1';

function loadConversations() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function createId() {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
}

export default function App() {
  const [activePage, setActivePage] = useState('chat');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [conversations, setConversations] = useState(loadConversations);
  const [activeConversationId, setActiveConversationId] = useState(
    () => loadConversations()[0]?.id || null
  );
  const [inputValue, setInputValue] = useState('');
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadNotice, setUploadNotice] = useState(null);

  const [health, setHealth] = useState({
    connected: false,
    checking: true,
    totalDocuments: 0,
    totalChunks: 0,
  });
  const [documents, setDocuments] = useState([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [docsError, setDocsError] = useState(null);
  const [status, setStatus] = useState(null);
  const [statusError, setStatusError] = useState(null);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
    } catch {
      // Ignore storage quota errors
    }
  }, [conversations]);

  const refreshHealth = useCallback(async () => {
    setHealth((prev) => ({ ...prev, checking: true }));
    try {
      const data = await checkHealth();
      setHealth({
        connected: data.status === 'ok',
        checking: false,
        totalDocuments: data.total_documents ?? 0,
        totalChunks: data.total_chunks ?? 0,
      });
    } catch {
      setHealth({
        connected: false,
        checking: false,
        totalDocuments: 0,
        totalChunks: 0,
      });
    }
  }, []);

  const refreshDocuments = useCallback(async () => {
    setLoadingDocs(true);
    setDocsError(null);
    try {
      const data = await getDocuments();
      setDocuments(Array.isArray(data) ? data : []);
    } catch (err) {
      setDocsError(err.message);
    } finally {
      setLoadingDocs(false);
    }
  }, []);

  const refreshStatus = useCallback(async () => {
    setStatusError(null);
    try {
      const data = await getStatus();
      setStatus(data);
    } catch (err) {
      setStatusError(err.message);
    }
  }, []);

  const refreshAll = useCallback(async () => {
    await Promise.all([refreshHealth(), refreshDocuments(), refreshStatus()]);
  }, [refreshHealth, refreshDocuments, refreshStatus]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const activeConversation =
    conversations.find((c) => c.id === activeConversationId) || null;
  const activeMessages = activeConversation?.messages || [];

  const handleNewChat = () => {
    setActiveConversationId(null);
    setInputValue('');
    setActivePage('chat');
  };

  const handleSelectConversation = (id) => {
    setActiveConversationId(id);
    setActivePage('chat');
  };

  const handleDeleteConversation = (id) => {
    setConversations((prev) => {
      const next = prev.filter((c) => c.id !== id);
      if (activeConversationId === id) {
        setActiveConversationId(next[0]?.id || null);
      }
      return next;
    });
  };

  const handleUploadFiles = async (files) => {
    if (!files?.length || uploading) return;
    setUploading(true);
    setUploadNotice(null);
    try {
      const res = await uploadDocuments(files, 'Uploads');
      const count = res.uploaded?.length || 0;
      const names = (res.uploaded || []).map((u) => u.file_name).join(', ');
      if (count > 0) {
        setUploadNotice({
          type: 'success',
          message: `Added ${count} document${count === 1 ? '' : 's'} (${names}). You can ask questions about them right away!`,
        });
      } else if (res.failed?.length) {
        setUploadNotice({
          type: 'error',
          message: res.failed.map((f) => `${f.file_name}: ${f.reason}`).join(' · '),
        });
      }
      await refreshAll();
    } catch (err) {
      setUploadNotice({ type: 'error', message: err.message });
    } finally {
      setUploading(false);
    }
  };

  const handleSend = async (rawQuery) => {
    const query = rawQuery.trim();
    if (!query || sending) return;

    setSending(true);
    setInputValue('');
    setActivePage('chat');

    const userMsg = {
      id: createId(),
      role: 'user',
      content: query,
    };
    const loadingMsgId = createId();
    const loadingMsg = {
      id: loadingMsgId,
      role: 'assistant',
      content: '',
      loading: true,
    };

    let targetConvId = activeConversationId;
    if (!targetConvId) {
      targetConvId = createId();
      const newConv = {
        id: targetConvId,
        title: query.length > 38 ? `${query.slice(0, 38)}…` : query,
        messages: [userMsg, loadingMsg],
      };
      setConversations((prev) => [newConv, ...prev]);
      setActiveConversationId(targetConvId);
    } else {
      setConversations((prev) =>
        prev.map((c) =>
          c.id === targetConvId
            ? { ...c, messages: [...c.messages, userMsg, loadingMsg] }
            : c
        )
      );
    }

    try {
      const res = await askQuestion({ query, includeChunks: true });
      const assistantMsg = {
        id: loadingMsgId,
        role: 'assistant',
        content: res.answer,
        sources: res.sources || [],
        chunks: res.chunks || [],
        cached: Boolean(res.cached),
        providerUsed: res.provider_used || '',
        latencyMs: res.latency_ms,
        loading: false,
      };
      setConversations((prev) =>
        prev.map((c) =>
          c.id === targetConvId
            ? {
                ...c,
                messages: c.messages.map((m) =>
                  m.id === loadingMsgId ? assistantMsg : m
                ),
              }
            : c
        )
      );
      refreshStatus();
    } catch (err) {
      const errorMsg = {
        id: loadingMsgId,
        role: 'assistant',
        content: err.message,
        isError: true,
        loading: false,
      };
      setConversations((prev) =>
        prev.map((c) =>
          c.id === targetConvId
            ? {
                ...c,
                messages: c.messages.map((m) =>
                  m.id === loadingMsgId ? errorMsg : m
                ),
              }
            : c
        )
      );
      if (err.isNetworkError) {
        refreshHealth();
      }
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-screen max-h-dvh overflow-hidden bg-cream text-bark">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        conversations={conversations}
        activeConversationId={activeConversationId}
        onSelectConversation={handleSelectConversation}
        onNewChat={handleNewChat}
        onDeleteConversation={handleDeleteConversation}
        health={{ ...health, refresh: refreshAll }}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="flex flex-1 flex-col min-w-0 min-h-0">
        {/* Compact mobile top bar */}
        <header className="flex items-center justify-between border-b border-line bg-paper px-4 py-3 lg:hidden">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            aria-label="Open sidebar"
            className="rounded-lg p-1.5 text-bark hover:bg-beige"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="font-serif text-base font-semibold text-bark">
            Highwatch
          </span>
          <span
            className={`h-2.5 w-2.5 rounded-full ${
              health.connected ? 'bg-forest' : 'bg-clay-ink'
            }`}
            title={health.connected ? 'Backend connected' : 'Backend offline'}
          />
        </header>

        {activePage === 'chat' && (
          <ChatPage
            messages={activeMessages}
            inputValue={inputValue}
            onInputChange={setInputValue}
            onSend={handleSend}
            onUploadFiles={handleUploadFiles}
            uploading={uploading}
            uploadNotice={uploadNotice}
            onDismissUploadNotice={() => setUploadNotice(null)}
            sending={sending}
            backendConnected={health.connected}
            totalDocuments={health.totalDocuments}
            onOpenKnowledgeBase={() => setActivePage('knowledge')}
          />
        )}

        {(activePage === 'knowledge' || activePage === 'documents') && (
          <KnowledgeBasePage
            mode={activePage}
            documents={documents}
            loadingDocs={loadingDocs}
            docsError={docsError}
            backendConnected={health.connected}
            onAfterSync={refreshAll}
          />
        )}

        {activePage === 'settings' && (
          <SettingsPage
            status={status}
            statusError={statusError}
            onRefreshStatus={refreshAll}
          />
        )}
      </div>
    </div>
  );
}
