import { Search } from 'lucide-react';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  mode?: string;
  onModeChange?: (mode: string) => void;
}

export default function SearchBar({ value, onChange, placeholder, mode, onModeChange }: SearchBarProps) {
  return (
    <div className="space-y-3">
      <div className="relative">
        <Search size={18} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#8b8fa3]" />
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder || 'Search notes...'}
          className="w-full bg-[#1a1d27] border border-[#2e3144] rounded-xl pl-11 pr-4 py-3 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3] focus:outline-none focus:border-[#6366f1] focus:ring-1 focus:ring-[#6366f1]/30 transition-all"
        />
      </div>
      {onModeChange && (
        <div className="flex gap-2">
          {['all', 'semantic', 'keyword'].map((m) => (
            <button
              key={m}
              onClick={() => onModeChange(m)}
              className={`px-3 py-1 rounded-full text-xs font-medium transition-all ${
                mode === m
                  ? 'bg-[#6366f1] text-white'
                  : 'bg-[#242736] text-[#8b8fa3] hover:text-[#e4e5ea]'
              }`}
            >
              {m.charAt(0).toUpperCase() + m.slice(1)}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
