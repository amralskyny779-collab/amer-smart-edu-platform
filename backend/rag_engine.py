"""RAG knowledge indexing & strict grade-isolated semantic retrieval engine."""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from backend.arabic_nlp import (
    extract_search_tokens,
    fix_pdf_page_text,
    format_timestamp,
    normalize_arabic,
)
from backend.database import db_session, dicts_from_rows


def _chunk_text(text: str, max_chars: int = 850, overlap: int = 120) -> list[str]:
    clean = re.sub(r"\n{3,}", "\n\n", (text or "").strip())
    if not clean:
        return []
    if len(clean) <= max_chars:
        return [clean]
    paragraphs = [p.strip() for p in re.split(r"\n\n+", clean) if p.strip()]
    chunks: list[str] = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) + 2 <= max_chars:
            current = (current + "\n\n" + p).strip()
        else:
            if current:
                chunks.append(current)
            if len(p) <= max_chars:
                tail = current[-overlap:] if current and overlap > 0 else ""
                current = (tail + "\n" + p).strip() if tail else p
            else:
                start = 0
                while start < len(p):
                    end = min(len(p), start + max_chars)
                    chunks.append(p[start:end].strip())
                    if end >= len(p):
                        break
                    start = end - overlap
                current = ""
    if current:
        chunks.append(current)
    return chunks


def _infer_heading(text: str, fallback: str) -> str:
    for line in (text or "").splitlines():
        s = line.strip()
        if 4 <= len(s) <= 85 and not s.startswith(("•", "-", "1.", "2.", "3.")):
            return s
    return fallback


def clear_source_chunks(conn, source_id: int) -> None:
    chunk_ids = [
        r["id"] for r in conn.execute("SELECT id FROM rag_chunks WHERE source_id = ?", (source_id,)).fetchall()
    ]
    if chunk_ids:
        placeholders = ",".join("?" for _ in chunk_ids)
        conn.execute(f"DELETE FROM rag_chunks_fts WHERE chunk_id IN ({placeholders})", chunk_ids)
    conn.execute("DELETE FROM rag_chunks WHERE source_id = ?", (source_id,))


