import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Send, FileText, Sparkles, Mic } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { ChatMessage } from '../types';
import * as api from '../api/client';

interface ChatPanelProps {
  showSources?: boolean;
}

export default function ChatPanel({ showSources = true }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const audioInputRef = useRef<HTMLInputElement>(null);
  const [transcribing, setTranscribing] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const send = async () => {
    if (!input.trim() || loading) return;
    const userMsg: ChatMessage = { role: 'user', content: input.trim() };
    const updated = [...messages, userMsg];
    setMessages(updated);
    setInput('');
    setLoading(true);

    try {
      const reply = await api.chat(updated);
      setMessages((prev) => [...prev, reply]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, I encountered an error. Please check your AI settings.' },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const onAudioPick = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setTranscribing(true);
    try {
      const r = await api.transcribeMeetingAudio(file);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Recorded and transcribed as **${r.title}**. Preview: ${r.text_preview.slice(0, 400)}${r.text_preview.length > 400 ? '…' : ''}`,
        },
      ]);
      navigate(`/notes/${r.note_id}`);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Transcription failed (install server extras: \`pip install anvaya[meeting]\`). ${String(err)}`,
        },
      ]);
    } finally {
      setTranscribing(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    const el = inputRef.current;
    if (el) {
      el.style.height = 'auto';
      el.style.height = Math.min(el.scrollHeight, 150) + 'px';
    }
  }, [input]);

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-4">
        {messages.length === 0 && !loading && (
          <div className="flex flex-col items-center justify-center h-full text-center">
            <div className="w-16 h-16 rounded-2xl bg-[#6366f1]/10 flex items-center justify-center mb-4">
              <Send size={28} className="text-[#6366f1]" />
            </div>
            <h3 className="text-lg font-semibold text-[#e4e5ea] mb-2">Ask anything about your notes</h3>
            <p className="text-sm text-[#8b8fa3] max-w-md">
              I can help you find connections, summarize ideas, or explore your knowledge base.
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div
            key={i}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}
          >
            <div
              className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-[#6366f1] text-white rounded-br-md'
                  : 'bg-[#1a1d27] text-[#e4e5ea] border border-[#2e3144] rounded-bl-md'
              }`}
            >
              {msg.role === 'assistant' ? (
                <div className="markdown-preview">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                </div>
              ) : (
                msg.content
              )}

              {/* Sources */}
              {showSources && msg.sources && msg.sources.length > 0 && (
                <div className="mt-3 pt-3 border-t border-[#2e3144] space-y-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] text-[#8b8fa3] uppercase tracking-wider">Sources</span>
                    {msg.graph_hops != null && msg.graph_hops > 0 && (
                      <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-[#6366f1]/10 text-[#6366f1]">
                        🔗 {msg.graph_hops}-hop graph
                      </span>
                    )}
                  </div>
                  {msg.sources.map((s) => (
                    <button
                      key={s.note_id}
                      onClick={() => navigate(`/notes/${s.note_id}`)}
                      className="flex items-center gap-2 w-full text-left px-2 py-1.5 rounded-md hover:bg-[#242736] transition-colors"
                    >
                      <FileText size={12} className="text-[#6366f1] shrink-0" />
                      <span className="text-xs text-[#6366f1] truncate">{s.title}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Compounded insight badge */}
              {msg.compounded && (
                <div className="mt-2 pt-2 border-t border-[#2e3144]">
                  <button
                    onClick={() => navigate(`/notes/${msg.compounded!.note_id}`)}
                    className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg bg-[#a855f7]/10 hover:bg-[#a855f7]/20 transition-colors w-full text-left"
                  >
                    <Sparkles size={12} className="text-[#a855f7] shrink-0" />
                    <span className="text-[10px] text-[#a855f7] font-medium">Saved as insight</span>
                    <span className="text-[10px] text-[#8b8fa3] truncate ml-auto">{msg.compounded.title.replace('Insight: ', '')}</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {loading && (
          <div className="flex justify-start animate-fade-in">
            <div className="bg-[#1a1d27] border border-[#2e3144] rounded-2xl rounded-bl-md px-4 py-3 flex gap-1.5">
              <div className="w-2 h-2 rounded-full bg-[#8b8fa3] typing-dot" />
              <div className="w-2 h-2 rounded-full bg-[#8b8fa3] typing-dot" />
              <div className="w-2 h-2 rounded-full bg-[#8b8fa3] typing-dot" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="border-t border-[#2e3144] p-4">
        <input
          ref={audioInputRef}
          type="file"
          accept="audio/*,.webm,.ogg,.wav,.mp3,.m4a"
          className="hidden"
          onChange={onAudioPick}
        />
        <div className="flex items-end gap-3 bg-[#1a1d27] border border-[#2e3144] rounded-xl px-4 py-3 focus-within:border-[#6366f1]/40 transition-colors">
          <button
            type="button"
            title="Upload voice note (local STT)"
            disabled={transcribing || loading}
            onClick={() => audioInputRef.current?.click()}
            className="shrink-0 w-8 h-8 rounded-lg border border-[#2e3144] flex items-center justify-center text-[#8b8fa3] hover:text-[#e4e5ea] hover:border-[#6366f1]/40 disabled:opacity-30"
          >
            <Mic size={16} />
          </button>
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your notes..."
            rows={1}
            className="flex-1 bg-transparent text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3] focus:outline-none resize-none leading-relaxed"
          />
          <button
            onClick={send}
            disabled={!input.trim() || loading}
            className="shrink-0 w-8 h-8 rounded-lg bg-[#6366f1] flex items-center justify-center text-white disabled:opacity-30 hover:bg-[#5558e6] transition-all"
          >
            <Send size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
