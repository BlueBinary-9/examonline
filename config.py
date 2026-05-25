import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = 'examonline-secret-key-2024'
JWT_EXPIRATION_HOURS = 24

SQLALCHEMY_DATABASE_URI = f'sqlite:///{os.path.join(BASE_DIR, "examonline.db")}'
SQLALCHEMY_TRACK_MODIFICATIONS = False
