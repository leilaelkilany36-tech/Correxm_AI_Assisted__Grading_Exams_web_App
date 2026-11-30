import uuid
import os
import logging
from datetime import datetime
from app.models.submission import Submission, GradingStatus
from app.models.exam import Exam
from app.models.user import User
from app.config.database import db

logger = logging.getLogger(__name__)


class SubmissionQueueError(RuntimeError):
    """Raised when a saved submission cannot be sent to Celery."""


class SubmissionService:
    """Service class for submission-related operations"""

    @staticmethod
    def save_locally(file_data, filename):
        """Save a file locally and return the public URL"""
        upload_dir = os.path.join(os.getcwd(), "uploads", "submissions")
        if not os.path.exists(upload_dir):
            os.makedirs(upload_dir)

        file_ext = os.path.splitext(filename)[1]
        file_name = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(upload_dir, file_name)

        with open(file_path, "wb") as f:
            f.write(file_data)

        backend_url = os.getenv("SERVICE_URL_BACKEND", "http://localhost:5000").rstrip("/")
        return f"{backend_url}/uploads/submissions/{file_name}"

    @staticmethod
    def create_submission(exam_id, student_id, pdf_file):
        """
        Create a new submission for a student
        
        Args:
            exam_id: ID of the exam
            student_id: ID of the student
            pdf_file: File object to upload
            
        Returns:
            Created submission as dictionary
            
        Raises:
            ValueError: If exam or student not found
        """
        from app.tasks.submission_tasks import process_submission_ocr
        
        # Validate exam exists
        exam = Exam.query.get(exam_id)
        if not exam:
            raise ValueError(f"Exam with ID {exam_id} not found")
        
        # Validate student exists
        student = User.query.get(student_id)
        if not student:
            raise ValueError(f"Student with ID {student_id} not found")
        
        # Save PDF file
        file_url = SubmissionService.save_locally(
            pdf_file.read(),
            pdf_file.filename
        )
        
        # Count pages (for now, set to 1, will be updated by OCR task)
        page_count = 1
        
        # Create submission
        submission = Submission(
            id=str(uuid.uuid4()),
            exam_id=exam_id,
            student_id=student_id,
            file_url=file_url,
            page_count=page_count,
            status=GradingStatus.PENDING_PROCESSING
        )
        
        db.session.add(submission)
        db.session.commit()
        submission_id = submission.id
        
        # Enqueue OCR and grading task
        try:
            process_submission_ocr.delay(submission_id)
        except Exception as error:
            db.session.rollback()
            submission = Submission.query.get(submission_id)
            if submission is not None:
                submission.status = GradingStatus.FAILED
                db.session.commit()
            logger.exception("Could not enqueue submission %s", submission_id)
            raise SubmissionQueueError(
                "The submission was saved, but processing could not be queued. "
                "Check that Redis and the Celery worker are running."
            ) from error
        
        return submission.to_dict()

    @staticmethod
    def get_submission_by_id(submission_id, include_structure=True):
        """Get submission by ID with optional structure (sections and questions)"""
        submission = Submission.query.get(submission_id)
        if not submission:
            return None
        
        return submission.to_dict(include_structure=include_structure)

    @staticmethod
    def delete_submission(submission_id):
        """Delete a submission"""
        submission = Submission.query.get(submission_id)
        if not submission:
            return False
        
        db.session.delete(submission)
        db.session.commit()
        return True

