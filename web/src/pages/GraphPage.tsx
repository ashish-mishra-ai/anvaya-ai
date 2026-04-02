import { useState, useEffect, useCallback } from 'react';
import { Network, X, ArrowRight, Zap, GitBranch, ChevronRight } from 'lucide-react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import GraphView from '../components/GraphView';
import * as api from '../api/client';
import type { GraphData, GraphNode, Connection } from '../types';

const TYPE_COLORS: Record<string, string> = {
  note: '#6366f1',
  meeting: '#22c55e',
  daily: '#f59e0b',
  idea: '#ec4899',
  decision: '#ef4444',
  project: '#8b5cf6',
  person: '#06b6d4',
  book: '#a855f7',
  thread: '#14b8a6',
};

const TYPE_LABELS: Record<string, string> = {
  note: '📝 Note',
  meeting: '🤝 Meeting',
  daily: '📅 Daily',
  idea: '💡 Idea',
  decision: '⚖️ Decision',
  project: '📋 Project',
  person: '👤 Person',
  book: '📚 Book',
  thread: '🧵 Thread',
};

function strengthLabel(s: number): string {
  if (s >= 0.8) return 'Very Strong';
  if (s >= 0.6) return 'Strong';
  if (s >= 0.4) return 'Moderate';
  if (s >= 0.2) return 'Weak';
  return 'Faint';
}

function strengthColor(s: number): string {
  if (s >= 0.8) return 'text-green-400';
  if (s >= 0.6) return 'text-blue-400';
  if (s >= 0.4) return 'text-yellow-400';
  if (s >= 0.2) return 'text-orange-400';
  return 'text-[#8b8fa3]';
}

const CONN_TYPE_LABELS: Record<string, { icon: string; label: string; color: string }> = {
  causal: { icon: '⚡', label: 'Caused by', color: '#f59e0b' },
  thematic: { icon: '🎯', label: 'Same theme', color: '#6366f1' },
  temporal: { icon: '📅', label: 'Timeline', color: '#22c55e' },
  'follow-up': { icon: '↩️', label: 'Follow-up', color: '#06b6d4' },
  contradictory: { icon: '⚔️', label: 'Contradicts', color: '#ef4444' },
  reference: { icon: '🔗', label: 'References', color: '#8b5cf6' },
  semantic: { icon: '🧠', label: 'Related', color: '#8b8fa3' },
};

