"""Celery worker entry point"""
from dotenv import load_dotenv
load_dotenv()

from app import create_app
from app.config.rq import celery
from app.config.celery_config import init_celery

# Initialize Flask app and configure Celery
app = create_app()
celery = init_celery(app)

print(f"DEBUG: Celery Worker Broker URL: {app.config['CELERY_BROKER_URL']}")

# Import tasks to register them
from app.tasks import ocr_tasks, submission_tasks  # noqa: F401, E402

