import io

import pytest
from openpyxl import load_workbook

from app import create_app
from app.utils.export import EXPORT_HEADERS, build_results_rows, build_results_xlsx


@pytest.fixture()
def client():
    app = create_app("development")
    app.config.update(TESTING=True)
    return app.test_client()


def test_export_xlsx_requires_authentication(client):
    response = client.get("/api/exams/00000000-0000-0000-0000-000000000000/export.xlsx")
    assert response.status_code == 401


def test_build_results_xlsx_content_and_formula_injection():
    rows = build_results_rows(
        20,
        [
            {"studentName": "=CMD()", "studentEmail": "a@b.ma", "status": "GRADED",
             "totalScore": 15.5, "confidence": 0.9, "createdAt": "2026-11-22"},
            {"studentName": "Sara", "studentEmail": "s@b.ma", "status": "PENDING_PROCESSING"},
        ],
    )
    sheet = load_workbook(io.BytesIO(build_results_xlsx(rows))).active
    assert [c.value for c in sheet[1]] == EXPORT_HEADERS
    assert sheet["A2"].value == "'=CMD()"  # formule neutralisee
    assert sheet["D2"].value == 15.5  # note numerique, pas du texte
    assert sheet["E2"].value == 20
    assert sheet["D3"].value is None