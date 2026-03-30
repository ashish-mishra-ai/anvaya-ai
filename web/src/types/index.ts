export interface Note {
  id: string;
  type: 'note' | 'meeting' | 'daily' | 'idea' | 'decision' | 'project';
  title: string;
  content: string;
  folder_id: string | null;
  is_favorite: boolean;
  created_at: string;
  updated_at: string;
  deleted_at: string | null;
  tags: Tag[];
}

export interface Tag {
  id: string;
  name: string;
  color: string | null;
  is_auto: boolean;
  confidence?: number;
  source?: string;
}

export interface SearchResult {
  note: Note;
  score: number;
  highlights: string[];
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface GraphNode {
  id: string;
  title: string;
  type: string;
  connections: number;
  tags: string[];
}

export interface GraphEdge {
  source: string;
  target: string;
  strength: number;
  type: string;
}

export interface ActionItem {
  id: string;
  note_id: string;
  text: string;
  assignee: string | null;
  due_date: string | null;
  status: 'todo' | 'done' | 'overdue';
  created_at: string;
  note_title?: string;
}

export interface Stats {
  total_notes: number;
  total_connections: number;
  total_tags: number;
  total_action_items: number;
  notes_this_week: number;
  connections_this_week: number;
  streak_days: number;
  note_types: Record<string, number>;
  recent_activity: Array<{id: string; title: string; type: string; updated_at: string}>;
  daily_counts: Array<{date: string; count: number}>;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: ChatSource[];
}

export interface ChatSource {
  note_id: string;
  title: string;
  excerpt: string;
  relevance: number;
}

export interface Settings {
  ai_provider: string;
  ai_model: string;
  ai_api_base: string;
  ai_api_key?: string;
  embeddings_provider: string;
  embeddings_model: string;
  auto_link: boolean;
  auto_tag: boolean;
  meeting_intelligence: boolean;
  weekly_digest: boolean;
}
