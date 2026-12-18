from app.rag.urls import is_blocked_address, normalize_url


def test_normalize_drops_fragment_tracking_and_slash():
    url = normalize_url("HTTPS://Example.com/docs/?utm_source=ad&id=3#top")
    assert url == "https://example.com/docs?id=3"


def test_normalize_rejects_files_and_mailto():
    assert normalize_url("mailto:a@b.test") is None
    assert normalize_url("https://example.com/files/manual.pdf") is None
    assert normalize_url("/relative") is None


def test_private_and_loopback_addresses_are_blocked():
    assert is_blocked_address("10.1.1.1")
    assert is_blocked_address("127.0.0.1")
    assert is_blocked_address("169.254.1.1")
    assert is_blocked_address("::1")
    assert not is_blocked_address("1.1.1.1")
