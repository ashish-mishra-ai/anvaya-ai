# Anvaya — Product Requirements Document (PRD)
## Your AI-Powered Second Brain
### Version 1.0 | March 2026

---

## 1. Vision & Positioning

**Name**: Anvaya (अन्वय) — Sanskrit for "connection, logical sequence, tracing back"

**Tagline**: *"Your notes, thinking for you."*

**One-liner**: Open-source, self-hostable AI second brain that captures your thoughts, automatically connects ideas across everything you write, and produces actionable outputs — weekly summaries, meeting insights, project tracking — without you asking.

### What Makes Anvaya Different

| Existing Tool | What It Does | What's Missing |
|---|---|---|
| **Obsidian** | Markdown notes + manual linking | No AI. You do all the connecting. |
| **Notion** | Rich documents + databases | Closed source, cloud-only, AI is an add-on afterthought |
| **Logseq** | Outline-based + bidirectional links | No AI synthesis, no auto-connection |
| **Mem.ai** | AI-powered notes | Closed source, $$$, cloud-only, no self-hosting |
| **Reflect** | AI notes with GPT | Closed source, $10/mo, no self-hosting |
| **Second Brain (henrydaum)** | File intelligence pipeline + RAG agent | Desktop-only, Windows-centric, no web UI, no synthesis/outputs |
| **Lumenote** | Clean markdown note-taking | No AI at all, just a pretty editor |

**Anvaya fills the gap**: Open-source + self-hostable + AI-native + web dashboard + actively produces outputs. Not just "chat with your notes" but "your notes work for you while you sleep."

### Core Philosophy
1. **Local-first, privacy-respecting** — your data stays on your machine unless YOU choose otherwise
2. **AI-native, not AI-bolted** — intelligence isn't a feature, it's the foundation
3. **Outputs, not just storage** — the system produces weekly summaries, action items, connection alerts, project updates automatically
4. **Open and extensible** — Apache 2.0, plugin architecture, no vendor lock-in
5. **Beautiful by default** — dark-themed, gamified, the kind of UI people screenshot and share

---

## 2. Target Users

### Primary Personas

**1. Engineering Leader (like you)**
- Juggles 10+ projects, 40+ reports, weekly stakeholder updates
- Dumps meeting notes, wants AI to extract action items and track them
- Needs weekly synthesis for boss updates
- Values: speed, privacy, self-hosting

**2. Developer / IC**
- Takes notes while debugging, reading docs, learning
- Wants auto-linked knowledge graph ("this error is related to that blog post I read last month")
- Values: markdown, keyboard-first, git-friendly, extensible

**3. Researcher / Writer**
- Captures ideas from papers, articles, conversations
- Needs "serendipity engine" — surface unexpected connections
- Values: distraction-free writing, powerful search, visualization

---

## 3. Feature Specification

### 3.1 Core — Note Capture & Management

#### 3.1.1 Note Editor
- **Markdown-first** with live preview (side-by-side or inline)
- Rich editor option (WYSIWYG mode toggle)
- Code block syntax highlighting (50+ languages)
- Mermaid diagram rendering
- LaTeX math support
- Table editor
- Slash commands (`/todo`, `/meeting`, `/idea`, `/daily`)
- Templates (meeting notes, daily journal, project brief, decision record)
- Full keyboard navigation (Vim keybindings optional)
- Auto-save (debounced, every keystroke)
- Version history (git-backed, viewable in UI)

#### 3.1.2 Note Types
| Type | Purpose | Template |
|------|---------|----------|
| **Note** | General capture | Freeform markdown |
| **Meeting** | Meeting notes | Date, attendees, agenda, notes, action items, decisions |
| **Daily** | Daily journal | Date, highlights, blockers, learnings, mood |
| **Idea** | Quick capture | One-liner + context + related notes |
| **Decision** | Architecture/ADR | Context, options, decision, consequences |
| **Project** | Project tracker | Status, milestones, blockers, links |
| **Person** | Contact/CRM | Name, role, org, interaction history, notes |

#### 3.1.3 Organization
- **Folders** (workspaces) — separate work/personal/projects
- **Tags** — manual + AI-suggested
- **Favorites** / **Pinned**
- **Smart filters** — saved searches with dynamic results
- **Recent** — chronological access

