# Graph Report - .  (2026-04-11)

## Corpus Check
- 85 files · ~51,743 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 509 nodes · 1012 edges · 35 communities detected
- Extraction: 64% EXTRACTED · 36% INFERRED · 0% AMBIGUOUS · INFERRED: 362 edges (avg confidence: 0.5)
- Token cost: 0 input · 0 output

## God Nodes (most connected - your core abstractions)
1. `TagResponse` - 37 edges
2. `ObjectResponse` - 30 edges
3. `NoteResponse` - 25 edges
4. `Anvaya (AI Second Brain)` - 19 edges
5. `ObjectListResponse` - 18 edges
6. `request()` - 14 edges
7. `ObjectCreate` - 14 edges
8. `ObjectUpdate` - 14 edges
9. `NoteCreate` - 13 edges
10. `NoteUpdate` - 13 edges

## Surprising Connections (you probably didn't know these)
- `Anvaya (AI Second Brain)` --provides--> `AI Auto-Tagging`  [EXTRACTED]
  README.md → docs/PRD.md
- `Anvaya (AI Second Brain)` --provides--> `Meeting Intelligence (Action Items + Decisions)`  [EXTRACTED]
  README.md → docs/PRD.md
- `Anvaya (AI Second Brain)` --provides--> `Weekly Digest Generator`  [EXTRACTED]
  README.md → docs/PRD.md
- `Anvaya (AI Second Brain)` --provides--> `Interactive Knowledge Graph`  [EXTRACTED]
  README.md → docs/PRD.md
- `Anvaya (AI Second Brain)` --provides--> `Calendar Heatmap`  [EXTRACTED]
  README.md → docs/PRD.md

## Hyperedges (group relationships)
- **AI Feature Stack** — auto_linking, auto_tagging, meeting_intelligence, rag_chat, weekly_digest, connection_explanations [EXTRACTED 1.00]
- **Lightweight Architecture** — sqlite_fts5, onnx_embeddings, no_pytorch, lightweight [INFERRED 0.90]

## Communities

### Community 0 - "Group 0"
Cohesion: 0.05
Nodes (16): handleKeyDown(), send(), createNote(), deleteNote(), getActions(), getConnections(), getGraph(), getNote() (+8 more)

### Community 1 - "Group 1"
Cohesion: 0.07
Nodes (48): BaseModel, Enum, get_graph(), Get all nodes (notes) and edges (connections) for graph visualization., cli(), health(), lifespan(), login() (+40 more)

### Community 2 - "Group 2"
Cohesion: 0.15
Nodes (39): ObjectCreate, ObjectListResponse, ObjectResponse, ObjectUpdate, TagResponse, TriageResult, TriageUpdate, create_object() (+31 more)

### Community 3 - "Group 3"
Cohesion: 0.18
Nodes (29): FolderCreate, FolderResponse, NoteCreate, NoteListResponse, NoteResponse, NoteUpdate, TagCreate, create_note() (+21 more)

### Community 4 - "Group 4"
Cohesion: 0.09
Nodes (28): add_sample(), add_style_sample(), _ai_configured(), auto_collect_samples(), delete_sample(), delete_style_sample(), _enforce_max_samples(), _ensure_table() (+20 more)

### Community 5 - "Group 5"
Cohesion: 0.24
Nodes (26): ai_chat(), _ai_configured(), get_connections(), instant_synthesize(), learning_path(), AI API endpoints — chat, connections, synthesis, learning paths., Generate a digest, summary, or instant synthesis.      If object_ids is provided, Instant synthesis — select objects and generate a structured output.      Dedica (+18 more)

### Community 6 - "Group 6"
Cohesion: 0.11
Nodes (25): Anvaya (AI Second Brain), Apache 2.0 License, AI Auto-Linking (Embeddings + LLM Explanations), AI Auto-Tagging, Calendar Heatmap, AI Connection Explanations (Causal/Thematic/Temporal), Docker (Slim + All-in-One with Ollama), FastAPI Backend (+17 more)

### Community 7 - "Group 7"
Cohesion: 0.13
Nodes (23): _ai_configured(), BlindSpotItem, BlindSpotsResponse, ContradictionDetectRequest, ContradictionDetectResponse, ContradictionItem, ContradictionListItem, detect_contradictions() (+15 more)

