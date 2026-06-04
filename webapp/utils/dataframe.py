from __future__ import annotations

import re
import unicodedata

import pandas as pd


def to_int_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0).astype(int)


def to_float_series(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(0.0).astype(float)


def normalize_text(value: str) -> str:
    text = str(value or "").strip().lower()
    text = text.replace("\u0111", "d").replace("\u0110", "d")
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def clean_cell_text(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text in {"nan", "None"} else text


def clean_phone_text(value) -> str:
    text = clean_cell_text(value)
    if not text:
        return ""
    text = text.removesuffix(".0")
    digits = re.sub(r"\D", "", text)
    if digits.startswith("84") and len(digits) == 11:
        digits = f"0{digits[2:]}"
    if len(digits) == 9:
        digits = f"0{digits}"
    if len(digits) > 10:
        digits = digits[-10:]
    return digits or text


def safe_float(value) -> float:
    parsed = pd.to_numeric(value, errors="coerce")
    if pd.isna(parsed):
        return 0.0
    return float(parsed)


def clean_code_text(value) -> str:
    return clean_cell_text(value).removesuffix(".0")
