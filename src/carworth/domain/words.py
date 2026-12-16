"""Word codes of an ad's description.

CarScope UA publishes descriptions only as these codes (see its ``description.py``): numbers are
dropped, words are cut to stems and hashed, the order is lost. The same function must run here
and in the browser (``web/src/words.ts``), so that a typed description means the same thing.
"""

from __future__ import annotations

import html
import re
import zlib

CODES = 65_536
STEM_LENGTH = 6
MAX_CODES = 300
_TAG = re.compile(r"<[^>]+>")
_WORD = re.compile(r"[a-zа-яіїєґё]+")
_APOSTROPHE = re.compile(r"['’ʼ`]")
_NEGATIONS = frozenset({"не", "ни", "ні", "без", "нет"})


def word_codes(text: str | None) -> tuple[int, ...]:
    if not text:
        return ()
    plain = _APOSTROPHE.sub("", _TAG.sub(" ", html.unescape(text)).lower())
    codes: set[int] = set()
    negated = False
    for word in _WORD.findall(plain):
        if word in _NEGATIONS:
            negated = True
            continue
        if len(word) > 2:
            stem = ("!" if negated else "") + word[:STEM_LENGTH]
            codes.add(zlib.crc32(stem.encode()) & 0xFFFF)
        negated = False
    return tuple(sorted(codes)[:MAX_CODES])