export default function GraphPage() {
  const [data, setData] = useState<GraphData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [connections, setConnections] = useState<Connection[]>([]);
  const [loadingConns, setLoadingConns] = useState(false);
  const [highlightedNodes, setHighlightedNodes] = useState<Set<string>>(new Set());
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  useEffect(() => {
    api.getGraph()
      .then(setData)
      .catch(() => setData({ nodes: [], edges: [] }))
      .finally(() => setLoading(false));
  }, []);

  // Auto-select node from URL param ?node=<id> or ?select=<title-substring>
  useEffect(() => {
    if (!data || data.nodes.length === 0) return;
    const nodeId = searchParams.get('node');
    const selectTitle = searchParams.get('select');
    if (nodeId) {
      const node = data.nodes.find(n => n.id === nodeId);
      if (node) handleNodeClick(node);
    } else if (selectTitle) {
      const node = data.nodes.find(n => n.title.toLowerCase().includes(selectTitle.toLowerCase()));
      if (node) handleNodeClick(node);
    }
  }, [data, searchParams]);

  const handleNodeClick = useCallback(async (node: GraphNode) => {
    setSelectedNode(node);
    setLoadingConns(true);
    try {
      const conns = await api.getConnections(node.id);
      setConnections(conns);
      // Highlight this node + all connected nodes
      const connected = new Set<string>([node.id]);
      conns.forEach(c => {
        connected.add(c.target_note?.id || c.target_note_id);
        connected.add(c.source_note_id);
      });
      setHighlightedNodes(connected);
    } catch {
      setConnections([]);
      setHighlightedNodes(new Set([node.id]));
    } finally {
      setLoadingConns(false);
    }
  }, []);

  const handleClosePanel = useCallback(() => {
    setSelectedNode(null);
    setConnections([]);
    setHighlightedNodes(new Set());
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
    <div className="h-full w-full relative animate-fade-in flex">
      {/* Graph canvas area */}
      <div className={`flex-1 relative transition-all duration-300 ${selectedNode ? 'mr-0' : ''}`}>
        {/* Legend */}
        <div className="absolute top-4 right-4 z-10 bg-[#1a1d27]/90 backdrop-blur-sm border border-[#2e3144] rounded-xl px-4 py-3 space-y-1.5">
          {Object.entries(TYPE_COLORS).filter(([key]) => 
            data.nodes.some(n => n.type === key)
          ).map(([type, color]) => (
            <div key={type} className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-[10px] text-[#8b8fa3] capitalize">{type}</span>
            </div>
          ))}
        </div>

        {/* Stats */}
        <div className="absolute top-4 left-4 z-10 bg-[#1a1d27]/90 backdrop-blur-sm border border-[#2e3144] rounded-xl px-4 py-3">
          <div className="text-xs text-[#8b8fa3]">
            <span className="text-[#e4e5ea] font-semibold">{data.nodes.length}</span> nodes ·{' '}
            <span className="text-[#e4e5ea] font-semibold">{data.edges.length}</span> connections
          </div>
          {selectedNode && (
            <div className="text-[10px] text-[#6366f1] mt-1">Click a node to explore connections</div>
          )}
        </div>

        {/* Hint when no node selected */}
        {!selectedNode && (
          <div className="absolute bottom-6 left-1/2 -translate-x-1/2 z-10 bg-[#1a1d27]/90 backdrop-blur-sm border border-[#2e3144] rounded-xl px-5 py-2.5">
            <div className="text-xs text-[#8b8fa3] flex items-center gap-2">
              <Zap size={12} className="text-[#6366f1]" />
              Click any node to see <span className="text-[#e4e5ea] font-medium">why</span> it's connected to others
            </div>
          </div>
        )}

        <GraphView
          data={data}
          onNodeClick={handleNodeClick}
          highlightedNodes={highlightedNodes}
          selectedNodeId={selectedNode?.id}
        />
      </div>

      {/* Detail Side Panel */}
      {selectedNode && (
        <div className="w-[380px] min-w-[380px] h-full border-l border-[#2e3144] bg-[#12141c] overflow-y-auto animate-slide-in-right">
          {/* Header */}
          <div className="sticky top-0 bg-[#12141c]/95 backdrop-blur-sm border-b border-[#2e3144] px-5 py-4 z-10">
            <div className="flex items-start justify-between mb-2">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className="text-[10px] font-medium px-2 py-0.5 rounded-full"
                    style={{
                      backgroundColor: (TYPE_COLORS[selectedNode.type] || '#6366f1') + '20',
                      color: TYPE_COLORS[selectedNode.type] || '#6366f1',
                    }}
                  >
                    {TYPE_LABELS[selectedNode.type] || selectedNode.type}
                  </span>
                </div>
                <h3 className="text-sm font-bold text-[#e4e5ea] leading-tight truncate">
                  {selectedNode.title}
                </h3>
              </div>
              <button
                onClick={handleClosePanel}
                className="p-1.5 rounded-lg hover:bg-[#2e3144] text-[#8b8fa3] hover:text-[#e4e5ea] transition-colors ml-2 flex-shrink-0"
              >
                <X size={16} />
              </button>
            </div>

            <div className="flex items-center gap-3 text-[11px] text-[#8b8fa3]">
              <span className="flex items-center gap-1">
                <GitBranch size={11} />
                {connections.length} connection{connections.length !== 1 ? 's' : ''}
              </span>
              {selectedNode.tags?.length > 0 && (
                <span>
                  {selectedNode.tags.slice(0, 3).map(t => `#${t}`).join(' ')}
                </span>
              )}
            </div>
          </div>

          {/* Connections List */}
          <div className="px-5 py-4">
            {loadingConns ? (
              <div className="flex items-center justify-center py-8">
                <div className="w-5 h-5 border-2 border-[#6366f1] border-t-transparent rounded-full animate-spin" />
              </div>
            ) : connections.length === 0 ? (
              <div className="text-center py-8">
                <div className="text-[#8b8fa3] text-sm">No connections yet</div>
                <div className="text-[#8b8fa3]/60 text-xs mt-1">Connections form as you add more notes</div>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="text-[10px] font-semibold text-[#8b8fa3] uppercase tracking-wider mb-3">
                  Connected To
                </div>
                {connections
                  .sort((a, b) => b.strength - a.strength)
                  .map((conn) => {
                    const targetNote = conn.target_note;
                    const noteType = targetNote?.type || 'note';
                    const noteTitle = targetNote?.title || 'Unknown note';
                    const noteId = targetNote?.id || conn.target_note_id;
                    const connTypeInfo = CONN_TYPE_LABELS[conn.type] || CONN_TYPE_LABELS.semantic;
                    return (
                      <div
                        key={conn.id}
                        className="group bg-[#1a1d27] border border-[#2e3144] rounded-xl p-3.5 hover:border-[#6366f1]/40 transition-all cursor-pointer"
                        onClick={() => navigate(`/notes/${noteId}`)}
                      >
                        {/* Target note header */}
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-1.5 mb-1">
                              <span
                                className="text-[9px] font-medium px-1.5 py-0.5 rounded-full"
                                style={{
                                  backgroundColor: (TYPE_COLORS[noteType] || '#6366f1') + '20',
                                  color: TYPE_COLORS[noteType] || '#6366f1',
                                }}
                              >
                                {noteType}
                              </span>
                              <span className={`text-[9px] font-medium ${strengthColor(conn.strength)}`}>
                                {strengthLabel(conn.strength)}
                              </span>
                              <span
                                className="text-[9px] font-medium px-1.5 py-0.5 rounded-full"
                                style={{
                                  backgroundColor: connTypeInfo.color + '20',
                                  color: connTypeInfo.color,
                                }}
                              >
                                {connTypeInfo.icon} {connTypeInfo.label}
                              </span>
                            </div>
                            <h4 className="text-xs font-semibold text-[#e4e5ea] leading-tight group-hover:text-[#6366f1] transition-colors">
                              {noteTitle}
                            </h4>
                          </div>
                          <ChevronRight size={14} className="text-[#8b8fa3] group-hover:text-[#6366f1] transition-colors mt-0.5 flex-shrink-0" />
                        </div>

                        {/* Strength bar */}
                        <div className="mb-2">
                          <div className="w-full h-1 bg-[#2e3144] rounded-full overflow-hidden">
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${Math.round(conn.strength * 100)}%`,
                                backgroundColor: TYPE_COLORS[noteType] || '#6366f1',
                              }}
                            />
                          </div>
                        </div>

                        {/* Explanation — the WHY */}
                        {conn.explanation && (
                          <div className="flex gap-2">
                            <ArrowRight size={11} className="text-[#6366f1] mt-0.5 flex-shrink-0" />
                            <p className="text-[11px] text-[#8b8fa3] leading-relaxed">
                              {conn.explanation}
                            </p>
                          </div>
                        )}

                        {/* Fallback: show content preview if no explanation */}
                        {!conn.explanation && targetNote?.content && (
                          <p className="text-[11px] text-[#8b8fa3]/60 leading-relaxed line-clamp-2">
                            {targetNote.content.slice(0, 150)}...
                          </p>
                        )}
                      </div>
                    );
                  })}
              </div>
            )}

            {/* Open Note button */}
            {selectedNode && (
              <button
                onClick={() => navigate(`/notes/${selectedNode.id}`)}
                className="w-full mt-4 py-2.5 bg-[#6366f1] hover:bg-[#5558e6] text-white text-xs font-medium rounded-xl transition-colors"
              >
                Open Note
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
