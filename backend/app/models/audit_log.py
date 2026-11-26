import uuid
from datetime import datetime

from app.config.database import db


class AuditLog(db.Model):
    """Journal d'audit (table `audit_log`, creee par le schema Prisma).

    Pas de cle etrangere vers `user` : le journal doit survivre a la
    suppression d'un compte.
    """

    __tablename__ = "audit_log"

    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column("userId", db.String, nullable=True, index=True)
    action = db.Column(db.String, nullable=False, index=True)
    entity_type = db.Column("entityType", db.String, nullable=True)
    entity_id = db.Column("entityId", db.String, nullable=True)
    details = db.Column(db.JSON, nullable=True)
    created_at = db.Column(
        "createdAt", db.DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "userId": self.user_id,
            "action": self.action,
            "entityType": self.entity_type,
            "entityId": self.entity_id,
            "details": self.details,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
        }
