import type { Note, SearchResult, GraphData, Stats, ActionItem, Settings, ChatMessage, Connection } from '../types';

const BASE = '';

async function request<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(opts?.headers as Record<string, string>) },
    ...opts,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// Notes
export async function getNotes(params?: {
  type?: string;
  tag?: string;
  favorite?: boolean;
  sort?: string;
  limit?: number;
  offset?: number;
}): Promise<Note[]> {
  const q = new URLSearchParams();
  if (params?.type) q.set('type', params.type);
  if (params?.tag) q.set('tag', params.tag);
  if (params?.favorite) q.set('favorite', 'true');
  if (params?.sort) q.set('sort', params.sort);
  if (params?.limit) q.set('limit', String(params.limit));
  if (params?.offset) q.set('offset', String(params.offset));
  const qs = q.toString();
  const data = await request<{ notes: Note[]; total: number }>(`/api/v1/notes${qs ? '?' + qs : ''}`);
  return data.notes;
}

export async function getNote(id: string): Promise<Note> {
  return request<Note>(`/api/v1/notes/${id}`);
}

export async function createNote(data: Partial<Note>): Promise<Note> {
  return request<Note>('/api/v1/notes', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updateNote(id: string, data: Partial<Note>): Promise<Note> {
  return request<Note>(`/api/v1/notes/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deleteNote(id: string): Promise<void> {
  return request<void>(`/api/v1/notes/${id}`, { method: 'DELETE' });
}

// Search
export async function search(query: string, mode: string = 'all'): Promise<SearchResult[]> {
  return request<SearchResult[]>('/api/v1/search', {
    method: 'POST',
    body: JSON.stringify({ query, mode }),
  });
}

// Chat
export async function chat(messages: ChatMessage[]): Promise<ChatMessage> {
  // API expects { message: "string" }, not { messages: [...] }
  // Send the last user message as the query
  const lastUserMsg = [...messages].reverse().find(m => m.role === 'user');
  const resp = await request<{ answer: string; sources?: Array<{ note_id: string; title: string; excerpt: string; relevance: number }>; graph_hops?: number; compounded?: { note_id: string; title: string; source_count: number; graph_hops: number } }>('/api/v1/ai/chat', {
    method: 'POST',
    body: JSON.stringify({ message: lastUserMsg?.content || '' }),
  });
  return { role: 'assistant', content: resp.answer, sources: resp.sources, graph_hops: resp.graph_hops, compounded: resp.compounded || undefined };
}

// Graph
export async function getGraph(): Promise<GraphData> {
  return request<GraphData>('/api/v1/graph');
}

// Connections for a note
export async function getConnections(noteId: string): Promise<Connection[]> {
  return request<Connection[]>(`/api/v1/ai/connections/${noteId}`);
}

// Stats
export async function getStats(): Promise<Stats> {
  return request<Stats>('/api/v1/stats');
}

// Action Items
export async function getActions(): Promise<ActionItem[]> {
  return request<ActionItem[]>('/api/v1/actions');
}

export async function updateAction(id: string, data: Partial<ActionItem>): Promise<ActionItem> {
  return request<ActionItem>(`/api/v1/actions/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

// Settings
export async function getSettings(): Promise<Settings> {
  return request<Settings>('/api/v1/settings');
}

export async function updateSettings(data: Partial<Settings>): Promise<Settings> {
  return request<Settings>('/api/v1/settings', {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

// Notes by date
export async function getNotesByDate(date: string): Promise<Note[]> {
  return request<Note[]>(`/api/v1/notes?date=${encodeURIComponent(date)}`);
}

/** Local STT — official Docker images include faster-whisper; from source use `pip install 'anvaya[meeting]'`. */
export async function transcribeMeetingAudio(file: File): Promise<{
  note_id: string;
  title: string;
  text_preview: string;
}> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${BASE}/api/v1/meeting/transcribe`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const text = await res.text().catch(() => '');
    throw new Error(text || res.statusText);
  }
  return res.json();
}
