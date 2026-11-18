import uuid
import os
from datetime import datetime
from app.models.exam import Exam, ExamType
from app.models.classroom import Classroom
from app.config.database import db


class ExamService:
    """Service class for exam-related operations"""

    @staticmethod
    def save_locally(file_data, filename):
        """Save a file locally and return the public URL"""
        upload_dir = os.path.join(os.getcwd(), "uploads")
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        file_ext = os.path.splitext(filename)[1]
        file_name = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(upload_dir, file_name)

        with open(file_path, "wb") as f:
            f.write(file_data)

        backend_url = os.getenv("SERVICE_URL_BACKEND", "http://localhost:5000").rstrip("/")
        return f"{backend_url}/uploads/{file_name}"

    @staticmethod
    def create_exam(
        classroom_id,
        title,
        exam_type,
        grading_criteria=None,
        total_score=20,
        exam_transcript=None,
        pdf_file=None,
    ):
        """
        Create a new exam for a classroom

        Args:
            classroom_id: ID of the classroom
            title: Exam title
            exam_type: Type of exam (qcm or written)
            grading_criteria: Grading instructions
            total_score: Maximum score (default 20)
            exam_transcript: Optional transcription
            pdf_file: Optional file object to upload

        Returns:
            Created exam as dictionary

        Raises:
            ValueError: If classroom not found
        """
        from app.tasks.ocr_tasks import process_exam_ocr

        # Validate classroom exists
        classroom = Classroom.query.get(classroom_id)
        if not classroom:
            raise ValueError(f"Classroom with ID {classroom_id} not found")

        pdf_url = None
        if pdf_file:
            pdf_url = ExamService.save_locally(
                pdf_file.read(), 
                pdf_file.filename
            )

        # Create exam
        exam = Exam(
            id=str(uuid.uuid4()),
            title=title,
            type=ExamType[exam_type] if isinstance(exam_type, str) else exam_type,
            classroom_id=classroom_id,
            total_score=total_score,
            grading_criteria=grading_criteria,
            exam_transcript=exam_transcript,
            pdf_url=pdf_url,
        )

        db.session.add(exam)
        db.session.commit()

        # Enqueue OCR task if PDF was uploaded
        if pdf_url:
            print(f"[DEBUG] Queueing OCR task for exam {exam.id}")
            print(f"[DEBUG] Task name: {process_exam_ocr.name}")
            result = process_exam_ocr.delay(exam.id)
            print(f"[DEBUG] Task queued with ID: {result.id}")
            print(f"[DEBUG] Task state: {result.state}")

        return exam.to_dict()

    @staticmethod
    def get_exam_by_id(exam_id, include_structure=False):
        """Get exam by ID with optional structure (sections/questions)"""
        exam = Exam.query.get(exam_id)
        if not exam:
            return None
            
        exam_data = exam.to_dict(include_relations=True)
        
        if include_structure:
            from app.models.section import Section
            from app.models.question import Question
            
            # Get sections with questions
            sections = Section.query.filter_by(exam_id=exam_id).order_by(Section.order).all()
            exam_data['sections'] = []
            
            for section in sections:
                section_data = section.to_dict()
                
                # Get questions for this section (only top-level, not sub-questions)
                questions = Question.query.filter_by(
                    section_id=section.id,
                    parent_question_id=None
                ).order_by(Question.order).all()
                
                section_data['questions'] = [q.to_dict(include_sub_questions=True) for q in questions]
                exam_data['sections'].append(section_data)
            
            # Note: All questions should be within sections now
            # Legacy support for orphan questions (questions without sections)
            # This shouldn't happen with the new OCR task that creates sections
            from sqlalchemy import and_
            orphan_questions = Question.query.filter(
                and_(
                    Question.exam_id == exam_id,
                    Question.section_id.is_(None),
                    Question.parent_question_id.is_(None)
                )
            ).order_by(Question.order).all()
            
            if orphan_questions:
                exam_data['orphanQuestions'] = [q.to_dict(include_sub_questions=True) for q in orphan_questions]
        
        return exam_data

    @staticmethod
    def delete_exam(exam_id):
        """Delete an exam"""
        exam = Exam.query.get(exam_id)
        if not exam:
            return False

        db.session.delete(exam)
        db.session.commit()
        return True

    @staticmethod
    def get_exam_submissions(exam_id):
        """Get all submissions for an exam"""
        from app.models.submission import Submission
        submissions = Submission.query.filter_by(exam_id=exam_id).all()
        
        result = []
        for sub in submissions:
            sub_data = {
                "id": sub.id,
                "studentId": sub.student_id,
                "studentName": sub.student.name,
                "studentEmail": sub.student.email,
                "status": sub.status.value,
                "totalScore": sub.total_score,
                "confidence": sub.confidence,
                "createdAt": sub.created_at.isoformat(),
                "updatedAt": sub.updated_at.isoformat(),
            }
            result.append(sub_data)
            
        return result

    @staticmethod
    def update_question(exam_id, question_id, data):
        """
        Update a question's properties (e.g., set correct answers for MCQ)
        
        Args:
            exam_id: ID of the exam
            question_id: ID of the question
            data: Dictionary with fields to update (options, text, points, etc.)
            
        Returns:
            Updated question as dictionary
        """
        from app.models.question import Question
        from app.models.question import QuestionType
        from app.pipeline.answer_key import has_valid_answer_key
        
        # Verify question belongs to this exam
        question = Question.query.filter_by(id=question_id, exam_id=exam_id).first()
        if not question:
            return None

        updated_type = question.question_type
        if 'questionType' in data:
            try:
                updated_type = QuestionType[data['questionType']]
            except (KeyError, TypeError):
                raise ValueError(f"Invalid question type: {data['questionType']}")

        updated_options = data.get('options', question.options)
        if updated_type == QuestionType.mcq and (
            'options' in data or 'questionType' in data
        ):
            if not has_valid_answer_key(updated_options):
                raise ValueError(
                    "A QCM question must have at least one explicitly selected correct option."
                )
        
        # Update allowed fields
        if 'options' in data:
            question.options = updated_options
        if 'text' in data:
            question.text = data['text']
        if 'points' in data:
            question.points = float(data['points'])
        if 'expectedAnswer' in data:
            question.expected_answer = data['expectedAnswer']
        if 'questionType' in data:
            question.question_type = updated_type
        
        question.updated_at = datetime.utcnow()
        db.session.commit()
        
        return question.to_dict()
