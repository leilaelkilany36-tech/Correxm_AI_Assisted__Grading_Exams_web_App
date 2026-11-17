from flask import Blueprint, request, jsonify
from app.services.exam_service import ExamService
from app.utils.helpers import validate_pdf
from app.utils.helpers import internal_error

exams_bp = Blueprint("exams", __name__, url_prefix="/api/exams")

@exams_bp.route("/", methods=["POST"])
def create_exam():
    """Create a new exam"""
    # Handle both JSON and Form Data
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form.to_dict()
    
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
        
    required_fields = ["classroom_id", "title", "type"]
    for field in required_fields:
        if field not in data:
            return jsonify({"success": False, "error": f"Missing required field: {field}"}), 400
            
    pdf_file = request.files.get("file")
    if pdf_file:
        try:
            validate_pdf(pdf_file)
        except ValueError as e:
            return jsonify({"success": False, "error": str(e)}), 400
            
    try:
        exam = ExamService.create_exam(
            classroom_id=data["classroom_id"],
            title=data["title"],
            exam_type=data["type"],
            grading_criteria=data.get("grading_criteria"),
            total_score=int(data.get("total_score", 20)),
            pdf_file=pdf_file
        )
        return jsonify({"success": True, "data": exam}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        return internal_error(e)

@exams_bp.route("/<exam_id>", methods=["GET"])
def get_exam(exam_id):
    """Get exam by ID with optional structure"""
    include_structure = request.args.get('include_structure', 'false').lower() == 'true'
    exam = ExamService.get_exam_by_id(exam_id, include_structure=include_structure)
    if not exam:
        return jsonify({"success": False, "error": "Exam not found"}), 404
    return jsonify({"success": True, "data": exam})

@exams_bp.route("/<exam_id>", methods=["DELETE"])
def delete_exam(exam_id):
    """Delete an exam"""
    success = ExamService.delete_exam(exam_id)
    if not success:
        return jsonify({"success": False, "error": "Exam not found"}), 404
    return jsonify({"success": True, "message": "Exam deleted successfully"})

@exams_bp.route("/<exam_id>/submissions", methods=["GET"])
def get_exam_submissions(exam_id):
    """Get all submissions for an exam"""
    try:
        submissions = ExamService.get_exam_submissions(exam_id)
        return jsonify({"success": True, "data": submissions}), 200
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500
@exams_bp.route("/<exam_id>/questions/<question_id>", methods=["PATCH"])
def update_question(exam_id, question_id):
    """Update a specific question (e.g., set correct answers for MCQ)"""
    data = request.get_json()
    
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
    
    try:
        question = ExamService.update_question(exam_id, question_id, data)
        if not question:
            return jsonify({"success": False, "error": "Question not found"}), 404
        return jsonify({"success": True, "data": question}), 200
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500