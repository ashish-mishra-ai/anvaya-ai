import { FileText, Zap, Target, Lightbulb, FolderKanban, CalendarDays } from 'lucide-react';
import { FileText as FileIcon, Link, CheckSquare, Flame } from 'lucide-react';
import type { Stats } from '../types';

const cardConfig = [
  { key: 'total_notes', label: 'Total Notes', icon: FileIcon, color: '#6366f1' },
  { key: 'total_connections', label: 'Connections', icon: Link, color: '#8b5cf6' },
  { key: 'total_action_items', label: 'Action Items', icon: CheckSquare, color: '#f59e0b' },
  { key: 'streak_days', label: 'Day Streak', icon: Flame, color: '#22c55e' },
] as const;

interface StatsCardsProps {
  stats: Stats | null;
  loading?: boolean;
}

export default function StatsCards({ stats, loading }: StatsCardsProps) {
  return (
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
      {cardConfig.map(({ key, label, icon: Icon, color }) => (
        <div
          key={key}
          className="group relative bg-[#1a1d27] border border-[#2e3144] rounded-xl p-5 hover:border-[#2e3144]/0 transition-all duration-300"
        >
          <div
            className="absolute inset-0 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity duration-300"
            style={{
              background: `linear-gradient(135deg, ${color}08, ${color}15)`,
              border: `1px solid ${color}30`,
              borderRadius: '0.75rem',
            }}
          />
          <div className="relative">
            <div className="flex items-center justify-between mb-3">
              <div
                className="w-9 h-9 rounded-lg flex items-center justify-center"
                style={{ backgroundColor: `${color}15` }}
              >
                <Icon size={18} style={{ color }} />
              </div>
            </div>
            <div className="text-2xl font-bold text-[#e4e5ea]">
              {loading ? (
                <div className="w-12 h-7 bg-[#242736] rounded animate-pulse" />
              ) : (
                (stats as any)?.[key] ?? 0
              )}
            </div>
            <div className="text-xs text-[#8b8fa3] mt-1">{label}</div>
          </div>
        </div>
      ))}
    </div>
  );
}

// Type badge colors
export const typeConfig: Record<string, { label: string; color: string; icon: typeof FileText }> = {
  note: { label: 'Note', color: '#6366f1', icon: FileText },
  meeting: { label: 'Meeting', color: '#22c55e', icon: CalendarDays },
  daily: { label: 'Daily', color: '#f59e0b', icon: Zap },
  idea: { label: 'Idea', color: '#ec4899', icon: Lightbulb },
  decision: { label: 'Decision', color: '#ef4444', icon: Target },
  project: { label: 'Project', color: '#8b5cf6', icon: FolderKanban },
};
