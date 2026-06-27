from app import cache


def test_make_key_is_deterministic() -> None:
    key_a = cache.make_key("template", "{}", "gpt-4o", "{}")
    key_b = cache.make_key("template", "{}", "gpt-4o", "{}")
    assert key_a == key_b


def test_make_key_differs_on_template() -> None:
    key_a = cache.make_key("template a", "{}", "gpt-4o", "{}")
    key_b = cache.make_key("template b", "{}", "gpt-4o", "{}")
    assert key_a != key_b


def test_make_key_differs_on_model() -> None:
    key_a = cache.make_key("template", "{}", "gpt-4o", "{}")
    key_b = cache.make_key("template", "{}", "gpt-4o-mini", "{}")
    assert key_a != key_b


def test_make_key_differs_on_params() -> None:
    key_a = cache.make_key("template", "{}", "gpt-4o", '{"temperature": 0}')
    key_b = cache.make_key("template", "{}", "gpt-4o", '{"temperature": 1}')
    assert key_a != key_b


def test_get_missing_key_returns_none(temp_db: None) -> None:
    assert cache.get("nonexistent") is None


def test_set_then_get_round_trip(temp_db: None) -> None:
    key = cache.make_key("template", "{}", "gpt-4o", "{}")
    cache.set(key, "the cached response")
    assert cache.get(key) == "the cached response"


def test_set_overwrites_existing_key(temp_db: None) -> None:
    key = cache.make_key("template", "{}", "gpt-4o", "{}")
    cache.set(key, "first response")
    cache.set(key, "second response")
    assert cache.get(key) == "second response"
