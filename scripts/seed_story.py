"""Seed Anvaya with story-driven demo data.

Story: "A Month in the Life of an Engineering Leader"
- Week 1: Checkout latency crisis hits
- Week 2: Building the solution + team growth
- Week 3: Shipping + seeing the bigger picture  
- Week 4: Reflection + new initiative
"""
import httpx
import time
import sqlite3
import os
import uuid

BASE = "http://127.0.0.1:8077/api/v1"

notes = [
    # ═══ WEEK 1: "Everything's on Fire" (March 3-7) ═══

    {"title": "🚨 War Room: Checkout Latency Crisis", "type": "meeting", "date": "2026-03-03",
     "content": """## Attendees
Maya Torres (PM), Liam Chen (Backend Lead), Sofia Andersson (SRE), Raj Krishnan (Frontend), self

## Context
CEO Slack at 7am: "Three enterprise accounts threatening to leave. Checkout is broken."

P99 checkout latency hit 4.2 seconds. Conversion dropped 23% overnight. Revenue impact: ~$340K/week.

## Root Cause Analysis
Sofia traced it to the fraud scoring service making 3 synchronous API calls:
- Device fingerprint (IP2Location): 800ms
- Velocity check (Redis): 50ms  
- **ML risk score (RiskShield API): 1200ms** ← the killer

RiskShield has no SLA. Their "enhanced analysis" mode triggers randomly and takes 2-5 seconds.

## The Debate
**Maya**: "Can we just turn off fraud scoring temporarily?"
**Me**: "No — we'd be flying blind. Chargebacks would eat us alive."
**Liam**: "What if we make it async? Score after the transaction, flag suspicious ones."
**Sofia**: "The ops team will never approve that. They want real-time blocking."

We're stuck between speed and safety.

## Action Items
- [ ] Sofia: Deploy per-service latency dashboards by Wednesday
- [ ] Liam: Prototype async scoring with safety net by Friday
- [ ] Maya: Call RiskShield account manager about SLA
- [ ] Raj: Add skeleton loading states to checkout UI
- [ ] Me: Dig into the data — is there a smarter approach?"""},

    {"title": "Deep Dive: Fraud Scoring Data Analysis", "type": "daily", "date": "2026-03-04",
     "content": """## The Question Nobody Asked
Everyone's focused on making the API faster. But what if we don't need to call it for every transaction?

Pulled 30 days of transaction data (847K transactions):
- 78.3% are from customers with 5+ previous purchases
- 93.1% of fraud occurs in first 3 purchases
- Only 4.7% of transactions are >$500

## The Insight
**We're treating a $12 coffee refill the same as a $3,000 first-time electronics purchase.**

80% of our transactions are low-risk repeat customers where a cached risk score would be fine. We're burning $4,200/month on RiskShield API calls for transactions that don't need real-time scoring.

## Tiered Scoring Concept
- **Tier 1** (78% of txns): Cached score for known customers → <10ms
- **Tier 2** (17%): Quick local ML model → <100ms  
- **Tier 3** (5%): Full RiskShield for genuinely risky transactions → 340ms median

Weighted average: ~50ms instead of 340ms. That's a **7x improvement**.

This could also save $48K/year in API costs."""},

    {"title": "Quick Capture: RiskShield Contract Clause", "type": "note", "date": "2026-03-05",
     "content": """Maya found something interesting in the RiskShield contract:

Section 4.2(b): "Client may reduce API call volume without penalty provided minimum annual commitment of $12,000 is maintained."

Our current spend: $50,400/year. Minimum commitment: $12,000/year. Potential savings: $38,400/year.

This means we can implement tiered scoring without any contractual issues. Green light."""},

    {"title": "Architecture Decision: Tiered Fraud Scoring", "type": "decision", "date": "2026-03-06",
     "content": """## Context
Checkout P99 at 4.2s due to synchronous fraud scoring. Revenue impact: ~$340K/week from lost conversions. See war room notes from March 3.

## Options Considered
1. **Async scoring** — score after transaction, hold high-value
2. **Tiered scoring** — different depth based on risk profile
3. **Switch vendors** — replace RiskShield entirely (6mo migration)
4. **Do nothing** — accept latency, focus on other optimizations

## Decision: Tiered Scoring (Option 2)

| Tier | Traffic | Method | Latency | Cost |
|------|---------|--------|---------|------|
| 1 | 78% | Cached score (Redis) | <10ms | $0 |
| 2 | 17% | Local XGBoost model | <100ms | $0 |
| 3 | 5% | RiskShield API | ~340ms | $0.03/call |

## Expected Outcome
- P99 latency: 4.2s → <800ms
- Fraud detection: maintained (Tier 3 for genuine risk)
- API cost: $4,200/mo → $210/mo (95% reduction)

## Approved By
VP Engineering approved on March 6. "Ship it fast, monitor closely." """},

    {"title": "1:1 with Sofia — SRE Burnout Warning Signs", "type": "meeting", "date": "2026-03-07",
     "content": """## Just the Two of Us
This wasn't a status update. I could see the exhaustion.

Sofia Andersson has been our only SRE for 8 months. She's handling:
- On-call rotation (alone — she IS the rotation)
- Infrastructure maintenance (12 services, 3 environments)
- Monitoring + alerting (200+ alerts/day, 15% actionable)
- Incident response
- The latency crisis investigation

She said: "I love this work but I can't keep doing it alone. I'm checking Slack at 2am because there's nobody else."

## My Failure
I should have caught this 3 months ago. Her survey scores dropped from 4.2 to 3.2 and I rationalized it as "project stress." That's on me.

## Immediate Actions
- [ ] Find a contract SRE this month to share on-call (budget pre-approved up to $78K)
- [ ] Start full-time SRE hiring process immediately
- [ ] Block one day per week for Sofia with no on-call (I'll cover)
- [ ] Set up alert deduplication to reduce the 200/day noise

## Longer Term
This connects to something bigger — we need a platform that reduces the SRE burden entirely. Engineers should be able to self-service most infra tasks."""},

    # ═══ WEEK 2: "Building the Solution" (March 10-14) ═══

    {"title": "Liam's Async Prototype — Impressive", "type": "meeting", "date": "2026-03-10",
     "content": """## Quick Sync with Liam Chen

He delivered the async prototype 2 days early. The code is clean, well-tested (92% coverage), and he proactively added an auto-hold mechanism for >$500 transactions that wasn't in the spec.

Results on staging:
- P99 dropped from 4.2s to 620ms
- 99.7% of transactions scored within 5 seconds
- Auto-hold caught the 2 test fraud transactions perfectly

But we decided to go with tiered scoring instead of pure async. I walked him through the data analysis from my March 4 journal. His response: "Why didn't I think of looking at the data first?"

That's a growth moment. He's been so focused on the code solution that he forgot to question the problem definition. Told him: "The best engineers don't just solve problems faster — they find better problems to solve."

## Liam's Growth Note
He's ready for senior engineer. The prototype quality, the proactive thinking, the willingness to pivot — it's all there. Starting the promotion conversation this week."""},

    {"title": "Pairing with Data Science on Tier 2 Model", "type": "daily", "date": "2026-03-11",
     "content": """## The ML Deep Dive

Spent 4 hours with Anika Sharma from the DS team training the Tier 2 fraud model.

Dataset: 14M transactions over 2 years, 23K confirmed fraudulent (0.16% rate).

Model choice: XGBoost — fast inference, interpretable, battle-tested.

Results after 3 hours of tuning:
| Metric | Our Model | RiskShield |
|--------|-----------|------------|
| Precision | 94.2% | 96.1% |
| Recall | 87.3% | 91.2% |
| F1 | 90.6% | 93.6% |
| **Inference** | **8ms** | **340ms** |
| Cost | $0 | $0.03/call |

2-3% accuracy gap but **40x faster and free**. For Tier 2 (medium-risk), this is more than acceptable.

## Key Learning
Anika Sharma said something that stuck: "Your labels are only as good as your feedback loop. Chargebacks happen 30-60 days later. You're always training on stale data."

This is important. We need a real-time feedback loop. Adding to the backlog."""},

    {"title": "Book Notes: Designing Data-Intensive Applications (Ch. 5-7)", "type": "note", "date": "2026-03-12",
     "content": """## Reading During the Train Commute

### Chapter 5: Replication
- Leader-based replication = simplest, most common
- Eventual consistency is fine for reads (our Tier 1 cached scores are eventually consistent!)

### Chapter 6: Partitioning  
- Hash partitioning distributes better but loses range queries
- **Relevance to our work**: our Redis cache for Tier 1 scores is essentially a partitioned key-value store keyed by customer_id

### Chapter 7: Transactions
- ACID isolation has 4 levels — we probably need "repeatable read" for the fraud scoring cache

## Connection I Just Made
The tiered fraud scoring system is essentially a multi-level cache with different consistency guarantees:
- Tier 1: eventually consistent (cached, refreshed nightly)
- Tier 2: strongly consistent (computed in real-time, deterministic)
- Tier 3: externally consistent (depends on RiskShield)

The DDIA framework maps perfectly. I should use this framing in the tech talk."""},

    {"title": "Team Health Check — Week 2", "type": "note", "date": "2026-03-14",
     "content": """## Pulse Survey Results (8 respondents, 1-5 scale)

| Dimension | Score | Trend |
|-----------|-------|-------|
| Energy | 3.8 | ↑ from 3.2 |
| Clarity | 4.1 | ↑ from 3.6 |
| Support | 3.5 | → same |
| Growth | 3.9 | ↑ from 3.4 |

The latency project has energized the team.

## Individual Notes
- **Liam Chen**: Thriving. The prototype + pivot experience has been a growth accelerator. Ready for promotion.
- **Sofia Andersson**: Slightly better since our 1:1. Contract SRE interviews starting next week.
- **Raj Krishnan**: Quiet in meetings but code quality is consistently top-tier. Need to create more visibility for his work.
- **Anika Sharma** (DS): Not my direct report but the cross-team collaboration has been excellent.
- **Elena Volkov**: Hasn't been involved in the fraud scoring work. She's restless — need to find her a challenge.

## The Pattern I See
When teams have: (1) clear problem, (2) measurable goal, (3) autonomy to solve it, (4) visible progress — everything else falls into place."""},

    # ═══ WEEK 3: "Shipping & Seeing Bigger" (March 17-21) ═══

    {"title": "🎉 Sprint Demo: Tiered Scoring Goes Live!", "type": "meeting", "date": "2026-03-19",
     "content": """## Attendees
Full team + Maya Torres (PM) + VP Engineering + CTO (!)

## The Numbers That Made the CTO Smile

| Metric | Before (Mar 3) | After (Mar 19) | Impact |
|--------|----------------|-----------------|--------|
| P50 latency | 1.2s | 180ms | **-85%** |
| P99 latency | 4.2s | 620ms | **-85%** |
| Checkout conversion | 3.2% | 4.1% | **+28%** |
| Fraud detection | 91.2% | 90.8% | -0.4% (acceptable) |
| Monthly API cost | $4,200 | $210 | **-95%** |
| Weekly revenue impact | -$340K | recovered | **+$340K/week** |

## CTO's Words
"This is a $17.6M annualized revenue recovery. And you shipped it in 16 days."

## VP Eng Follow-up
"I'm putting you forward for the Distinguished Engineer track. The way you reframed this from a 'make the API faster' problem to a 'do we even need the API' problem — that's exactly the kind of thinking we need."

## Team Recognition
- Liam Chen: async prototype → foundation for Tier 3
- Anika Sharma: ML model training (8ms inference!)
- Sofia Andersson: latency dashboards that made the problem visible
- Raj Krishnan: skeleton UI that improved perceived performance
- Maya Torres: vendor contract analysis that confirmed feasibility"""},

    {"title": "Decision: SRE Hiring — Hybrid Approach", "type": "decision", "date": "2026-03-20",
     "content": """## Context
Sofia Andersson is our only SRE. 55 hours/week. Engagement score 3.2/5. See 1:1 notes from March 7.

## Decision: All Three (Sequenced)
1. **Immediately**: Contract SRE starting March 24 ($78K for 3 months)
2. **By April 15**: Full-time SRE req posted and actively recruiting
3. **Starting now**: Raj Krishnan gets 20% time on SRE tasks, paired with Sofia

This gives Sofia Andersson relief in days (not months), builds long-term bench strength, and develops Raj's career.

## Connection to Bigger Picture
The SRE burnout is a symptom — too much manual infrastructure work. The real fix isn't more SREs, it's an Internal Developer Platform that makes most SRE tasks self-service."""},

    {"title": "💡 Idea: Internal Developer Platform", "type": "idea", "date": "2026-03-21",
     "content": """## The Seed
Three things converged this week:
1. Sofia Andersson's burnout (SRE can't scale with headcount alone)
2. The fraud scoring success (what if we could ship everything this fast?)
3. Survey data: engineers spend 30% of time on infra tasks

## The Vision
A self-service platform where engineers never wait for SRE:
- **One-click dev environments** (currently takes 2-3 days!)
- **Service template generator** (new microservice with all boilerplate in 30 minutes)
- **Self-service deployments** (with guardrails, rollback, canary)

## The Math
12 engineers × 30% infra time × $85/hr = $26,520/month wasted.
Reduce to 10% → save $17,680/month → pays for itself in ~4 months.

## Who Should Lead This?
Elena Volkov. She's been restless without a big challenge. This is a Staff-level project."""},

    # ═══ WEEK 4: "Reflection & Growth" (March 24-28) ═══

    {"title": "Reading: The Staff Engineer's Path (Chapters 1-4)", "type": "note", "date": "2026-03-24",
     "content": """## Key Takeaways

### The Role Shift
Staff Engineer is NOT "really good senior engineer." It's fundamentally different:
- **Scope**: impact spans multiple teams
- **Influence**: lead through persuasion, not authority
- **Ambiguity**: define the problem, not just solve it

### Self-Assessment
I was a Tech Lead who's becoming an Architect. The fraud scoring project was my transition moment — I defined the architecture, connected cross-team resources, and didn't write a single line of production code.

### Connecting to My Team
- **Liam Chen** → growing into Tech Lead (ready for promotion)
- **Elena Volkov** → could be a Solver or Architect (needs the platform project)
- **Raj Krishnan** → the quiet craftsperson who needs more visibility
- **Sofia Andersson** → SRE Tech Lead, but only if we give her a team

My job isn't to be the best engineer. It's to build the conditions where these people do their best work."""},

    {"title": "Q1 Reflection: What I Learned About Leadership", "type": "daily", "date": "2026-03-25",
     "content": """## End of Quarter Reflection

### Three Themes

**1. Reframe > React**
The checkout crisis: everyone wanted to "make the API faster." I asked "do we even need to call this API for every transaction?" That reframe turned a 3-month optimization into a 16-day architecture win worth $17.6M/year.

**2. People Are the Multiplier**
I didn't write a single line of production code this quarter. And it was my highest-impact quarter ever.
- Liam Chen built a better prototype than I would have
- Anika Sharma trained a model in 4 hours that took RiskShield a year
- Sofia Andersson made the latency visible with her dashboards

**3. Watch for Silent Signals**
Sofia's burnout built for months. I caught it too late.

### Q2 Goals
- [ ] Ship the Internal Developer Platform MVP
- [ ] Promote Liam Chen to Senior Engineer
- [ ] Hire SRE #2 + land contract SRE
- [ ] Launch Elena Volkov on the platform tech lead track"""},

    {"title": "Project Plan: Internal Developer Platform", "type": "project", "date": "2026-03-26",
     "content": """## Status: RFC Approved ✅

### Vision
"Engineers should ship features, not fight infrastructure."

### Milestones
- [x] Problem validation — survey: 73% cite infra as #1 friction
- [x] RFC written and reviewed
- [x] VP Eng approved ($50K Q2 budget)
- [ ] Elena Volkov assigned as tech lead (pending promotion paperwork)
- [ ] MVP: service templates + one-click environments — May 15
- [ ] Beta with 3 teams — June 1
- [ ] Company rollout — July 1

### Success Metrics
| Metric | Current | Target |
|--------|---------|--------|
| Time to provision dev env | 2-3 days | 15 minutes |
| Time to create new service | 1-2 days | 30 minutes |
| Deployments needing SRE | 40% | 10% |

### Origin
This project exists because Sofia Andersson was burning out (March 7 1:1) and I realized we can't solve the SRE problem with headcount alone."""},

    {"title": "Meeting: Tech Talk Prep — Tiered Fraud Scoring", "type": "meeting", "date": "2026-03-27",
     "content": """## Prep Session with Liam Chen and Anika Sharma

Planning the company-wide tech talk requested by the CTO.

### Talk Structure (30 min)
1. **The Crisis** (5 min): 4.2s checkout, revenue bleeding
2. **The Wrong Question** (5 min): "How do we make the API faster?" vs "Do we need the API?"
3. **The Data** (5 min): 78% of transactions don't need real-time scoring
4. **The Architecture** (5 min): Three-tier system design
5. **The Results** (5 min): 85% latency reduction, $17.6M impact
6. **The Meta-Lesson** (5 min): reframe > react, data before code

### Presenter Roles
- Me: Opening (the crisis), closing (the meta-lesson)
- Liam Chen: The async prototype and why we pivoted
- Anika Sharma: The ML model — 8ms inference, 94% precision"""},

    {"title": "Weekly Digest — March Week 4", "type": "note", "date": "2026-03-28",
     "content": """## This Week's Themes

### 🏆 Wins
- Contract SRE (Diana) started Monday — Sofia Andersson visibly relieved
- Tech talk slides drafted — CTO scheduled it for April 3 all-hands
- Platform RFC approved by VP Eng with $50K budget
- Liam Chen's promotion paperwork submitted

### 🔗 Connections I Noticed
- The fraud scoring success pattern (data → reframe → ship fast) is exactly what we need for the developer platform
- Sofia's burnout led to the platform idea — sometimes the worst problems seed the best solutions
- The Staff Engineer book's "Architect" archetype describes exactly what I did this quarter

### 📋 Open Action Items
- [ ] Elena Volkov promotion — waiting on HR
- [ ] SRE job posting — recruiter assigned
- [ ] Fraud model monitoring — 30-day evaluation period ongoing
- [ ] Tech talk rehearsal — scheduled for April 1

### 🧠 What I'm Thinking About
Every crisis this quarter was solved not by working harder but by stepping back and reframing. What else am I solving at the wrong level of abstraction?"""},
]

