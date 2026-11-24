import re
import unittest
from pathlib import Path

from app.models.classroom import Major
from app.models.submission import GradingStatus

# backend/tests/ -> backend/ -> racine du projet
SCHEMA_PRISMA = (
    Path(__file__).resolve().parents[2] / "frontend" / "prisma" / "schema.prisma"
)


def valeurs_enum_prisma(nom_enum: str) -> set[str]:
    """Lit schema.prisma et retourne les valeurs de l'enum demandé."""
    contenu = SCHEMA_PRISMA.read_text(encoding="utf-8", errors="replace")
    bloc = re.search(rf"enum\s+{nom_enum}\s*\{{(.*?)\}}", contenu, re.DOTALL)
    if bloc is None:
        raise AssertionError(f"Enum {nom_enum} introuvable dans schema.prisma")

    valeurs = set()
    for ligne in bloc.group(1).splitlines():
        ligne = ligne.split("//")[0].strip()
        if ligne:
            valeurs.add(ligne.split()[0])
    return valeurs


class SchemaContractTests(unittest.TestCase):
    """Prisma est la source de vérité : SQLAlchemy doit rester son miroir."""

    def test_schema_prisma_existe(self):
        self.assertTrue(SCHEMA_PRISMA.exists(), f"Fichier absent : {SCHEMA_PRISMA}")

    def test_grading_status_identique(self):
        prisma = valeurs_enum_prisma("GradingStatus")
        sqlalchemy = {statut.value for statut in GradingStatus}
        self.assertEqual(
            prisma,
            sqlalchemy,
            f"Écart GradingStatus. Seulement Prisma : {prisma - sqlalchemy}. "
            f"Seulement SQLAlchemy : {sqlalchemy - prisma}.",
        )

    def test_major_identique(self):
        prisma = valeurs_enum_prisma("Major")
        sqlalchemy = {filiere.value for filiere in Major}
        self.assertEqual(
            prisma,
            sqlalchemy,
            f"Écart Major. Seulement Prisma : {prisma - sqlalchemy}. "
            f"Seulement SQLAlchemy : {sqlalchemy - prisma}.",
        )


if __name__ == "__main__":
    unittest.main()
    