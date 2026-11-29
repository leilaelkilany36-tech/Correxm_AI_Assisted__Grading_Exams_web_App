from app.config.database import db
from datetime import datetime
import enum


class QuestionType(enum.Enum):
    mcq = 'mcq'
    open = 'open'
    algorithm = 'algorithm'
    proof = 'proof'
    calculation = 'calculation'
    truefalse = 'truefalse'
    shortanswer = 'shortanswer'


class SubmissionQuestion(db.Model):
    """Submission Question model - questions AND answers from student's sheet"""
    __tablename__ = 'submission_questions'

    id = db.Column(db.String, primary_key=True)
    section_id = db.Column('section_id', db.String, db.ForeignKey('submission_sections.id', ondelete='CASCADE'), nullable=False, index=True)
    parent_question_id = db.Column('parent_question_id', db.String, db.ForeignKey('submission_questions.id', ondelete='CASCADE'), nullable=True, index=True)
    
    question_number = db.Column('question_number', db.String, nullable=False)
    order = db.Column(db.Integer, nullable=False)
    question_text = db.Column('question_text', db.Text, nullable=True)  # Question text as on student sheet
    question_type = db.Column('question_type', db.Enum(QuestionType), nullable=False)
    options = db.Column(db.JSON, nullable=True)  # MCQ options if visible
    
    # STUDENT'S ANSWER
    student_answer = db.Column('student_answer', db.Text, nullable=True)
    is_answered = db.Column('is_answered', db.Boolean, default=False, nullable=False)
    
    # GRADING RESULTS
    score = db.Column(db.Float, nullable=True)
    feedback = db.Column(db.Text, nullable=True)
    is_correct = db.Column('is_correct', db.Boolean, nullable=True)
    
    # Optional: Reference to original exam question
    exam_question_id = db.Column('exam_question_id', db.String, nullable=True, index=True)
    
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    section = db.relationship('SubmissionSection', back_populates='questions')
    parent_question = db.relationship('SubmissionQuestion', remote_side=[id], back_populates='sub_questions')
    sub_questions = db.relationship('SubmissionQuestion', back_populates='parent_question', cascade='all, delete-orphan')

    def to_dict(self, include_sub_questions=False):
        data = {
            'id': self.id,
            'sectionId': self.section_id,
            'parentQuestionId': self.parent_question_id,
            'questionNumber': self.question_number,
            'order': self.order,
            'questionText': self.question_text,
            'questionType': self.question_type.value if isinstance(self.question_type, QuestionType) else self.question_type,
            'options': self.options,
            'studentAnswer': self.student_answer,
            'isAnswered': self.is_answered,
            'score': self.score,
            'feedback': self.feedback,
            'isCorrect': self.is_correct,
            'examQuestionId': self.exam_question_id,
            'maxPoints': self._exam_question_points(),
            'createdAt': self.created_at.isoformat() if self.created_at else None,
            'updatedAt': self.updated_at.isoformat() if self.updated_at else None,
        }
        
        if include_sub_questions and self.sub_questions:
            data['subQuestions'] = [q.to_dict(include_sub_questions=True) for q in self.sub_questions]
        
        return data

    def _exam_question_points(self):
        if not self.exam_question_id:
            return None
        from app.models.question import Question

        exam_question = db.session.get(Question, self.exam_question_id)
        return float(exam_question.points) if exam_question else None

