"""AI News Digest — Configuration"""

# RSS feed sources with tier and base weight
SOURCES = [
    # Tier 1: Official AI company blogs (base weight 90)
    {"name": "OpenAI", "url": "https://openai.com/blog/rss.xml", "tier": 1, "base_weight": 95},
    {"name": "Google Research", "url": "https://research.google/blog/feed.xml", "tier": 1, "base_weight": 90},
    {"name": "NVIDIA", "url": "https://blogs.nvidia.com/feed/", "tier": 1, "base_weight": 85},
    {"name": "Microsoft Research", "url": "https://www.microsoft.com/en-us/research/feed/", "tier": 1, "base_weight": 85},

    # Tier 2: Major tech media (base weight 70)
    {"name": "TechCrunch", "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "tier": 2, "base_weight": 75},
    {"name": "VentureBeat", "url": "https://venturebeat.com/category/ai/feed/", "tier": 2, "base_weight": 75},
    {"name": "The Verge", "url": "https://www.theverge.com/rss/index.xml", "tier": 2, "base_weight": 70},
    {"name": "ArsTechnica", "url": "https://feeds.arstechnica.com/arstechnica/technology-lab", "tier": 2, "base_weight": 70},
    {"name": "Wired", "url": "https://www.wired.com/feed/tag/ai/latest/rss", "tier": 2, "base_weight": 65},
    {"name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/", "tier": 2, "base_weight": 70},

    # Tier 3: Community, aggregators & alt sources (base weight 50)
    {"name": "arXiv AI", "url": "http://export.arxiv.org/rss/cs.AI", "tier": 3, "base_weight": 55},
    {"name": "arXiv ML", "url": "http://export.arxiv.org/rss/cs.LG", "tier": 3, "base_weight": 55},
    {"name": "MarkTechPost", "url": "https://www.marktechpost.com/feed/", "tier": 3, "base_weight": 50},
    {"name": "KDnuggets", "url": "https://www.kdnuggets.com/feed", "tier": 3, "base_weight": 45},
    {"name": "Google News AI", "url": "https://news.google.com/rss/search?q=AI+artificial+intelligence&hl=en-US&gl=US&ceid=US:en", "tier": 3, "base_weight": 50},
]

# Scoring weights (must sum to 1.0)
SCORE_WEIGHTS = {
    "source_authority": 0.30,
    "recency": 0.20,
    "cross_coverage": 0.15,
    "ai_relevance": 0.25,
    "content_depth": 0.10,
}

# Grade thresholds
GRADE_THRESHOLDS = [
    ("S", 80),
    ("A", 65),
    ("B", 45),
    ("C", 0),
]

# Dedup settings
DEDUP_TITLE_SIMILARITY_THRESHOLD = 0.60
DEDUP_EVENT_SCORE_THRESHOLD = 0.35

# Recency scoring
RECENCY_PEAK_HOURS = 6
RECENCY_DECAY_HOURS = 48

# AI relevance keywords
AI_KEYWORDS = [
    "artificial intelligence", "machine learning", "deep learning", "neural network",
    "large language model", "llm", "gpt", "transformer", "diffusion",
    "openai", "anthropic", "claude", "gemini", "deepseek", "llama",
    "mistral", "copilot", "chatgpt", "gpt-4", "gpt-5", "gpt-5.5",
    "reinforcement learning", "RLHF", "fine-tuning", "RAG",
    "multimodal", "vision model", "speech recognition", "text-to-speech",
    "AI agent", "autonomous", "AGI", "reasoning",
    "parameter", "training", "inference", "quantization",
    "open source", "foundation model", "embedding",
]

# Paths
DATA_DIR = "data"
DB_PATH = "data/ai_digest.db"
