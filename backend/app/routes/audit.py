from flask import Blueprint, jsonify, request

from app.models.audit_log import AuditLog
from app.utils.auth import require_role

audit_bp = Blueprint("audit", __name__, url_prefix="/api/audit-logs")

DEFAULT_LIMIT = 50
MAX_LIMIT = 200


@audit_bp.route("/", methods=["GET"])
@require_role("admin")
def list_audit_logs(current_user):
    """Journal d'audit (administrateur seulement).

    Parametres : limit (50 par defaut, 200 au maximum), offset,
    action (ex. exam.delete), userId. Les plus recentes d'abord.
    """
    limit = request.args.get("limit", DEFAULT_LIMIT, type=int)
    limit = min(max(limit, 1), MAX_LIMIT)
    offset = max(request.args.get("offset", 0, type=int), 0)

    query = AuditLog.query
    action = request.args.get("action")
    if action:
        query = query.filter(AuditLog.action == action)
    user_id = request.args.get("userId")
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)

    total = query.count()
    rows = (
        query.order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    return jsonify(
        {
            "success": True,
            "data": [row.to_dict() for row in rows],
            "total": total,
            "limit": limit,
            "offset": offset,
        }
    )
