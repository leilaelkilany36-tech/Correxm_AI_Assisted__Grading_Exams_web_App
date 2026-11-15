from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy instance with utf8 client encoding
db = SQLAlchemy(engine_options={"client_encoding": "utf8"})
