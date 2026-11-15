from datetime import datetime
from app.config.database import db


class Verification(db.Model):
    __tablename__ = 'verification'
    
    id = db.Column(db.String, primary_key=True)
    identifier = db.Column(db.String, nullable=False, index=True)
    value = db.Column(db.String, nullable=False)
    expires_at = db.Column('expiresAt', db.DateTime, nullable=False)
    created_at = db.Column('createdAt', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updatedAt', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
