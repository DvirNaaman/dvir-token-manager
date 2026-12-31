"""Languages for the CLI and the tips.

The strings live in web/locales/<code>.json, the same files the dashboard
loads, so a translation is one file and never two.
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

LOCALES_DIR = Path(__file__).resolve().parent.parent / "web" / "locales"
LANGS = ("he", "en")
DEFAULT = "en"

_PLACEHOLDER = re.compile(r"\{(\w+)\}")


@lru_cache(maxsize=None)
def _table(lang: str) -> dict:
    return json.loads((LOCALES_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def pick(value: Optional[str]) -> Optional[str]:
    """Turn a tag such as "he-IL" or "en_US.UTF-8" into a supported code, or None."""
    code = re.split(r"[-_.@]", (value or "").strip().lower(), maxsplit=1)[0]
    code = "he" if code == "iw" else code  # the pre-1989 code, still used by Java and Android
    return code if code in LANGS else None


def t(lang: str, key: str, **values) -> str:
    text = _table(pick(lang) or DEFAULT)[key]
    # One pass, so a brace inside a file name is never read as a placeholder.
    return _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), m.group(0))), text)


def resolve(explicit: Optional[str] = None) -> str:
    return pick(explicit) or pick(os.environ.get("TOKEN_MANAGER_LANG")) or DEFAULT
