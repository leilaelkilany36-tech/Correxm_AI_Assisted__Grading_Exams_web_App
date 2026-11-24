"""Export des resultats d'un examen en .xlsx."""
import io

EXPORT_HEADERS = [
    "Etudiant",
    "Email",
    "Statut",
    "Note",
    "Note maximale",
    "Confiance",
    "Depose le",
]


def build_results_rows(exam_total_score, submissions):
    rows = []
    for submission in submissions:
        total = submission.get("totalScore")
        confidence = submission.get("confidence")
        rows.append(
            [
                submission.get("studentName") or "",
                submission.get("studentEmail") or "",
                submission.get("status") or "",
                total if total is not None else "",
                exam_total_score,
                confidence if confidence is not None else "",
                submission.get("createdAt") or "",
            ]
        )
    return rows


def _safe_cell(value):
    """Neutralise l'injection de formules Excel (=, +, -, @ en debut de texte)."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def build_results_xlsx(rows):
    """Retourne le contenu d'un classeur .xlsx (octets)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Resultats"
    sheet.append(EXPORT_HEADERS)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append([_safe_cell(v) for v in row])
    for column in sheet.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
        sheet.column_dimensions[column[0].column_letter].width = min(max(width + 2, 10), 50)
    sheet.freeze_panes = "A2"

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()