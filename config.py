"""Configuration values for Guess the Magic Number."""

import os


class Config:
    """Base configuration used by the Flask application."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-before-deploy")
    DATABASE_NAME = os.environ.get("DATABASE_NAME", "game.db")
    DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
