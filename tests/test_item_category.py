from list_items.service import normalize_category


def test_normalize_category_trims_and_collapses_whitespace():
    assert normalize_category("  Home   goods ") == "Home goods"


def test_normalize_category_empty():
    assert normalize_category("") == ""
    assert normalize_category(None) == ""


def test_normalize_category_truncates():
    assert len(normalize_category("x" * 50)) == 40
