# config.py
import os
import json
import redis
from dotenv import load_dotenv
load_dotenv()

ROOT_DIRECTORY = os.path.dirname(os.path.realpath(__file__))

class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REDIS_CLIENT = redis.StrictRedis(host='localhost', port=6379, db=0)
    CELERY_BROKER_URL: str = os.environ.get("CELERY_BROKER_URL","redis://127.0.0.1:6379/0")
    CELERY_RESULT_BACKEND: str = os.environ.get("CELERY_RESULT_BACKEND","redis://127.0.0.1:6379/0")
    CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

    @staticmethod
    def is_production():
        return os.getenv('APP_ENVIRONMENT') == 'production'

    @staticmethod
    def is_development():
        return os.getenv('APP_ENVIRONMENT') == 'development'

    @staticmethod
    def is_testing():
        return os.getenv('APP_ENVIRONMENT') == 'testing'

    @staticmethod
    def is_staging():
        return os.getenv('APP_ENVIRONMENT') == 'staging'

settings = Config() 
