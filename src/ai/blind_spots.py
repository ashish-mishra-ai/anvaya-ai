"""Blind Spot Detection — identify topics frequently mentioned but never actioned."""

from __future__ import annotations

import json
import logging
import re
from collections import Counter
from datetime import UTC, datetime, timedelta

from src.config import get_config
from src.database import get_db

logger = logging.getLogger("anvaya.ai.blind_spots")

# Common stop words to filter out of keyword analysis
_STOP_WORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "and",
        "or",
        "but",
        "in",
        "on",
        "at",
        "to",
        "for",
        "of",
        "with",
        "by",
        "from",
        "up",
        "about",
        "into",
        "through",
        "during",
        "before",
        "after",
        "above",
        "below",
        "between",
        "out",
        "off",
        "over",
        "under",
        "again",
        "further",
        "then",
        "once",
        "here",
        "there",
        "when",
        "where",
        "why",
        "how",
        "all",
        "both",
        "each",
        "few",
        "more",
        "most",
        "other",
        "some",
        "such",
        "no",
        "nor",
        "not",
        "only",
        "own",
        "same",
        "so",
        "than",
        "too",
        "very",
        "can",
        "will",
        "just",
        "don",
        "should",
        "now",
        "also",
        "that",
        "this",
        "these",
        "those",
        "been",
        "being",
        "have",
        "has",
        "had",
        "having",
        "do",
        "does",
        "did",
        "doing",
        "would",
        "could",
        "might",
        "must",
        "shall",
        "need",
        "dare",
        "ought",
        "used",
        "what",
        "which",
        "who",
        "whom",
        "whose",
        "was",
        "were",
        "are",
        "is",
        "its",
        "it",
        "them",
        "they",
        "their",
        "we",
        "our",
        "you",
        "your",
        "he",
        "she",
        "his",
        "her",
        "him",
        "my",
        "me",
        "i",
        "us",
        "note",
        "notes",
        "meeting",
        "meetings",
        "today",
        "tomorrow",
        "yesterday",
        "week",
        "month",
        "year",
        "time",
        "thing",
        "things",
        "way",
        "make",
        "like",
        "get",
        "new",
        "one",
        "two",
        "first",
        "last",
        "well",
    }
)

# Minimum word length to consider
_MIN_WORD_LEN = 4


def _extract_keywords(text: str) -> list[str]:
    """Extract meaningful keywords from text."""
    if not text:
        return []
    # Lowercase and extract word tokens
    words = re.findall(r"[a-z][a-z0-9_-]+", text.lower())
    return [w for w in words if len(w) >= _MIN_WORD_LEN and w not in _STOP_WORDS]


