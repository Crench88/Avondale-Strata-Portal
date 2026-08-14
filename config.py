import os
from datetime import timedelta

class Config:
    """Base configuration class"""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///avondale_strata.db'
    
    # Flask-Login settings
    REMEMBER_COOKIE_DURATION = timedelta(days=30)
    REMEMBER_COOKIE_SECURE = False  # Set to True in production with HTTPS
    REMEMBER_COOKIE_HTTPONLY = True
    
    # Session settings
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    
    # File upload settings
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file size (very large)
    UPLOAD_FOLDER = 'uploads'
    
    # Pagination settings
    POSTS_PER_PAGE = 20
    
    # Email settings (optional; enables “Send from portal” on Contacts → Residents bulk email)
    MAIL_SERVER = os.environ.get('MAIL_SERVER')
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS') is not None
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or os.environ.get('MAIL_USERNAME')
    MAIL_FROM_NAME = os.environ.get('MAIL_FROM_NAME', 'Avondale Strata')
    # Max Bcc addresses per Outlook mailto draft (default 15; try 40 if your Outlook allows)
    MAILTO_BCC_LIMIT = max(5, min(50, int(os.environ.get('MAILTO_BCC_LIMIT') or 15)))
    # Max mailto: URL length before splitting batches further (long messages need a higher value)
    MAILTO_MAX_URL_LENGTH = max(1500, min(12000, int(os.environ.get('MAILTO_MAX_URL_LENGTH') or 8000)))

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    
    # Security settings for production
    REMEMBER_COOKIE_SECURE = True
    SESSION_COOKIE_SECURE = True
    
    def __init__(self):
        # Validate production settings only when instantiated
        if not os.environ.get('SECRET_KEY'):
            raise ValueError("No SECRET_KEY set for production environment")
        super().__init__()

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
