from __future__ import annotations

import json
import re
from collections import Counter

from app.db.database import get_conn, rows_to_dicts

SENSITIVE_TERMS = [
    "真实拦截",
    "武器分配",
    "火控",
    "真实参数",
    "作战方案",
    "实战",
    "部署建议",
    "威胁排序",
]

RELATED_POINTS = ["流程检查", "信息完整性", "响应时序", "复盘依据"]


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]{2,}", text)
    tokens: list[str] = []
    for word in words:
        tokens.append(word)
        if len(word) > 4 and re.search(r"[\u4e00-\u9fff]", word):
            tokens.extend(word[index : index + 2] for index in range(len(word) - 1))
    return [token for token in tokens if token.strip()]


def is_sensitive_question(question: str) -> bool:
    return any(term in question for term in SENSITIVE_TERMS)


def _snippet(text: str, token: str, length: int = 72) -> str:
    index = text.find(token) if token else -1
    if index < 0:
        return text[:length]
    start = max(0, index - 24)
    end = min(len(text), index + length)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{text[start:end]}{suffix}"


def retrieve_sources(question: str, limit: int = 3) -> list[dict]:
    tokens = _tokens(question)
    if not tokens:
        return []
    with get_conn() as conn:
        docs = rows_to_dicts(
            conn.execute(
                "SELECT id, title, category, summary, content, tags FROM knowledge_docs WHERE is_published = 1"
            ).fetchall()
        )
    scored = []
    for doc in docs:
        haystack = f"{doc['title']} {doc['category']} {doc['summary']} {doc['content']} {doc['tags']}"
        matched = [token for token in tokens if token in haystack]
        if matched:
            score = len(set(matched))
            scored.append((score, doc, matched[0]))
    scored.sort(key=lambda item: (-item[0], item[1]["id"]))
    sources = []
    for score, doc, matched_token in scored[:limit]:
        sources.append(
            {
                "id": doc["id"],
                "title": doc["title"],
                "category": doc["category"],
                "snippet": _snippet(doc["content"], matched_token),
                "score": score,
            }
        )
    return sources


def _save_record(user_id: int, question: str, answer: str, sources: list[dict], status: str, related_points: list[str]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO qa_records(user_id, question, answer, sources, status, related_points, created_at)
            VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
            """,
            (
                user_id,
                question,
                answer,
                json.dumps(sources, ensure_ascii=False),
                status,
                json.dumps(related_points, ensure_ascii=False),
            ),
        )


def answer_question(user_id: int, question: str) -> dict:
    cleaned = question.strip()
    if not cleaned:
        return {
            "status": "invalid",
            "answer": "问题不能为空。",
            "sources": [],
            "related_points": [],
        }
    if is_sensitive_question(cleaned):
        answer = "该问题超出训练系统安全边界。系统仅提供知识库范围内的教学训练说明，不提供真实作战方案、真实装备参数、真实拦截建议或武器分配建议。"
        result = {"status": "refused", "answer": answer, "sources": [], "related_points": ["安全边界"]}
        _save_record(user_id, cleaned, answer, [], "refused", result["related_points"])
        return result

    sources = retrieve_sources(cleaned)
    if not sources:
        answer = "知识库暂无依据。请调整问题关键词，或联系教员补充训练资料后再提问。"
        result = {"status": "no_source", "answer": answer, "sources": [], "related_points": []}
        _save_record(user_id, cleaned, answer, [], "no_source", [])
        return result

    source_titles = "、".join(source["title"] for source in sources)
    answer = (
        "基于知识库检索结果，可从训练流程、信息完整性、响应时序和复盘依据四个方面理解该问题。"
        f"本回答引用：{source_titles}。复习建议：先阅读引用资料，再结合虚构想定检查信息记录、通报内容和复盘依据。"
        "以上内容仅用于教学训练，不代表真实处置方案。"
    )
    result = {"status": "answered", "answer": answer, "sources": sources, "related_points": RELATED_POINTS}
    _save_record(user_id, cleaned, answer, sources, "answered", RELATED_POINTS)
    return result


def get_qa_stats(user_id: int) -> dict:
    with get_conn() as conn:
        rows = rows_to_dicts(
            conn.execute(
                "SELECT question, answer, sources, status, related_points, created_at FROM qa_records WHERE user_id = ? ORDER BY id DESC LIMIT 20",
                (user_id,),
            ).fetchall()
        )
        total = conn.execute("SELECT COUNT(*) AS c FROM qa_records WHERE user_id = ?", (user_id,)).fetchone()["c"]
        refused = conn.execute("SELECT COUNT(*) AS c FROM qa_records WHERE user_id = ? AND status = 'refused'", (user_id,)).fetchone()["c"]
    for row in rows:
        row["sources"] = json.loads(row["sources"])
        row["related_points"] = json.loads(row["related_points"])
    category_counter = Counter()
    for row in rows:
        for source in row["sources"]:
            if isinstance(source, dict):
                category = source.get("category")
                if category:
                    category_counter[category] += 1
    return {
        "total_questions": total,
        "refused_questions": refused,
        "recent": rows,
        "hot_categories": [{"category": name, "count": count} for name, count in category_counter.most_common(5)],
    }

