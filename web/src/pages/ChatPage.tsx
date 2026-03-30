import { useState, useEffect } from 'react';
import { MessageSquare, Settings } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import ChatPanel from '../components/ChatPanel';
import * as api from '../api/client';

export default function ChatPage() {
  const [hasProvider, setHasProvider] = useState<boolean | null>(null);
  const navigate = useNavigate();

  useEffect(() => {
    api.getSettings()
      .then((s) => setHasProvider(!!s.ai_provider && !!s.ai_model))
      .catch(() => setHasProvider(true)); // Assume configured if settings API fails
  }, []);

  if (hasProvider === false) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
        <div className="w-20 h-20 rounded-2xl bg-[#6366f1]/10 flex items-center justify-center mb-6">
          <MessageSquare size={32} className="text-[#6366f1]" />
        </div>
        <h2 className="text-xl font-bold text-[#e4e5ea] mb-2">Set up AI to chat</h2>
        <p className="text-sm text-[#8b8fa3] max-w-md mb-6">
          Configure an AI provider in Settings to start chatting with your notes.
        </p>
        <button
          onClick={() => navigate('/settings')}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#6366f1] text-white text-sm font-medium hover:bg-[#5558e6] transition-colors"
        >
          <Settings size={16} />
          Go to Settings
        </button>
      </div>
    );
  }

  return (
    <div className="h-full animate-fade-in">
      <ChatPanel />
    </div>
  );
}
