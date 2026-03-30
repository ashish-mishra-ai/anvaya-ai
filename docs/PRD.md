# Anvaya — Product Requirements Document (PRD)
## Your AI-Powered Second Brain
### Version 2.0 | March 2026

---

## 1. Vision & Positioning

**Name**: Anvaya (अन्वय) — Sanskrit for "connection, logical sequence, tracing back"

**Tagline**: *"Anvaya doesn't just store your thoughts — it thinks with you."*

**One-liner**: Open-source, self-hostable AI second brain that captures your thoughts, auto-connects ideas, transcribes meetings without bots, learns your communication style, and actively produces insights — all offline-capable, privacy-first, and free.

### What Makes Anvaya Different

| Existing Tool | What It Does | What's Missing |
|---|---|---|
| **Obsidian** | Markdown notes + manual linking | No AI. You do all the connecting. 1000+ plugins = config hell. |
| **Notion AI** | Rich documents + AI agents | Closed source, cloud-only, AI bolted onto a database, expensive per-seat |
| **Khoj** | OSS AI second brain | Bad UX, developer-only, no meeting intelligence, no object types |
| **Reflect** | Networked notes + E2E encryption | $10/mo, iOS only, limited AI, no self-hosting |
| **Capacities** | Object-based note-taking | No AI, no self-hosting, no meeting intelligence |
| **Heptabase** | Visual whiteboards + cards | Limited AI, no meeting transcription, closed source |
| **Granola** | Bot-free meeting transcription | Meetings only, no knowledge management, closed source, paid |
| **NotebookLM** | Q&A over uploaded docs | Google-only, no note-taking, no proactive intelligence |
| **Tana** | AI agents during meetings | Still in waitlist, not shipping, no self-hosting |
| **Otter.ai** | Meeting transcription | $20/mo, meetings only, cloud-only, bot joins calls |

**Anvaya fills the gap**: The only tool that combines **object-based knowledge management** + **bot-free meeting AI** + **proactive intelligence** + **offline AI** + **self-hosted** + **open source**. No other tool has all six.

### Core Philosophy
1. **AI-native, not AI-bolted** — intelligence isn't a feature, it's the architecture
2. **Local-first, privacy-respecting** — your data stays on your machine. Full offline AI with ONNX + Ollama.
3. **Objects, not files** — People, Meetings, Projects, Books are first-class types, not just markdown blobs
4. **Proactive, not reactive** — the system produces outputs (morning briefs, meeting prep, contradiction alerts) without you asking
5. **Open and extensible** — Apache 2.0, plugin system, no vendor lock-in, community-driven
6. **Beautiful by default** — dark-themed, fast, the kind of UI people screenshot and share

---

## 2. Target Users

### Primary Personas

**1. Engineering Leader**
- Juggles 10+ projects, 40+ reports, weekly stakeholder updates
- Dumps meeting notes, wants AI to extract action items and track them
- Needs weekly synthesis for boss updates, pre-meeting briefs
- Values: speed, privacy, self-hosting, keyboard-first

**2. Developer / Researcher**
- Takes notes while debugging, reading, learning
- Wants auto-linked knowledge graph + semantic version control for evolving ideas
- Values: markdown, git-friendly, offline, extensible via plugins

**3. Privacy-Conscious Knowledge Worker**
- Uses multiple tools (Notion, Obsidian, Google Docs) — knowledge is scattered
- Needs cross-tool federation without migrating everything
- Companies that ban meeting bots — needs bot-free transcription
- Values: self-hosting, data portability, open source

---

## 3. Feature Specification

### 3.1 Core — Object-Based Knowledge Management

#### 3.1.1 Object Types (Inspired by Capacities, Done Better)

Everything in Anvaya is a **typed object**, not just a markdown file. Each type has its own schema, views, and AI behaviors.

