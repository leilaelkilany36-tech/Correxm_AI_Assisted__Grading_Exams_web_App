from datetime import datetime
from app.config.database import db


class Account(db.Model):
    __tablename__ = 'account'
    
    id = db.Column(db.String, primary_key=True)
    account_id = db.Column('accountId', db.String, nullable=False)
    provider_id = db.Column('providerId', db.String, nullable=False)
    user_id = db.Column('userId', db.String, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False, index=True)
    access_token = db.Column('accessToken', db.String, nullable=True)
    refresh_token = db.Column('refreshToken', db.String, nullable=True)
    id_token = db.Column('idToken', db.String, nullable=True)
    access_token_expires_at = db.Column('accessTokenExpiresAt', db.DateTime, nullable=True)
    refresh_token_expires_at = db.Column('refreshTokenExpiresAt', db.DateTime, nullable=True)
    scope = db.Column(db.String, nullable=True)
    password = db.Column(db.String, nullable=True)
    created_at = db.Column('createdAt', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updatedAt', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = db.relationship('User', back_populates='accounts')
