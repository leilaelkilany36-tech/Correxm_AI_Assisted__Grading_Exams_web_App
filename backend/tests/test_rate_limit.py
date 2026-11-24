"""Limitation de debit de l'API (limite n°1 de la section 6 du rapport).

Aucune base de donnees ni Redis requis : le stockage est en memoire et
l'authentification est simulee.
"""

import pytest

from app import create_app
from app.extensions import limiter


@pytest.fixture()
def app(monkeypatch):
    application = create_app("testing")
    application.config.update(TESTING=True)
    limiter.reset()  # compteurs propres a chaque test

    # Route de test dans /api/ : traversee par protect_api puis par le limiteur
    @application.route("/api/ping")
    def ping():
        return {"ok": True}

    # Authentification simulee : "Bearer alice" => utilisateur alice
    def fake_user():
        from flask import request

        header = request.headers.get("Authorization", "")
        name = header.removeprefix("Bearer ").strip()
        return {"id": name, "role": "teacher"} if name else None

    monkeypatch.setattr("app.get_current_user", fake_user)
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def _ping(client, who="alice"):
    return client.get("/api/ping", headers={"Authorization": f"Bearer {who}"})


def test_requests_are_blocked_after_the_limit(app, client):
    app.config["RATE_LIMIT_DEFAULT"] = "3 per minute"
    codes = [_ping(client).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_429_is_json_with_retry_after(app, client):
    app.config["RATE_LIMIT_DEFAULT"] = "1 per minute"
    _ping(client)
    blocked = _ping(client)
    assert blocked.status_code == 429
    assert blocked.get_json()["success"] is False
    assert blocked.headers.get("Retry-After")


def test_limit_is_per_user_not_shared(app, client):
    """Une ecole derriere une seule IP ne doit pas etre bloquee d'un coup."""
    app.config["RATE_LIMIT_DEFAULT"] = "1 per minute"
    assert _ping(client, "alice").status_code == 200
    assert _ping(client, "alice").status_code == 429
    assert _ping(client, "bob").status_code == 200  # autre utilisateur, meme IP


def test_files_route_is_limited_by_ip(app, client):
    app.config["RATE_LIMIT_DEFAULT"] = "2 per minute"
    codes = [client.get("/uploads/inconnu.pdf").status_code for _ in range(4)]
    assert codes == [404, 404, 429, 429]


def test_default_limit_is_generous_enough_for_normal_use(app, client):
    codes = {_ping(client).status_code for _ in range(50)}
    assert codes == {200}
