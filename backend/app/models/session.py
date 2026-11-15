from datetime import datetime
from app.config.database import db


class Session(db.Model):
    __tablename__ = 'session'
    
    id = db.Column(db.String, primary_key=True)
    expires_at = db.Column('expiresAt', db.DateTime, nullable=False)
    token = db.Column(db.String, unique=True, nullable=False, index=True)
    created_at = db.Column('createdAt', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updatedAt', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    ip_address = db.Column('ipAddress', db.String, nullable=True)
    user_agent = db.Column('userAgent', db.String, nullable=True)
    user_id = db.Column('userId', db.String, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Relationships
    user = db.relationship('User', back_populates='sessions')
