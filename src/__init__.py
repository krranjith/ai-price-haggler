from flask import Flask, app
from routes.routes import bp
import os
from dotenv import load_dotenv

load_dotenv()

def validate_env_vars():
    required_keys = ['OPENAI_API_KEY']
    missing_keys = [key for key in required_keys if not os.getenv(key)]
    if missing_keys:
        raise EnvironmentError(f"Missing required environment variables: {', '.join(missing_keys)}")

def create_app():
    validate_env_vars()
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app