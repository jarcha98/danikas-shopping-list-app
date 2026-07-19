import pytest
from fastapi import HTTPException

from list_items.url_safety import validate_external_url


def test_validate_external_url_allows_public_https():
    validate_external_url("https://www.example.com/product/123")


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/file",
        "http://localhost:3000",
        "http://127.0.0.1:8000",
        "http://10.0.0.7/internal",
        "http://192.168.1.15/private",
        "http://[::1]/",
    ],
)
def test_validate_external_url_rejects_local_or_invalid(url):
    with pytest.raises(HTTPException):
        validate_external_url(url)
