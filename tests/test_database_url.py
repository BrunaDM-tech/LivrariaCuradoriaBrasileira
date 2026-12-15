from database import normalize_database_url


def test_render_url_gets_psycopg_driver():
    url = "postgresql://user:password@host:5432/livraria"
    assert normalize_database_url(url) == "postgresql+psycopg://user:password@host:5432/livraria"


def test_url_with_psycopg_driver_is_unchanged():
    url = "postgresql+psycopg://user:password@localhost:5432/livraria"
    assert normalize_database_url(url) == url


def test_only_the_prefix_is_replaced():
    url = "postgresql://user:password@host:5432/postgresql://"
    assert normalize_database_url(url) == "postgresql+psycopg://user:password@host:5432/postgresql://"
