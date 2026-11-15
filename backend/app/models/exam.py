import enum
from datetime import datetime
from app.config.database import db


class ExamType(enum.Enum):
    qcm = "qcm"
    written = "written"


class Exam(db.Model):
    __tablename__ = "exams"

    id = db.Column(db.String, primary_key=True)
    title = db.Column(db.String, nullable=False)
    type = db.Column(db.Enum(ExamType), default=ExamType.written, nullable=False)
    classroom_id = db.Column(
        "classroom_id",
        db.String,
        db.ForeignKey("Classroom.id"),
        nullable=False,
        index=True,
    )
    total_score = db.Column("total_score", db.Integer, default=20, nullable=False)
    pdf_url = db.Column("pdf_url", db.String, nullable=True)
    exam_transcript = db.Column("exam_transcript", db.String, nullable=True)
    grading_criteria = db.Column("grading_criteria", db.Text, nullable=True)
    created_at = db.Column(
        "createdAt", db.DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at = db.Column(
        "updatedAt",
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    classroom = db.relationship("Classroom", back_populates="exams")
    sections = db.relationship(
        "Section", back_populates="exam", cascade="all, delete-orphan"
    )
    questions = db.relationship(
        "Question", back_populates="exam", cascade="all, delete-orphan"
    )
    submissions = db.relationship(
        "Submission", back_populates="exam", cascade="all, delete-orphan"
    )

    def to_dict(self, include_relations=False):
        """Convert exam to dictionary"""
        data = {
            "id": self.id,
            "title": self.title,
            "type": self.type.value,
            "classroomId": self.classroom_id,
            "totalScore": self.total_score,
            "pdfUrl": self.pdf_url,
            "examTranscript": self.exam_transcript,
            "gradingCriteria": self.grading_criteria,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
        }

        if include_relations:
            data["questionsCount"] = len(self.questions)
            data["sectionsCount"] = len(self.sections)
            data["submissionsCount"] = len(self.submissions)

        return data
