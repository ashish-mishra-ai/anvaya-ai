import { NavLink, useLocation } from 'react-router-dom';
import {
  Home, FileText, PlusCircle, Network, Calendar,
  MessageSquare, Settings, ChevronLeft, ChevronRight, Brain
} from 'lucide-react';
import { useState } from 'react';

const navItems = [
  { to: '/', icon: Home, label: 'Home' },
  { to: '/notes', icon: FileText, label: 'Notes' },
  { to: '/notes/new', icon: PlusCircle, label: 'New Note' },
  { to: '/graph', icon: Network, label: 'Graph' },
  { to: '/calendar', icon: Calendar, label: 'Calendar' },
  { to: '/chat', icon: MessageSquare, label: 'Chat' },
  { to: '/settings', icon: Settings, label: 'Settings' },
];

export default function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();

  return (
    <aside
      className={`sidebar-transition flex flex-col h-full bg-[#1a1d27] border-r border-[#2e3144] shrink-0 ${
        collapsed ? 'w-16' : 'w-60'
      }`}
    >
      {/* Logo */}
      <div className={`flex items-center gap-3 h-16 px-4 border-b border-[#2e3144] ${collapsed ? 'justify-center' : ''}`}>
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#6366f1] to-[#8b5cf6] flex items-center justify-center shrink-0">
          <Brain size={18} className="text-white" />
        </div>
        {!collapsed && (
          <span className="text-lg font-bold tracking-tight bg-gradient-to-r from-[#6366f1] to-[#8b5cf6] bg-clip-text text-transparent">
            Anvaya
          </span>
        )}
      </div>

      {/* Nav */}
      <nav className="flex-1 py-3 px-2 space-y-0.5">
        {navItems.map(({ to, icon: Icon, label }) => {
          const isActive = to === '/'
            ? location.pathname === '/'
            : location.pathname.startsWith(to) && !(to === '/notes' && location.pathname === '/notes/new');

          return (
            <NavLink
              key={to}
              to={to}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 group relative ${
                isActive
                  ? 'bg-[#6366f1]/10 text-[#6366f1]'
                  : 'text-[#8b8fa3] hover:text-[#e4e5ea] hover:bg-[#242736]'
              } ${collapsed ? 'justify-center' : ''}`}
            >
              {isActive && (
                <div className="absolute left-0 top-1/2 -translate-y-1/2 w-[3px] h-5 bg-[#6366f1] rounded-r" />
              )}
              <Icon size={20} className="shrink-0" />
              {!collapsed && <span>{label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {/* Bottom */}
      <div className="border-t border-[#2e3144] px-2 py-3 space-y-2">
        {!collapsed && (
          <div className="px-3 text-[10px] text-[#8b8fa3] tracking-wider uppercase">v0.1.0</div>
        )}
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="flex items-center justify-center w-full py-2 rounded-lg text-[#8b8fa3] hover:text-[#e4e5ea] hover:bg-[#242736] transition-colors"
        >
          {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
        </button>
      </div>
    </aside>
  );
}
