import os
from app import create_app
from app.config.celery_config import init_celery

# Create Flask application
app = create_app(config_name=os.getenv('FLASK_ENV', 'development'))

# Initialize Celery with Flask app context
init_celery(app)


@app.route('/')
def index():
    """Health check endpoint"""
    return {
        'status': 'ok',
        'message': 'Intelligent Exam Correction System API',
        'version': '1.0.0'
    }


@app.route('/health')
def health():
    """Detailed health check"""
    from app.config.database import db
    
    try:
        # Check database connection
        db.session.execute(db.text('SELECT 1'))
        db_status = 'connected'
    except Exception as e:
        db_status = f'error: {str(e)}'
    
    return {
        'status': 'ok',
        'database': db_status,
        'environment': os.getenv('FLASK_ENV', 'development')
    }


if __name__ == '__main__':
    # Run the application
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('FLASK_ENV', 'development') == 'development'
    
    app.run(
        host='127.0.0.1',
        port=port,
        debug=os.getenv('FLASK_DEBUG') == '1'
    )