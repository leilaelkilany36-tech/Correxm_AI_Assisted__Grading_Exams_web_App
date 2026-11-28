import os
from dotenv import load_dotenv

# Load .env.local first (takes precedence), then .env
load_dotenv('.env.local')
load_dotenv()


class Config:
    """Base configuration"""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024
    
    # Rate limiting: see app/extensions.py
    RATE_LIMIT_DEFAULT = os.getenv('RATE_LIMIT_DEFAULT', '600 per minute')
    RATE_LIMIT_UPLOADS = os.getenv('RATE_LIMIT_UPLOADS', '30 per minute')
    RATE_LIMIT_IMPORTS = os.getenv('RATE_LIMIT_IMPORTS', '10 per minute')
    RATELIMIT_STORAGE_URI = os.getenv('REDIS_URL', 'memory://')
    RATELIMIT_HEADERS_ENABLED = True
    RATELIMIT_SWALLOW_ERRORS = True  # Do not block the API when Redis is unavailable

    # Better Auth: public URL (used by the token) and internal URL (used to reach the frontend)
    BETTER_AUTH_URL = os.getenv('BETTER_AUTH_URL', 'http://localhost:3000')
    BETTER_AUTH_INTERNAL_URL = os.getenv('BETTER_AUTH_INTERNAL_URL', BETTER_AUTH_URL)

    # Database URL - should be set in .env
    DATABASE_URL = os.getenv('DATABASE_URL')
    if DATABASE_URL:
        # Fix for Heroku postgres:// -> postgresql://
        if DATABASE_URL.startswith('postgres://'):
            DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

        # Remove schema parameter (Prisma format) - psycopg2 doesn't support it
        if '?schema=' in DATABASE_URL:
            DATABASE_URL = DATABASE_URL.split('?schema=')[0]

    SQLALCHEMY_DATABASE_URI = DATABASE_URL or 'postgresql://postgres:postgres@localhost:5432/gradeflow'

    # Celery configuration
    # Ensure explicit DB index (e.g. /0)
    CELERY_BROKER_URL = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0')
    CELERY_RESULT_BACKEND = os.getenv('REDIS_URL', 'redis://127.0.0.1:6379/0')


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SQLALCHEMY_ECHO = False


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    RATELIMIT_STORAGE_URI = 'memory://'
    SQLALCHEMY_DATABASE_URI = 'postgresql://postgres:postgres@localhost:5432/gradeflow_test'
