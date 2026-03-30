interface TagBadgeProps {
  name: string;
  color?: string | null;
  onRemove?: () => void;
  small?: boolean;
}

export default function TagBadge({ name, color, onRemove, small }: TagBadgeProps) {
  const bg = color || '#6366f1';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full font-medium ${
        small ? 'px-2 py-0.5 text-[10px]' : 'px-2.5 py-0.5 text-xs'
      }`}
      style={{ backgroundColor: `${bg}22`, color: bg, border: `1px solid ${bg}33` }}
    >
      {name}
      {onRemove && (
        <button
          onClick={(e) => { e.stopPropagation(); onRemove(); }}
          className="ml-0.5 hover:opacity-70 transition-opacity"
        >
          ×
        </button>
      )}
    </span>
  );
}
