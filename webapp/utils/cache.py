from __future__ import annotations

import time
from collections.abc import Callable

import pandas as pd


CACHE_TTL_SECONDS = 120

QUERY_CACHE: dict[tuple, tuple[float, pd.DataFrame]] = {}
META_CACHE: dict[tuple, tuple[float, dict]] = {}
PRICING_CACHE: dict[str, tuple[float, dict]] = {}
TRANSPORT_CACHE: dict[str, tuple[float, dict]] = {}
COLLECTION_CACHE: dict[str, tuple[float, dict]] = {}
DELIVERY_CACHE: dict[str, tuple[float, dict]] = {}
LABOR_CACHE: dict[str, tuple[float, dict]] = {}


def copy_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    return frame.copy(deep=True)


def cached_dataframe(
    cache_key: tuple,
    loader: Callable[[], pd.DataFrame],
    *,
    cache_store: dict[tuple, tuple[float, pd.DataFrame]] | None = None,
    ttl_seconds: int = CACHE_TTL_SECONDS,
) -> pd.DataFrame:
    store = QUERY_CACHE if cache_store is None else cache_store
    now = time.time()
    cached = store.get(cache_key)
    if cached and now - cached[0] < ttl_seconds:
        return copy_dataframe(cached[1])
    frame = loader()
    store[cache_key] = (now, frame)
    return copy_dataframe(frame)


def cached_mapping(
    cache_key: tuple,
    loader: Callable[[], dict],
    *,
    cache_store: dict[tuple, tuple[float, dict]] | None = None,
    ttl_seconds: int = 30,
) -> dict:
    store = META_CACHE if cache_store is None else cache_store
    now = time.time()
    cached = store.get(cache_key)
    if cached and now - cached[0] < ttl_seconds:
        return dict(cached[1])
    data = loader()
    store[cache_key] = (now, data)
    return dict(data)
