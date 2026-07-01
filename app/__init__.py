from flask import Flask
from flask_pymongo import PyMongo
from config import Config
import os

# Initialize PyMongo extension
mongo = PyMongo()

def create_app():
    # locate project root (one level up from this file)
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

    # point Flask to the top-level templates and static folders
    templates_path = os.path.join(project_root, 'templates')
    static_path = os.path.join(project_root, 'static')

    app = Flask(__name__, template_folder=templates_path, static_folder=static_path)
    app.config.from_object(Config)

    # Initialize MongoDB with the Flask app
    # Ensure MONGO_URI contains a database name; PyMongo may leave .db as None if omitted
    uri = app.config.get('MONGO_URI')
    if uri and uri.rstrip().endswith('/'):
        # append default database name if none provided
        uri = uri.rstrip() + 'ride_forecast_db'
        app.config['MONGO_URI'] = uri

    mongo.init_app(app)

    # Register blueprints
    from app.routes import main_routes
    app.register_blueprint(main_routes)

    return app