# Create all notes
for i, note in enumerate(notes):
    payload = {
        "title": note["title"],
        "type": note["type"],
        "content": note["content"],
    }
    resp = httpx.post(f"{BASE}/notes", json=payload, timeout=30)
    print(f"  [{i+1}/{len(notes)}] {note['title'][:55]}... → {resp.status_code}")
    time.sleep(1.5)  # Give auto-linker time to run

print(f"\nSeeded {len(notes)} notes. Waiting for auto-linking to finish...")
time.sleep(8)

# Backdate notes
DB_PATH = "data/anvaya.db"
if os.path.exists(DB_PATH):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    for note in notes:
        d = note["date"]
        title_prefix = note["title"][:25]
        c.execute("UPDATE notes SET created_at = ?, updated_at = ? WHERE title LIKE ?",
                  (f"{d} 09:00:00", f"{d} 10:30:00", f"{title_prefix}%"))
        c.execute("UPDATE objects SET created_at = ?, updated_at = ? WHERE title LIKE ?",
                  (f"{d} 09:00:00", f"{d} 10:30:00", f"{title_prefix}%"))
    conn.commit()
    
    # Check connections have explanations
    rows = c.execute("SELECT source_note_id, target_note_id, strength, explanation FROM connections ORDER BY strength DESC LIMIT 10").fetchall()
    print(f"\nTop 10 connections:")
    for r in rows:
        src = c.execute("SELECT title FROM notes WHERE id=?", (r[0],)).fetchone()
        tgt = c.execute("SELECT title FROM notes WHERE id=?", (r[1],)).fetchone()
        src_t = src[0][:30] if src else "?"
        tgt_t = tgt[0][:30] if tgt else "?"
        expl = r[3] or "(no explanation)"
        print(f"  {src_t} → {tgt_t} [{r[2]:.2f}]")
        print(f"    WHY: {expl}")
    
    total_conns = c.execute("SELECT COUNT(*) FROM connections").fetchone()[0]
    with_expl = c.execute("SELECT COUNT(*) FROM connections WHERE explanation IS NOT NULL AND explanation != ''").fetchone()[0]
    print(f"\n{total_conns} total connections, {with_expl} have explanations")
    
    conn.close()

stats = httpx.get(f"{BASE}/stats", timeout=10).json()
print(f"\n📊 Final: {stats['total_notes']} notes, {stats['total_connections']} connections")