### Community 8 - "Group 8"
Cohesion: 0.18
Nodes (20): create_action(), delete_action(), list_actions(), Action items API endpoints., Delete an action item., List action items with optional filters., Create a new action item., Update an action item. (+12 more)

### Community 9 - "Group 9"
Cohesion: 0.14
Nodes (20): download_model(), embed_local(), embed_ollama(), embed_openai(), ensure_model_ready(), generate_embeddings(), _get_model_dir(), _load_onnx_session() (+12 more)

### Community 10 - "Group 10"
Cohesion: 0.15
Nodes (13): AIConfig, AppConfig, AuthConfig, DataConfig, EmbeddingsConfig, FeaturesConfig, get_config(), load_config() (+5 more)

### Community 11 - "Group 11"
Cohesion: 0.29
Nodes (12): Thread object with its entries., ThreadDetailResponse, ThreadEntryCreate, ThreadEntryResponse, add_thread_entry(), _entry_row_to_response(), get_thread(), list_threads() (+4 more)

### Community 12 - "Group 12"
Cohesion: 0.35
Nodes (12): SearchMode, SearchResponse, SearchResult, keyword_search(), _note_to_response(), Search API endpoints — keyword, semantic, and hybrid search., Search notes using keyword, semantic, or hybrid mode., Convert note row to NoteResponse with tags. (+4 more)

### Community 13 - "Group 13"
Cohesion: 0.21
Nodes (11): close_db(), get_db(), init_db(), _migrate_add_columns(), _migrate_notes_to_objects(), Database setup, migrations, and helpers for Anvaya., Migrate existing notes into the objects table (one-time migration)., Get or create database connection. (+3 more)

### Community 14 - "Group 14"
Cohesion: 0.17
Nodes (11): batch_cosine_similarity(), blob_to_vector(), cosine_similarity(), Vector math utilities for Anvaya., Compute cosine similarity between two vectors., Serialize a numpy vector to bytes for SQLite BLOB storage., Deserialize bytes from SQLite BLOB to numpy vector., Compute cosine similarity between a query and a list of vectors. (+3 more)

### Community 15 - "Group 15"
Cohesion: 0.22
Nodes (1): Tests for notes CRUD endpoints.

### Community 16 - "Group 16"
Cohesion: 0.29
Nodes (4): decode_token(), get_current_user(), JWT authentication for Anvaya., Validate JWT token. If no password is set in config, auth is disabled.

