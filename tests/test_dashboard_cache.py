from app.storage.dashboard_cache import DashboardCacheStore


def test_dashboard_cache_saves_latest_payload(tmp_path):

    cache = DashboardCacheStore(tmp_path)

    payload = {
        "dashboard": {
            "signals": {}
        },
        "generated_at": "2026-06-30T12:00:00"
    }

    cache.save(payload)

    latest = cache.load_latest()

    assert latest["payload"] == payload

    assert cache.load_latest_payload() == payload

    assert cache.is_fresh(300) is True
