import { useRef, useEffect, useCallback, useState } from 'react';
import type { GraphData, GraphNode, GraphEdge } from '../types';

interface SimNode extends GraphNode {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
}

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

interface GraphViewProps {
  data: GraphData;
  onNodeClick?: (node: GraphNode) => void;
  highlightedNodes?: Set<string>;
  selectedNodeId?: string;
}

export default function GraphView({ data, onNodeClick, highlightedNodes, selectedNodeId }: GraphViewProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nodesRef = useRef<SimNode[]>([]);
  const edgesRef = useRef<GraphEdge[]>([]);
  const animRef = useRef<number>(0);

  const [tooltip, setTooltip] = useState<{ x: number; y: number; text: string; type: string; connections: number } | null>(null);
  const dragRef = useRef<{ node: SimNode | null; offsetX: number; offsetY: number; isDrag: boolean }>({
    node: null, offsetX: 0, offsetY: 0, isDrag: false,
  });
  const viewRef = useRef({ zoom: 1, panX: 0, panY: 0, isPanning: false, lastX: 0, lastY: 0 });

  const hasHighlights = highlightedNodes && highlightedNodes.size > 0;

  // Initialize nodes
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;

    nodesRef.current = data.nodes.map((n) => ({
      ...n,
      x: w / 2 + (Math.random() - 0.5) * Math.min(w, 600),
      y: h / 2 + (Math.random() - 0.5) * Math.min(h, 400),
      vx: 0,
      vy: 0,
      radius: Math.max(6, Math.min(24, 4 + n.connections * 2.5)),
    }));
    edgesRef.current = data.edges;
  }, [data]);

  const screenToWorld = useCallback((sx: number, sy: number) => {
    const v = viewRef.current;
    const canvas = canvasRef.current!;
    return {
      x: (sx - canvas.width / (2 * window.devicePixelRatio)) / v.zoom - v.panX + canvas.width / (2 * window.devicePixelRatio),
      y: (sy - canvas.height / (2 * window.devicePixelRatio)) / v.zoom - v.panY + canvas.height / (2 * window.devicePixelRatio),
    };
  }, []);

  const findNode = useCallback((wx: number, wy: number): SimNode | null => {
    const nodes = nodesRef.current;
    for (let i = nodes.length - 1; i >= 0; i--) {
      const n = nodes[i];
      const dx = wx - n.x;
      const dy = wy - n.y;
      if (dx * dx + dy * dy < (n.radius + 6) * (n.radius + 6)) return n;
    }
    return null;
  }, []);

  // Physics simulation
  const simulate = useCallback(() => {
    const nodes = nodesRef.current;
    const edges = edgesRef.current;
    if (!nodes.length) return;

    const canvas = canvasRef.current!;
    const cx = canvas.width / (2 * window.devicePixelRatio);
    const cy = canvas.height / (2 * window.devicePixelRatio);

    const nodeMap = new Map<string, SimNode>();
    nodes.forEach((n) => nodeMap.set(n.id, n));

    // Repulsion
    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        let dx = b.x - a.x;
        let dy = b.y - a.y;
        let dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = 800 / (dist * dist);
        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;
        a.vx -= fx; a.vy -= fy;
        b.vx += fx; b.vy += fy;
      }
    }

    // Attraction along edges
    edges.forEach((e) => {
      const a = nodeMap.get(e.source);
      const b = nodeMap.get(e.target);
      if (!a || !b) return;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1;
      const force = (dist - 100) * 0.005 * (e.strength || 0.5);
      const fx = (dx / dist) * force;
      const fy = (dy / dist) * force;
      a.vx += fx; a.vy += fy;
      b.vx -= fx; b.vy -= fy;
    });

    // Center gravity
    nodes.forEach((n) => {
      n.vx += (cx - n.x) * 0.0003;
      n.vy += (cy - n.y) * 0.0003;
    });

    // Apply velocity + damping
    nodes.forEach((n) => {
      if (dragRef.current.node === n) return;
      n.vx *= 0.92;
      n.vy *= 0.92;
      n.x += n.vx;
      n.y += n.vy;
    });
  }, []);

  // Render loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d')!;

    const resize = () => {
      const rect = canvas.parentElement!.getBoundingClientRect();
      canvas.width = rect.width * window.devicePixelRatio;
      canvas.height = rect.height * window.devicePixelRatio;
      canvas.style.width = rect.width + 'px';
      canvas.style.height = rect.height + 'px';
      ctx.setTransform(window.devicePixelRatio, 0, 0, window.devicePixelRatio, 0, 0);
    };
    resize();

    const render = () => {
      simulate();
      const w = canvas.width / window.devicePixelRatio;
      const h = canvas.height / window.devicePixelRatio;
      const v = viewRef.current;

      ctx.save();
      ctx.setTransform(window.devicePixelRatio, 0, 0, window.devicePixelRatio, 0, 0);
      ctx.clearRect(0, 0, w, h);

      ctx.save();
      ctx.translate(w / 2, h / 2);
      ctx.scale(v.zoom, v.zoom);
      ctx.translate(v.panX - w / 2, v.panY - h / 2);

      const nodes = nodesRef.current;
      const edges = edgesRef.current;
      const nodeMap = new Map<string, SimNode>();
      nodes.forEach((n) => nodeMap.set(n.id, n));

      // Edges
      edges.forEach((e) => {
        const a = nodeMap.get(e.source);
        const b = nodeMap.get(e.target);
        if (!a || !b) return;

        const isHighlighted = hasHighlights && highlightedNodes!.has(e.source) && highlightedNodes!.has(e.target);
        const isDimmed = hasHighlights && !isHighlighted;

        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);

        if (isDimmed) {
          ctx.strokeStyle = 'rgba(99, 102, 241, 0.04)';
          ctx.lineWidth = 0.5;
        } else if (isHighlighted) {
          const baseColor = TYPE_COLORS[a.type] || '#6366f1';
          ctx.strokeStyle = baseColor + 'aa';
          ctx.lineWidth = 1.5 + (e.strength || 0.5) * 2;
        } else {
          ctx.strokeStyle = `rgba(99, 102, 241, ${0.08 + (e.strength || 0.5) * 0.15})`;
          ctx.lineWidth = 1 + (e.strength || 0.5);
        }
        ctx.stroke();
      });

      // Nodes
      nodes.forEach((n) => {
        const color = TYPE_COLORS[n.type] || '#6366f1';
        const isSelected = n.id === selectedNodeId;
        const isHighlighted = hasHighlights ? highlightedNodes!.has(n.id) : true;
        const isDimmed = hasHighlights && !isHighlighted;

        const alpha = isDimmed ? 0.15 : 1;

        // Glow (enhanced for selected)
        if (isSelected) {
          // Pulsing glow for selected node
          const gradient = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, n.radius * 4);
          gradient.addColorStop(0, color + '60');
          gradient.addColorStop(0.5, color + '20');
          gradient.addColorStop(1, color + '00');
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.radius * 4, 0, Math.PI * 2);
          ctx.fillStyle = gradient;
          ctx.fill();
        } else if (!isDimmed) {
          const gradient = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, n.radius * 2.5);
          gradient.addColorStop(0, color + '30');
          gradient.addColorStop(1, color + '00');
          ctx.beginPath();
          ctx.arc(n.x, n.y, n.radius * 2.5, 0, Math.PI * 2);
          ctx.fillStyle = gradient;
          ctx.fill();
        }

        // Node circle
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
        ctx.globalAlpha = alpha;
        ctx.fillStyle = color;
        ctx.fill();

        if (isSelected) {
          ctx.strokeStyle = '#ffffff';
          ctx.lineWidth = 3;
          ctx.stroke();
        } else if (isHighlighted && hasHighlights) {
          ctx.strokeStyle = color;
          ctx.lineWidth = 2.5;
          ctx.stroke();
        } else {
          ctx.strokeStyle = color + '60';
          ctx.lineWidth = 2;
          ctx.stroke();
        }
        ctx.globalAlpha = 1;

        // Label
        if (v.zoom > 0.4 && (n.radius > 6 || isHighlighted)) {
          ctx.font = `${isSelected ? 'bold ' : ''}11px Inter, -apple-system, sans-serif`;
          ctx.fillStyle = isDimmed ? '#e4e5ea30' : '#e4e5ea';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'top';
          const maxLen = isSelected ? 35 : 20;
          const label = n.title.length > maxLen ? n.title.slice(0, maxLen - 2) + '…' : n.title;
          ctx.fillText(label, n.x, n.y + n.radius + 6);
        }
      });

      ctx.restore();
      ctx.restore();
      animRef.current = requestAnimationFrame(render);
    };

    animRef.current = requestAnimationFrame(render);
    window.addEventListener('resize', resize);

    return () => {
      cancelAnimationFrame(animRef.current);
      window.removeEventListener('resize', resize);
    };
  }, [simulate, hasHighlights, highlightedNodes, selectedNodeId]);

  // Mouse handlers
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;
    const { x, y } = screenToWorld(sx, sy);
    const node = findNode(x, y);
    if (node) {
      dragRef.current = { node, offsetX: node.x - x, offsetY: node.y - y, isDrag: false };
    } else {
      // Start panning
      viewRef.current.isPanning = true;
      viewRef.current.lastX = sx;
      viewRef.current.lastY = sy;
    }
  }, [screenToWorld, findNode]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    const sx = e.clientX - rect.left;
    const sy = e.clientY - rect.top;

    if (viewRef.current.isPanning) {
      const dx = (sx - viewRef.current.lastX) / viewRef.current.zoom;
      const dy = (sy - viewRef.current.lastY) / viewRef.current.zoom;
      viewRef.current.panX += dx;
      viewRef.current.panY += dy;
      viewRef.current.lastX = sx;
      viewRef.current.lastY = sy;
      setTooltip(null);
      return;
    }

    const { x, y } = screenToWorld(sx, sy);

    if (dragRef.current.node) {
      dragRef.current.isDrag = true;
      dragRef.current.node.x = x + dragRef.current.offsetX;
      dragRef.current.node.y = y + dragRef.current.offsetY;
      dragRef.current.node.vx = 0;
      dragRef.current.node.vy = 0;
      setTooltip(null);
    } else {
      const node = findNode(x, y);
      if (node) {
        setTooltip({ x: sx, y: sy - 40, text: node.title, type: node.type, connections: node.connections });
        canvasRef.current!.style.cursor = 'pointer';
      } else {
        setTooltip(null);
        canvasRef.current!.style.cursor = 'grab';
      }
    }
  }, [screenToWorld, findNode]);

  const handleMouseUp = useCallback((e: React.MouseEvent) => {
    if (viewRef.current.isPanning) {
      viewRef.current.isPanning = false;
      return;
    }

    const dragged = dragRef.current.isDrag;
    const node = dragRef.current.node;
    dragRef.current = { node: null, offsetX: 0, offsetY: 0, isDrag: false };

    // If it was a click (not drag), fire onNodeClick
    if (node && !dragged && onNodeClick) {
      onNodeClick(node);
    }
  }, [onNodeClick]);

  const handleWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? 0.9 : 1.1;
    const v = viewRef.current;
    v.zoom = Math.max(0.2, Math.min(3, v.zoom * delta));
  }, []);

  return (
    <div className="relative w-full h-full">
      <canvas
        ref={canvasRef}
        className="w-full h-full cursor-grab active:cursor-grabbing"
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={(e) => { handleMouseUp(e as any); setTooltip(null); }}
        onWheel={handleWheel}
      />
      {tooltip && (
        <div
          className="absolute pointer-events-none z-20 bg-[#1a1d27] border border-[#2e3144] px-3 py-2 rounded-lg shadow-2xl whitespace-nowrap"
          style={{ left: tooltip.x, top: tooltip.y, transform: 'translateX(-50%)' }}
        >
          <div className="flex items-center gap-2">
            <div
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: TYPE_COLORS[tooltip.type] || '#6366f1' }}
            />
            <span className="text-xs text-[#e4e5ea] font-medium">{tooltip.text}</span>
          </div>
          <div className="text-[10px] text-[#8b8fa3] mt-0.5 ml-4">
            {tooltip.connections} connection{tooltip.connections !== 1 ? 's' : ''} · Click to explore
          </div>
        </div>
      )}
    </div>
  );
}
