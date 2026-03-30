import { useRef, useEffect, useCallback, useState } from 'react';
import { useNavigate } from 'react-router-dom';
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
};

interface GraphViewProps {
  data: GraphData;
}

export default function GraphView({ data }: GraphViewProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const nodesRef = useRef<SimNode[]>([]);
  const edgesRef = useRef<GraphEdge[]>([]);
  const animRef = useRef<number>(0);
  const navigate = useNavigate();

  const [tooltip, setTooltip] = useState<{ x: number; y: number; text: string } | null>(null);
  const dragRef = useRef<{ node: SimNode | null; offsetX: number; offsetY: number }>({
    node: null, offsetX: 0, offsetY: 0,
  });
  const viewRef = useRef({ zoom: 1, panX: 0, panY: 0 });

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
      radius: Math.max(6, Math.min(20, 4 + n.connections * 3)),
    }));
    edgesRef.current = data.edges;
  }, [data]);

  const screenToWorld = useCallback((sx: number, sy: number) => {
    const v = viewRef.current;
    const canvas = canvasRef.current!;
    return {
      x: (sx - canvas.width / 2) / v.zoom - v.panX + canvas.width / 2,
      y: (sy - canvas.height / 2) / v.zoom - v.panY + canvas.height / 2,
    };
  }, []);

  const findNode = useCallback((wx: number, wy: number): SimNode | null => {
    const nodes = nodesRef.current;
    for (let i = nodes.length - 1; i >= 0; i--) {
      const n = nodes[i];
      const dx = wx - n.x;
      const dy = wy - n.y;
      if (dx * dx + dy * dy < (n.radius + 4) * (n.radius + 4)) return n;
    }
    return null;
  }, []);

  // Physics simulation
  const simulate = useCallback(() => {
    const nodes = nodesRef.current;
    const edges = edgesRef.current;
    if (!nodes.length) return;

    const canvas = canvasRef.current!;
    const cx = canvas.width / 2;
    const cy = canvas.height / 2;

    // Build adjacency map
    const nodeMap = new Map<string, SimNode>();
    nodes.forEach((n) => nodeMap.set(n.id, n));

    // Repulsion (Coulomb)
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

    // Attraction along edges (Hooke)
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
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
    };
    resize();

    const render = () => {
      simulate();
      const w = canvas.width / window.devicePixelRatio;
      const h = canvas.height / window.devicePixelRatio;
      const v = viewRef.current;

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
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.strokeStyle = `rgba(99, 102, 241, ${0.08 + (e.strength || 0.5) * 0.15})`;
        ctx.lineWidth = 1 + (e.strength || 0.5);
        ctx.stroke();
      });

      // Nodes
      nodes.forEach((n) => {
        const color = TYPE_COLORS[n.type] || '#6366f1';

        // Glow
        const gradient = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, n.radius * 2.5);
        gradient.addColorStop(0, color + '30');
        gradient.addColorStop(1, color + '00');
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius * 2.5, 0, Math.PI * 2);
        ctx.fillStyle = gradient;
        ctx.fill();

        // Node circle
        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        ctx.strokeStyle = color + '60';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Label
        if (v.zoom > 0.5 && n.radius > 8) {
          ctx.font = '11px Inter, sans-serif';
          ctx.fillStyle = '#e4e5ea';
          ctx.textAlign = 'center';
          ctx.textBaseline = 'top';
          const label = n.title.length > 20 ? n.title.slice(0, 18) + '…' : n.title;
          ctx.fillText(label, n.x, n.y + n.radius + 6);
        }
      });

      ctx.restore();
      animRef.current = requestAnimationFrame(render);
    };

    animRef.current = requestAnimationFrame(render);
    window.addEventListener('resize', resize);

    return () => {
      cancelAnimationFrame(animRef.current);
      window.removeEventListener('resize', resize);
    };
  }, [simulate]);

  // Mouse handlers
  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    const { x, y } = screenToWorld(e.clientX - rect.left, e.clientY - rect.top);
    const node = findNode(x, y);
    if (node) {
      dragRef.current = { node, offsetX: node.x - x, offsetY: node.y - y };
    }
  }, [screenToWorld, findNode]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    const { x, y } = screenToWorld(e.clientX - rect.left, e.clientY - rect.top);

    if (dragRef.current.node) {
      dragRef.current.node.x = x + dragRef.current.offsetX;
      dragRef.current.node.y = y + dragRef.current.offsetY;
      dragRef.current.node.vx = 0;
      dragRef.current.node.vy = 0;
      setTooltip(null);
    } else {
      const node = findNode(x, y);
      if (node) {
        setTooltip({ x: e.clientX - rect.left, y: e.clientY - rect.top - 30, text: node.title });
      } else {
        setTooltip(null);
      }
    }
  }, [screenToWorld, findNode]);

  const handleMouseUp = useCallback(() => {
    dragRef.current.node = null;
  }, []);

  const handleDoubleClick = useCallback((e: React.MouseEvent) => {
    const rect = canvasRef.current!.getBoundingClientRect();
    const { x, y } = screenToWorld(e.clientX - rect.left, e.clientY - rect.top);
    const node = findNode(x, y);
    if (node) navigate(`/notes/${node.id}`);
  }, [screenToWorld, findNode, navigate]);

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
        onMouseLeave={handleMouseUp}
        onDoubleClick={handleDoubleClick}
        onWheel={handleWheel}
      />
      {tooltip && (
        <div
          className="absolute pointer-events-none bg-[#1a1d27] border border-[#2e3144] px-3 py-1.5 rounded-lg text-xs text-[#e4e5ea] shadow-xl whitespace-nowrap"
          style={{ left: tooltip.x, top: tooltip.y, transform: 'translateX(-50%)' }}
        >
          {tooltip.text}
        </div>
      )}
    </div>
  );
}
