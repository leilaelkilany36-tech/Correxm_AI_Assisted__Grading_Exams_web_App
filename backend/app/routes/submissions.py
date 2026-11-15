from flask import Blueprint, request, jsonify
from app.services.submission_service import SubmissionService

submissions_bp = Blueprint("submissions", __name__, url_prefix="/api/submissions")

@submissions_bp.route("/", methods=["POST"])
def create_submission():
    """Upload a new submission"""
    # Handle form data
    data = request.form.to_dict()
    
    if not data:
        return jsonify({"success": False, "error": "No data provided"}), 400
        
    required_fields = ["exam_id", "student_id"]
    for field in required_fields:
        if field not in data:
            return jsonify({"success": False, "error": f"Missing required field: {field}"}), 400
            
    pdf_file = request.files.get("file")
    if not pdf_file:
        return jsonify({"success": False, "error": "No file provided"}), 400
            
    try:
        submission = SubmissionService.create_submission(
            exam_id=data["exam_id"],
            student_id=data["student_id"],
            pdf_file=pdf_file
        )
        return jsonify({"success": True, "data": submission}), 201
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@submissions_bp.route("/<submission_id>", methods=["GET"])
def get_submission(submission_id):
    """Get submission by ID with answers"""
    submission = SubmissionService.get_submission_by_id(submission_id)
    if not submission:
        return jsonify({"success": False, "error": "Submission not found"}), 404
    return jsonify({"success": True, "data": submission})

@submissions_bp.route("/<submission_id>", methods=["DELETE"])
def delete_submission(submission_id):
    """Delete a submission"""
    success = SubmissionService.delete_submission(submission_id)
    if not success:
        return jsonify({"success": False, "error": "Submission not found"}), 404
    return jsonify({"success": True, "message": "Submission deleted successfully"})

