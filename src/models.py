"""Pydantic models for Anvaya API."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

# --- Enums ---


class NoteType(StrEnum):
    note = "note"
    meeting = "meeting"
    daily = "daily"
    idea = "idea"
    decision = "decision"
    project = "project"


class ObjectType(StrEnum):
    note = "note"
    meeting = "meeting"
    daily = "daily"
    idea = "idea"
    decision = "decision"
    project = "project"
    person = "person"
    book = "book"
    thread = "thread"


class TriageStatus(StrEnum):
    act = "act"
    read = "read"
    file = "file"
    ignore = "ignore"


class ActionStatus(StrEnum):
    todo = "todo"
    done = "done"
    overdue = "overdue"


class SearchMode(StrEnum):
    keyword = "keyword"
    semantic = "semantic"
    hybrid = "hybrid"


class ThreadEntryType(StrEnum):
    update = "update"
    decision_point = "decision_point"
    question = "question"
    insight = "insight"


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
    rrf_score: float | None = None
    rerank_score: float | None = None
    retrieval_confidence: float | None = None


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


class CompoundedInsight(BaseModel):
    note_id: str
    title: str
    source_count: int
    graph_hops: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource] = Field(default_factory=list)
    conversation_id: str
    graph_hops: int = 0
    compounded: CompoundedInsight | None = None
    retrieval_confidence: float | None = None
    low_confidence: bool = False
    crag_expanded: bool = False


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
    type: str = "weekly"  # weekly, project, custom, instant
    project_name: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    # Instant synthesis fields
    object_ids: list[str] | None = None
    output_format: str | None = None  # summary, email, blog_post, decision_doc, presentation_outline, action_plan


class SynthesizeResponse(BaseModel):
    id: str = ""
    title: str
    content: str
    period_start: str = ""
    period_end: str = ""
    created_at: str = ""
    # Instant synthesis fields
    format: str | None = None
    source_count: int | None = None
    source_ids: list[str] | None = None


class InstantSynthesizeRequest(BaseModel):
    object_ids: list[str] = Field(..., min_length=1, max_length=20)
    output_format: str = Field(
        default="summary",
        description="Output format: summary, email, blog_post, decision_doc, presentation_outline, action_plan",
    )


class InstantSynthesizeResponse(BaseModel):
    title: str
    content: str
    format: str
    source_count: int
    source_ids: list[str] = Field(default_factory=list)


class LearningPathRequest(BaseModel):
    topic: str | None = None
    tag: str | None = None


class LearningPathResponse(BaseModel):
    topic: str
    mastered: list[str] = Field(default_factory=list)
    intermediate: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    recommended_path: list[str] = Field(default_factory=list)
    raw_analysis: str = ""
    source_count: int = 0
    generated_at: str = ""
    message: str | None = None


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
    source_title: str = ""
    target_title: str = ""
    strength: float
    type: str = "semantic"
    connection_type: str = ""
    explanation: str = ""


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
    version: str = "0.3.0"
    database: str = "connected"
    embeddings: str = "ready"


# --- Objects (typed knowledge objects) ---


class ObjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    content: str = ""
    type: ObjectType = ObjectType.note
    metadata: dict = Field(default_factory=dict)
    space_id: str | None = None
    is_favorite: bool = False
    tags: list[str] = Field(default_factory=list)


class ObjectUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    type: ObjectType | None = None
    metadata: dict | None = None
    space_id: str | None = None
    is_favorite: bool | None = None
    tags: list[str] | None = None


class ObjectResponse(BaseModel):
    id: str
    type: str
    title: str
    content: str
    metadata: dict = Field(default_factory=dict)
    space_id: str | None = None
    is_favorite: bool = False
    freshness: float = 1.0
    freshness_updated: str | None = None
    triage_status: str | None = None
    created_at: str
    updated_at: str
    deleted_at: str | None = None
    tags: list[TagResponse] = Field(default_factory=list)
    connections_count: int = 0


class ObjectListResponse(BaseModel):
    objects: list[ObjectResponse]
    total: int
    page: int
    per_page: int


# --- Thread Entries ---


class ThreadEntryCreate(BaseModel):
    content: str = Field(..., min_length=1)
    entry_type: ThreadEntryType = ThreadEntryType.update
    linked_object_id: str | None = None
    version_label: str | None = None


class ThreadEntryResponse(BaseModel):
    id: str
    thread_id: str
    content: str
    entry_type: str
    linked_object_id: str | None = None
    version_label: str | None = None
    created_at: str


class ThreadDetailResponse(BaseModel):
    """Thread object with its entries."""

    object: ObjectResponse
    entries: list[ThreadEntryResponse] = Field(default_factory=list)


# --- Transcripts ---


class TranscriptResponse(BaseModel):
    id: str
    meeting_id: str
    raw_text: str
    segments: list = Field(default_factory=list)
    model: str | None = None
    created_at: str


# --- People (enhanced) ---


class PersonResponse(BaseModel):
    id: str
    name: str
    role: str | None = None
    org: str | None = None
    email: str | None = None
    metadata: dict = Field(default_factory=dict)
    created_at: str
    interaction_count: int = 0


class PersonDetailResponse(BaseModel):
    person: PersonResponse
    meetings: list[ObjectResponse] = Field(default_factory=list)
    notes: list[ObjectResponse] = Field(default_factory=list)
    action_items: list[ActionItemResponse] = Field(default_factory=list)


# --- Triage ---


class TriageUpdate(BaseModel):
    triage_status: TriageStatus


class TriageResult(BaseModel):
    object_id: str
    triage_status: str
    action_items: list[str] = Field(default_factory=list)
    reasoning: str = ""


# --- Freshness / Decay ---


class FreshnessReport(BaseModel):
    total_objects: int = 0
    fresh_count: int = 0  # freshness >= 0.7
    aging_count: int = 0  # 0.3 <= freshness < 0.7
    stale_count: int = 0  # freshness < 0.3
    stale_objects: list[ObjectResponse] = Field(default_factory=list)
    avg_freshness: float = 1.0
