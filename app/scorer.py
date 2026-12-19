from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SKILL_ALIASES = {
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "postgres": "postgresql",
    "psql": "postgresql",
    "k8s": "kubernetes",
    "tf": "tensorflow",
    "torch": "pytorch",
    "js": "javascript",
    "ts": "typescript",
    "node": "nodejs",
    "node.js": "nodejs",
    "gh actions": "github actions",
    "ci/cd": "cicd",
    "ci-cd": "cicd",
}
STOP_TOKENS = {
    "and", "or", "the", "for", "with", "from", "that", "this", "are", "you",
    "your", "our", "will", "have", "has", "using", "used", "role", "team",
    "work", "years", "experience", "strong", "ability", "plus", "etc",
}
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#./\-]{1,}")


def normalize_aliases(text: str) -> str:
    lowered = text.lower()
    for alias in sorted(SKILL_ALIASES, key=len, reverse=True):
        lowered = re.compile(rf"(?<!\w){re.escape(alias)}(?!\w)").sub(
            SKILL_ALIASES[alias], lowered
        )
    return lowered


def extract_normalized_terms(text: str, *, already_normalized: bool = False) -> set[str]:
    prepared = text if already_normalized else normalize_aliases(text)
    return {
        raw.strip(".,;:")
        for raw in TOKEN_RE.findall(prepared)
        if len(raw.strip(".,;:")) >= 2 and raw.strip(".,;:") not in STOP_TOKENS
    }


def _matches_skill_boundary(skill: str, normalized_text: str) -> bool:
    escaped = re.escape(skill.strip().lower())
    return bool(escaped) and (
        re.compile(rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#])").search(normalized_text) is not None
    )


@lru_cache(maxsize=1)
def _load_embedding_model(model_name: str = "all-MiniLM-L6-v2"):
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore

        return SentenceTransformer(model_name)
    except Exception:
        return None


def score_resume_against_jd(
    resume_text: str,
    job_description: str,
    must_have_skills: list[str] | None = None,
    *,
    enable_embeddings: bool = True,
    embedding_model: str = "all-MiniLM-L6-v2",
) -> dict:
    norm_resume = normalize_aliases(resume_text)
    norm_jd = normalize_aliases(job_description)
    tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(
        [norm_resume, norm_jd]
    )
    lexical_sim = max(0.0, min(1.0, float(cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0])))
    if enable_embeddings and (model := _load_embedding_model(embedding_model)) is not None:
        emb = model.encode([norm_resume, norm_jd], normalize_embeddings=True)
        semantic_sim = max(0.0, min(1.0, float(np.dot(emb[0], emb[1]))))
        backend = f"sentence-transformers:{embedding_model}"
    else:
        semantic_sim = lexical_sim
        backend = "tfidf-fallback" if enable_embeddings else "tfidf-only"

    r_terms = extract_normalized_terms(norm_resume, already_normalized=True)
    j_terms = extract_normalized_terms(norm_jd, already_normalized=True)
    matched = sorted(r_terms & j_terms)
    missing = sorted(j_terms - r_terms)[:25]

    must_have = [normalize_aliases(s).strip() for s in (must_have_skills or []) if s.strip()]
    cov = (
        sum(1 for s in must_have if _matches_skill_boundary(s, norm_resume)) / len(must_have)
        if must_have
        else len(matched) / max(len(j_terms), 1)
    )
    overall = round(100.0 * (0.45 * semantic_sim + 0.25 * lexical_sim + 0.30 * cov), 2)

    recs: list[str] = []
    if cov < 0.8:
        recs.append(
            "Surface missing must-have skills in Skills or Projects bullets with concrete outcomes."
        )
    if lexical_sim < 0.25:
        recs.append(
            "Align core domain and tooling terms with the job description "
            "where genuinely supported."
        )

    return {
        "overall_score": overall,
        "lexical_score": round(lexical_sim * 100, 2),
        "semantic_score": round(semantic_sim * 100, 2),
        "must_have_coverage": round(cov * 100, 2),
        "backend": backend,
        "matched_terms": matched[:30],
        "missing_terms": missing,
        "recommendations": recs,
    }