### Community 17 - "Group 17"
Cohesion: 0.32
Nodes (7): auto_link(), _heuristic_explain(), _llm_explain(), Auto-linking — compute semantic connections between notes with AI-powered explan, Auto-link a note to related notes using embeddings + AI explanations.      1. Em, Use LLM to generate a semantic explanation of the connection.          Returns (, Fallback heuristic explanation when LLM is unavailable.

### Community 18 - "Group 18"
Cohesion: 0.25
Nodes (7): generate_morning_brief(), get_brief_history(), get_todays_brief(), Morning Brief — daily proactive intelligence digest., Generate today's morning brief with proactive intelligence.      Collects:     -, Check if a morning brief already exists for today., Get past morning briefs.

### Community 19 - "Group 19"
Cohesion: 0.25
Nodes (7): get_stale_objects(), Temporal Knowledge Decay — freshness scores that decay over time., Return objects that need review (freshness below threshold).      Returns list o, Reset freshness of an object to 1.0 (user confirmed it's still current).      Re, Update freshness scores for all objects based on time decay.      For each objec, refresh_object(), update_freshness()

### Community 20 - "Community 20"
Cohesion: 0.4
Nodes (5): process_note(), Background task runner — wraps AI operations for FastAPI BackgroundTasks., Generate and store embedding for a note.      Returns True if successful., Run all AI processing for a note: embedding, auto-link, auto-tag, meeting extrac, _store_embedding()

### Community 21 - "Community 21"
Cohesion: 0.33
Nodes (5): detect_contradictions(), list_contradictions(), Contradiction Detection — find conflicting information across the knowledge base, Check if an object contradicts existing knowledge.      Finds semantically simil, List all detected contradictions.

### Community 22 - "Community 22"
Cohesion: 0.4
Nodes (5): generate_learning_path(), _parse_learning_sections(), Learning Path Generation — analyze notes and recommend what to learn next., Generate a learning path based on the user's notes.      Steps:     1. Find all, Parse LLM learning analysis into structured sections.      Best-effort parsing:

### Community 23 - "Community 23"
Cohesion: 0.4
Nodes (5): detect_blind_spots(), _extract_keywords(), Blind Spot Detection — identify topics frequently mentioned but never actioned., Extract meaningful keywords from text., Identify topics frequently mentioned but never actioned.      Approach:     1. S

### Community 24 - "Community 24"
Cohesion: 0.33
Nodes (5): instant_synthesis(), Digest, summary, and instant synthesis generation., Synthesize multiple objects into a structured output.      Args:         object_, Generate a weekly digest for the given period.      Args:         date_from: Sta, weekly_digest()

### Community 25 - "Community 25"
Cohesion: 0.4
Nodes (1): Tests for search endpoints.

### Community 26 - "Community 26"
Cohesion: 0.4
Nodes (1): Tests for AI endpoints.

### Community 27 - "Community 27"
Cohesion: 0.5
Nodes (3): client(), Test fixtures for Anvaya., Create test client with temp database.

### Community 28 - "Community 28"
Cohesion: 0.5
Nodes (3): extract_meeting_data(), Meeting intelligence — extract action items, decisions, and people from meeting, Extract action items, decisions, and people from a meeting-type note.      Retur

### Community 29 - "Community 29"
Cohesion: 0.5
Nodes (3): auto_tag(), Auto-tagging — suggest tags for notes using LLM., Auto-tag a note using LLM.      Sends note title + first 500 chars of content to

### Community 30 - "Community 30"
Cohesion: 0.5
Nodes (3): generate_meeting_prep(), Pre-Meeting Prep — generate preparation materials for upcoming meetings., Generate pre-meeting preparation materials.      Given a meeting object, gathers

### Community 31 - "Community 31"
Cohesion: 1.0
Nodes (1): Seed Anvaya with story-driven demo data.  Story: "A Month in the Life of an Engi

### Community 32 - "Community 32"
Cohesion: 1.0
Nodes (0): 

### Community 33 - "Community 33"
Cohesion: 1.0
Nodes (0): 

### Community 34 - "Community 34"
Cohesion: 1.0
Nodes (0): 

## Knowledge Gaps
- **106 isolated node(s):** `Tests for search endpoints.`, `Tests for AI endpoints.`, `Test fixtures for Anvaya.`, `Create test client with temp database.`, `Tests for notes CRUD endpoints.` (+101 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 31`** (2 nodes): `seed_story.py`, `Seed Anvaya with story-driven demo data.  Story: "A Month in the Life of an Engi`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 32`** (1 nodes): `vite.config.ts`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 33`** (1 nodes): `index.ts`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 34`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Are the 35 inferred relationships involving `TagResponse` (e.g. with `Notes CRUD API endpoints.` and `Fetch tags for a note.`) actually correct?**
  _`TagResponse` has 35 INFERRED edges - model-reasoned connections that need verification._
- **Are the 28 inferred relationships involving `ObjectResponse` (e.g. with `Stats API endpoint — dashboard statistics and freshness analytics.` and `Return dashboard statistics.`) actually correct?**
  _`ObjectResponse` has 28 INFERRED edges - model-reasoned connections that need verification._
- **Are the 23 inferred relationships involving `NoteResponse` (e.g. with `Notes CRUD API endpoints.` and `Fetch tags for a note.`) actually correct?**
  _`NoteResponse` has 23 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Tests for search endpoints.`, `Tests for AI endpoints.`, `Test fixtures for Anvaya.` to the rest of the system?**
  _106 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Group 0` be split into smaller, more focused modules?**
  _Cohesion score 0.05 - nodes in this community are weakly interconnected._
- **Should `Group 1` be split into smaller, more focused modules?**
  _Cohesion score 0.07 - nodes in this community are weakly interconnected._
- **Should `Group 4` be split into smaller, more focused modules?**
  _Cohesion score 0.09 - nodes in this community are weakly interconnected._