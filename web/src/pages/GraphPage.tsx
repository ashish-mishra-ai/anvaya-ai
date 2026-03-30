import { useState, useEffect } from 'react';
import { Network } from 'lucide-react';
import GraphView from '../components/GraphView';
import * as api from '../api/client';
import type { GraphData } from '../types';

export default function GraphPage() {
  const [data, setData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getGraph()
      .then(setData)
      .catch(() => setData({ nodes: [], edges: [] }))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-8 h-8 border-2 border-[#6366f1] border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!data || data.nodes.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center animate-fade-in">
        <div className="w-20 h-20 rounded-2xl bg-[#6366f1]/10 flex items-center justify-center mb-6">
          <Network size={32} className="text-[#6366f1]" />
        </div>
        <h2 className="text-xl font-bold text-[#e4e5ea] mb-2">Your Knowledge Graph</h2>
        <p className="text-sm text-[#8b8fa3] max-w-md">
          Add some notes to see connections form between your ideas. The graph builds automatically as AI discovers relationships.
        </p>
      </div>
    );
  }

  return (
    <div className="h-full w-full relative animate-fade-in">
      {/* Legend */}
      <div className="absolute top-4 right-4 z-10 bg-[#1a1d27]/90 backdrop-blur-sm border border-[#2e3144] rounded-xl px-4 py-3 space-y-1.5">
        {[
          { label: 'Note', color: '#6366f1' },
          { label: 'Meeting', color: '#22c55e' },
          { label: 'Daily', color: '#f59e0b' },
          { label: 'Idea', color: '#ec4899' },
          { label: 'Decision', color: '#ef4444' },
          { label: 'Project', color: '#8b5cf6' },
        ].map((item) => (
          <div key={item.label} className="flex items-center gap-2">
            <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
            <span className="text-[10px] text-[#8b8fa3]">{item.label}</span>
          </div>
        ))}
      </div>

      {/* Stats */}
      <div className="absolute top-4 left-4 z-10 bg-[#1a1d27]/90 backdrop-blur-sm border border-[#2e3144] rounded-xl px-4 py-3">
        <div className="text-xs text-[#8b8fa3]">
          <span className="text-[#e4e5ea] font-semibold">{data.nodes.length}</span> nodes ·{' '}
          <span className="text-[#e4e5ea] font-semibold">{data.edges.length}</span> connections
        </div>
      </div>

      <GraphView data={data} />
    </div>
  );
}