async def detect_blind_spots() -> list[dict]:
    """Identify topics frequently mentioned but never actioned.

    Approach:
    1. Scan all objects/notes for recurring themes via tag frequency + keyword analysis
    2. For each high-frequency topic (5+ mentions), check if there's:
       - A project object tracking it
       - Action items related to it
       - A thread exploring it
    3. Flag topics with no project/action/thread as blind spots
    4. Also check goals/objectives not reviewed in 30+ days
    5. Use LLM to synthesize actionable recommendations

    Returns list of blind spots with topic, frequency, and recommendation.
    """
    cfg = get_config()
    db = await get_db()
    now = datetime.now(UTC)
    thirty_days_ago = (now - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")

    # ---------- 1. Gather tag frequency ----------

    tag_counts = Counter()
    tag_rows = await db.execute_fetchall(
        """SELECT t.name, COUNT(ot.object_id) as cnt
           FROM object_tags ot
           JOIN tags t ON ot.tag_id = t.id
           GROUP BY t.name
           ORDER BY cnt DESC"""
    )
    for r in tag_rows:
        tag_counts[r["name"].lower()] = r["cnt"]

    # Also check note_tags
    note_tag_rows = await db.execute_fetchall(
        """SELECT t.name, COUNT(nt.note_id) as cnt
           FROM note_tags nt
           JOIN tags t ON nt.tag_id = t.id
           GROUP BY t.name
           ORDER BY cnt DESC"""
    )
    for r in note_tag_rows:
        tag_counts[r["name"].lower()] += r["cnt"]

    # ---------- 2. Keyword frequency analysis ----------

    keyword_counts = Counter()
    keyword_to_objects: dict[str, list[str]] = {}

    # Scan all objects
    all_objects = await db.execute_fetchall(
        """SELECT id, title, content, type FROM objects
           WHERE deleted_at IS NULL"""
    )

    for obj in all_objects:
        text = f"{obj['title']} {obj['content'] or ''}"
        keywords = _extract_keywords(text)
        unique_kw = set(keywords)  # Count each keyword once per object
        for kw in unique_kw:
            keyword_counts[kw] += 1
            keyword_to_objects.setdefault(kw, []).append(obj["id"])

    # Also scan notes table
    all_notes = await db.execute_fetchall(
        """SELECT id, title, content, type FROM notes
           WHERE deleted_at IS NULL"""
    )

    for note in all_notes:
        text = f"{note['title']} {note['content'] or ''}"
        keywords = _extract_keywords(text)
        unique_kw = set(keywords)
        for kw in unique_kw:
            keyword_counts[kw] += 1
            keyword_to_objects.setdefault(kw, []).append(note["id"])

    # ---------- 3. Merge tags and keywords, filter high-frequency topics ----------

    # Combine tag counts and keyword counts
    all_topics = Counter()
    for tag, cnt in tag_counts.items():
        all_topics[tag] += cnt * 2  # Tags are more intentional, weight them higher
    for kw, cnt in keyword_counts.items():
        all_topics[kw] += cnt

    # Filter to topics mentioned 5+ times
    frequent_topics = {topic: count for topic, count in all_topics.items() if count >= 5}

    if not frequent_topics:
        # Lower threshold if nothing found
        frequent_topics = {topic: count for topic, count in all_topics.most_common(20) if count >= 3}

    # ---------- 4. Check if topics have projects, actions, or threads ----------

    # Fetch projects
    project_titles = set()
    project_rows = await db.execute_fetchall(
        """SELECT title, content FROM objects
           WHERE type = 'project' AND deleted_at IS NULL"""
    )
    for p in project_rows:
        project_titles.update(_extract_keywords(f"{p['title']} {p['content'] or ''}"))

    project_notes = await db.execute_fetchall(
        """SELECT title, content FROM notes
           WHERE type = 'project' AND deleted_at IS NULL"""
    )
    for p in project_notes:
        project_titles.update(_extract_keywords(f"{p['title']} {p['content'] or ''}"))

    # Fetch action item keywords
    action_keywords = set()
    action_rows = await db.execute_fetchall("""SELECT text FROM action_items WHERE status IN ('todo', 'done')""")
    for a in action_rows:
        action_keywords.update(_extract_keywords(a["text"]))

    # Fetch thread keywords
    thread_keywords = set()
    thread_rows = await db.execute_fetchall(
        """SELECT title, content FROM objects
           WHERE type = 'thread' AND deleted_at IS NULL"""
    )
    for t in thread_rows:
        thread_keywords.update(_extract_keywords(f"{t['title']} {t['content'] or ''}"))

    # ---------- 5. Identify blind spots ----------

    blind_spots_raw = []
    for topic, count in sorted(frequent_topics.items(), key=lambda x: x[1], reverse=True):
        has_project = topic in project_titles
        has_action = topic in action_keywords
        has_thread = topic in thread_keywords

        if not has_project and not has_action and not has_thread:
            blind_spots_raw.append(
                {
                    "topic": topic,
                    "frequency": count,
                    "mentioned_in": len(keyword_to_objects.get(topic, [])),
                    "has_project": False,
                    "has_action": False,
                    "has_thread": False,
                }
            )

    # Limit to top 20 blind spots
    blind_spots_raw = blind_spots_raw[:20]

    # ---------- 6. Check for stale goals/objectives ----------

    stale_goals = []
    goal_rows = await db.execute_fetchall(
        """SELECT id, title, type, content, updated_at
           FROM objects
           WHERE deleted_at IS NULL
             AND type IN ('project', 'decision')
             AND updated_at < ?
           ORDER BY updated_at LIMIT 10""",
        (thirty_days_ago,),
    )
    for g in goal_rows:
        stale_goals.append(
            {
                "id": g["id"],
                "title": g["title"],
                "type": g["type"],
                "last_updated": g["updated_at"],
            }
        )

    # Also check notes
    stale_goal_notes = await db.execute_fetchall(
        """SELECT id, title, type, updated_at
           FROM notes
           WHERE deleted_at IS NULL
             AND type IN ('project', 'decision')
             AND updated_at < ?
           ORDER BY updated_at LIMIT 10""",
        (thirty_days_ago,),
    )
    for g in stale_goal_notes:
        stale_goals.append(
            {
                "id": g["id"],
                "title": g["title"],
                "type": g["type"],
                "last_updated": g["updated_at"],
            }
        )

    # ---------- 7. Synthesize with LLM ----------

    if not blind_spots_raw and not stale_goals:
        return [
            {
                "topic": "No blind spots detected",
                "frequency": 0,
                "recommendation": "Your knowledge base appears well-organized. All frequently mentioned topics have associated projects, actions, or threads.",
                "type": "info",
            }
        ]

    sections = []
    if blind_spots_raw:
        sections.append("## Frequently Mentioned But Un-Actioned Topics")
        for bs in blind_spots_raw:
            sections.append(
                f"- **{bs['topic']}**: mentioned {bs['frequency']} times across {bs['mentioned_in']} objects, but has no project, action item, or thinking thread"
            )

    if stale_goals:
        sections.append("\n## Stale Goals/Projects (not updated in 30+ days)")
        for g in stale_goals:
            sections.append(f'- [{g["type"]}] "{g["title"]}" — last updated {g["last_updated"]}')

    context = "\n".join(sections)

    recommendations: list[dict] = []

    try:
        from litellm import acompletion

        prompt = f"""You are Anvaya, a personal knowledge assistant. Analyze these blind spots and stale items in the user's knowledge base.

{context}

For each blind spot or stale item, provide:
1. Why it matters (why should the user care about this topic)
2. A specific, actionable recommendation (create a project? add action items? start a thinking thread?)
3. Priority (high/medium/low)

Respond in JSON format:
[
  {{"topic": "...", "why_it_matters": "...", "recommendation": "...", "priority": "high|medium|low"}}
]

Be practical and specific. Don't recommend things for trivially common words."""

        provider = cfg.ai.provider
        model_name = cfg.ai.model

        if provider == "ollama":
            model = f"ollama/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a knowledge assistant. Respond only with valid JSON arrays.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_base=cfg.ai.api_base,
                temperature=0.3,
                max_tokens=2000,
            )
        else:
            model = f"{provider}/{model_name}"
            response = await acompletion(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are Anvaya, a knowledge assistant. Respond only with valid JSON arrays.",
                    },
                    {"role": "user", "content": prompt},
                ],
                api_key=cfg.ai.api_key,
                temperature=0.3,
                max_tokens=2000,
            )

        answer_text = response.choices[0].message.content.strip()

        # Handle markdown code blocks
        if answer_text.startswith("```"):
            lines = answer_text.split("\n")
            answer_text = "\n".join(line for line in lines if not line.startswith("```"))

        parsed = json.loads(answer_text)
        if isinstance(parsed, list):
            recommendations = parsed

    except json.JSONDecodeError:
        logger.warning("Failed to parse LLM response for blind spots")
    except Exception as e:
        logger.warning("LLM synthesis for blind spots failed: %s", e)

    # ---------- 8. Build final result ----------

    result = []

    # Merge LLM recommendations with raw data
    rec_by_topic = {r.get("topic", "").lower(): r for r in recommendations}

    for bs in blind_spots_raw:
        llm_rec = rec_by_topic.get(bs["topic"], {})
        result.append(
            {
                "topic": bs["topic"],
                "type": "blind_spot",
                "frequency": bs["frequency"],
                "mentioned_in_count": bs["mentioned_in"],
                "has_project": bs["has_project"],
                "has_action": bs["has_action"],
                "has_thread": bs["has_thread"],
                "why_it_matters": llm_rec.get("why_it_matters", ""),
                "recommendation": llm_rec.get(
                    "recommendation",
                    f"Consider creating a project or thread to explore '{bs['topic']}' further.",
                ),
                "priority": llm_rec.get("priority", "medium"),
            }
        )

    for g in stale_goals:
        llm_rec = rec_by_topic.get(g["title"].lower(), {})
        result.append(
            {
                "topic": g["title"],
                "type": "stale_goal",
                "object_id": g["id"],
                "object_type": g["type"],
                "last_updated": g["last_updated"],
                "why_it_matters": llm_rec.get("why_it_matters", ""),
                "recommendation": llm_rec.get(
                    "recommendation",
                    f"Review and update '{g['title']}' — it hasn't been touched in over 30 days.",
                ),
                "priority": llm_rec.get("priority", "medium"),
            }
        )

    logger.info(
        "Blind spot detection complete: %d blind spots, %d stale goals",
        len(blind_spots_raw),
        len(stale_goals),
    )

    return result
