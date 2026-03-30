import { useState, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { Flame, Calendar as CalIcon, X } from 'lucide-react';
import { format, parseISO } from 'date-fns';
import CalendarHeatmap from '../components/CalendarHeatmap';
import { useStats } from '../hooks/useStats';
import * as api from '../api/client';
import type { Note } from '../types';
import { typeConfig } from '../components/StatsCards';

export default function CalendarPage() {
  const { stats, loading } = useStats();
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedDate, setSelectedDate] = useState<string | null>(searchParams.get('date'));
  const [dayNotes, setDayNotes] = useState<Note[]>([]);
  const [dayLoading, setDayLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!selectedDate) return;
    setDayLoading(true);
    api.getNotesByDate(selectedDate)
      .then(setDayNotes)
      .catch(() => setDayNotes([]))
      .finally(() => setDayLoading(false));
  }, [selectedDate]);

  const handleDayClick = (date: string) => {
    setSelectedDate(date);
    setSearchParams({ date });
  };

  return (
    <div className="flex h-full animate-fade-in">
      {/* Main content */}
      <div className="flex-1 px-6 py-8 overflow-y-auto">
        <div className="max-w-5xl mx-auto space-y-8">
          {/* Header */}
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-[#e4e5ea] flex items-center gap-3">
                <CalIcon size={24} className="text-[#6366f1]" />
                Activity Calendar
              </h1>
              <p className="text-sm text-[#8b8fa3] mt-1">Your writing activity over the past year</p>
            </div>
            {stats && (
              <div className="flex items-center gap-2 bg-[#1a1d27] border border-[#2e3144] rounded-xl px-4 py-3">
                <Flame size={20} className="text-[#f59e0b]" />
                <div>
                  <div className="text-lg font-bold text-[#e4e5ea]">{stats.streak_days}</div>
                  <div className="text-[10px] text-[#8b8fa3]">day streak</div>
                </div>
              </div>
            )}
          </div>

          {/* Heatmap */}
          <div className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-6 overflow-x-auto">
            {loading ? (
              <div className="h-32 flex items-center justify-center">
                <div className="w-6 h-6 border-2 border-[#6366f1] border-t-transparent rounded-full animate-spin" />
              </div>
            ) : (
              <CalendarHeatmap
                dailyCounts={stats?.daily_counts || []}
                days={365}
                onDayClick={handleDayClick}
              />
            )}
          </div>

          {/* Stats summary */}
          {stats && (
            <div className="grid grid-cols-3 gap-4">
              <div className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-4 text-center">
                <div className="text-xl font-bold text-[#e4e5ea]">{stats.notes_this_week}</div>
                <div className="text-xs text-[#8b8fa3] mt-1">This week</div>
              </div>
              <div className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-4 text-center">
                <div className="text-xl font-bold text-[#e4e5ea]">{stats.total_notes}</div>
                <div className="text-xs text-[#8b8fa3] mt-1">Total notes</div>
              </div>
              <div className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-4 text-center">
                <div className="text-xl font-bold text-[#e4e5ea]">
                  {stats.daily_counts?.length || 0}
                </div>
                <div className="text-xs text-[#8b8fa3] mt-1">Active days</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Side panel - Day notes */}
      {selectedDate && (
        <div className="w-80 border-l border-[#2e3144] bg-[#1a1d27] overflow-y-auto animate-fade-in">
          <div className="p-4 border-b border-[#2e3144] flex items-center justify-between">
            <div>
              <div className="text-sm font-semibold text-[#e4e5ea]">
                {format(parseISO(selectedDate), 'MMMM d, yyyy')}
              </div>
              <div className="text-xs text-[#8b8fa3] mt-0.5">
                {dayNotes.length} note{dayNotes.length !== 1 ? 's' : ''}
              </div>
            </div>
            <button
              onClick={() => { setSelectedDate(null); setSearchParams({}); }}
              className="p-1.5 rounded-lg hover:bg-[#242736] text-[#8b8fa3] transition-colors"
            >
              <X size={16} />
            </button>
          </div>

          <div className="p-4 space-y-2">
            {dayLoading ? (
              <div className="flex justify-center py-8">
                <div className="w-5 h-5 border-2 border-[#6366f1] border-t-transparent rounded-full animate-spin" />
              </div>
            ) : dayNotes.length > 0 ? (
              dayNotes.map((note) => {
                const cfg = typeConfig[note.type] || typeConfig.note;
                return (
                  <button
                    key={note.id}
                    onClick={() => navigate(`/notes/${note.id}`)}
                    className="w-full text-left p-3 rounded-lg bg-[#0f1117] border border-[#2e3144] hover:border-[#6366f1]/30 transition-colors"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <div className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: cfg.color }} />
                      <span className="text-sm text-[#e4e5ea] font-medium truncate">{note.title || 'Untitled'}</span>
                    </div>
                    <p className="text-[11px] text-[#8b8fa3] line-clamp-2 pl-3.5">
                      {note.content?.replace(/[#*`>\-\[\]]/g, '').slice(0, 100) || ''}
                    </p>
                  </button>
                );
              })
            ) : (
              <p className="text-sm text-[#8b8fa3] text-center py-8">No notes on this day</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
