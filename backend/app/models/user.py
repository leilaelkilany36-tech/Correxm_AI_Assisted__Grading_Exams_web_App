import enum
from datetime import datetime
from app.config.database import db


class Role(enum.Enum):
    student = "student"
    teacher = "teacher"
    admin = "admin"


class User(db.Model):
    __tablename__ = 'user'
    
    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String, nullable=False)
    email = db.Column(db.String, unique=True, nullable=False, index=True)
    email_verified = db.Column('emailVerified', db.Boolean, default=False, nullable=False)
    image = db.Column(db.String, nullable=True)
    role = db.Column(db.Enum(Role), default=Role.student, nullable=False)
    created_at = db.Column('createdAt', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updatedAt', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    sessions = db.relationship('Session', back_populates='user', cascade='all, delete-orphan')
    accounts = db.relationship('Account', back_populates='user', cascade='all, delete-orphan')
    taught_classes = db.relationship('Classroom', back_populates='instructor', foreign_keys='Classroom.instructor_id')
    enrollments = db.relationship('ClassroomStudent', back_populates='student')
    submissions = db.relationship('Submission', back_populates='student')
    
    def to_dict(self, include_relations=False):
        """Convert user to dictionary"""
        data = {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'emailVerified': self.email_verified,
            'image': self.image,
            'role': self.role.value,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_relations:
            data['taughtClassesCount'] = len(self.taught_classes) if self.taught_classes else 0
            data['enrollmentsCount'] = len(self.enrollments) if self.enrollments else 0
        
        return data
