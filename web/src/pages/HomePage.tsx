import { useNavigate } from 'react-router-dom';
import { Plus, ArrowRight } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { useStats } from '../hooks/useStats';
import StatsCards from '../components/StatsCards';
import QuickCapture from '../components/QuickCapture';
import CalendarHeatmap from '../components/CalendarHeatmap';
import { typeConfig } from '../components/StatsCards';

function getGreeting(): string {
  const h = new Date().getHours();
  if (h < 12) return 'Good morning';
  if (h < 17) return 'Good afternoon';
  return 'Good evening';
}

export default function HomePage() {
  const { stats, loading } = useStats();
  const navigate = useNavigate();

  const hasNotes = stats && stats.total_notes > 0;

  return (
    <div className="max-w-5xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
      {/* Greeting */}
      <div>
        <h1 className="text-2xl font-bold text-[#e4e5ea]">{getGreeting()}</h1>
        <p className="text-sm text-[#8b8fa3] mt-1">Here's what's happening in your knowledge base</p>
      </div>

      {/* Stats */}
      <StatsCards stats={stats} loading={loading} />

      {/* Quick Capture */}
      <div>
        <h2 className="text-sm font-semibold text-[#8b8fa3] uppercase tracking-wider mb-3">Quick Capture</h2>
        <QuickCapture />
      </div>

      {hasNotes ? (
        <>
          {/* Recent Activity */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-semibold text-[#8b8fa3] uppercase tracking-wider">Recent Notes</h2>
              <button
                onClick={() => navigate('/notes')}
                className="flex items-center gap-1 text-xs text-[#6366f1] hover:text-[#818cf8] transition-colors"
              >
                View all <ArrowRight size={12} />
              </button>
            </div>
            <div className="space-y-1">
              {stats?.recent_activity?.slice(0, 10).map((item) => {
                const cfg = typeConfig[item.type] || typeConfig.note;
                return (
                  <button
                    key={item.id}
                    onClick={() => navigate(`/notes/${item.id}`)}
                    className="flex items-center gap-3 w-full px-4 py-3 rounded-lg hover:bg-[#1a1d27] transition-colors text-left group"
                  >
                    <div
                      className="w-2 h-2 rounded-full shrink-0"
                      style={{ backgroundColor: cfg.color }}
                    />
                    <span className="text-sm text-[#e4e5ea] flex-1 truncate group-hover:text-[#6366f1] transition-colors">
                      {item.title || 'Untitled'}
                    </span>
                    <span className="text-[10px] text-[#8b8fa3] shrink-0">
                      {item.updated_at ? formatDistanceToNow(new Date(item.updated_at), { addSuffix: true }) : ''}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Heatmap */}
          <div>
            <h2 className="text-sm font-semibold text-[#8b8fa3] uppercase tracking-wider mb-3">Activity</h2>
            <div className="bg-[#1a1d27] border border-[#2e3144] rounded-xl p-5 overflow-x-auto">
              <CalendarHeatmap
                dailyCounts={stats?.daily_counts || []}
                days={90}
                onDayClick={(date) => navigate(`/calendar?date=${date}`)}
              />
            </div>
          </div>
        </>
      ) : (
        /* Empty state */
        <div className="flex flex-col items-center justify-center py-20 text-center">
          <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-[#6366f1]/20 to-[#8b5cf6]/20 flex items-center justify-center mb-6">
            <Plus size={32} className="text-[#6366f1]" />
          </div>
          <h2 className="text-xl font-bold text-[#e4e5ea] mb-2">Create your first note</h2>
          <p className="text-sm text-[#8b8fa3] max-w-md mb-6">
            Start building your second brain. Capture ideas, meeting notes, decisions, and more.
          </p>
          <button
            onClick={() => navigate('/notes/new')}
            className="px-6 py-3 rounded-xl bg-[#6366f1] text-white text-sm font-medium hover:bg-[#5558e6] transition-colors"
          >
            Create Note
          </button>
        </div>
      )}
    </div>
  );
}
