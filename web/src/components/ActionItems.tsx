import { CheckSquare, Circle, AlertCircle } from 'lucide-react';
import { format, parseISO } from 'date-fns';
import type { ActionItem } from '../types';
import * as api from '../api/client';

interface ActionItemsProps {
  items: ActionItem[];
  onUpdate?: () => void;
}

const statusConfig: Record<string, { icon: typeof Circle; color: string; label: string }> = {
  todo: { icon: Circle, color: '#8b8fa3', label: 'To Do' },
  done: { icon: CheckSquare, color: '#22c55e', label: 'Done' },
  overdue: { icon: AlertCircle, color: '#ef4444', label: 'Overdue' },
};

export default function ActionItems({ items, onUpdate }: ActionItemsProps) {
  if (!items.length) return null;

  const toggleDone = async (item: ActionItem) => {
    try {
      await api.updateAction(item.id, {
        status: item.status === 'done' ? 'todo' : 'done',
      });
      onUpdate?.();
    } catch {
      // ignore
    }
  };

  return (
    <div className="space-y-2">
      {items.slice(0, 10).map((item) => {
        const cfg = statusConfig[item.status] || statusConfig.todo;
        const Icon = cfg.icon;
        return (
          <div
            key={item.id}
            className="flex items-start gap-3 p-3 rounded-lg bg-[#1a1d27] border border-[#2e3144] hover:border-[#2e3144]/50 transition-colors group"
          >
            <button
              onClick={() => toggleDone(item)}
              className="mt-0.5 shrink-0 transition-colors hover:opacity-80"
            >
              <Icon size={16} style={{ color: cfg.color }} />
            </button>
            <div className="flex-1 min-w-0">
              <p className={`text-sm ${item.status === 'done' ? 'line-through text-[#8b8fa3]' : 'text-[#e4e5ea]'}`}>
                {item.text}
              </p>
              <div className="flex items-center gap-2 mt-1">
                {item.note_title && (
                  <span className="text-[10px] text-[#8b8fa3]">{item.note_title}</span>
                )}
                {item.due_date && (
                  <span className="text-[10px] text-[#f59e0b]">
                    Due {format(parseISO(item.due_date), 'MMM d')}
                  </span>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
