"""Enregistrement des actions sensibles dans le journal d'audit (defaut C2).

Regles :
  - appeler `log_action` APRES la reussite de l'action, jamais avant ;
  - ne jamais mettre de mot de passe, de jeton ni d'e-mail dans `details` :
    l'identifiant de l'utilisateur suffit ;
  - un echec du journal ne doit jamais faire echouer la requete : l'erreur est
    ecrite dans les logs de l'application et la requete continue.
"""

import logging

from app.config.database import db
from app.models.audit_log import AuditLog

logger = logging.getLogger(__name__)


def log_action(user, action, entity_type=None, entity_id=None, details=None):
    try:
        db.session.add(
            AuditLog(
                user_id=(user or {}).get("id"),
                action=action,
                entity_type=entity_type,
                entity_id=str(entity_id) if entity_id is not None else None,
                details=details,
            )
        )
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception("Journal d'audit : echec d'enregistrement de %s", action)
