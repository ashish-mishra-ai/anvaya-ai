"""Pydantic models for Anvaya API."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


# --- Enums ---

class NoteType(str, Enum):
    note = "note"
    meeting = "meeting"
    daily = "daily"
    idea = "idea"
    decision = "decision"
    project = "project"


class ActionStatus(str, Enum):
    todo = "todo"
    done = "done"
    overdue = "overdue"


class SearchMode(str, Enum):
    keyword = "keyword"
    semantic = "semantic"
    hybrid = "hybrid"


# --- Notes ---

class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    content: str = ""
    type: NoteType = NoteType.note
    folder_id: str | None = None
    is_favorite: bool = False
    tags: list[str] = Field(default_factory=list)


class NoteUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    type: NoteType | None = None
    folder_id: str | None = None
    is_favorite: bool | None = None
    tags: list[str] | None = None


class NoteResponse(BaseModel):
    id: str
    type: str
    title: str
    content: str
    folder_id: str | None = None
    is_favorite: bool = False
    created_at: str
    updated_at: str
    deleted_at: str | None = None
    tags: list[TagResponse] = Field(default_factory=list)


class NoteListResponse(BaseModel):
    notes: list[NoteResponse]
    total: int
    page: int
    per_page: int


# --- Folders ---

class FolderCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    parent_id: str | None = None
    icon: str | None = None
    color: str | None = None


class FolderResponse(BaseModel):
    id: str
    name: str
    parent_id: str | None = None
    icon: str | None = None
    color: str | None = None
    created_at: str


# --- Tags ---

class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    color: str | None = None


class TagResponse(BaseModel):
    id: str
    name: str
    color: str | None = None
    is_auto: bool = False
    confidence: float | None = None
    source: str | None = None


# --- Search ---

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    mode: SearchMode = SearchMode.hybrid
    limit: int = Field(default=20, ge=1, le=100)
    folder_id: str | None = None
    note_type: NoteType | None = None
    tags: list[str] = Field(default_factory=list)


class SearchResult(BaseModel):
    note: NoteResponse
    score: float
    highlights: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    results: list[SearchResult]
    total: int
    mode: str
    query: str


# --- AI ---

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    context_note_id: str | None = None
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource] = Field(default_factory=list)
    conversation_id: str


class ChatSource(BaseModel):
    note_id: str
    title: str
    excerpt: str
    relevance: float


# Fix forward ref
ChatResponse.model_rebuild()


class ConnectionResponse(BaseModel):
    id: str
    source_note_id: str
    target_note_id: str
    type: str
    strength: float
    explanation: str | None = None
    created_at: str
    target_note: NoteResponse | None = None


class SynthesizeRequest(BaseModel):
    type: str = "weekly"  # weekly, project, custom
    project_name: str | None = None
    date_from: str | None = None
    date_to: str | None = None


class SynthesizeResponse(BaseModel):
    id: str
    title: str
    content: str
    period_start: str
    period_end: str
    created_at: str


# --- Graph ---

class GraphNode(BaseModel):
    id: str
    title: str
    type: str
    connections: int = 0
    tags: list[str] = Field(default_factory=list)


class GraphEdge(BaseModel):
    source: str
    target: str
    strength: float
    type: str = "semantic"


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


# --- Action Items ---

class ActionItemCreate(BaseModel):
    note_id: str
    text: str
    assignee: str | None = None
    due_date: str | None = None


class ActionItemUpdate(BaseModel):
    text: str | None = None
    assignee: str | None = None
    due_date: str | None = None
    status: ActionStatus | None = None


class ActionItemResponse(BaseModel):
    id: str
    note_id: str
    text: str
    assignee: str | None = None
    due_date: str | None = None
    status: str
    created_at: str
    note_title: str | None = None


# --- Stats ---

class StatsResponse(BaseModel):
    total_notes: int
    total_connections: int
    total_tags: int
    total_action_items: int
    notes_this_week: int
    connections_this_week: int
    streak_days: int
    note_types: dict[str, int] = Field(default_factory=dict)
    recent_activity: list[dict] = Field(default_factory=list)  # type: ignore[type-arg]
    daily_counts: list[dict] = Field(default_factory=list)  # type: ignore[type-arg]


# --- Settings ---

class SettingsUpdate(BaseModel):
    ai_provider: str | None = None
    ai_model: str | None = None
    ai_api_base: str | None = None
    ai_api_key: str | None = None
    embeddings_provider: str | None = None
    embeddings_model: str | None = None
    auto_link: bool | None = None
    auto_tag: bool | None = None
    meeting_intelligence: bool | None = None
    weekly_digest: bool | None = None


class SettingsResponse(BaseModel):
    ai_provider: str
    ai_model: str
    ai_api_base: str
    embeddings_provider: str
    embeddings_model: str
    auto_link: bool
    auto_tag: bool
    meeting_intelligence: bool
    weekly_digest: bool


# --- Auth ---

class LoginRequest(BaseModel):
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Health ---

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    database: str = "connected"
    embeddings: str = "ready"
