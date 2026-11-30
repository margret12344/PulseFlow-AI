import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pulseflow.api.cors import DEV_ORIGINS, configure_cors, get_allowed_origins


def make_client() -> TestClient:
    app = FastAPI()
    configure_cors(app)

    @app.get("/ping")
    def ping() -> dict[str, str]:
        return {"ok": "yes"}

    return TestClient(app)


def preflight(client, origin):
    return client.options(
        "/ping",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )


def test_defaults_to_local_dev_origins(monkeypatch):
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
    monkeypatch.setenv("APP_ENV", "development")

    assert get_allowed_origins() == list(DEV_ORIGINS)


def test_no_origins_by_default_in_production(monkeypatch):
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
    monkeypatch.setenv("APP_ENV", "Production")

    assert get_allowed_origins() == []


def test_explicit_list_is_cleaned_up(monkeypatch):
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGINS",
        " https://a.example/ , http://localhost:5173,,https://a.example ",
    )

    assert get_allowed_origins() == ["https://a.example", "http://localhost:5173"]


def test_explicit_list_overrides_production_default(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://helpdesk.example")

    assert get_allowed_origins() == ["https://helpdesk.example"]


def test_empty_value_turns_cors_off(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "")

    assert get_allowed_origins() == []


def test_wildcard_is_refused(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://a.example,*")

    with pytest.raises(ValueError, match="not allowed"):
        get_allowed_origins()


@pytest.mark.parametrize("value", ["helpdesk.example.com", "localhost:5173"])
def test_origin_without_scheme_is_refused(monkeypatch, value):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", value)

    with pytest.raises(ValueError, match="scheme"):
        get_allowed_origins()


def test_allowed_origin_passes_preflight_with_authorization_header(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://helpdesk.example")
    client = make_client()

    response = preflight(client, "https://helpdesk.example")

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://helpdesk.example"
    assert "authorization" in response.headers["access-control-allow-headers"].lower()
    assert "access-control-allow-credentials" not in response.headers


def test_other_origin_is_rejected(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://helpdesk.example")
    client = make_client()

    response = preflight(client, "https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_simple_request_gets_the_cors_header(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://helpdesk.example")
    client = make_client()

    response = client.get("/ping", headers={"Origin": "https://helpdesk.example"})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://helpdesk.example"


def test_cors_is_not_added_when_no_origin_is_allowed(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "")
    client = make_client()

    response = client.get("/ping", headers={"Origin": "https://helpdesk.example"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers