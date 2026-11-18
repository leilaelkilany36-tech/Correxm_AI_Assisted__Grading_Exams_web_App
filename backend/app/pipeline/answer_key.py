"""Contrôle du corrigé : un QCM sans bonne réponse marquée ne doit pas être noté."""


def _type_of(question):
    """Retourne le type de la question en minuscules (énumération ou texte simple)."""
    value = getattr(question.question_type, "value", question.question_type)
    return str(value).lower()


def has_valid_answer_key(options):
    """Return whether an MCQ has a correct option with a usable identifier."""
    return isinstance(options, list) and any(
        isinstance(option, dict)
        and option.get("isCorrect") is True
        and isinstance(option.get("id"), str)
        and option["id"].strip()
        for option in options
    )


def missing_answer_key(questions):
    """Return MCQ numbers whose answer key has no valid explicitly correct option."""
    missing = []
    for question in questions:
        if _type_of(question) != "mcq":
            continue
        if not has_valid_answer_key(question.options):
            missing.append(question.question_number)
    return missing