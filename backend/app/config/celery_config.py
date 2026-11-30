import ssl
from app.config.rq import celery
from app import create_app

def init_celery(app=None):
    """Initialize Celery with Flask app context"""
    app = app or create_app()
    
    celery.conf.update(
        broker_url=app.config['CELERY_BROKER_URL'],
        result_backend=app.config['CELERY_RESULT_BACKEND'],
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_default_queue='celery',
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_track_started=True,
        include=[
            'app.tasks.ocr_tasks',
            'app.tasks.submission_tasks',
        ],
    )
    
    class ContextTask(celery.Task):
        """Make celery tasks work with Flask app context"""
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery

