import enum
from datetime import datetime
from app.config.database import db


class GradingStatus(enum.Enum):
    PENDING_PROCESSING = "PENDING_PROCESSING"
    PROCESSING = "PROCESSING"
    TRANSCRIPTION_A_VERIFIER = "TRANSCRIPTION_A_VERIFIER"
    NEEDS_MANUAL_REVIEW = "NEEDS_MANUAL_REVIEW"
    FAILED = "FAILED"
    GRADED = "GRADED"
    PUBLISHED = "PUBLISHED"


class Submission(db.Model):
    __tablename__ = 'submissions'
    
    id = db.Column(db.String, primary_key=True)
    exam_id = db.Column('exam_id', db.String, db.ForeignKey('exams.id'), nullable=False, index=True)
    student_id = db.Column('student_id', db.String, db.ForeignKey('user.id'), nullable=False, index=True)
    file_url = db.Column('file_url', db.String, nullable=False)
    page_count = db.Column('page_count', db.Integer, nullable=False)
    submission_transcript = db.Column('submission_transcript', db.Text, nullable=True)
    status = db.Column(db.Enum(GradingStatus), default=GradingStatus.PENDING_PROCESSING, nullable=False)
    confidence = db.Column(db.Float, nullable=True)
    total_score = db.Column('total_score', db.Float, nullable=True)
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    student = db.relationship('User', back_populates='submissions')
    exam = db.relationship('Exam', back_populates='submissions')
    sections = db.relationship('SubmissionSection', back_populates='submission', cascade='all, delete-orphan')
    
    def to_dict(self, include_structure=False):
        data = {
            'id': self.id,
            'examId': self.exam_id,
            'studentId': self.student_id,
            'studentName': self.student.name if self.student else None,
            'studentEmail': self.student.email if self.student else None,
            'fileUrl': self.file_url,
            'pageCount': self.page_count,
            'submissionTranscript': self.submission_transcript,
            'status': self.status.value,
            'confidence': self.confidence,
            'totalScore': self.total_score,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_structure:
            data['sections'] = [section.to_dict(include_questions=True) for section in self.sections]
        
        return data
