import enum
from datetime import datetime
from app.config.database import db


class Major(enum.Enum):
    IL = "IL"  # ingenierie logicielle
    SDBDIA = "SDBDIA"  # science des donnés big data ia
    SITCN = "SITCN"  # Sécurité IT et Confiance Numérique
    MGSI = "MGSI"  # Management et Gouvernance des Systèmes d'Information


class Classroom(db.Model):
    __tablename__ = 'Classroom'
    
    id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String, nullable=False)
    description = db.Column(db.String, nullable=True)
    major = db.Column(db.Enum(Major), nullable=True)
    academic_year = db.Column('academic_year', db.String, nullable=False)
    instructor_id = db.Column('instructor_id', db.String, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column('created_at', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updated_at', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    instructor = db.relationship('User', back_populates='taught_classes', foreign_keys=[instructor_id])
    students = db.relationship('ClassroomStudent', back_populates='classroom', cascade='all, delete-orphan')
    exams = db.relationship('Exam', back_populates='classroom', cascade='all, delete-orphan')
    
    def to_dict(self, include_relations=False):
        """Convert classroom to dictionary"""
        data = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'major': self.major.value if self.major else None,
            'academicYear': self.academic_year,
            'instructorId': self.instructor_id,
            'createdAt': self.created_at.isoformat(),
            'updatedAt': self.updated_at.isoformat(),
        }
        
        if include_relations:
            data['instructor'] = self.instructor.to_dict() if self.instructor else None
            data['studentsCount'] = len(self.students) if self.students else 0
            data['examsCount'] = len(self.exams) if self.exams else 0
        
        return data


class ClassroomStudent(db.Model):
    __tablename__ = 'classroom_students'
    
    id = db.Column(db.String, primary_key=True)
    student_id = db.Column('student_id', db.String, db.ForeignKey('user.id'), nullable=False)
    classroom_id = db.Column('classroom_id', db.String, db.ForeignKey('Classroom.id'), nullable=False)
    exam_number = db.Column('exam_number', db.Integer, nullable=False)
    created_at = db.Column('createdAt', db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column('updatedAt', db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    student = db.relationship('User', back_populates='enrollments')
    classroom = db.relationship('Classroom', back_populates='students')
    
    __table_args__ = (
        db.UniqueConstraint('classroom_id', 'student_id', name='_classroom_student_uc'),
        db.UniqueConstraint('classroom_id', 'exam_number', name='_classroom_exam_number_uc'),
    )
