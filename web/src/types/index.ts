export interface Tag {
  id: string;
  name: string;
  color: string | null;
  is_auto?: boolean;
  confidence?: number;
  source?: string;
}

export interface Note {
  id: string;
  title: string;
  type: string;
  content: string;
  folder_id?: string;
  is_favorite?: boolean;
  tags: Tag[];
  created_at: string;
  updated_at: string;
  deleted_at?: string;
  connections_count?: number;
}

export interface SearchResult {
  id: string;
  title: string;
  type: string;
  content: string;
  score: number;
  tags: string[];
  created_at: string;
  note?: Note;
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

export interface Connection {
  id: string;
  source_note_id: string;
  target_note_id: string;
  type: string;
  strength: number;
  explanation: string;
  created_at: string;
  target_note: Note;
}

export interface ActionItem {
  id: string;
  note_id: string;
  note_title?: string;
  text: string;
  status: string;
  due_date?: string;
  created_at: string;
}

export interface DailyCount {
  date: string;
  count: number;
}

export interface RecentActivity {
  id: string;
  title: string;
  type: string;
  created_at: string;
  updated_at?: string;
}

export interface Stats {
  total_notes: number;
  total_connections: number;
  total_action_items: number;
  notes_this_week: number;
  connections_this_week: number;
  note_types: Record<string, number>;
  day_streak: number;
  daily_counts?: DailyCount[];
  recent_activity?: RecentActivity[];
  [key: string]: unknown;
}

export interface Settings {
  ai_provider: string;
  ai_model: string;
  ai_api_key?: string;
  ai_api_base?: string;
  embeddings_provider?: string;
  embeddings_model?: string;
  auto_link?: boolean;
  auto_tag?: boolean;
  meeting_intelligence?: boolean;
  weekly_digest?: boolean;
  theme?: string;
  [key: string]: unknown;
}

export interface ChatSource {
  note_id: string;
  title: string;
  excerpt: string;
  relevance: number;
}

export interface CompoundedInsight {
  note_id: string;
  title: string;
  source_count: number;
  graph_hops: number;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: ChatSource[];
  graph_hops?: number;
  compounded?: CompoundedInsight;
}
