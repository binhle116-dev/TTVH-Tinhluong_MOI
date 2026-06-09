from __future__ import annotations


CANONICAL_OFFICE_NAMES: dict[str, str] = {
    "530100": "KTC1 Hu\u1ebf 1",
    "533140": "BCVH Thu\u1eadn H\u00f3a",
    "535470": "BCVH H\u01b0\u01a1ng Tr\u00e0",
    "535790": "BCVH A L\u01b0\u1edbi",
    "536250": "BCVH H\u01b0\u01a1ng Th\u1ee7y",
    "537015": "BCVH Thu\u1eadn An",
    "537220": "BCVH Ph\u00fa L\u1ed9c",
}

MOJIBAKE_MARKERS = (
    "\u00c3",
    "\u00c6",
    "\u00c2",
    "\u00ef\u00bf\u00bd",
    "\u00e1\u00ba",
    "\u00e1\u00bb",
)


def contains_mojibake(value: str) -> bool:
    text = str(value or "")
    if not text:
        return False
    return any(marker in text for marker in MOJIBAKE_MARKERS)


def get_canonical_office_name(office_code: str, fallback: str | None = None) -> str:
    code = str(office_code or "").strip()
    if code in CANONICAL_OFFICE_NAMES:
        return CANONICAL_OFFICE_NAMES[code]
    return str(fallback or "")


def normalize_office_name(office_code: str, office_name: str | None = None) -> str:
    canonical = get_canonical_office_name(office_code)
    if canonical:
        return canonical
    return str(office_name or "")