def insert_chunk(
    conn,
    source_id: int,
    grade_id: int | None,
    subject_id: int | None,
    academic_year: str,
    content: str,
    heading: str = "",
    page_number: int | None = None,
    timestamp_sec: float | None = None,
) -> int:
    norm = normalize_arabic(f"{heading} {content}", expand_dialect=False)
    if not norm:
        return 0
    cur = conn.execute(
        """
        INSERT INTO rag_chunks (source_id, grade_id, subject_id, academic_year, page_number, timestamp_sec, heading, content, normalized_content)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (source_id, grade_id, subject_id, academic_year, page_number, timestamp_sec, heading[:140], content, norm),
    )
    cid = cur.lastrowid
    conn.execute(
        "INSERT INTO rag_chunks_fts (chunk_id, grade_id, subject_id, heading, normalized_content) VALUES (?, ?, ?, ?, ?)",
        (cid, grade_id if grade_id is not None else -1, subject_id if subject_id is not None else -1, normalize_arabic(heading, False), norm),
    )
    return cid


def index_pdf_file(
    source_id: int,
    pdf_path: str | Path,
    grade_id: int | None,
    subject_id: int | None,
    academic_year: str = "2026-2027",
) -> tuple[int, int]:
    """Extract & index every page of a PDF into rag_chunks + FTS5. Returns (page_count, chunks_count)."""
    import pymupdf

    path = Path(pdf_path)
    if not path.exists():
        return 0, 0
    doc = pymupdf.open(str(path))
    page_count = len(doc)
    total_chunks = 0
    with db_session() as conn:
        clear_source_chunks(conn, source_id)
        for idx in range(page_count):
            raw_text = doc[idx].get_text("text") or ""
            cleaned = fix_pdf_page_text(raw_text)
            if len(cleaned.strip()) < 20:
                continue
            page_num = idx + 1
            heading = _infer_heading(cleaned, f"صفحة {page_num}")
            for chunk in _chunk_text(cleaned, max_chars=900, overlap=100):
                if len(chunk.strip()) < 25:
                    continue
                if insert_chunk(
                    conn,
                    source_id=source_id,
                    grade_id=grade_id,
                    subject_id=subject_id,
                    academic_year=academic_year,
                    content=chunk,
                    heading=heading,
                    page_number=page_num,
                ):
                    total_chunks += 1
        conn.execute("UPDATE ai_sources SET chunks_count = ? WHERE id = ?", (total_chunks, source_id))
    doc.close()
    return page_count, total_chunks


def index_text_source(
    source_id: int,
    text: str,
    grade_id: int | None,
    subject_id: int | None,
    academic_year: str = "2026-2027",
    heading: str = "",
    page_number: int | None = None,
    timestamp_sec: float | None = None,
) -> int:
    chunks = _chunk_text(text, max_chars=900, overlap=120)
    total = 0
    with db_session() as conn:
        clear_source_chunks(conn, source_id)
        for i, ch in enumerate(chunks, start=1):
            h = heading or f"مقطع {i}"
            if insert_chunk(
                conn,
                source_id=source_id,
                grade_id=grade_id,
                subject_id=subject_id,
                academic_year=academic_year,
                content=ch,
                heading=h,
                page_number=page_number,
                timestamp_sec=timestamp_sec,
            ):
                total += 1
        conn.execute("UPDATE ai_sources SET chunks_count = ? WHERE id = ?", (total, source_id))
    return total


def index_video_segments(
    source_id: int,
    grade_id: int | None,
    subject_id: int | None,
    academic_year: str,
    segments: list[dict[str, Any]],
) -> int:
    total = 0
    with db_session() as conn:
        clear_source_chunks(conn, source_id)
        for seg in segments:
            text = f"{seg.get('chapter_title', '')}\n{seg.get('transcript_text', '')}".strip()
            if not text:
                continue
            if insert_chunk(
                conn,
                source_id=source_id,
                grade_id=grade_id,
                subject_id=subject_id,
                academic_year=academic_year,
                content=text,
                heading=seg.get("chapter_title", "مقطع فيديو"),
                timestamp_sec=float(seg.get("start_sec", 0)),
            ):
                total += 1
        conn.execute("UPDATE ai_sources SET chunks_count = ? WHERE id = ?", (total, source_id))
    return total


def _char_ngrams(text: str, n: int = 3) -> Counter:
    compact = re.sub(r"\s+", " ", text)
    if len(compact) < n:
        return Counter([compact]) if compact else Counter()
    return Counter(compact[i : i + n] for i in range(len(compact) - n + 1))


def _cosine_similarity(c1: Counter, c2: Counter) -> float:
    if not c1 or not c2:
        return 0.0
    common = set(c1.keys()) & set(c2.keys())
    if not common:
        return 0.0
    dot = sum(c1[k] * c2[k] for k in common)
    n1 = math.sqrt(sum(v * v for v in c1.values()))
    n2 = math.sqrt(sum(v * v for v in c2.values()))
    if n1 == 0 or n2 == 0:
        return 0.0
    return dot / (n1 * n2)


def _make_snippet(content: str, query_tokens: list[str], max_len: int = 300) -> str:
    flat = re.sub(r"\s+", " ", content).strip()
    if len(flat) <= max_len:
        return flat
    norm_flat = normalize_arabic(flat, expand_dialect=False)
    pos = -1
    for tok in query_tokens:
        if len(tok) >= 3:
            p = norm_flat.find(tok)
            if p != -1:
                pos = p
                break
    if pos == -1:
        return flat[:max_len].rstrip() + "..."
    start = max(0, pos - 90)
    end = min(len(flat), start + max_len)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(flat) else ""
    return f"{prefix}{flat[start:end].strip()}{suffix}"


def retrieve_curriculum_context(
    query: str,
    grade_id: int | None = None,
    subject_id: int | None = None,
    academic_year: str | None = None,
    top_k: int = 6,
) -> list[dict[str, Any]]:
    """Hybrid FTS5 + semantic character n-gram retrieval with STRICT grade isolation."""
    tokens = extract_search_tokens(query)
    norm_query = normalize_arabic(query, expand_dialect=True)
    if not norm_query:
        return []

    where_parts = ["s.is_active = 1"]
    params: list[Any] = []
    # Strict curriculum isolation: never mix different grades!
    if grade_id is not None:
        where_parts.append("c.grade_id = ?")
        params.append(int(grade_id))
    if subject_id is not None:
        where_parts.append("c.subject_id = ?")
        params.append(int(subject_id))
    if academic_year:
        where_parts.append("c.academic_year = ?")
        params.append(academic_year)

    base_where = " AND ".join(where_parts)
    candidates: dict[int, dict[str, Any]] = {}

    with db_session() as conn:
        # Stage 1: FTS5 OR query for fast candidate recall
        fts_terms = [re.sub(r'[^0-9a-zA-Z\u0600-\u06FF]', '', t) for t in tokens[:14]]
        fts_terms = [t for t in fts_terms if len(t) >= 2]
        if fts_terms:
            fts_expr = " OR ".join(f'"{t}"*' for t in fts_terms)
            try:
                fts_rows = dicts_from_rows(
                    conn.execute(
                        f"""
                        SELECT c.id, c.source_id, c.grade_id, c.subject_id, c.academic_year,
                               c.page_number, c.timestamp_sec, c.heading, c.content, c.normalized_content,
                               s.title AS source_title, s.source_type, s.lecture_id, s.file_id, s.video_id,
                               bm25(rag_chunks_fts) AS bm25_rank
                        FROM rag_chunks_fts
                        JOIN rag_chunks c ON c.id = rag_chunks_fts.chunk_id
                        JOIN ai_sources s ON s.id = c.source_id
                        WHERE rag_chunks_fts MATCH ? AND {base_where}
                        ORDER BY bm25_rank ASC
                        LIMIT 45
                        """,
                        [fts_expr, *params],
                    ).fetchall()
                )
                for r in fts_rows:
                    candidates[r["id"]] = r
            except Exception:
                pass

        # Stage 2: Exact LIKE fallback if FTS returned few matches
        if len(candidates) < 8 and fts_terms:
            like_clauses = " OR ".join("c.normalized_content LIKE ?" for _ in fts_terms[:5])
            like_params = [f"%{t}%" for t in fts_terms[:5]]
            fb_rows = dicts_from_rows(
                conn.execute(
                    f"""
                    SELECT c.id, c.source_id, c.grade_id, c.subject_id, c.academic_year,
                           c.page_number, c.timestamp_sec, c.heading, c.content, c.normalized_content,
                           s.title AS source_title, s.source_type, s.lecture_id, s.file_id, s.video_id,
                           0.0 AS bm25_rank
                    FROM rag_chunks c
                    JOIN ai_sources s ON s.id = c.source_id
                    WHERE ({like_clauses}) AND {base_where}
                    LIMIT 30
                    """,
                    [*like_params, *params],
                ).fetchall()
            )
            for r in fb_rows:
                candidates.setdefault(r["id"], r)

        if not candidates:
            return []

    # Stage 3: Hybrid lexical + char-trigram cosine re-ranking
    q_ngrams = _char_ngrams(norm_query, 3)
    scored: list[dict[str, Any]] = []
    token_set = set(tokens)
    for row in candidates.values():
        doc_norm = row["normalized_content"]
        heading_norm = normalize_arabic(row["heading"], False)
        doc_tokens = set(doc_norm.split())
        overlap = len(token_set & doc_tokens)
        substr_hits = sum(1 for t in tokens if len(t) >= 3 and t in doc_norm)
        heading_hits = sum(1 for t in tokens if len(t) >= 3 and t in heading_norm)
        sim = _cosine_similarity(q_ngrams, _char_ngrams(doc_norm[:1200], 3))

        # Slight boost for structured curriculum/ministerial/video transcript chunks alongside PDFs
        type_boost = {
            "curriculum": 0.28,
            "lecture": 0.24,
            "video_transcript": 0.22,
            "ministerial": 0.20,
            "pdf": 0.14,
        }.get(row["source_type"], 0.1)

        score = (substr_hits * 1.15) + (overlap * 0.9) + (heading_hits * 1.8) + (sim * 4.2) + type_boost
        if row["source_type"] == "pdf" and row["page_number"]:
            score += 0.05

        scored.append(
            {
                "chunk_id": row["id"],
                "source_id": row["source_id"],
                "source_title": row["source_title"],
                "source_type": row["source_type"],
                "grade_id": row["grade_id"],
                "subject_id": row["subject_id"],
                "academic_year": row["academic_year"],
                "page_number": row["page_number"],
                "timestamp_sec": row["timestamp_sec"],
                "timestamp_formatted": format_timestamp(row["timestamp_sec"]) if row["timestamp_sec"] is not None else None,
                "heading": row["heading"],
                "content": row["content"],
                "snippet": _make_snippet(row["content"], tokens, 280),
                "lecture_id": row["lecture_id"],
                "file_id": row["file_id"],
                "video_id": row["video_id"],
                "file_url": f"/api/media/file/{row['file_id']}" + (f"#page={row['page_number']}" if row["page_number"] else "")
                if row["file_id"]
                else None,
                "confidence": round(min(0.99, score / 10.0), 2),
                "_raw_score": score,
                "_hits": substr_hits + overlap + heading_hits,
            }
        )

    scored.sort(key=lambda x: x["_raw_score"], reverse=True)
    # Require minimum relevance so unrelated queries honestly report ungrounded general response
    relevant = [item for item in scored if item["_hits"] >= 1 or item["confidence"] >= 0.25]
    # Diversify across source types so user sees PDF page + Lecture + Video timestamp citations when available
    picked: list[dict[str, Any]] = []
    seen_pages = set()
    for item in relevant:
        key = (item["source_id"], item["page_number"], item["timestamp_sec"])
        if key in seen_pages:
            continue
        seen_pages.add(key)
        item.pop("_raw_score", None)
        item.pop("_hits", None)
        picked.append(item)
        if len(picked) >= top_k:
            break
    return picked
