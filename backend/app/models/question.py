from app.config.database import db
from datetime import datetime
import enum


class QuestionType(enum.Enum):
    """Question type enum"""
    mcq = 'mcq'
    open = 'open'
    algorithm = 'algorithm'
    proof = 'proof'
    calculation = 'calculation'
    truefalse = 'truefalse'
    shortanswer = 'shortanswer'


class Question(db.Model):
    """Question model"""
    __tablename__ = 'questions'

    id = db.Column(db.String, primary_key=True)
    exam_id = db.Column('exam_id', db.String, db.ForeignKey('exams.id', ondelete='CASCADE'), nullable=False, index=True)
    section_id = db.Column('section_id', db.String, db.ForeignKey('sections.id', ondelete='SET NULL'), nullable=True, index=True)
    parent_question_id = db.Column('parent_question_id', db.String, db.ForeignKey('questions.id', ondelete='CASCADE'), nullable=True, index=True)
    
    question_number = db.Column('question_number', db.String, nullable=False)
    order = db.Column(db.Integer, nullable=False)
    text = db.Column(db.Text, nullable=False)
    question_type = db.Column('question_type', db.Enum(QuestionType), default=QuestionType.open, nullable=False)
    points = db.Column(db.Float, default=1.0, nullable=False)
    options = db.Column(db.JSON, nullable=True)  # For MCQ: [{id, text, isCorrect}]
    expected_answer = db.Column('expected_answer', db.Text, nullable=True)
    
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    exam = db.relationship('Exam', back_populates='questions')
    section = db.relationship('Section', back_populates='questions')
    parent_question = db.relationship('Question', remote_side=[id], backref='sub_questions')

    def to_dict(self, include_sub_questions=False):
        data = {
            'id': self.id,
            'sectionId': self.section_id,
            'questionNumber': self.question_number,
            'order': self.order,
            'text': self.text,
            'type': self.question_type.value if isinstance(self.question_type, QuestionType) else self.question_type,
            'points': self.points,
            'options': self.options,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        # Only include parent_question_id if this is a sub-question
        if self.parent_question_id:
            data['parentQuestionId'] = self.parent_question_id
        
        if include_sub_questions and hasattr(self, 'sub_questions') and self.sub_questions:
            data['subQuestions'] = [sq.to_dict(include_sub_questions=True) for sq in self.sub_questions]
        
        return data

