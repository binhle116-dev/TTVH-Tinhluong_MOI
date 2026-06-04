import pandas as pd

from webapp.utils import cache as cache_utils


def test_cache_utils_import_and_constants():
    assert cache_utils.CACHE_TTL_SECONDS == 120
    assert isinstance(cache_utils.QUERY_CACHE, dict)
    assert isinstance(cache_utils.META_CACHE, dict)


def test_cached_dataframe_uses_cache_store():
    calls = {"count": 0}

    def loader():
        calls["count"] += 1
        return pd.DataFrame([{"value": 1}])

    store = {}
    first = cache_utils.cached_dataframe(("demo",), loader, cache_store=store, ttl_seconds=120)
    second = cache_utils.cached_dataframe(("demo",), loader, cache_store=store, ttl_seconds=120)

    assert calls["count"] == 1
    assert first.iloc[0]["value"] == 1
    assert second.iloc[0]["value"] == 1
    assert first is not second


def test_cached_mapping_uses_cache_store():
    calls = {"count": 0}

    def loader():
        calls["count"] += 1
        return {"status": "ok"}

    store = {}
    first = cache_utils.cached_mapping(("meta",), loader, cache_store=store, ttl_seconds=30)
    second = cache_utils.cached_mapping(("meta",), loader, cache_store=store, ttl_seconds=30)

    assert calls["count"] == 1
    assert first == {"status": "ok"}
    assert second == {"status": "ok"}
    assert first is not second
