"""Intelligent deduplication engine.

4-layer strategy:
1. URL normalization & exact dedup
2. Fuzzy title matching via TF-IDF cosine similarity
3. Event clustering via entity fingerprinting
4. Event evolution detection (new / duplicate / update / follow-up)
"""

import re
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone

from config import DEDUP_TITLE_SIMILARITY_THRESHOLD, DEDUP_EVENT_SCORE_THRESHOLD, DB_PATH

# ── Entity extraction patterns ──────────────────────────────────

COMPANY_PATTERNS = [
    r'\b(OpenAI|DeepMind|Anthropic|Google|Meta|Microsoft|NVIDIA|Apple|Amazon|Tesla|IBM|Intel|AMD|Salesforce|Adobe|Hugging\s?Face|Cohere|AI21|Stability\s?AI|Midjourney|Runway|Perplexity|Mistral|DeepSeek|Baichuan|Zhipu|Qwen|ByteDance|Alibaba|Baidu|Tencent|Xai|Groq|Together\s?AI|Fireworks\s?AI|Replit|Cursor|Copilot)\b',
    r'\b(Meta|Google|Apple|Amazon|Microsoft)\s*(AI|Research|DeepMind)\b',
    r'\b(Thinking\s?Machines\s?Lab|Mira\s?Murati)\b',
]

PRODUCT_PATTERNS = [
    r'\b(GPT-4\.?\d*|GPT-5\.?\d*|Claude\s*\d\.?\d*|Gemini\s*\d\.?\d*|Llama\s*\d\.?\d*|Mistral\s*\d\.?\d*|DALL-E|Stable\s?Diffusion|Midjourney|Sora|Copilot|Gemini|Bard|Qwen|DeepSeek[- ]?[VR]?\d*|Codex|Canvas|Cowork)\b',
    r'\b(Transformer|Diffusion\s?Model|NeRF|GAN|RLHF|RAG|LoRA|QLoRA|MoE|Mamba|Agent|Reasoning)\b',
]

PERSON_PATTERNS = [
    r'\b(Sam\s?Altman|Elon\s?Musk|Demis\s?Hassabis|Jensen\s?Huang|Satya\s?Nadella|Tim\s?Cook|Mark\s?Zuckerberg|Andrej\s?Karpathy|Geoffrey\s?Hinton|Yann\s?LeCun|Andrew\s?Ng|Fei-Fei\s?Li|Ilya\s?Sutskever|Alec\s?Radford|Dario\s?Amodei|Miriam\s?Amodei)\b',
]

KEYWORD_PATTERNS = [
    r'\b(release|launch|announce|introduc|unveil|debut|update|upgrade|breakthrough|milestone|record|new\s+model|open\s+source|acqui|partner|invest|funding|regulation|ban|safety|alignment)\b',
]


def _entities_jaccard(a: set[str], b: set[str]) -> float:
    """Jaccard similarity between two entity sets."""
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _extract_entities(text: str) -> set[str]:
    """Extract key entities from text for event fingerprinting."""
    entities = set()
    for pattern in COMPANY_PATTERNS + PRODUCT_PATTERNS + PERSON_PATTERNS:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            entities.add(m.group(0).lower().replace(" ", "-"))
    return entities


def _extract_keywords(text: str) -> set[str]:
    """Extract action/event keywords."""
    words = set()
    for pattern in KEYWORD_PATTERNS:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            words.add(m.group(0).lower())
    return words


def _normalize_title(title: str) -> str:
    """Normalize title for comparison."""
    t = title.lower().strip()
    t = re.sub(r'[^\w\s]', '', t)
    t = re.sub(r'\s+', ' ', t)
    return t.strip()


def _tokenize(text: str) -> list[str]:
    """Simple tokenization."""
    return re.findall(r'\w+', text.lower())


