from flask import Blueprint, jsonify
from app.utils.auth import require_auth
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from app.config.database import db
from app.models.user import User
from app.models.classroom import Classroom, ClassroomStudent
from app.models.exam import Exam
from app.models.submission import Submission, GradingStatus

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")

@dashboard_bp.route("/stats", methods=["GET"])
@require_auth
def get_dashboard_stats(current_user):
    """Get dashboard statistics for the current user"""
    user_id = current_user["id"]
    user_role = current_user.get("role", "student")
    
    stats = {}
    
    if user_role == "teacher":
        # Teacher stats
        classrooms_count = Classroom.query.filter_by(instructor_id=user_id).count()
        
        # Get exams from teacher's classrooms
        classroom_ids = [c.id for c in Classroom.query.filter_by(instructor_id=user_id).all()]
        exams_count = Exam.query.filter(Exam.classroom_id.in_(classroom_ids)).count() if classroom_ids else 0
        
        # Get submissions needing review
        pending_submissions = Submission.query.join(Exam).filter(
            Exam.classroom_id.in_(classroom_ids),
            Submission.status == GradingStatus.NEEDS_MANUAL_REVIEW
        ).count() if classroom_ids else 0
        
        # Get total students across all classrooms
        total_students = db.session.query(func.count(func.distinct(ClassroomStudent.student_id))).filter(
            ClassroomStudent.classroom_id.in_(classroom_ids)
        ).scalar() if classroom_ids else 0
        
        stats = {
            "classrooms": classrooms_count,
            "exams": exams_count,
            "pendingReviews": pending_submissions,
            "students": total_students
        }
        
    else:
        # Student stats
        classrooms_count = db.session.query(func.count(ClassroomStudent.classroom_id)).filter(
            ClassroomStudent.student_id == user_id
        ).scalar() or 0
        
        submissions_count = Submission.query.filter_by(student_id=user_id).count()
        
        # Get graded submissions
        graded_count = Submission.query.filter_by(
            student_id=user_id,
            status=GradingStatus.PUBLISHED
        ).count()
        
        # Calculate average score
        avg_score = db.session.query(func.avg(Submission.total_score)).filter(
            Submission.student_id == user_id,
            Submission.status == GradingStatus.PUBLISHED,
            Submission.total_score.isnot(None)
        ).scalar() or 0
        
        stats = {
            "classrooms": classrooms_count,
            "submissions": submissions_count,
            "graded": graded_count,
            "averageScore": round(float(avg_score), 2)
        }
    
    return jsonify({"success": True, "data": stats})

@dashboard_bp.route("/recent-activity", methods=["GET"])
@require_auth
def get_recent_activity(current_user):
    """Get recent activity for the current user"""
    user_id = current_user["id"]
    user_role = current_user.get("role", "student")
    
    activities = []
    
    if user_role == "teacher":
        # Get recent submissions from teacher's classrooms
        classroom_ids = [c.id for c in Classroom.query.filter_by(instructor_id=user_id).all()]
        
        if classroom_ids:
            recent_submissions = Submission.query.join(Exam).join(User, Submission.student_id == User.id).filter(
                Exam.classroom_id.in_(classroom_ids)
            ).order_by(desc(Submission.created_at)).limit(10).all()
            
            for sub in recent_submissions:
                activities.append({
                    "id": sub.id,
                    "type": "submission",
                    "title": f"{sub.student.name} submitted {sub.exam.title}",
                    "description": f"Status: {sub.status.value}",
                    "timestamp": sub.created_at.isoformat(),
                    "status": sub.status.value,
                    "link": f"/dashboard/submissions/{sub.id}"
                })
        
        # Get recently created exams
        recent_exams = Exam.query.filter(
            Exam.classroom_id.in_(classroom_ids)
        ).order_by(desc(Exam.created_at)).limit(5).all() if classroom_ids else []
        
        for exam in recent_exams:
            activities.append({
                "id": exam.id,
                "type": "exam",
                "title": f"Created exam: {exam.title}",
                "description": f"Classroom: {exam.classroom.name}",
                "timestamp": exam.created_at.isoformat(),
                "status": "created",
                "link": f"/dashboard/classrooms/{exam.classroom_id}/exams/{exam.id}"
            })
    
    else:
        # Get student's recent submissions
        recent_submissions = Submission.query.filter_by(
            student_id=user_id
        ).order_by(desc(Submission.created_at)).limit(10).all()
        
        for sub in recent_submissions:
            activities.append({
                "id": sub.id,
                "type": "submission",
                "title": f"Submitted {sub.exam.title}",
                "description": (
                    f"Score: {sub.total_score}"
                    if sub.status == GradingStatus.PUBLISHED and sub.total_score is not None
                    else "Results pending publication"
                ),
                "timestamp": sub.created_at.isoformat(),
                "status": sub.status.value if sub.status == GradingStatus.PUBLISHED else "PENDING_PUBLICATION",
                "link": f"/dashboard/submissions/{sub.id}"
            })
    
    # Sort by timestamp descending
    activities.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return jsonify({"success": True, "data": activities[:15]})

@dashboard_bp.route("/recent-exams", methods=["GET"])
@require_auth
def get_recent_exams(current_user):
    """Get recent exams for the current user"""
    user_id = current_user["id"]
    user_role = current_user.get("role", "student")
    
    if user_role == "teacher":
        # Get teacher's classrooms
        classroom_ids = [c.id for c in Classroom.query.filter_by(instructor_id=user_id).all()]
        
        recent_exams = Exam.query.filter(
            Exam.classroom_id.in_(classroom_ids)
        ).order_by(desc(Exam.created_at)).limit(6).all() if classroom_ids else []
        
    else:
        # Get exams from student's classrooms
        classroom_ids = db.session.query(ClassroomStudent.classroom_id).filter(
            ClassroomStudent.student_id == user_id
        ).all()
        classroom_ids = [c[0] for c in classroom_ids]
        
        recent_exams = Exam.query.filter(
            Exam.classroom_id.in_(classroom_ids)
        ).order_by(desc(Exam.created_at)).limit(6).all() if classroom_ids else []
    
    exams_data = []
    for exam in recent_exams:
        exam_dict = exam.to_dict()
        
        # Add submission info if student
        if user_role == "student":
            submission = Submission.query.filter_by(
                exam_id=exam.id,
                student_id=user_id
            ).first()
            exam_dict["hasSubmission"] = submission is not None
            exam_dict["submissionStatus"] = submission.status.value if submission else None
        
        exams_data.append(exam_dict)
    
    return jsonify({"success": True, "data": exams_data})
