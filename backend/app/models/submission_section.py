from app.config.database import db
from datetime import datetime
import enum


class SectionType(enum.Enum):
    qcm = "qcm"
    written = "written"
    mixed = "mixed"


class SubmissionSection(db.Model):
    """Submission Section model - sections as they appear on student's sheet"""
    __tablename__ = 'submission_sections'

    id = db.Column(db.String, primary_key=True)
    submission_id = db.Column('submission_id', db.String, db.ForeignKey('submissions.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String, nullable=False)
    type = db.Column(db.Enum(SectionType), nullable=False)
    order = db.Column(db.Integer, nullable=False)
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    submission = db.relationship('Submission', back_populates='sections')
    questions = db.relationship('SubmissionQuestion', back_populates='section', cascade='all, delete-orphan')

    def to_dict(self, include_questions=True):
        data = {
            'id': self.id,
            'submissionId': self.submission_id,
            'title': self.title,
            'type': self.type.value if isinstance(self.type, SectionType) else self.type,
            'order': self.order,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_questions:
            # Child questions are already serialized inside their parent.
            data['questions'] = [
                q.to_dict(include_sub_questions=True)
                for q in self.questions
                if q.parent_question_id is None
            ]
        
        return data

