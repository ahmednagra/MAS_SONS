# app/Utils/catalog_normalize.py
"""Text helpers for what units are called. The names themselves live in the database (app/Services/ReferenceService.py)."""
import re
import secrets
import unicodedata
from typing import Optional

_JAPANESE = re.compile(r"[々-〇぀-ヿ㐀-鿿豈-﫿ｦ-ﾟ]")


def has_japanese(value: Optional[str]) -> bool:
    return bool(value and _JAPANESE.search(value))


def name_key(value: str) -> str:
    """What two spellings of one name have in common: ﾊｲｴｰｽ and ハイエース, "land rover" and "Land-Rover".

    Stored in reference_names.key, so changing this needs a migration that recomputes the column."""
    return re.sub(r"[\s\-‐‑–—・･/().,&]+", "", unicodedata.normalize("NFKC", value)).lower()


def unit_slug(make: str, model: str, suffix: Optional[str] = None) -> str:
    """Readable where it can be, always unique. Names in Japanese script leave only the random part."""
    words = re.sub(r"[^a-z0-9]+", "-", f"{make} {model}".lower()).strip("-")[:80]
    return f"{words or 'unit'}-{suffix or secrets.token_hex(4)}"
