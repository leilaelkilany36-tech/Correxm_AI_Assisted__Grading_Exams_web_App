import uuid
import io
import csv
from datetime import datetime
from app.models.classroom import Classroom, Major
from app.models.user import User, Role
from app.config.database import db
from app.models.classroom import ClassroomStudent
from app.models.submission import Submission, GradingStatus
from app.models.exam import Exam
from sqlalchemy import func
import secrets


class ClassroomService:
    """Service class for classroom-related operations"""

    @staticmethod
    def get_classrooms(
        instructor_id=None, major=None, academic_year=None, limit=100, offset=0
    ):
        """
        Get classrooms with optional filters

        Args:
            instructor_id: Filter by instructor
            major: Filter by major
            academic_year: Filter by academic year
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of classrooms as dictionaries
        """
        query = Classroom.query

        # Apply filters
        if instructor_id:
            query = query.filter_by(instructor_id=instructor_id)

        if major:
            try:
                major_enum = Major[major]
                query = query.filter_by(major=major_enum)
            except KeyError:
                # Invalid major, return empty list
                return []

        if academic_year:
            query = query.filter_by(academic_year=academic_year)

        # Order by name
        query = query.order_by(Classroom.name.asc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        classrooms = query.all()
        return [classroom.to_dict(include_relations=True) for classroom in classrooms]

    @staticmethod
    def get_classroom_by_id(classroom_id):
        """
        Get a classroom by ID

        Args:
            classroom_id: The classroom ID

        Returns:
            Classroom as dictionary or None if not found
        """
        classroom = Classroom.query.get(classroom_id)
        return classroom.to_dict(include_relations=True) if classroom else None

    @staticmethod
    def create_classroom(
        name, academic_year, instructor_id, description=None, major=None
    ):
        """
        Create a new classroom

        Args:
            name: Classroom name
            academic_year: Academic year (e.g., "2025-2026")
            instructor_id: ID of the instructor
            description: Optional description
            major: Optional major (IL, SDBDIA, SITCN, MGSI)

        Returns:
            Created classroom as dictionary

        Raises:
            ValueError: If instructor not found or is not a teacher
        """
        # Validate instructor exists and is a teacher
        instructor = User.query.get(instructor_id)
        if not instructor:
            raise ValueError(f"Instructor with ID {instructor_id} not found")

        if instructor.role != Role.teacher:
            raise ValueError(f"User {instructor_id} is not a teacher")

        # Convert major string to enum if provided
        major_enum = None
        if major:
            try:
                major_enum = Major[major]
            except KeyError:
                raise ValueError(
                    f"Invalid major: {major}. Valid options are: IL, SDBDIA, SITCN, MGSI"
                )

        # Create classroom
        classroom = Classroom(
            id=str(uuid.uuid4()),
            name=name,
            description=description,
            major=major_enum,
            academic_year=academic_year,
            instructor_id=instructor_id,
        )

        db.session.add(classroom)
        db.session.commit()

        return classroom.to_dict(include_relations=True)

    @staticmethod
    def update_classroom(classroom_id, **kwargs):
        """
        Update a classroom

        Args:
            classroom_id: The classroom ID
            **kwargs: Fields to update

        Returns:
            Updated classroom as dictionary or None if not found
        """
        classroom = Classroom.query.get(classroom_id)
        if not classroom:
            return None

        # Update allowed fields
        allowed_fields = ["name", "description", "academic_year", "instructor_id"]
        for field in allowed_fields:
            if field in kwargs:
                setattr(classroom, field, kwargs[field])

        # Handle major separately (enum conversion)
        if "major" in kwargs:
            try:
                classroom.major = Major[kwargs["major"]]
            except KeyError:
                raise ValueError(f'Invalid major: {kwargs["major"]}')

        db.session.commit()
        return classroom.to_dict(include_relations=True)

    @staticmethod
    def delete_classroom(classroom_id):
        """
        Delete a classroom

        Args:
            classroom_id: The classroom ID

        Returns:
            True if deleted, False if not found
        """
        classroom = Classroom.query.get(classroom_id)
        if not classroom:
            return False

        db.session.delete(classroom)
        db.session.commit()
        return True

    @staticmethod
    def get_classroom_students(classroom_id):
        """
        Get all students enrolled in a classroom

        Args:
            classroom_id: The classroom ID

        Returns:
            List of students with their stats
        """

        enrollments = ClassroomStudent.query.filter_by(classroom_id=classroom_id).all()

        students_data = []
        for enrollment in enrollments:
            student = enrollment.student

            # Get submissions count for this student in this classroom's exams
            submissions_count = (
                Submission.query.join(Exam)
                .filter(
                    Submission.student_id == student.id,
                    Exam.classroom_id == classroom_id,
                )
                .count()
            )

            # Get average score
            avg_score = (
                db.session.query(func.avg(Submission.total_score))
                .join(Exam)
                .filter(
                    Submission.student_id == student.id,
                    Exam.classroom_id == classroom_id,
                    Submission.status == GradingStatus.PUBLISHED,
                    Submission.total_score.isnot(None),
                )
                .scalar()
                or 0
            )

            student_dict = student.to_dict()
            student_dict.update(
                {
                    "enrolledAt": enrollment.created_at.isoformat(),
                    "examNumber": enrollment.exam_number,
                    "submissionsCount": submissions_count,
                    "averageScore": round(float(avg_score), 2),
                }
            )
            students_data.append(student_dict)

        return students_data

    @staticmethod
    def get_classroom_exams(classroom_id):
        """
        Get all exams for a classroom

        Args:
            classroom_id: The classroom ID

        Returns:
            List of exams with their stats
        """
        from app.models.exam import Exam

        exams = Exam.query.filter_by(classroom_id=classroom_id).all()
        return [exam.to_dict(include_relations=True) for exam in exams]

    @staticmethod
    def enroll_student(
        classroom_id, exam_number, student_id=None, name=None, email=None
    ):
        """
        Enroll a student in a classroom.
        If student_id is provided, uses existing student.
        If name and email are provided, creates a new student if they don't exist.

        Args:
            classroom_id: The classroom ID
            exam_number: The student's exam number in this classroom
            student_id: Optional existing student ID
            name: Optional name for new student
            email: Optional email for new student

        Returns:
            Enrolled student data
        """
        from app.services.user_service import UserService

        # 1. Get or create the student
        student = None
        temporary_password = None

        if student_id:
            student = User.query.get(student_id)
            if not student:
                raise ValueError(f"Student with ID {student_id} not found")
        elif name and email:
            # Check if user already exists by email
            student = User.query.filter_by(email=email).first()
            if not student:
                # Generate a random password and show it to the teacher only once
                temporary_password = secrets.token_urlsafe(9)
                student_data = UserService.create_user(
                    name=name, email=email, password=temporary_password, role="student"
                )
                student = User.query.get(student_data["id"])
        else:
            raise ValueError("Either student_id or name and email must be provided")

        # 2. Check if already enrolled
        enrollment = ClassroomStudent.query.filter_by(
            classroom_id=classroom_id, student_id=student.id
        ).first()

        if enrollment:
            # Update exam number if it changed
            enrollment.exam_number = exam_number
            enrollment.updated_at = datetime.utcnow()
        else:
            # Check if exam number is already taken in this classroom
            existing_exam_num = ClassroomStudent.query.filter_by(
                classroom_id=classroom_id, exam_number=exam_number
            ).first()

            if existing_exam_num:
                raise ValueError(
                    f"Exam number {exam_number} is already assigned to another student in this classroom"
                )

            # Create new enrollment
            enrollment = ClassroomStudent(
                id=str(uuid.uuid4()),
                classroom_id=classroom_id,
                student_id=student.id,
                exam_number=exam_number,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
            db.session.add(enrollment)

        db.session.commit()

        # Return student data with enrollment info
        student_dict = student.to_dict()
        student_dict.update(
            {
                "enrolledAt": enrollment.created_at.isoformat(),
                "examNumber": enrollment.exam_number,
                "submissionsCount": 0,  # New enrollment
                "averageScore": 0,
            }
        )

        if temporary_password:
            student_dict["temporaryPassword"] = temporary_password

        return student_dict

    @staticmethod
    def unenroll_student(classroom_id, student_id):
        """
        Remove a student from a classroom

        Args:
            classroom_id: The classroom ID
            student_id: The student ID

        Returns:
            True if unenrolled, False if not found
        """
        enrollment = ClassroomStudent.query.filter_by(
            classroom_id=classroom_id, student_id=student_id
        ).first()

        if not enrollment:
            return False

        db.session.delete(enrollment)
        db.session.commit()
        return True

    @staticmethod
    def bulk_enroll_students(classroom_id, file):
        """
        Bulk enroll students from a CSV file

        Args:
            classroom_id: The classroom ID
            file: The CSV file object

        Returns:
            Dictionary with success/failed counts and errors
        """
        import csv
        import io

        results = {"success": 0, "failed": 0, "errors": []}

        try:
            # Read file content
            content = file.read().decode("UTF-8")
            stream = io.StringIO(content)
            reader = csv.DictReader(stream)

            for index, row in enumerate(reader):
                name = row.get("name")
                email = row.get("email")
                exam_number_str = row.get("exam_number")

                if not all([name, email, exam_number_str]):
                    results["failed"] += 1
                    results["errors"].append(
                        f"Row {index + 1}: Missing required fields (name, email, or exam_number)"
                    )
                    continue

                try:
                    exam_number = int(str(exam_number_str))
                except ValueError:
                    results["failed"] += 1
                    results["errors"].append(
                        f"Row {index + 1}: Invalid exam number {exam_number_str}"
                    )
                    continue

                try:
                    # Use the existing enroll_student logic which handles user creation/lookup
                    ClassroomService.enroll_student(
                        classroom_id=classroom_id,
                        exam_number=exam_number,
                        name=name,
                        email=email,
                    )
                    results["success"] += 1
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append(f"Row {index + 1}: {str(e)}")

            return results
        except Exception as e:
            raise e