| Object Type | Fields | AI Behavior |
|---|---|---|
| **Note** | title, content (markdown), tags | Auto-link, auto-tag, embed |
| **Meeting** | title, attendees, date, agenda, notes, transcript | Extract action items, decisions, people. Pre-meeting prep. |
| **Daily** | date, highlights, blockers, learnings, mood | Streak tracking, weekly digest source |
| **Idea** | title, description, status (seed/growing/mature/archived) | Incubation — resurfaced when relevant context appears |
| **Decision** | title, context, options, chosen, consequences | Contradiction detection against future decisions |
| **Project** | title, status, milestones, blockers, linked notes | AI-generated status updates, burndown tracking |
| **Person** | name, role, org, email, interaction history | Auto-linked from meeting attendees, relationship timeline |
| **Book / Article** | title, author, highlights, notes | Connected to reading threads |
| **Thread** | title, evolution timeline, linked objects | Semantic version control — tracks how thinking evolves |

#### 3.1.2 Object Relationships
- Every object can link to any other object (bidirectional)
- AI discovers relationships automatically (semantic similarity)
- Manual linking via `[[wikilinks]]` or drag-and-drop
- Relationship types: semantic, manual, meeting, project, temporal

#### 3.1.3 Organization
- **Spaces** (workspaces) — separate work/personal/project contexts
- **Tags** — manual + AI-suggested with confidence scores
- **Favorites** / **Pinned**
- **Smart filters** — saved queries with dynamic results
- **Timeline view** — see all objects chronologically

#### 3.1.4 Capture Methods
- Web UI editor (markdown + rich text toggle)
- API endpoint (`POST /api/v1/objects` — for integrations)
- Voice capture (Whisper transcription → structured object)
- Bot-free meeting transcription (system audio → transcript → Meeting object)
- Screenshot-to-note (OCR → auto-categorize)
- Browser extension (clip web pages, highlights)
- Mobile PWA (quick capture)
- Email-to-note (forward emails → Note object)

### 3.2 Intelligence — The AI Layer

#### 3.2.1 Auto-Linking (Existing — Enhanced)
Every time an object is saved:
1. Generate embeddings (ONNX local or external API)
2. Find semantically related objects (not just keyword — meaning)
3. Create bidirectional links with explanations
4. Build knowledge graph — nodes are objects, edges are relationships
5. Detect themes — clusters of related objects

#### 3.2.2 Auto-Tagging & Categorization (Existing — Enhanced)
- AI reads every object and suggests tags
- Confidence scores — high-confidence auto-applied, low-confidence suggested
- User corrections train local preferences

#### 3.2.3 Bot-Free Meeting Transcription (NEW — Inspired by Granola)
**How it works:**
1. User clicks "Start Meeting" in Anvaya
2. Anvaya captures system audio (via PulseAudio/CoreAudio/WASAPI)
3. Audio streamed to local Whisper model (offline) or cloud STT
4. Real-time transcription displayed in UI
5. After meeting ends:
   - AI extracts: action items, decisions, attendees, key topics
   - Creates Meeting object with structured fields
   - Links to Person objects for attendees
   - Creates follow-up reminders
6. **No bot joins the call** — works with Zoom, Teams, Meet, anything

**Privacy advantage**: Audio processed locally, never leaves machine. Companies that ban meeting bots can use this.

#### 3.2.4 Meeting Intelligence (Existing — Enhanced)
- Pre-meeting prep: before a calendar event, auto-surface previous meeting notes with this person, pending action items, recent context
- Action item extraction with owners and due dates
- Decision extraction linked to Decision objects
- People detection linked to Person objects
- Follow-up scheduling

#### 3.2.5 Proactive Intelligence (NEW — The Big Differentiator)

**Morning Brief** (runs daily at configured time):
- Today's calendar events with prep materials
- Overdue action items
- Recently discovered connections
- Ideas resurfaced from incubation
- "What you were thinking about most this week"
- Delivered as: in-app notification, email digest, or API webhook

**Pre-Meeting Prep** (triggered by calendar events):
- Last meeting notes with this person/group
- Pending action items from previous meetings
- Recent relevant notes/decisions
- Suggested talking points

