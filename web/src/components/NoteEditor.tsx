import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Columns2, Eye, Pencil } from 'lucide-react';

interface NoteEditorProps {
  content: string;
  onChange: (content: string) => void;
}

type ViewMode = 'edit' | 'preview' | 'split';

export default function NoteEditor({ content, onChange }: NoteEditorProps) {
  const [mode, setMode] = useState<ViewMode>('split');

  const modeButtons: { key: ViewMode; icon: typeof Pencil; label: string }[] = [
    { key: 'edit', icon: Pencil, label: 'Edit' },
    { key: 'split', icon: Columns2, label: 'Split' },
    { key: 'preview', icon: Eye, label: 'Preview' },
  ];

  return (
    <div className="flex flex-col h-full">
      {/* Mode toggle */}
      <div className="flex items-center gap-1 mb-3 bg-[#1a1d27] p-1 rounded-lg w-fit border border-[#2e3144]">
        {modeButtons.map(({ key, icon: Icon, label }) => (
          <button
            key={key}
            onClick={() => setMode(key)}
            className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
              mode === key
                ? 'bg-[#6366f1] text-white'
                : 'text-[#8b8fa3] hover:text-[#e4e5ea]'
            }`}
          >
            <Icon size={14} />
            {label}
          </button>
        ))}
      </div>

      {/* Editor area */}
      <div className="flex flex-1 gap-4 min-h-0">
        {/* Textarea */}
        {mode !== 'preview' && (
          <div className={`flex-1 min-w-0 ${mode === 'split' ? 'w-1/2' : 'w-full'}`}>
            <textarea
              value={content}
              onChange={(e) => onChange(e.target.value)}
              placeholder="Start writing in Markdown..."
              className="w-full h-full bg-[#0f1117] border border-[#2e3144] rounded-xl p-5 text-sm text-[#e4e5ea] placeholder:text-[#8b8fa3] focus:outline-none focus:border-[#6366f1]/40 resize-none font-mono leading-relaxed"
              spellCheck={false}
            />
          </div>
        )}

        {/* Preview */}
        {mode !== 'edit' && (
          <div className={`flex-1 min-w-0 ${mode === 'split' ? 'w-1/2' : 'w-full'}`}>
            <div className="h-full bg-[#0f1117] border border-[#2e3144] rounded-xl p-5 overflow-y-auto markdown-preview">
              {content ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
              ) : (
                <p className="text-[#8b8fa3] text-sm italic">Preview will appear here...</p>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
