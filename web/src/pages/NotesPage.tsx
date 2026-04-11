import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { useNotes } from '../hooks/useNotes';
import { useSearch } from '../hooks/useSearch';
import type { Note } from '../types';
import SearchBar from '../components/SearchBar';
import NoteCard from '../components/NoteCard';

const FILTERS = [
  { key: 'all', label: 'All' },
  { key: 'note', label: 'Notes' },
  { key: 'meeting', label: 'Meetings' },
  { key: 'idea', label: 'Ideas' },
  { key: 'decision', label: 'Decisions' },
  { key: 'project', label: 'Projects' },
  { key: 'favorites', label: '★ Favorites' },
];

const SORTS = [
  { key: 'recent', label: 'Recent' },
  { key: 'oldest', label: 'Oldest' },
  { key: 'alpha', label: 'A-Z' },
];

export default function NotesPage() {
  const [filter, setFilter] = useState('all');
  const [sort, setSort] = useState('recent');
  const navigate = useNavigate();

  const { notes, loading, reload } = useNotes({
    type: filter !== 'all' && filter !== 'favorites' ? filter : undefined,
    favorite: filter === 'favorites' ? true : undefined,
    sort,
  });

  const { results, loading: searchLoading, query, mode, setMode, search } = useSearch();

  const displayNotes = useMemo(() => {
    if (query.trim()) {
      return results.map((r) => r.note).filter((n): n is Note => !!n);
    }

    const sorted = [...notes];
    if (sort === 'oldest') sorted.reverse();
    if (sort === 'alpha') sorted.sort((a, b) => (a.title || '').localeCompare(b.title || ''));
    return sorted;
  }, [notes, results, query, sort]);

  return (
    <div className="max-w-5xl mx-auto px-6 py-8 space-y-6 animate-fade-in">
      {/* Search */}
      <SearchBar
        value={query}
        onChange={search}
        placeholder="Search your notes..."
        mode={mode}
        onModeChange={setMode}
      />

      {/* Filters + Sort */}
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              onClick={() => setFilter(f.key)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all ${
                filter === f.key
                  ? 'bg-[#6366f1] text-white'
                  : 'bg-[#1a1d27] border border-[#2e3144] text-[#8b8fa3] hover:text-[#e4e5ea] hover:border-[#6366f1]/30'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-1.5">
          {SORTS.map((s) => (
            <button
              key={s.key}
              onClick={() => setSort(s.key)}
              className={`px-2.5 py-1 rounded-md text-[11px] font-medium transition-all ${
                sort === s.key
                  ? 'bg-[#242736] text-[#e4e5ea]'
                  : 'text-[#8b8fa3] hover:text-[#e4e5ea]'
              }`}
            >
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {/* Notes Grid */}
      {loading || searchLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-5 space-y-3 animate-pulse">
              <div className="h-4 bg-[#242736] rounded w-3/4" />
              <div className="h-3 bg-[#242736] rounded w-full" />
              <div className="h-3 bg-[#242736] rounded w-1/2" />
            </div>
          ))}
        </div>
      ) : displayNotes.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {displayNotes.map((note) => (
            <NoteCard key={note.id} note={note} onDelete={() => reload()} />
          ))}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <p className="text-[#8b8fa3] text-sm">
            {query ? 'No notes found matching your search' : 'No notes yet'}
          </p>
          {!query && (
            <button
              onClick={() => navigate('/notes/new')}
              className="mt-4 px-5 py-2.5 rounded-xl bg-[#6366f1] text-white text-sm font-medium hover:bg-[#5558e6] transition-colors"
            >
              Create your first note
            </button>
          )}
        </div>
      )}
    </div>
  );
}
