"""Journal d'audit (limite n°2 de la section 6 du rapport, defaut C2 de l'audit).

Base SQLite en memoire : aucun PostgreSQL requis. Les jetons sont simules :
"Bearer admin" => l'administrateur.
"""

from unittest.mock import patch

import pytest

from app import create_app
from app.config.database import db
from app.config.settings import TestingConfig
from app.extensions import limiter
from app.models.classroom import Classroom
from app.models.exam import Exam
from app.models.submission import GradingStatus, Submission
from app.models.user import Role, User

USERS = {
    "admin": {"id": "admin", "role": "admin", "email": "admin@test.ma"},
    "t1": {"id": "t1", "role": "teacher", "email": "t1@test.ma"},
    "s1": {"id": "s1", "role": "student", "email": "s1@test.ma"},
}


@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setattr(TestingConfig, "SQLALCHEMY_DATABASE_URI", "sqlite://")
    monkeypatch.setattr(db, "_engine_options", {})  # client_encoding : PostgreSQL seulement

    def fake_verify(token):
        if token in USERS:
            return USERS[token]
        raise Exception("jeton invalide")

    monkeypatch.setattr("app.utils.auth.verify_jwt_token", fake_verify)

    application = create_app("testing")
    limiter.reset()
    with application.app_context():
        db.create_all()
        for uid, data in USERS.items():
            db.session.add(
                User(id=uid, name=uid, email=data["email"], role=Role(data["role"]))
            )
        db.session.add(
            Classroom(id="c1", name="Classe", academic_year="2026", instructor_id="t1")
        )
        db.session.add(Exam(id="e1", title="Examen 1", classroom_id="c1", pdf_url=None))
        db.session.commit()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def _h(who):
    return {"Authorization": f"Bearer {who}"}


def _logs(client, query=""):
    response = client.get(f"/api/audit-logs/{query}", headers=_h("admin"))
    assert response.status_code == 200
    return response.get_json()


def _actions(client):
    return [entry["action"] for entry in _logs(client)["data"]]


# --------------------------------------------------------------------------
# Lecture du journal : administrateur seulement
# --------------------------------------------------------------------------
@pytest.mark.parametrize("who,expected", [("admin", 200), ("t1", 403), ("s1", 403)])
def test_only_admin_can_read_the_audit_log(client, who, expected):
    assert client.get("/api/audit-logs/", headers=_h(who)).status_code == expected


def test_audit_log_requires_authentication(client):
    assert client.get("/api/audit-logs/").status_code == 401


# --------------------------------------------------------------------------
# Actions journalisees
# --------------------------------------------------------------------------
def test_exam_delete_is_logged(client):
    assert client.delete("/api/exams/e1", headers=_h("admin")).status_code == 200
    entry = _logs(client)["data"][0]
    assert entry["action"] == "exam.delete"
    assert entry["entityType"] == "exam"
    assert entry["entityId"] == "e1"
    assert entry["userId"] == "admin"
    assert entry["createdAt"]


@pytest.mark.parametrize("extension,action", [("csv", "export.csv"), ("xlsx", "export.xlsx")])
def test_exports_are_logged(client, extension, action):
    response = client.get(f"/api/exams/e1/export.{extension}", headers=_h("t1"))
    assert response.status_code == 200
    entry = _logs(client)["data"][0]
    assert entry["action"] == action
    assert entry["entityId"] == "e1"
    assert entry["userId"] == "t1"


def test_user_create_is_logged_without_password_or_email(client):
    with patch(
        "app.routes.users.UserService.create_user",
        return_value={"id": "new-user", "email": "secret@test.ma"},
    ):
        response = client.post(
            "/api/users/",
            json={"name": "A", "email": "secret@test.ma", "password": "MotDePasse123", "role": "student"},
            headers=_h("admin"),
        )
    assert response.status_code == 201
    entry = _logs(client)["data"][0]
    assert entry["action"] == "user.create"
    assert entry["entityId"] == "new-user"
    stored = str(entry)
    assert "MotDePasse123" not in stored
    assert "secret@test.ma" not in stored


def test_bulk_import_is_logged_with_counts_only(client):
    with patch(
        "app.routes.users.UserService.bulk_create_users",
        return_value={"success": 2, "failed": 1, "errors": ["Row 3: x"], "users": []},
    ):
        response = client.post(
            "/api/users/bulk",
            json={"users": [{"name": "A", "email": "a@x.ma"}]},
            headers=_h("admin"),
        )
    assert response.status_code == 200
    entry = _logs(client)["data"][0]
    assert entry["action"] == "user.bulk_import"
    assert entry["details"] == {"success": 2, "failed": 1}


def test_submission_delete_is_logged(app, client):
    with app.app_context():
        db.session.add(
            Submission(
                id="sub1", exam_id="e1", student_id="s1", file_url="x",
                page_count=1, status=GradingStatus.GRADED,
            )
        )
        db.session.commit()
    with patch("app.routes.submissions.SubmissionService.delete_submission", return_value=True):
        assert client.delete("/api/submissions/sub1", headers=_h("admin")).status_code == 200
    entry = _logs(client)["data"][0]
    assert entry["action"] == "submission.delete"
    assert entry["entityId"] == "sub1"
    assert entry["details"] == {"examId": "e1", "studentId": "s1"}


def test_refused_action_is_not_logged(client):
    """Un 403 n'a rien change : il ne doit pas laisser de trace d'action."""
    assert client.delete("/api/exams/e1", headers=_h("s1")).status_code == 403
    assert _logs(client)["total"] == 0


def test_reading_the_audit_log_is_not_logged(client):
    _logs(client)
    _logs(client)
    assert _logs(client)["total"] == 0


# --------------------------------------------------------------------------
# Robustesse
# --------------------------------------------------------------------------
def test_audit_failure_never_breaks_the_request(client):
    with patch("app.utils.audit.AuditLog", side_effect=RuntimeError("table absente")):
        response = client.delete("/api/exams/e1", headers=_h("admin"))
    assert response.status_code == 200  # l'examen est bien supprime malgre l'echec du journal


# --------------------------------------------------------------------------
# Pagination et filtres
# --------------------------------------------------------------------------
@pytest.fixture()
def five_entries(app):
    from app.utils.audit import log_action

    with app.app_context():
        for index in range(3):
            log_action(USERS["admin"], "exam.delete", "exam", f"e{index}")
        for index in range(2):
            log_action(USERS["t1"], "export.csv", "exam", f"x{index}")


def test_pagination(client, five_entries):
    page = _logs(client, "?limit=2&offset=0")
    assert page["total"] == 5
    assert len(page["data"]) == 2
    assert len(_logs(client, "?limit=2&offset=4")["data"]) == 1


def test_filter_by_action_and_by_user(client, five_entries):
    assert _logs(client, "?action=export.csv")["total"] == 2
    assert _logs(client, "?userId=admin")["total"] == 3


def test_limit_is_capped_and_invalid_values_are_ignored(client, five_entries):
    assert _logs(client, "?limit=100000")["limit"] == 200
    assert _logs(client, "?limit=abc&offset=-5")["limit"] == 50


def test_newest_entries_come_first(client, five_entries):
    dates = [entry["createdAt"] for entry in _logs(client)["data"]]
    assert dates == sorted(dates, reverse=True)
