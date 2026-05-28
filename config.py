import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))

SECRET_KEY = os.getenv('SECRET_KEY', 'change-me')
SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///' + os.path.join(basedir, 'ride_sharing.db'))
SQLALCHEMY_TRACK_MODIFICATIONS = False