**Contradiction Detection**:
- When a new Decision is created, compare against previous decisions
- "Your March 5 note says 'avoid microservices for small teams', but today's design proposes 12 services. Resolve?"
- Also detects factual contradictions across notes

**Blind Spot Detection**:
- "You've mentioned 'technical debt' in 8 meetings but have no project or action plan for it"
- "You haven't reviewed your Q1 goals in 6 weeks"

**Idea Incubation**:
- Ideas in "seed" status are periodically re-evaluated
- When new information arrives that makes an idea more relevant, surface it
- "Your idea about AI code review from January is now relevant — Anthropic just released their code review API"

#### 3.2.6 Thinking Threads (NEW — Semantic Version Control)
The evolution of an idea over time:
1. Create a Thread: "Should we adopt Kubernetes?"
2. Add entries over weeks: research, meeting notes, conversations, decisions
3. Thread auto-grows — AI finds related content and suggests additions
4. Each Thread has:
   - **Timeline**: chronological evolution of thinking
   - **Current stance**: what you currently believe
   - **Decision points**: where the thinking changed direction
   - **Open questions**: unresolved aspects
   - **Version history**: "v1: skeptical → v2: exploring → v3: committed"
5. Think: `git log` for your brain

#### 3.2.7 Smart Search (Existing — Enhanced)
Four search modes fused with Reciprocal Rank Fusion:
1. **Keyword** (FTS) — exact matches
2. **Semantic** (Vector) — meaning-based
3. **AI** (RAG) — natural language Q&A with citations
4. **Temporal** — "what was I thinking about in January?" — time-aware search

#### 3.2.8 AI Chat (Existing — Enhanced with Style Learning)
- Chat with your entire knowledge base (RAG)
- Grounded answers with source citations
- **Communication Style Learning** (NEW):
  - AI learns your writing style from your notes
  - Generated summaries, emails, reports sound like YOU
  - "Write a status update for my boss" → uses your tone, vocabulary, level of detail
  - Style model stored locally, not in cloud

#### 3.2.9 Smart Triage (NEW)
When new information arrives (note, email, clip, meeting note):
- AI categorizes: **Act** (needs action), **Read** (worth reading), **File** (store for reference), **Ignore** (noise)
- Act items get action items + due dates auto-created
- Read items go to a "Reading Queue" with priority ranking
- File items are auto-tagged and linked
- Configurable rules + AI learning from your triage decisions

#### 3.2.10 Temporal Knowledge Decay (NEW)
- Every object has a **freshness score** that decays over time
- Decay rate varies by type: tech notes decay fast, principles decay slow
- Stale objects surface for review: "Is this still true?"
- User confirms → freshness resets. User updates → new version in thread.
- Prevents your brain from being cluttered with outdated information
- Configurable decay curves per tag/type

#### 3.2.11 Synthesis Engine (Existing — Enhanced)

**Weekly Digest** (automated):
- Summary of everything captured this week
- Key themes and patterns
- Action items status (completed, overdue, in-progress)
- New connections discovered
- Formatted in YOUR writing style

**Instant Synthesis** (on-demand — NotebookLM killer):
- Select any 3-20 objects → "Synthesize"
- Output options: executive summary, blog post draft, decision document, email, presentation outline
- Key advantage over NotebookLM: your objects are already connected and enriched

**Learning Path Generation** (NEW):
- Based on notes tagged with "learning" or a topic
- AI generates a structured learning path: what you know, what gaps exist, recommended next steps
- "Based on your 12 notes on distributed systems, here's what you understand well (consensus protocols) and where you have gaps (partition tolerance)"

### 3.3 Integrations

#### 3.3.1 Cross-Tool Federation (NEW — Nobody Has This)
Don't migrate — federate. Connect Anvaya to your existing tools:

