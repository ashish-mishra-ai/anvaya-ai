import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Zap } from 'lucide-react';
import * as api from '../api/client';

export default function QuickCapture() {
  const [value, setValue] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async () => {
    if (!value.trim() || loading) return;
    setLoading(true);
    try {
      const note = await api.createNote({ title: value.trim(), content: '', type: 'note' });
      navigate(`/notes/${note.id}`);
    } catch {
      // If API fails, navigate to new note with title pre-filled via query param
      navigate(`/notes/new?title=${encodeURIComponent(value.trim())}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative group">
      <div className="absolute -inset-0.5 bg-gradient-to-r from-[#6366f1] to-[#8b5cf6] rounded-xl opacity-0 group-hover:opacity-20 transition-opacity blur-sm" />
      <div className="relative flex items-center bg-[#1a1d27] border border-[#2e3144] rounded-xl overflow-hidden">
        <Zap size={18} className="ml-4 text-[#6366f1] shrink-0" />
        <input
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
          placeholder="Capture a thought..."
          className="flex-1 bg-transparent px-3 py-3.5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3] focus:outline-none"
        />
        {value.trim() && (
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="px-4 py-2 mr-2 rounded-lg bg-[#6366f1] text-white text-xs font-medium hover:bg-[#5558e6] transition-colors disabled:opacity-50"
          >
            {loading ? '...' : 'Create'}
          </button>
        )}
      </div>
    </div>
  );
}