def _tfidf_vector(tokens: list[str], vocab: dict[str, int], idf: dict[str, float]) -> list[float]:
    """Compute TF-IDF vector for a document."""
    vec = [0.0] * len(vocab)
    if not tokens:
        return vec
    tf = defaultdict(int)
    for t in tokens:
        tf[t] += 1
    for t, count in tf.items():
        if t in vocab:
            vec[vocab[t]] = (count / len(tokens)) * idf.get(t, 1.0)
    return vec


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two vectors."""
    dot = sum(ai * bi for ai, bi in zip(a, b))
    na = sum(ai * ai for ai in a) ** 0.5
    nb = sum(bi * bi for bi in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _build_similarity_matrix(articles: list[dict]) -> list[list[float]]:
    """Build similarity matrix combining TF-IDF title similarity + entity Jaccard."""
    if not articles:
        return []

    titles = [_normalize_title(a["title"]) for a in articles]
    tokenized = [_tokenize(t) for t in titles]
    entities = [_extract_entities(a["title"] + " " + a.get("summary", "")) for a in articles]

    # Build vocab
    vocab = {}
    for tokens in tokenized:
        for t in tokens:
            if t not in vocab:
                vocab[t] = len(vocab)

    n_docs = len(tokenized)
    df = defaultdict(int)
    for tokens in tokenized:
        for t in set(tokens):
            df[t] += 1
    idf = {t: (n_docs / (1 + df[t])) for t in vocab}
    vectors = [_tfidf_vector(tokens, vocab, idf) for tokens in tokenized]

    n = len(articles)
    sim_matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            sim = _cosine_similarity(vectors[i], vectors[j])
            entity_sim = _entities_jaccard(entities[i], entities[j])
            # Hybrid: TF-IDF + entity bonus
            combined = max(sim, entity_sim * 0.6 + sim * 0.4)
            sim_matrix[i][j] = combined
            sim_matrix[j][i] = combined

    return sim_matrix


class DedupEngine:
    """Intelligent deduplication engine with event tracking."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database for event tracking."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                title TEXT,
                first_seen TEXT,
                last_updated TEXT,
                article_count INTEGER DEFAULT 1,
                status TEXT DEFAULT 'active'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS article_events (
                article_id TEXT,
                event_id TEXT,
                relation TEXT,
                PRIMARY KEY (article_id, event_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS seen_urls (
                url_hash TEXT PRIMARY KEY,
                article_id TEXT,
                seen_date TEXT
            )
        """)
        conn.commit()
        conn.close()

    def _is_url_seen(self, url: str) -> bool:
        """Check if URL has been seen before."""
        url_hash = re.sub(r'[^a-zA-Z0-9]', '', url)[:64]
        conn = sqlite3.connect(self.db_path)
        cur = conn.execute("SELECT article_id FROM seen_urls WHERE url_hash = ?", (url_hash,))
        row = cur.fetchone()
        conn.close()
        return row is not None

    def _mark_url_seen(self, article_id: str, url: str):
        """Mark URL as seen."""
        url_hash = re.sub(r'[^a-zA-Z0-9]', '', url)[:64]
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT OR IGNORE INTO seen_urls (url_hash, article_id, seen_date) VALUES (?, ?, ?)",
            (url_hash, article_id, today),
        )
        conn.commit()
        conn.close()

    def _create_or_update_event(self, title: str, article_id: str, relation: str):
        """Create or update an event cluster."""
        event_id = f"evt_{hash(title) % 10**10:010x}"
        today = datetime.now(timezone.utc).isoformat()

        conn = sqlite3.connect(self.db_path)
        # Check if similar event exists
        cur = conn.execute(
            "SELECT event_id, title, article_count FROM events WHERE title LIKE ? ORDER BY article_count DESC LIMIT 1",
            (title[:50] + "%",),
        )
        row = cur.fetchone()

        if row:
            event_id = row[0]
            conn.execute(
                "UPDATE events SET last_updated = ?, article_count = article_count + 1 WHERE event_id = ?",
                (today, event_id),
            )
        else:
            conn.execute(
                "INSERT OR IGNORE INTO events (event_id, title, first_seen, last_updated, article_count) VALUES (?, ?, ?, ?, 1)",
                (event_id, title[:200], today, today),
            )

        conn.execute(
            "INSERT OR IGNORE INTO article_events (article_id, event_id, relation) VALUES (?, ?, ?)",
            (article_id, event_id, relation),
        )
        conn.commit()
        conn.close()
        return event_id

    def _get_event_history(self, entities: set[str]) -> list[dict]:
        """Get recent events that share entities with the given article."""
        if not entities:
            return []

        conn = sqlite3.connect(self.db_path)
        cur = conn.execute(
            "SELECT event_id, title, article_count, last_updated FROM events WHERE status = 'active' ORDER BY last_updated DESC LIMIT 50"
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {"event_id": r[0], "title": r[1], "article_count": r[2], "last_updated": r[3]}
            for r in rows
        ]

    def process(self, articles: list[dict]) -> list[dict]:
        """Run full dedup pipeline. Returns deduplicated & enriched articles."""
        if not articles:
            return []

        # Phase 1: URL dedup
        url_unique = []
        for a in articles:
            if not self._is_url_seen(a["link"]):
                url_unique.append(a)

        # Phase 2: Title + entity similarity clustering
        sim_matrix = _build_similarity_matrix(url_unique)
        n = len(url_unique)
        merged = set()
        clusters = []

        for i in range(n):
            if i in merged:
                continue
            cluster = [i]
            merged.add(i)
            for j in range(i + 1, n):
                if j in merged:
                    continue
                if sim_matrix[i][j] >= DEDUP_TITLE_SIMILARITY_THRESHOLD:
                    cluster.append(j)
                    merged.add(j)
            clusters.append(cluster)

        # Phase 3-4: Event analysis for each cluster
        result = []
        for cluster_indices in clusters:
            cluster_articles = [url_unique[i] for i in cluster_indices]

            # Pick best article from cluster (highest base_weight)
            best = max(cluster_articles, key=lambda a: (a["base_weight"], a.get("content", "")))

            # Entity analysis for event matching
            all_entities = set()
            for a in cluster_articles:
                all_entities |= _extract_entities(a["title"] + " " + a.get("summary", ""))
            all_keywords = set()
            for a in cluster_articles:
                all_keywords |= _extract_keywords(a["title"])

            # Check against historical events
            event_history = self._get_event_history(all_entities)
            related_events = [
                e for e in event_history
                if any(e_entity in e["title"].lower() for e_entity in all_entities)
                or any(kw in e["title"].lower() for kw in all_keywords)
            ]

            # Determine relation type
            if len(cluster_articles) > 1:
                # Multiple sources covering same event
                relation = "update"
            elif related_events:
                # Same event seen before
                last = max(datetime.fromisoformat(e["last_updated"]) for e in related_events)
                hours_since = (datetime.now(timezone.utc) - last).total_seconds() / 3600
                if hours_since < 24:
                    relation = "follow-up"
                else:
                    relation = "update"
            else:
                relation = "new"

            best["relation"] = relation
            best["cross_sources"] = [a["source"] for a in cluster_articles]

            # Register in event database
            entity_str = " ".join(sorted(all_entities)[:5]) or best["title"][:50]
            event_id = self._create_or_update_event(entity_str, best["id"], relation)
            best["event_id"] = event_id

            # Mark URL as seen
            self._mark_url_seen(best["id"], best["link"])

            result.append(best)

        result.sort(key=lambda a: a["published_ts"], reverse=True)
        return result
