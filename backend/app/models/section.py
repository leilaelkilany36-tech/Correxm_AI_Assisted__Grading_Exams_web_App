from app.config.database import db
from datetime import datetime
import enum


class SectionType(enum.Enum):
    qcm = "qcm"
    written = "written"
    mixed = "mixed"


class Section(db.Model):
    """Section model for grouping exam questions"""
    __tablename__ = 'sections'

    id = db.Column(db.String, primary_key=True)
    exam_id = db.Column('exam_id', db.String, db.ForeignKey('exams.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String, nullable=False)
    type = db.Column(db.Enum(SectionType), nullable=False)  # qcm, written, mixed
    order = db.Column(db.Integer, nullable=False)
    points = db.Column(db.Float, nullable=True)
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    exam = db.relationship('Exam', back_populates='sections')
    questions = db.relationship('Question', back_populates='section', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'examId': self.exam_id,
            'title': self.title,
            'type': self.type.value if isinstance(self.type, SectionType) else self.type,
            'order': self.order,
            'points': self.points,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }

