"""Rule-based tips engine - produces actionable suggestions from SQLite."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from .db import connect
from .pricing import load_pricing, rates_for_tier

PRICING_JSON = Path(__file__).resolve().parent.parent / "pricing.json"


def _now_iso() -> str:
    """UTC now, without the naive datetime.utcnow() deprecated in Python 3.12."""
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat()


def _iso_days_ago(today_iso: str, n: int) -> str:
    d = datetime.fromisoformat(today_iso.replace("Z", ""))
    return (d - timedelta(days=n)).isoformat()


def _key(category: str, scope: str) -> str:
    return f"{category}:{scope}"


def _is_dismissed(db_path, key: str) -> bool:
    with connect(db_path) as c:
        r = c.execute("SELECT dismissed_at FROM dismissed_tips WHERE tip_key=?", (key,)).fetchone()
    if not r:
        return False
    return (time.time() - r["dismissed_at"]) < 14 * 86400


def dismiss_tip(db_path, key: str) -> None:
    with connect(db_path) as c:
        c.execute(
            "INSERT OR REPLACE INTO dismissed_tips (tip_key, dismissed_at) VALUES (?, ?)",
            (key, time.time()),
        )
        c.commit()


def cache_discipline_tips(db_path, today_iso: Optional[str] = None) -> List[dict]:
    today_iso = today_iso or _now_iso()
    since = _iso_days_ago(today_iso, 7)
    sql = """
      SELECT project_slug,
             SUM(cache_read_tokens) AS cr,
             SUM(input_tokens + cache_create_5m_tokens + cache_create_1h_tokens) AS rebuild
        FROM messages
       WHERE type='assistant' AND timestamp >= ?
       GROUP BY project_slug
       HAVING (cr + rebuild) > 100000
    """
    out = []
    with connect(db_path) as c:
        for row in c.execute(sql, (since,)):
            total = (row["cr"] or 0) + (row["rebuild"] or 0)
            hit = (row["cr"] or 0) / total if total else 0
            if hit < 0.40:
                key = _key("cache", row["project_slug"])
                if _is_dismissed(db_path, key):
                    continue
                out.append({
                    "key": key,
                    "category": "cache",
                    "title": f"שיעור פגיעות בזיכרון נמוך בפרויקט {row['project_slug']}",
                    "body": f"שיעור הפגיעות בזיכרון עומד על {hit*100:.0f}% ב-7 הימים האחרונים. שיחות שמאתחלות את ההקשר תכופות בונים את הזיכרון מחדש בכל פעם. כדאי לשמור על שיחות ארוכות יותר או למעט באיפוסי הקשר.",
                    "scope": row["project_slug"],
                })
    return out


def repeated_target_tips(db_path, today_iso: Optional[str] = None) -> List[dict]:
    today_iso = today_iso or _now_iso()
    since = _iso_days_ago(today_iso, 7)
    out = []
    with connect(db_path) as c:
        for row in c.execute("""
          SELECT target, COUNT(*) AS n, COUNT(DISTINCT session_id) AS sessions
            FROM tool_calls
           WHERE tool_name IN ('Read','Edit','Write') AND timestamp >= ?
           GROUP BY target HAVING n > 10
           ORDER BY n DESC LIMIT 10
        """, (since,)):
            key = _key("repeat-file", row["target"] or "?")
            if _is_dismissed(db_path, key):
                continue
            out.append({
                "key": key, "category": "repeat-file",
                "title": f"הקובץ {row['target']} נקרא {row['n']} פעמים",
                "body": f"הקובץ נפתח {row['n']} פעמים על פני {row['sessions']} שיחות ב-7 הימים האחרונים. סיכום הקובץ ב-CLAUDE.md או קריאה אחת לשיחה ימנעו את הקריאות החוזרות.",
                "scope": row["target"],
            })
        for row in c.execute("""
          SELECT target, COUNT(*) AS n
            FROM tool_calls
           WHERE tool_name='Bash' AND timestamp >= ?
           GROUP BY target HAVING n > 15
           ORDER BY n DESC LIMIT 10
        """, (since,)):
            key = _key("repeat-bash", row["target"] or "?")
            if _is_dismissed(db_path, key):
                continue
            out.append({
                "key": key, "category": "repeat-bash",
                "title": f"הפקודה `{row['target']}` רצה {row['n']} פעמים",
                "body": f"פקודת bash זו רצה {row['n']} פעמים ב-7 הימים האחרונים. כדאי לשקול דגל watch או alias בשל.",
                "scope": row["target"],
            })
    return out


def right_size_tips(db_path, today_iso: Optional[str] = None, pricing: Optional[dict] = None) -> List[dict]:
    today_iso = today_iso or _now_iso()
    since = _iso_days_ago(today_iso, 7)
    sql = """
      SELECT COUNT(*) AS n,
             SUM(input_tokens+cache_create_5m_tokens+cache_create_1h_tokens) AS in_tok,
             SUM(output_tokens) AS out_tok
        FROM messages
       WHERE type='assistant' AND model LIKE '%opus%'
         AND output_tokens < 500 AND is_sidechain = 0
         AND timestamp >= ?
    """
    with connect(db_path) as c:
        row = c.execute(sql, (since,)).fetchone()
    if not row or (row["n"] or 0) < 10:
        return []
    # Rates come from pricing.json rather than being written into this file.
    # They used to be hardcoded at 15/75 and 3/15, which stopped matching
    # reality the moment Opus pricing changed, and the tip then advertised a
    # saving three times larger than the real one.
    p = pricing or load_pricing(PRICING_JSON)
    opus = rates_for_tier("opus", p)
    sonnet = rates_for_tier("sonnet", p)
    if not opus or not sonnet:
        return []
    in_tok, out_tok = (row["in_tok"] or 0), (row["out_tok"] or 0)
    api_opus   = (in_tok * opus["input"]   + out_tok * opus["output"])   / 1_000_000
    api_sonnet = (in_tok * sonnet["input"] + out_tok * sonnet["output"]) / 1_000_000
    savings = api_opus - api_sonnet
    if savings < 1.0:
        return []
    key = _key("right-size", "opus-short-turns-7d")
    if _is_dismissed(db_path, key):
        return []
    return [{
        "key": key, "category": "right-size",
        "title": f"{row['n']} תגובות קצרות של Opus היו יכולות לרוץ ב-Sonnet",
        "body": f"תגובות Opus עם פחות מ-500 טוקני פלט עלו כ-${api_opus:.2f} ב-7 הימים האחרונים. ב-Sonnet הם היו עולים כ-${api_sonnet:.2f} (חיסכון פוטנציאלי כ-${savings:.2f}).",
        "scope": "opus-short-turns-7d",
    }]


def outlier_tips(db_path, today_iso: Optional[str] = None) -> List[dict]:
    today_iso = today_iso or _now_iso()
    since = _iso_days_ago(today_iso, 7)
    out = []
    with connect(db_path) as c:
        big = c.execute("""
          SELECT COUNT(*) AS n, AVG(result_tokens) AS avg_t
            FROM tool_calls
           WHERE tool_name='_tool_result' AND result_tokens > 50000 AND timestamp >= ?
        """, (since,)).fetchone()
        if big and (big["n"] or 0) >= 5:
            key = _key("tool-bloat", "result-50k+")
            if not _is_dismissed(db_path, key):
                out.append({
                    "key": key, "category": "tool-bloat",
                    "title": f"{big['n']} תוצאות כלי מעל 50 אלף טוקנים השבוע",
                    "body": f"הגודל הממוצע הוא {int(big['avg_t']):,} טוקנים. כדאי לצנרר פלט ארוך של Bash ל-head/tail ולבקש קריאות קובץ ממוקדות יותר.",
                    "scope": "result-50k+",
                })
        for row in c.execute("""
          SELECT agent_id, COUNT(*) AS n,
                 AVG(input_tokens+output_tokens) AS mean_t,
                 MAX(input_tokens+output_tokens) AS max_t
            FROM messages
           WHERE is_sidechain=1 AND agent_id IS NOT NULL AND timestamp >= ?
           GROUP BY agent_id HAVING n >= 10
        """, (since,)):
            if (row["max_t"] or 0) > 6 * (row["mean_t"] or 1) and (row["max_t"] or 0) > 50_000:
                key = _key("subagent-outlier", row["agent_id"])
                if _is_dismissed(db_path, key):
                    continue
                out.append({
                    "key": key, "category": "subagent-outlier",
                    "title": f"לסאב-אגנט {row['agent_id']} יש חריגות עלות",
                    "body": f"ההפעלה הגדולה ביותר השתמשה ב-{int(row['max_t']):,} טוקנים מול ממוצע של {int(row['mean_t']):,}. שווה לבדוק מה הן עשו אחרת.",
                    "scope": row["agent_id"],
                })
    return out


def all_tips(db_path, today_iso: Optional[str] = None, pricing: Optional[dict] = None) -> List[dict]:
    return [
        *cache_discipline_tips(db_path, today_iso),
        *repeated_target_tips(db_path, today_iso),
        *right_size_tips(db_path, today_iso, pricing),
        *outlier_tips(db_path, today_iso),
    ]
