from pathlib import Path

import pytest

from cse_lens.storage import LocalStore, content_key


def test_local_store_round_trip(tmp_path: Path) -> None:
    store = LocalStore(tmp_path)
    key, digest = content_key("filings", b"%PDF-1.7 hello", "pdf")
    assert key.startswith(f"filings/{digest[:2]}/") and key.endswith(".pdf")
    assert not store.exists(key)
    store.put(key, b"%PDF-1.7 hello", "application/pdf")
    assert store.exists(key)
    assert store.get(key) == b"%PDF-1.7 hello"


def test_local_store_rejects_escaping_keys(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        LocalStore(tmp_path / "root").put("../outside.pdf", b"x", "application/pdf")
