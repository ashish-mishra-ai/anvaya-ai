import { useNavigate } from 'react-router-dom';
import { Star, Trash2 } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import type { Note } from '../types';
import TagBadge from './TagBadge';
import { typeConfig } from './StatsCards';
import * as api from '../api/client';

interface NoteCardProps {
  note: Note;
  onDelete?: (id: string) => void;
}

export default function NoteCard({ note, onDelete }: NoteCardProps) {
  const navigate = useNavigate();

  const handleDelete = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm(`Delete "${note.title || 'Untitled'}"?`)) return;
    try {
      await api.deleteNote(note.id);
      onDelete?.(note.id);
    } catch {
      // silent
    }
  };
  const cfg = typeConfig[note.type] || typeConfig.note;
  const preview = note.content?.replace(/[#*`>\-\[\]]/g, '').slice(0, 120) || '';

  return (
    <div
      onClick={() => navigate(`/notes/${note.id}`)}
      className="group relative bg-[#1a1d27] border border-[#2e3144] rounded-xl p-5 cursor-pointer transition-all duration-200 hover:border-[#6366f1]/30 hover:shadow-[0_0_20px_-5px_rgba(99,102,241,0.15)]"
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-2">
        <h3 className="text-sm font-semibold text-[#e4e5ea] line-clamp-1 flex-1">
          {note.title || 'Untitled'}
        </h3>
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={handleDelete}
            className="p-1 rounded-md opacity-0 group-hover:opacity-100 hover:bg-[#ef4444]/10 text-[#8b8fa3] hover:text-[#ef4444] transition-all"
            title="Delete note"
          >
            <Trash2 size={14} />
          </button>
          {note.is_favorite && <Star size={14} className="text-[#f59e0b] fill-[#f59e0b]" />}
          <span
            className="text-[10px] font-medium px-2 py-0.5 rounded-full"
            style={{ backgroundColor: `${cfg.color}18`, color: cfg.color }}
          >
            {cfg.label}
          </span>
        </div>
      </div>

      {/* Preview */}
      {preview && (
        <p className="text-xs text-[#8b8fa3] line-clamp-2 mb-3 leading-relaxed">{preview}</p>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 flex-wrap">
          {note.tags?.slice(0, 3).map((tag) => (
            <TagBadge key={tag.id || tag.name} name={tag.name} color={tag.color} small />
          ))}
          {(note.tags?.length || 0) > 3 && (
            <span className="text-[10px] text-[#8b8fa3]">+{note.tags.length - 3}</span>
          )}
        </div>
        <span className="text-[10px] text-[#8b8fa3] shrink-0">
          {formatDistanceToNow(new Date(note.updated_at), { addSuffix: true })}
        </span>
      </div>
    </div>
  );
}
