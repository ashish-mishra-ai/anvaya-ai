import { useState, useEffect, useCallback, useRef } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import { Star, Trash2, Check, Loader2, Link2 } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { useNote } from '../hooks/useNotes';
import NoteEditor from '../components/NoteEditor';
import TagBadge from '../components/TagBadge';
import { typeConfig } from '../components/StatsCards';
import * as api from '../api/client';
import type { Note } from '../types';

const NOTE_TYPES = ['note', 'meeting', 'daily', 'idea', 'decision', 'project'] as const;

export default function EditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const isNew = !id || id === 'new';

  const { note: existingNote, loading: noteLoading } = useNote(isNew ? undefined : id);

  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [type, setType] = useState<Note['type']>('note');
  const [isFavorite, setIsFavorite] = useState(false);
  const [tags, setTags] = useState<Array<{ id: string; name: string; color: string | null }>>([]);
  const [tagInput, setTagInput] = useState('');
  const [connections, setConnections] = useState<Note[]>([]);

  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [noteId, setNoteId] = useState<string | null>(isNew ? null : id || null);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);

  // Load existing note
  useEffect(() => {
    if (existingNote) {
      setTitle(existingNote.title);
      setContent(existingNote.content);
      setType(existingNote.type);
      setIsFavorite(existingNote.is_favorite ?? false);
      setTags((existingNote.tags || []).map((t: string) => ({ id: crypto.randomUUID(), name: t, color: null })));
      setNoteId(existingNote.id);
    } else if (isNew) {
      const preTitle = searchParams.get('title');
      if (preTitle) setTitle(preTitle);
    }
  }, [existingNote, isNew, searchParams]);

  // Load connections
  useEffect(() => {
    if (!noteId) return;
    api.getConnections(noteId).then(conns => setConnections(conns.map(c => c.target_note).filter(Boolean))).catch(() => {});
  }, [noteId]);

  // Auto-save
  const save = useCallback(async (data: { title: string; content: string; type: Note['type']; is_favorite: boolean }) => {
    setSaving(true);
    try {
      if (noteId) {
        await api.updateNote(noteId, data);
      } else {
        const created = await api.createNote(data);
        setNoteId(created.id);
        // Replace URL without re-rendering
        window.history.replaceState(null, '', `/notes/${created.id}`);
      }
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch {
      // silent
    } finally {
      setSaving(false);
    }
  }, [noteId]);

  const debouncedSave = useCallback((data: Parameters<typeof save>[0]) => {
    if (saveTimer.current) clearTimeout(saveTimer.current);
    saveTimer.current = setTimeout(() => save(data), 1000);
  }, [save]);

  const handleChange = (field: string, value: string | boolean) => {
    const data = { title, content, type, is_favorite: isFavorite };
    if (field === 'title') { setTitle(value as string); data.title = value as string; }
    if (field === 'content') { setContent(value as string); data.content = value as string; }
    if (field === 'type') { const v = value as Note['type']; setType(v); data.type = v; }
    if (field === 'is_favorite') { setIsFavorite(value as boolean); data.is_favorite = value as boolean; }
    debouncedSave(data);
  };

  const handleAddTag = () => {
    if (!tagInput.trim()) return;
    setTags((prev) => [...prev, { id: crypto.randomUUID(), name: tagInput.trim(), color: null }]);
    setTagInput('');
  };

  const handleDelete = async () => {
    if (!noteId || !window.confirm('Delete this note?')) return;
    try {
      await api.deleteNote(noteId);
      navigate('/notes');
    } catch {
      // silent
    }
  };

  if (noteLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 size={24} className="text-[#6366f1] animate-spin" />
      </div>
    );
  }

  return (
    <div className="flex h-full animate-fade-in">
      {/* Main editor */}
      <div className="flex-1 flex flex-col min-w-0 px-6 py-6">
        {/* Toolbar */}
        <div className="flex items-center justify-between mb-4 gap-4">
          <div className="flex items-center gap-2">
            {/* Type selector */}
            <div className="flex items-center gap-1 bg-[#1a1d27] p-1 rounded-lg border border-[#2e3144]">
              {NOTE_TYPES.map((t) => {
                const cfg = typeConfig[t];
                return (
                  <button
                    key={t}
                    onClick={() => handleChange('type', t)}
                    className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-all ${
                      type === t
                        ? 'text-white'
                        : 'text-[#8b8fa3] hover:text-[#e4e5ea]'
                    }`}
                    style={type === t ? { backgroundColor: cfg.color } : {}}
                  >
                    {cfg.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Save indicator */}
            {saving && <Loader2 size={14} className="text-[#8b8fa3] animate-spin" />}
            {saved && (
              <span className="flex items-center gap-1 text-xs text-[#22c55e]">
                <Check size={12} /> Saved
              </span>
            )}

            {/* Favorite */}
            <button
              onClick={() => handleChange('is_favorite', !isFavorite)}
              className="p-2 rounded-lg hover:bg-[#242736] transition-colors"
            >
              <Star
                size={18}
                className={isFavorite ? 'text-[#f59e0b] fill-[#f59e0b]' : 'text-[#8b8fa3]'}
              />
            </button>

            {/* Delete */}
            {noteId && (
              <button
                onClick={handleDelete}
                className="p-2 rounded-lg hover:bg-[#ef4444]/10 text-[#8b8fa3] hover:text-[#ef4444] transition-colors"
              >
                <Trash2 size={18} />
              </button>
            )}
          </div>
        </div>

        {/* Title */}
        <input
          type="text"
          value={title}
          onChange={(e) => handleChange('title', e.target.value)}
          placeholder="Untitled"
          className="text-2xl font-bold bg-transparent text-[#e4e5ea] placeholder:text-[#2e3144] focus:outline-none mb-2 w-full"
        />

        {/* Tags */}
        <div className="flex items-center gap-2 mb-4 flex-wrap">
          {tags.map((tag) => (
            <TagBadge
              key={tag.id}
              name={tag.name}
              color={tag.color}
              onRemove={() => setTags((prev) => prev.filter((t) => t.id !== tag.id))}
            />
          ))}
          <input
            type="text"
            value={tagInput}
            onChange={(e) => setTagInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAddTag()}
            placeholder="Add tag..."
            className="bg-transparent text-xs text-[#8b8fa3] placeholder:text-[#8b8fa3]/50 focus:outline-none w-24"
          />
        </div>

        {/* Editor */}
        <div className="flex-1 min-h-0">
          <NoteEditor content={content} onChange={(v) => handleChange('content', v)} />
        </div>
      </div>

      {/* Side panel - Connections */}
      {noteId && connections.length > 0 && (
        <div className="w-72 border-l border-[#2e3144] p-4 overflow-y-auto hidden lg:block">
          <h3 className="text-xs font-semibold text-[#8b8fa3] uppercase tracking-wider mb-3 flex items-center gap-1.5">
            <Link2 size={12} /> Related Notes
          </h3>
          <div className="space-y-2">
            {connections.map((n) => (
              <button
                key={n.id}
                onClick={() => navigate(`/notes/${n.id}`)}
                className="w-full text-left p-3 rounded-lg bg-[#1a1d27] border border-[#2e3144] hover:border-[#6366f1]/30 transition-colors"
              >
                <div className="text-sm text-[#e4e5ea] font-medium truncate">{n.title || 'Untitled'}</div>
                <div className="text-[10px] text-[#8b8fa3] mt-1">
                  {formatDistanceToNow(new Date(n.updated_at), { addSuffix: true })}
                </div>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
