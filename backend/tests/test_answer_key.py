from types import SimpleNamespace as NS

from app.pipeline.answer_key import missing_answer_key


def _q(num, type_, options):
    """Fausse question : le type est un objet avec .value, comme l'énumération du projet."""
    return NS(question_number=num, question_type=NS(value=type_), options=options)


def test_qcm_sans_bonne_reponse_detecte():
    qs = [_q("1", "mcq", [{"id": "A", "isCorrect": False}, {"id": "B", "isCorrect": False}])]
    assert missing_answer_key(qs) == ["1"]


def test_qcm_avec_bonne_reponse_ok():
    qs = [_q("1", "mcq", [{"id": "A", "isCorrect": False}, {"id": "B", "isCorrect": True}])]
    assert missing_answer_key(qs) == []


def test_qcm_sans_options_detecte():
    assert missing_answer_key([_q("3", "mcq", None)]) == ["3"]


def test_qcm_refuse_is_correct_truthy_mais_non_booleen():
    qs = [_q("4", "mcq", [{"id": "A", "isCorrect": "true"}])]
    assert missing_answer_key(qs) == ["4"]


def test_qcm_refuse_option_correcte_sans_identifiant():
    qs = [_q("5", "mcq", [{"isCorrect": True}])]
    assert missing_answer_key(qs) == ["5"]


def test_question_ouverte_ignoree():
    assert missing_answer_key([_q("2", "open", None)]) == []


def test_plusieurs_questions_retourne_seulement_les_incompletes():
    qs = [
        _q("1", "mcq", [{"id": "A", "isCorrect": True}]),
        _q("2", "mcq", [{"id": "A", "isCorrect": False}]),
        _q("3", "open", None),
        _q("4", "mcq", []),
    ]
    assert missing_answer_key(qs) == ["2", "4"]