import pytest

from app.config import ProductionConfig, _normalize_database_uri


@pytest.mark.parametrize(
    ("database_uri", "expected_uri"),
    [
        ("postgres://db.example/test", "postgresql+psycopg://db.example/test"),
        ("postgresql://db.example/test", "postgresql+psycopg://db.example/test"),
        ("postgresql+psycopg://db.example/test", "postgresql+psycopg://db.example/test"),
        ("sqlite:///vidhisara.db", "sqlite:///vidhisara.db"),
    ],
)
def test_normalize_database_uri_for_deployment(database_uri, expected_uri):
    assert _normalize_database_uri(database_uri) == expected_uri


def test_production_csp_allows_bootstrap_icon_assets():
    assert "cdn.jsdelivr.net" in ProductionConfig.CSP["style-src"]
    assert "cdn.jsdelivr.net" in ProductionConfig.CSP["font-src"]