#### 3.1.4 Capture Methods
- Web UI (primary)
- API endpoint (`POST /api/v1/notes` — for integrations, webhooks, automation)
- Email-to-note (forward emails to a dedicated address → creates note)
- Voice-to-note (Whisper transcription → structured note)
- Browser extension (clip web pages, highlights, quotes)
- Mobile PWA (quick capture)

### 3.2 Intelligence — The AI Layer

#### 3.2.1 Auto-Linking (The Core Differentiator)
Every time a note is saved, the AI:
1. **Generates embeddings** (vector representation of the note's meaning)
2. **Finds semantically related notes** (not just keyword match — meaning match)
3. **Creates bidirectional links** with explanations ("This note about the SentinelOne interview is related to your note about building 40-person engineering orgs")
4. **Builds a knowledge graph** — nodes are notes, edges are relationships
5. **Detects themes** — groups of related notes form clusters ("You've been thinking a lot about AI security lately")

**Display**: Links appear as a sidebar panel. Graph visualization shows the full knowledge web.

#### 3.2.2 Auto-Tagging & Categorization
- AI reads every note and suggests tags
- Categories: Work, Personal, Learning, Project:<name>, Person:<name>
- Confidence scores — high-confidence tags are auto-applied, low-confidence are suggested
- User corrections train the model (local preference learning)

#### 3.2.3 Meeting Intelligence
When a note is tagged as "meeting":
1. **Extract action items** → create linked todo items with owners and due dates
2. **Extract decisions** → create linked decision records
3. **Identify people mentioned** → link to Person notes
4. **Detect follow-ups** → schedule smart reminders
5. **Cross-reference** — "This was also discussed in [meeting from March 15]"

#### 3.2.4 Smart Search
Three search modes, fused with Reciprocal Rank Fusion:
1. **Keyword** (FTS) — exact word/phrase matches
2. **Semantic** (Vector) — meaning-based ("notes about leadership" finds notes that never use the word "leadership")
3. **AI** (RAG) — ask questions in natural language, get answers with citations from your notes

#### 3.2.5 AI Chat
- Chat with your entire knowledge base
- Grounded answers with source citations (click to jump to the source note)
- Contextual — can reference the current note, current folder, or entire brain
- Multi-turn conversations with memory

#### 3.2.6 Synthesis Engine (The "Wow" Feature)

**Weekly Digest** (automated, runs Sunday evening or configurable):
- Summary of everything captured this week
- Key themes and patterns
- Action items status (completed, overdue, in-progress)
- New connections discovered
- "What you were thinking about most" analysis
- Formatted email or markdown ready to send to your boss

**Project Updates** (on-demand or scheduled):
- For each project, synthesize recent notes into a status update
- Progress against milestones
- Blockers and risks detected from notes
- Next steps extracted

**Connection Alerts** (real-time):
- When you write something that strongly connects to an old note, get a notification
- "Serendipity engine" — surfaces unexpected connections
- "You wrote about X 3 months ago, and today's note about Y is related because..."

### 3.3 Dashboard — The Visual Layer

#### 3.3.1 Home Dashboard
- **Today's Focus** — daily note, upcoming calendar events, overdue action items
- **Recent Activity** — timeline of notes, edits, connections
- **Knowledge Graph** — interactive 3D/2D graph of all notes and connections
- **Stats** — notes this week, connections made, streaks, word count
- **Quick Capture** — input field always visible

#### 3.3.2 Graph View
- Force-directed graph visualization (D3.js or Sigma.js)
- Nodes = notes, sized by connection count
- Edges = relationships, colored by type (semantic, manual, meeting, project)
- Cluster detection — related notes group visually
- Click node → open note
- Filter by tag, date, type, folder
- Time-lapse mode — watch your knowledge grow over time

#### 3.3.3 Calendar View
- Meeting notes plotted on calendar
- Daily journals visible
- Heatmap overlay — activity intensity per day (GitHub contribution graph style)
- Click any day → see all notes from that day

#### 3.3.4 Project Tracker
- Kanban board per project (auto-populated from notes tagged with project)
- Milestone timeline
- Burndown of action items
- AI-generated project health score

#### 3.3.5 People View
- Contact cards linked to meeting notes
- Interaction timeline ("Last spoke to X on March 15 about Y")
- Relationship graph

#### 3.3.6 Analytics
- Writing streaks and heatmaps
- Knowledge growth over time (notes, connections, themes)
- Topic frequency trends
- Most connected notes (your "hub" ideas)
- Weekly/monthly comparisons

### 3.4 Integrations

#### Phase 1 (MVP)
| Integration | Direction | Method |
|---|---|---|
| **Google Calendar** | Import | OAuth — pull events, auto-create meeting note templates |
| **Webhook** | Inbound | POST endpoint — any automation tool can push notes |
| **Email** | Inbound | IMAP polling or forwarding address |
| **REST API** | Both | Full CRUD + search API for external tools |

#### Phase 2
| Integration | Direction | Method |
|---|---|---|
| **Slack** | Inbound | Slack app — save messages/threads as notes |
| **Discord** | Inbound | Bot — capture messages |
| **Zoom/Teams** | Inbound | Meeting transcript → meeting note |
| **GitHub** | Inbound | Webhook — PR descriptions, issue comments as notes |
| **Whisper** | Inbound | Voice → text transcription |
| **Browser Extension** | Inbound | Clip pages, highlights, quotes |

#### Phase 3
| Integration | Direction | Method |
|---|---|---|
| **Obsidian vault** | Import | Read existing Obsidian markdown files + wikilinks |
| **Notion** | Import | API export → Anvaya notes |
| **Export** | Outbound | Markdown zip, JSON, PDF, Obsidian-compatible |

### 3.5 Privacy & Data

- **Local-first** — all data stored on user's machine/server by default
- **AI provider choice** — Ollama (fully local, free), OpenAI, Anthropic, Bedrock, any OpenAI-compatible endpoint
- **Embeddings** — local by default (sentence-transformers, runs on CPU)
- **No telemetry** — zero data collection unless user explicitly opts in
- **Encryption at rest** — Turso's built-in encryption
- **Git export** — notes can be synced to a git repo for backup/versioning
- **Self-hosted only for v1** — no cloud service (keeps it simple and trustworthy)

---

## 4. Technical Architecture

### 4.1 Stack

| Component | Technology | Rationale |
|---|---|---|
| **Backend** | Python 3.12+ / FastAPI | Largest OSS contributor base, best AI libraries |
| **Database** | Turso (SQLite-compatible) | Embedded, vector search, FTS, encryption, zero-config |
| **Frontend** | React 19 + Vite + TypeScript | Modern, fast, massive ecosystem |
| **AI Gateway** | LiteLLM | One interface for any LLM provider (Ollama, OpenAI, Anthropic, etc.) |
| **Embeddings** | sentence-transformers (local) | all-MiniLM-L6-v2, runs on CPU, ~80MB |
| **Task Queue** | APScheduler + threading | Background AI tasks (embedding, linking, synthesis) |
| **Auth** | JWT + bcrypt | Simple, self-hosted, no external dependency |
| **Packaging** | Docker + pip install + binary (PyInstaller) | Multiple deployment options |
| **Docs** | MkDocs Material | Beautiful, searchable, GitHub Pages |

### 4.2 Database Schema (Turso/SQLite)

```sql
-- Core
notes (id, type, title, content_md, folder_id, created_at, updated_at, deleted_at)
folders (id, name, parent_id, icon, color, created_at)
tags (id, name, color, is_auto)
note_tags (note_id, tag_id, confidence, source [manual|ai])

-- AI
embeddings (id, note_id, chunk_index, vector BLOB, model, created_at)
connections (id, source_note_id, target_note_id, type [semantic|manual|meeting|project], strength REAL, explanation TEXT, created_at)
themes (id, name, description, created_at)
note_themes (note_id, theme_id, confidence)

-- Meeting Intelligence
action_items (id, note_id, text, assignee, due_date, status [todo|done|overdue], created_at)
decisions (id, note_id, text, context, created_at)
people (id, name, role, org, email, notes_text, created_at)
note_people (note_id, person_id)

-- Synthesis
digests (id, type [weekly|project|custom], title, content_md, period_start, period_end, created_at)
digest_notes (digest_id, note_id)

-- System
search_index (FTS5 virtual table on notes.title + notes.content_md)
settings (key, value)
ai_jobs (id, type, status, input_json, output_json, created_at, completed_at)
```

### 4.3 AI Pipeline

```
Note Saved
    │
    ├──▶ [1] Generate embeddings (async, background)
    │         └── sentence-transformers → vector → store
    │
    ├──▶ [2] Auto-tag (async)
    │         └── LLM classifies → suggest/apply tags
    │
    ├──▶ [3] Find connections (async)
    │         └── Vector similarity search → top-K related notes
    │         └── LLM explains each connection
    │         └── Store as edges in connection graph
    │
    ├──▶ [4] Extract entities (async, if meeting type)
    │         └── LLM extracts: action items, decisions, people
    │         └── Store structured data
    │
    └──▶ [5] Update themes (async, debounced)
              └── Re-cluster notes periodically
              └── Detect emerging themes
```

### 4.4 API Design

```
# Notes
POST   /api/v1/notes                    # Create
GET    /api/v1/notes                    # List (with filters)
GET    /api/v1/notes/:id                # Get
PUT    /api/v1/notes/:id                # Update
DELETE /api/v1/notes/:id                # Soft delete

# Search
GET    /api/v1/search?q=&mode=hybrid    # Search (keyword|semantic|hybrid|ai)

# AI
POST   /api/v1/ai/chat                  # Chat with knowledge base
GET    /api/v1/ai/connections/:noteId   # Get connections for a note
POST   /api/v1/ai/synthesize            # Generate digest/summary

# Graph
GET    /api/v1/graph                    # Full graph data
GET    /api/v1/graph/clusters           # Theme clusters

# Actions
GET    /api/v1/actions                  # Action items (across all notes)
PUT    /api/v1/actions/:id              # Update action status

# Integrations
POST   /api/v1/webhook/inbound         # Generic webhook capture
POST   /api/v1/import/obsidian         # Import Obsidian vault
GET    /api/v1/export/markdown         # Export all as markdown zip

# System
GET    /api/v1/health                   # Health check
GET    /api/v1/stats                    # Dashboard stats
GET    /api/v1/settings                 # User settings
PUT    /api/v1/settings                 # Update settings
```

---

## 5. Security Architecture

### 5.1 Application Security
- **Input validation**: Pydantic models on every endpoint
- **SQL injection**: Parameterized queries only (Turso/SQLite)
- **XSS prevention**: React's built-in escaping + CSP headers
- **CSRF protection**: SameSite cookies + CSRF tokens
- **Rate limiting**: Per-IP and per-user limits
- **Auth**: JWT with refresh tokens, bcrypt password hashing, configurable session expiry
- **CORS**: Strict origin allowlist
- **Headers**: HSTS, X-Content-Type-Options, X-Frame-Options, CSP

### 5.2 Data Security
- **Encryption at rest**: Turso built-in encryption (optional, user-configurable key)
- **No plaintext secrets**: All API keys stored encrypted in settings
- **No telemetry**: Zero phone-home, zero analytics collection
- **Local AI default**: Embeddings run locally, LLM defaults to Ollama (local)
- **Audit log**: All data mutations logged with timestamp and source

### 5.3 Supply Chain Security
- **Dependency pinning**: All dependencies version-pinned with SHA256 hashes in lock file
- **SBOM**: CycloneDX SBOM generated on every release
- **Container signing**: Docker images signed with cosign/Sigstore
- **License compliance**: Automated license checker in CI
- **Socket.dev**: Supply chain attack detection in CI
- **Reproducible builds**: Dockerfile with pinned base images + checksums

### 5.4 CI/CD Security
- **SAST**: CodeQL + Semgrep + Bandit on every PR
- **SCA**: Snyk + pip-audit for vulnerability scanning
- **Container scanning**: Trivy on Docker images
- **Secret scanning**: GitHub secret scanning + git-leaks in pre-commit
- **OpenSSF Scorecard**: Weekly assessment, badge in README
- **Branch protection**: Required reviews, signed commits encouraged
- **SECURITY.md**: Responsible disclosure policy + security@anvaya.dev contact

---

## 6. Deployment Options

| Method | For Who | Command |
|---|---|---|
| **Docker Compose** | Most users | `docker compose up -d` |
| **pip install** | Python developers | `pip install anvaya` |
| **Kubernetes Helm** | Enterprise/self-hosted | `helm install anvaya anvaya/anvaya` |
| **Binary** | Non-technical users | Download from releases, double-click |

### Minimum Requirements
- 2 CPU cores, 2GB RAM (4GB if running local LLM)
- 1GB disk + your notes
- Python 3.12+ (if not using Docker)

---

## 7. Roadmap

### Phase 1 — Foundation (Week 1-2) → v0.1.0
- [ ] Project scaffolding (full CI/CD, security, quality pipeline)
- [ ] Note CRUD with markdown editor
- [ ] Turso database with FTS
- [ ] Embedding pipeline (local sentence-transformers)
- [ ] Semantic + keyword hybrid search
- [ ] Auto-linking (find related notes)
- [ ] Dark-themed dashboard (notes list, editor, search)
- [ ] Docker packaging
- [ ] API with OpenAPI docs

### Phase 2 — Intelligence (Week 3-4) → v0.2.0
- [ ] AI chat with knowledge base (RAG)
- [ ] Auto-tagging
- [ ] Meeting note intelligence (action items, decisions, people)
- [ ] Knowledge graph visualization
- [ ] Note templates (meeting, daily, decision, project)
- [ ] Weekly digest synthesis
- [ ] Calendar view + heatmap

### Phase 3 — Polish & Integrations (Week 5-6) → v0.3.0
- [ ] Google Calendar integration
- [ ] Webhook inbound
- [ ] Email-to-note
- [ ] Voice-to-note (Whisper)
- [ ] Obsidian import
- [ ] Project tracker view
- [ ] People view
- [ ] Analytics dashboard

### Phase 4 — Community & Scale (Week 7-8) → v1.0.0
- [ ] Browser extension
- [ ] Slack/Discord integration
- [ ] Plugin system
- [ ] Mobile PWA
- [ ] Multi-user support
- [ ] Documentation site
- [ ] Public launch (HN, Reddit, ProductHunt)

---

## 8. Go-Viral Strategy

### README Engineering
- Hero image/GIF showing the dashboard (dark theme, graph view, AI chat)
- "Quick Start" in 3 lines (`docker compose up` → open browser → start typing)
- Feature comparison table vs Obsidian/Notion/Mem.ai
- Badges: OpenSSF Scorecard, coverage, CI, license, Docker pulls
- Screenshots of every major feature
- "Why Anvaya?" section with clear positioning

### Launch Channels
1. **Hacker News** — "Show HN: Anvaya — Open-source AI second brain" (self-hostable + privacy angle plays well)
2. **Reddit** — r/selfhosted, r/ObsidianMD, r/productivity, r/python
3. **ProductHunt** — polished launch page
4. **Twitter/X** — demo GIF threads
5. **YouTube** — 5-min demo video

### Community Building
- Discord server from day 1
- "Good first issue" labels for contributors
- Hacktoberfest ready
- Monthly roadmap updates
- Plugin ecosystem (let others build integrations)

### What Makes People Share
- Beautiful graph visualization (people screenshot and share these)
- "Weekly digest" output (people will share their AI-generated summaries)
- "Look what it connected" moments (serendipity engine)
- Self-hostable + privacy story (the Hacker News crowd loves this)
- Comparison table showing it's free and better than paid alternatives

---

## 9. Success Metrics

| Metric | 30 Days | 90 Days | 180 Days |
|---|---|---|---|
| GitHub Stars | 500 | 2,000 | 5,000 |
| Docker Pulls | 1,000 | 5,000 | 20,000 |
| Contributors | 5 | 15 | 30 |
| Forks | 50 | 200 | 500 |

---

## 10. Open Questions

1. **Multi-user vs single-user for v1?** — Recommend single-user to keep it simple. Multi-user in v1.0.
2. **Mobile app vs PWA?** — PWA first, native app later (if ever — PWA might be enough).
3. **Paid cloud offering later?** — Possible "Anvaya Cloud" hosted version for revenue. Keep core OSS.
4. **Plugin system architecture?** — Python-based plugins (like Second Brain's sandbox) vs webhook-based. TBD for Phase 4.
5. **Sync across devices?** — Git-based sync for v1. Optional Turso cloud replication later.

---

*Anvaya — because your thoughts deserve better than a folder full of forgotten files.*
