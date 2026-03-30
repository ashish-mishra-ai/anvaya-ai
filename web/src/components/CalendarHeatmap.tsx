import { useMemo, useState } from 'react';
import { format, subDays, startOfWeek, addDays } from 'date-fns';

interface CalendarHeatmapProps {
  dailyCounts: Array<{ date: string; count: number }>;
  days?: number;
  onDayClick?: (date: string) => void;
}

const CELL = 13;
const GAP = 3;
const TOTAL = CELL + GAP;

export default function CalendarHeatmap({ dailyCounts, days = 365, onDayClick }: CalendarHeatmapProps) {
  const [hoveredDay, setHoveredDay] = useState<{ date: string; count: number; x: number; y: number } | null>(null);

  const { cells, months, maxCount } = useMemo(() => {
    const countMap = new Map<string, number>();
    dailyCounts.forEach((d) => countMap.set(d.date, d.count));

    const today = new Date();
    const start = startOfWeek(subDays(today, days - 1));
    const cellList: Array<{ date: Date; dateStr: string; count: number; col: number; row: number }> = [];
    const monthList: Array<{ label: string; col: number }> = [];
    let maxC = 0;
    let lastMonth = -1;

    let current = start;
    while (current <= today) {
      const col = Math.floor((current.getTime() - start.getTime()) / (7 * 86400000));
      const row = current.getDay();
      const dateStr = format(current, 'yyyy-MM-dd');
      const count = countMap.get(dateStr) || 0;
      if (count > maxC) maxC = count;

      if (current.getMonth() !== lastMonth) {
        monthList.push({ label: format(current, 'MMM'), col });
        lastMonth = current.getMonth();
      }

      cellList.push({ date: current, dateStr, count, col, row });
      current = addDays(current, 1);
    }

    return { cells: cellList, months: monthList, maxCount: maxC };
  }, [dailyCounts, days]);

  const getColor = (count: number) => {
    if (count === 0) return '#1a1d27';
    const intensity = Math.min(count / Math.max(maxCount, 1), 1);
    if (intensity <= 0.25) return '#22c55e30';
    if (intensity <= 0.5) return '#22c55e60';
    if (intensity <= 0.75) return '#22c55e99';
    return '#22c55e';
  };

  const totalCols = cells.length > 0 ? cells[cells.length - 1].col + 1 : 53;
  const svgWidth = totalCols * TOTAL + 30;
  const svgHeight = 7 * TOTAL + 30;

  return (
    <div className="relative">
      <svg width={svgWidth} height={svgHeight} className="overflow-visible">
        {/* Month labels */}
        {months.map((m, i) => (
          <text
            key={i}
            x={30 + m.col * TOTAL}
            y={10}
            fontSize={10}
            fill="#8b8fa3"
            fontFamily="Inter, sans-serif"
          >
            {m.label}
          </text>
        ))}

        {/* Day labels */}
        {['', 'Mon', '', 'Wed', '', 'Fri', ''].map((label, i) => (
          <text
            key={i}
            x={0}
            y={22 + i * TOTAL + CELL / 2}
            fontSize={9}
            fill="#8b8fa3"
            dominantBaseline="middle"
            fontFamily="Inter, sans-serif"
          >
            {label}
          </text>
        ))}

        {/* Cells */}
        {cells.map((cell) => (
          <rect
            key={cell.dateStr}
            x={30 + cell.col * TOTAL}
            y={18 + cell.row * TOTAL}
            width={CELL}
            height={CELL}
            rx={2}
            fill={getColor(cell.count)}
            stroke="#2e3144"
            strokeWidth={0.5}
            className="cursor-pointer transition-all hover:stroke-[#6366f1] hover:stroke-[1.5px]"
            onMouseEnter={(e) => {
              const rect = (e.target as SVGRectElement).getBoundingClientRect();
              setHoveredDay({
                date: cell.dateStr,
                count: cell.count,
                x: rect.x + rect.width / 2,
                y: rect.y,
              });
            }}
            onMouseLeave={() => setHoveredDay(null)}
            onClick={() => onDayClick?.(cell.dateStr)}
          />
        ))}
      </svg>

      {/* Tooltip */}
      {hoveredDay && (
        <div
          className="fixed pointer-events-none bg-[#1a1d27] border border-[#2e3144] px-2.5 py-1.5 rounded-lg text-xs shadow-xl z-50 whitespace-nowrap"
          style={{ left: hoveredDay.x, top: hoveredDay.y - 35, transform: 'translateX(-50%)' }}
        >
          <span className="text-[#e4e5ea] font-medium">{hoveredDay.count} note{hoveredDay.count !== 1 ? 's' : ''}</span>
          <span className="text-[#8b8fa3] ml-1.5">{hoveredDay.date}</span>
        </div>
      )}
    </div>
  );
}
