from app.models.user import User, Role
from app.models.account import Account
from app.config.database import db
from app.utils.password import hash_password
import uuid
from datetime import datetime
import secrets


class UserService:
    """Service class for user-related operations"""

    @staticmethod
    def create_user(name, email, password, role="student"):
        """
        Create a new user with email and password

        Args:
            name: User's full name
            email: User's email address
            password: Plain text password (will be hashed)
            role: User role (student, teacher, or admin)

        Returns:
            Created user as dictionary

        Raises:
            ValueError: If email already exists or role is invalid
        """
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            raise ValueError("User with this email already exists")

        # Validate role
        try:
            role_enum = Role[role]
        except KeyError:
            raise ValueError(
                f"Invalid role: {role}. Must be student, teacher, or admin"
            )

        # Generate user ID
        user_id = str(uuid.uuid4()).replace("-", "")

        # Create user
        user = User(
            id=user_id,
            name=name,
            email=email,
            role=role_enum,
            image=f'https://api.dicebear.com/9.x/thumbs/svg?seed={name.replace(" ", "%20")}',
            email_verified=False,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        # Hash the password
        hashed_password = hash_password(password)

        # Create account with hashed password
        account = Account(
            id=str(uuid.uuid4()).replace("-", ""),
            account_id=user_id,
            provider_id="credential",  # Better Auth uses 'credential' for email/password
            user_id=user_id,
            password=hashed_password,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )

        # Add to database
        db.session.add(user)
        db.session.add(account)
        db.session.commit()

        return user.to_dict(include_relations=True)

    @staticmethod
    def bulk_create_users(users_data):
        """
        Create multiple users at once

        Args:
            users_data: List of dictionaries containing name, email, password, and role

        Returns:
            Dictionary with success and failed counts, errors and created accounts
        """
        results = {"success": 0, "failed": 0, "errors": [], "created": []}

        for index, data in enumerate(users_data):
            try:
                name = data.get("name")
                email = data.get("email")
                role = data.get("role", "student")

                # Generate a random password if none was provided
                password = data.get("password")
                generated = False
                if not password:
                    password = secrets.token_urlsafe(9)
                    generated = True

                if not all([name, email]):
                    results["failed"] += 1
                    results["errors"].append(
                        f"Row {index + 1}: Missing required fields (name or email)"
                    )
                    continue

                # Check if user already exists
                existing_user = User.query.filter_by(email=email).first()
                if existing_user:
                    results["failed"] += 1
                    results["errors"].append(
                        f"Row {index + 1}: Email {email} already exists"
                    )
                    continue

                # Validate role
                try:
                    role_enum = Role[role]
                except KeyError:
                    results["failed"] += 1
                    results["errors"].append(f"Row {index + 1}: Invalid role {role}")
                    continue

                # Generate user ID
                user_id = str(uuid.uuid4()).replace("-", "")

                # Create user
                user = User(
                    id=user_id,
                    name=name,
                    email=email,
                    role=role_enum,
                    image=f'https://api.dicebear.com/9.x/thumbs/svg?seed={name.replace(" ", "%20")}',
                    email_verified=False,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )

                # Hash the password
                hashed_password = hash_password(password)

                # Create account with hashed password
                account = Account(
                    id=str(uuid.uuid4()).replace("-", ""),
                    account_id=user_id,
                    provider_id="credential",
                    user_id=user_id,
                    password=hashed_password,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )

                db.session.add(user)
                db.session.add(account)
                results["success"] += 1

                if generated:
                    results["created"].append(
                        {"email": email, "temporaryPassword": password}
                    )

            except Exception as e:
                results["failed"] += 1
                results["errors"].append(f"Row {index + 1}: {str(e)}")

        if results["success"] > 0:
            db.session.commit()

        return results

    @staticmethod
    def get_teachers(search="", limit=100, offset=0):
        """
        Get all users with role 'teacher'

        Args:
            search: Optional search term for filtering by name or email
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            List of teacher users as dictionaries
        """
        query = User.query.filter_by(role=Role.teacher)

        # Apply search filter if provided
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    User.name.ilike(search_pattern), User.email.ilike(search_pattern)
                )
            )

        # Order by name
        query = query.order_by(User.name.asc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        teachers = query.all()
        return [teacher.to_dict(include_relations=True) for teacher in teachers]

    @staticmethod
    def get_students(search="", limit=100, offset=0):
        """
        Get all users with role 'student'

        Args:
            search: Optional search term for filtering by name or email
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            List of student users as dictionaries
        """
        query = User.query.filter_by(role=Role.student)

        # Apply search filter if provided
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    User.name.ilike(search_pattern), User.email.ilike(search_pattern)
                )
            )

        # Order by name
        query = query.order_by(User.name.asc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        students = query.all()
        return [student.to_dict(include_relations=True) for student in students]

    @staticmethod
    def get_user_by_id(user_id):
        """
        Get a user by ID

        Args:
            user_id: The user ID

        Returns:
            User as dictionary or None if not found
        """
        user = User.query.get(user_id)
        return user.to_dict(include_relations=True) if user else None

    @staticmethod
    def get_users(role=None, search="", limit=100, offset=0):
        """
        Get users with optional filters

        Args:
            role: Optional role filter (student, teacher, admin)
            search: Optional search term
            limit: Maximum number of results
            offset: Number of results to skip

        Returns:
            List of users as dictionaries
        """
        query = User.query

        # Apply role filter if provided
        if role:
            try:
                role_enum = Role[role]
                query = query.filter_by(role=role_enum)
            except KeyError:
                # Invalid role, return empty list
                return []

        # Apply search filter if provided
        if search:
            search_pattern = f"%{search}%"
            query = query.filter(
                db.or_(
                    User.name.ilike(search_pattern), User.email.ilike(search_pattern)
                )
            )

        # Order by name
        query = query.order_by(User.name.asc())

        # Apply pagination
        query = query.limit(limit).offset(offset)

        users = query.all()
        return [user.to_dict(include_relations=True) for user in users]
