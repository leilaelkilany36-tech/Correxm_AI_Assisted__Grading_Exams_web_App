import io

import pytest
from werkzeug.datastructures import FileStorage

from app import create_app
from app.utils.helpers import validate_pdf


def _pdf_file(content: bytes, filename: str = "test.pdf") -> FileStorage:
    return FileStorage(
        stream=io.BytesIO(content),
        filename=filename,
        content_type="application/pdf",
    )


# --- S6 : validation des fichiers ---

def test_validate_pdf_accepts_valid_pdf():
    assert validate_pdf(_pdf_file(b"%PDF-1.4\n%...")) is True


def test_validate_pdf_rejects_wrong_extension():
    with pytest.raises(ValueError):
        validate_pdf(_pdf_file(b"%PDF-1.4", filename="notes.txt"))


def test_validate_pdf_rejects_missing_signature():
    with pytest.raises(ValueError) as exc:
        validate_pdf(_pdf_file(b"ceci n'est pas un pdf"))
    assert "signature" in str(exc.value).lower()


def test_validate_pdf_rejects_too_large():
    big = b"%PDF-" + b"0" * (10 * 1024 * 1024 + 1)
    with pytest.raises(ValueError) as exc:
        validate_pdf(_pdf_file(big))
    assert "volumineux" in str(exc.value).lower()


# --- S2 : authentification obligatoire ---

@pytest.fixture()
def client():
    app = create_app("development")
    app.config.update(TESTING=True)
    return app.test_client()


def test_users_requires_authentication(client):
    response = client.get("/api/users/")
    assert response.status_code == 401
    assert response.get_json()["success"] is False


def test_classrooms_requires_authentication(client):
    response = client.get("/api/classrooms/")
    assert response.status_code == 401


def test_export_requires_authentication(client):
    response = client.get(
        "/api/exams/00000000-0000-0000-0000-000000000000/export.csv"
    )
    assert response.status_code == 401