| Integration | What It Does |
|---|---|
| **Obsidian Vault** | Read Obsidian markdown + wikilinks, create bidirectional links |
| **Notion** | API sync — link to Notion pages, import key docs |
| **Google Docs** | Link to docs, import highlights |
| **Google Calendar** | Sync events for pre-meeting prep |
| **Slack** | Save threads/messages as objects |
| **GitHub** | Link PRs, issues, commits to Project/Decision objects |
| **Email (IMAP)** | Forward → create objects with smart triage |
| **Webhook** | Generic inbound — any tool can push to Anvaya |
| **Browser Extension** | Clip pages, highlights, quotes with context |

**Federation ≠ Import**: objects stay in their source tool. Anvaya creates lightweight references and builds connections across tools. Your knowledge graph spans everything.

#### 3.3.2 Plugin Ecosystem (NEW — Inspired by Obsidian)
- Python-based plugin API
- Plugins can: add new object types, add new AI behaviors, add new integrations, add new UI views
- Plugin registry (community-maintained)
- Sandboxed execution (plugins can't access data outside their scope)
- Examples: Pomodoro tracker, Readwise sync, Zotero integration, custom AI prompts

### 3.4 Dashboard — The Visual Layer

#### 3.4.1 Home Dashboard
- **Morning Brief** panel (proactive intelligence)
- **Today's Focus** — calendar events, action items, daily note
- **Smart Triage Inbox** — new items awaiting triage
- **Recent Activity** — timeline of changes
- **Quick Capture** — always-visible input

#### 3.4.2 Object Views
- **List view** — all objects with filters, sort, search
- **Grid view** — card layout for visual browsing
- **Timeline view** — chronological, like a git log
- **Table view** — spreadsheet-like for structured data (Notion-style)

#### 3.4.3 Graph View (Existing — Enhanced)
- Force-directed graph of all objects and connections
- Nodes sized by connection count, colored by type
- Click → open object, double-click → focus graph on that node
- Time-lapse mode — watch your knowledge grow
- Filter by type, date, tag, space

#### 3.4.4 Calendar Heatmap (Existing)
- GitHub contribution graph style
- Click day → see objects from that day

#### 3.4.5 Thread View (NEW)
- Vertical timeline showing evolution of a thinking thread
- Each entry shows: date, what changed, why
- Branch points where thinking diverged
- Current stance prominently displayed

#### 3.4.6 People View (Existing — Enhanced)
- Contact cards linked to meeting notes
- Interaction timeline per person
- Relationship graph
- "Prepare for meeting with X" button

#### 3.4.7 Analytics (Existing — Enhanced)
- Writing streaks and heatmaps
- Knowledge growth over time
- Topic frequency trends (where is your attention going?)
- Decision quality tracker
- Focus drift detection ("your strategic thinking dropped 40% this week")
- Knowledge freshness dashboard (what's getting stale?)

### 3.5 Privacy & Offline (Structural Advantage)

- **100% offline-capable**: ONNX embeddings + Ollama LLM + local Whisper = full AI without internet
- **AI provider choice**: Ollama (free/local), OpenAI, Anthropic, Bedrock, any OpenAI-compatible
- **No telemetry**: zero data collection
- **Encryption at rest**: SQLite encryption layer
- **Local audio processing**: meeting transcription never leaves machine
- **Communication style model**: stored locally, not in cloud
- **Export everything**: markdown, JSON, PDF, Obsidian-compatible
- **Self-hosted only for v1**: no cloud service — keeps it trustworthy

---

## 4. Technical Architecture

### 4.1 Stack

| Component | Technology | Rationale |
|---|---|---|
| **Backend** | Python 3.12+ / FastAPI | Largest OSS contributor base, best AI libraries |
| **Database** | SQLite + FTS5 + vector BLOBs | Embedded, zero-config, single file, fast |
| **Frontend** | React 19 + Vite + TypeScript + Tailwind | Modern, fast, massive ecosystem |
| **AI Gateway** | LiteLLM | One interface for any LLM provider |
| **Embeddings** | ONNX Runtime (local) or external API | 30MB, CPU-only, offline-capable |
| **Transcription** | Whisper (local via whisper.cpp or faster-whisper) | Offline meeting transcription |
| **Audio Capture** | System audio via sounddevice/pyaudio | Bot-free meeting recording |
| **Task Queue** | APScheduler + asyncio | Background AI tasks, scheduled jobs |
| **Auth** | JWT + bcrypt | Simple, self-hosted |
| **Packaging** | Docker + pip install | Multiple deployment options |
| **Plugins** | Python entry_points + sandboxed import | Extensible by community |

### 4.2 Database Schema

```sql
-- Core object table (all types inherit from this)
CREATE TABLE objects (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,          -- note, meeting, daily, idea, decision, project, person, book, thread
    title TEXT NOT NULL,
    content TEXT DEFAULT '',     -- markdown body
    metadata JSON DEFAULT '{}', -- type-specific fields (attendees, status, etc.)
    space_id TEXT,
    is_favorite INTEGER DEFAULT 0,
    freshness REAL DEFAULT 1.0, -- temporal decay score (0.0 = stale, 1.0 = fresh)
    freshness_updated TEXT,
    triage_status TEXT,          -- act, read, file, ignore, null (not triaged)
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    deleted_at TEXT
);

-- Spaces (workspaces)
CREATE TABLE spaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    icon TEXT,
    color TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Tags
CREATE TABLE tags (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    color TEXT,
    is_auto INTEGER DEFAULT 0,
    decay_rate REAL DEFAULT 0.02  -- per-tag freshness decay rate
);

CREATE TABLE object_tags (
    object_id TEXT,
    tag_id TEXT,
    confidence REAL DEFAULT 1.0,
    source TEXT DEFAULT 'manual',
    PRIMARY KEY (object_id, tag_id)
);

-- Embeddings
CREATE TABLE embeddings (
    id TEXT PRIMARY KEY,
    object_id TEXT NOT NULL,
    chunk_index INTEGER DEFAULT 0,
    vector BLOB NOT NULL,
    model TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    FOREIGN KEY (object_id) REFERENCES objects(id)
);

-- Connections
CREATE TABLE connections (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    type TEXT DEFAULT 'semantic',
    strength REAL NOT NULL,
    explanation TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Action Items
CREATE TABLE action_items (
    id TEXT PRIMARY KEY,
    object_id TEXT NOT NULL,
    text TEXT NOT NULL,
    assignee TEXT,
    due_date TEXT,
    status TEXT DEFAULT 'todo',
    created_at TEXT DEFAULT (datetime('now'))
);

-- People
CREATE TABLE people (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT,
    org TEXT,
    email TEXT,
    metadata JSON DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE object_people (
    object_id TEXT,
    person_id TEXT,
    PRIMARY KEY (object_id, person_id)
);

-- Thinking Threads
CREATE TABLE thread_entries (
    id TEXT PRIMARY KEY,
    thread_id TEXT NOT NULL,      -- references objects.id where type='thread'
    content TEXT NOT NULL,
    entry_type TEXT DEFAULT 'update', -- update, decision_point, question, insight
    linked_object_id TEXT,        -- optional link to source object
    version_label TEXT,           -- e.g. "v1: skeptical", "v2: exploring"
    created_at TEXT DEFAULT (datetime('now'))
);

-- Meeting Transcripts
CREATE TABLE transcripts (
    id TEXT PRIMARY KEY,
    meeting_id TEXT NOT NULL,     -- references objects.id where type='meeting'
    raw_text TEXT NOT NULL,
    segments JSON,                -- [{start: 0.0, end: 2.5, text: "...", speaker: "..."}]
    model TEXT,                   -- whisper model used
    created_at TEXT DEFAULT (datetime('now'))
);

-- Communication Style
CREATE TABLE style_samples (
    id TEXT PRIMARY KEY,
    context TEXT,                 -- email, meeting_summary, status_update, etc.
    sample_text TEXT NOT NULL,    -- example of user's writing
    created_at TEXT DEFAULT (datetime('now'))
);

-- Digests / Briefs
CREATE TABLE digests (
    id TEXT PRIMARY KEY,
    type TEXT DEFAULT 'weekly',   -- weekly, morning_brief, meeting_prep
    title TEXT,
    content TEXT,
    metadata JSON DEFAULT '{}',
    period_start TEXT,
    period_end TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);

-- Plugin Registry
CREATE TABLE plugins (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT,
    enabled INTEGER DEFAULT 1,
    config JSON DEFAULT '{}',
    installed_at TEXT DEFAULT (datetime('now'))
);

-- FTS
CREATE VIRTUAL TABLE objects_fts USING fts5(
    title, content, content=objects, content_rowid=rowid
);

-- Settings
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);

-- AI Jobs
CREATE TABLE ai_jobs (
    id TEXT PRIMARY KEY,
    type TEXT NOT NULL,
    status TEXT DEFAULT 'pending',
    object_id TEXT,
    result TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);
```

### 4.3 API Design (v2)

```
# Objects (replaces notes-only CRUD)
POST   /api/v1/objects                      # Create any object type
GET    /api/v1/objects                      # List (filter by type, space, tag, triage)
GET    /api/v1/objects/:id                  # Get single object
PUT    /api/v1/objects/:id                  # Update
DELETE /api/v1/objects/:id                  # Soft delete

# Search
GET    /api/v1/search?q=&mode=hybrid       # Hybrid search
GET    /api/v1/search/temporal?q=&from=&to= # Time-aware search

# AI
POST   /api/v1/ai/chat                     # RAG chat (with style learning)
GET    /api/v1/ai/connections/:id           # Connections for object
POST   /api/v1/ai/synthesize               # Instant synthesis
POST   /api/v1/ai/triage                   # Smart triage
GET    /api/v1/ai/morning-brief            # Today's morning brief
GET    /api/v1/ai/meeting-prep/:meetingId  # Pre-meeting prep
POST   /api/v1/ai/detect-contradictions    # Contradiction check
GET    /api/v1/ai/blind-spots              # Blind spot detection
POST   /api/v1/ai/learning-path            # Generate learning path

# Threads
GET    /api/v1/threads                     # List threads
GET    /api/v1/threads/:id                 # Thread with entries
POST   /api/v1/threads/:id/entries         # Add entry to thread

# Meeting Transcription
POST   /api/v1/meetings/start-recording    # Start system audio capture
POST   /api/v1/meetings/stop-recording     # Stop + transcribe + extract
GET    /api/v1/meetings/:id/transcript     # Get transcript

# Triage
GET    /api/v1/triage/inbox                # Items awaiting triage
PUT    /api/v1/triage/:id                  # Set triage status

# Graph
GET    /api/v1/graph                       # Full graph data

# Actions
GET    /api/v1/actions                     # All action items
PUT    /api/v1/actions/:id                 # Update action

# People
GET    /api/v1/people                      # List people
GET    /api/v1/people/:id                  # Person with interaction history

# Style
POST   /api/v1/style/sample               # Add writing sample
POST   /api/v1/style/generate             # Generate text in user's style

# Plugins
GET    /api/v1/plugins                     # List installed plugins
POST   /api/v1/plugins/install             # Install plugin
PUT    /api/v1/plugins/:id                 # Enable/disable/configure

# Federation
POST   /api/v1/federation/connect          # Connect external tool
GET    /api/v1/federation/sources           # List connected sources

# Stats & Analytics
GET    /api/v1/stats                       # Dashboard stats
GET    /api/v1/analytics/focus             # Focus/attention analytics
GET    /api/v1/analytics/freshness         # Knowledge freshness report

# System
GET    /api/v1/health
GET    /api/v1/settings
PUT    /api/v1/settings
```

---

## 5. Roadmap (Updated)

### Phase 1 — Foundation (DONE ✅) → v0.1.0
- [x] Note CRUD with markdown editor
- [x] SQLite database with FTS5
- [x] ONNX embedding pipeline
- [x] Semantic + keyword hybrid search
- [x] Auto-linking
- [x] Auto-tagging
- [x] Meeting intelligence (action items, decisions, people)
- [x] AI Chat (RAG)
- [x] Weekly digest
- [x] Knowledge graph visualization
- [x] Calendar heatmap
- [x] Dark-themed React dashboard (7 pages)
- [x] Docker packaging
- [x] Full CI/CD + security pipeline
- [x] OSS community files

### Phase 2 — Differentiation (NOW) → v0.2.0
- [ ] **Object types** — migrate from notes-only to typed objects (Meeting, Person, Decision, Project, Idea, Thread, Book)
- [ ] **Bot-free meeting transcription** — system audio capture + Whisper
- [ ] **Thinking Threads** — semantic version control for evolving ideas
- [ ] **Smart Triage** — auto-categorize incoming info (act/read/file/ignore)
- [ ] **Temporal knowledge decay** — freshness scores + stale content surfacing
- [ ] **Proactive intelligence** — morning brief, pre-meeting prep, contradiction detection, blind spots
- [ ] **Communication style learning** — AI learns YOUR voice
- [ ] **Instant synthesis** — select objects → generate any output format
- [ ] **Learning path generation** — identify knowledge gaps + recommend next steps
- [ ] **Enhanced search** — temporal search, cross-type search

### Phase 3 — Ecosystem (Weeks 5-8) → v0.3.0
- [ ] **Plugin system** — Python-based, sandboxed, community registry
- [ ] **Cross-tool federation** — connect Obsidian, Notion, Google Docs, Slack, GitHub
- [ ] **Browser extension** — clip pages, highlights, quotes
- [ ] **Google Calendar integration** — sync for pre-meeting prep
- [ ] **Obsidian import** — read vaults with wikilinks
- [ ] **Email-to-object** — forward emails → smart triage
- [ ] **Voice capture** — Whisper transcription for quick voice notes

### Phase 4 — Scale & Community (Weeks 9-12) → v1.0.0
- [ ] **Mobile PWA** — quick capture, voice notes
- [ ] **Multi-user** — team knowledge sharing
- [ ] **Federated knowledge sharing** — share specific threads across instances
- [ ] **Analytics dashboard** — focus tracking, decision quality, knowledge freshness
- [ ] **Plugin marketplace**
- [ ] **Documentation site** (MkDocs Material)
- [ ] **Public launch** (HN, Reddit, ProductHunt)

---

## 6. Security Architecture
(Same as v1 — see previous PRD for full SAST/SCA/supply-chain details)

## 7. Go-Viral Strategy

### Positioning
> "The AI second brain that prepares your morning brief, catches your contradictions, transcribes your meetings without bots, and surfaces the idea you forgot you had — all running locally on your machine."

### Against Each Competitor
- **vs Notion AI**: "AI-native design, not AI bolted onto databases. Free, self-hosted."
- **vs Khoj**: "Same open-source values, dramatically better UX."
- **vs Reflect/Capacities**: "Self-hosted privacy + more AI features + free."
- **vs Obsidian + plugins**: "Built-in intelligence, not plugin dependency hell."
- **vs Granola**: "Bot-free meetings + full knowledge management, not just meeting notes."
- **vs NotebookLM**: "Your entire thinking process, not just Q&A over documents."

### What Makes People Share
1. Knowledge graph visualization (screenshot-worthy)
2. Morning brief output (people share their AI summaries)
3. "Look what it connected" moments (serendipity)
4. Contradiction detection ("my AI caught me contradicting myself")
5. Self-hostable + free (the HN crowd loves this)
6. Object-based UI (Capacities users will want this)

---

*Anvaya — because your thoughts deserve better than a folder full of forgotten files.*
