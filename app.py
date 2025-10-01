"""
Avondale Strata Portal - Main Application File

This is the main application file for the Avondale Strata Portal.
It contains all the routes (web pages), database models (data structures),
and core functionality for managing a strata community.

Key Features:
- User authentication (login/logout)
- Contact management
- Maintenance tracking
- Clubhouse booking
- Document management
- Community information

For new developers:
- Routes are functions that handle web page requests (decorated with @app.route)
- Models are Python classes that represent database tables
- Each function has a docstring explaining what it does
"""

# ============================================================================
# IMPORTS - External libraries and modules needed for the application
# ============================================================================

from flask import Flask, render_template, redirect, url_for, flash, request, session, send_file, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy  # Database management
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin  # User session management
from datetime import datetime  # Date and time handling
import os  # Operating system functions (file paths, etc.)
import tempfile  # Temporary file creation
import uuid  # Unique identifier generation
from werkzeug.utils import secure_filename  # Secure file name handling
from pdf_generator import generate_clubhouse_rental_agreement, generate_simple_rental_form  # PDF generation functions

# Try to import pandas for Excel support, but don't fail if it's not available
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None
    print("Warning: pandas not available. Excel import will not work.")

# ============================================================================
# HELPER FUNCTIONS - Utility functions used throughout the application
# ============================================================================

def convert_to_boolean(value):
    """
    Convert various string/boolean values to proper boolean.
    
    Used when processing HTML form data, which often sends 'on', 'true', etc.
    instead of actual boolean values.
    
    Args:
        value: The value to convert (can be bool, string, or other type)
        
    Returns:
        bool: True or False based on the input value
        
    Example:
        convert_to_boolean('on') -> True
        convert_to_boolean('false') -> False
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ['true', 'on', '1', 'yes']
    return bool(value)

def add_community_activity(activity_type, title, description=None, user_id=None, related_id=None, related_type=None):
    """
    Add a new community activity to the database.
    
    This creates a log entry for actions taken in the system (like bookings,
    maintenance requests, etc.) to keep a history of community activities.
    
    Args:
        activity_type: Type of activity (e.g., 'booking', 'maintenance')
        title: Short title describing the activity
        description: Optional longer description
        user_id: ID of the user who performed the activity
        related_id: ID of related record (e.g., booking ID, maintenance ID)
        related_type: Type of related record (e.g., 'booking', 'maintenance')
        
    Returns:
        bool: True if successful, False if there was an error
    """
    try:
        activity = CommunityActivity(
            activity_type=activity_type,
            title=title,
            description=description,
            user_id=user_id,
            related_id=related_id,
            related_type=related_type
        )
        db.session.add(activity)
        db.session.commit()
        return True
    except Exception as e:
        db.session.rollback()
        print(f"Error adding community activity: {e}")
        return False

def format_phone_number(phone):
    """
    Format phone number to standardized (XXX) XXX-XXXX format.
    
    Takes various phone number formats and converts them to a consistent
    display format for better readability.
    
    Args:
        phone: Phone number as string (can include spaces, dashes, etc.)
        
    Returns:
        str: Formatted phone number or original if can't be formatted
        
    Examples:
        format_phone_number('5551234567') -> '(555) 123-4567'
        format_phone_number('1-555-123-4567') -> '1 (555) 123-4567'
        format_phone_number('123-4567') -> '123-4567'
    """
    if not phone:
        return phone
    
    # Remove all non-digit characters (spaces, dashes, parentheses, etc.)
    digits = ''.join(filter(str.isdigit, str(phone)))
    
    # Handle different phone number lengths
    if len(digits) == 10:
        # Standard 10-digit format: (XXX) XXX-XXXX
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 11 and digits[0] == '1':
        # 11-digit with country code: 1 (XXX) XXX-XXXX
        return f"1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    elif len(digits) == 7:
        # 7-digit local format: XXX-XXXX
        return f"{digits[:3]}-{digits[3:]}"
    else:
        # Return original if length doesn't match expected formats
        return phone

# ============================================================================
# FLASK APP INITIALIZATION AND CONFIGURATION
# ============================================================================

# Create the Flask application instance
# Flask is the web framework that handles HTTP requests and responses
app = Flask(__name__)

# SECRET_KEY: Used for session encryption and security features
# IMPORTANT: Change this to a random string in production!
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'

# DATABASE CONFIGURATION
# We're using SQLite, a simple file-based database stored as 'avondale_strata.db'
# In production, you might use PostgreSQL or MySQL instead
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(os.getcwd(), "avondale_strata.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # Disable Flask-SQLAlchemy event system (improves performance)

# ============================================================================
# FILE UPLOAD CONFIGURATION
# ============================================================================

# Directory where uploaded files will be stored
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'Uploads')

# File extensions that users are allowed to upload
# This prevents users from uploading dangerous file types (.exe, .bat, etc.)
ALLOWED_EXTENSIONS = {
    'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',  # Common documents
    'bmp', 'tiff', 'tif', 'svg', 'webp',  # Additional image formats
    'rtf', 'odt', 'ods', 'odp',  # OpenDocument formats
    'csv',  # CSV files for data import
    'zip', 'rar', '7z'  # Archive formats
}

# Store configuration in Flask app
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Maximum file size: 16 megabytes

# Create the upload folder if it doesn't exist yet
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ============================================================================
# FILE HANDLING HELPER FUNCTIONS
# ============================================================================

def allowed_file(filename):
    """
    Check if a file's extension is in the list of allowed extensions.
    
    This security function prevents users from uploading potentially
    dangerous files like .exe or .bat files.
    
    Args:
        filename: Name of the file to check
        
    Returns:
        bool: True if file extension is allowed, False otherwise
        
    Example:
        allowed_file('document.pdf') -> True
        allowed_file('virus.exe') -> False
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_extension(filename):
    """
    Extract the file extension from a filename.
    
    Args:
        filename: Name of the file
        
    Returns:
        str: File extension in lowercase (without the dot), or empty string if no extension
        
    Example:
        get_file_extension('document.pdf') -> 'pdf'
        get_file_extension('noextension') -> ''
    """
    return filename.rsplit('.', 1)[1].lower() if '.' in filename else ''

def format_file_size(size_bytes):
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    size_names = ["B", "KB", "MB", "GB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    return f"{size_bytes:.1f} {size_names[i]}"

# ============================================================================
# DATABASE INITIALIZATION
# ============================================================================

# Initialize SQLAlchemy - this connects our app to the database
# SQLAlchemy is an ORM (Object-Relational Mapping) tool that lets us
# work with database tables as Python objects instead of writing SQL
db = SQLAlchemy(app)

# ============================================================================
# TEMPLATE FILTERS - Custom functions available in HTML templates
# ============================================================================

@app.template_filter('format_phone')
def format_phone_filter(phone):
    """
    Make phone formatting function available in Jinja2 templates.
    Usage in templates: {{ phone_number|format_phone }}
    """
    return format_phone_number(phone)

@app.template_filter('format_file_size')
def format_file_size_filter(size_bytes):
    """
    Make file size formatting function available in Jinja2 templates.
    Usage in templates: {{ file_size|format_file_size }}
    """
    return format_file_size(size_bytes)

@app.context_processor
def inject_format_file_size():
    """
    Make format_file_size available globally in all templates.
    This allows using {{ format_file_size(size) }} directly.
    """
    return dict(format_file_size=format_file_size)

# ============================================================================
# USER AUTHENTICATION SETUP
# ============================================================================

# Initialize Flask-Login - handles user sessions and login/logout
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # Redirect to 'login' route if user tries to access protected page

# ============================================================================
# DATABASE MODELS - These define the structure of our database tables
# ============================================================================
# Each class represents a table in the database
# Each class variable (db.Column) represents a column in that table

class Bylaw(db.Model):
    """
    Bylaw Model - Stores community bylaws and rules documents.
    
    This model stores both the metadata about bylaws (title, category, etc.)
    and the actual file content as a binary blob in the database.
    
    Table name: bylaw
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each bylaw
    title = db.Column(db.String(200), nullable=False)  # Title of the bylaw (required)
    content = db.Column(db.Text, nullable=False)  # Text content description (required)
    category = db.Column(db.String(50))  # Category (e.g., 'Parking', 'Pets', optional)
    effective_date = db.Column(db.Date)  # When the bylaw takes effect (optional)
    file_name = db.Column(db.String(255))  # Original filename when uploaded
    file_path = db.Column(db.String(500))  # Legacy: old file path (being phased out)
    file_size = db.Column(db.Integer)  # Size of file in bytes
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class User(UserMixin, db.Model):
    """
    User Model - Stores user accounts for the portal.
    
    This model represents all users who can log into the system.
    UserMixin provides Flask-Login integration (is_authenticated, etc.).
    
    Table name: user
    
    Roles:
    - 'admin': Full access to everything
    - 'council': Administrative access to most features
    - 'resident': Standard user access
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each user
    username = db.Column(db.String(80), unique=True, nullable=False)  # Login username (must be unique)
    email = db.Column(db.String(120), unique=True, nullable=False)  # Email address (must be unique)
    password_hash = db.Column(db.String(120), nullable=False)  # Encrypted password (never store plain text!)
    role = db.Column(db.String(20), default='resident')  # User's permission level
    first_name = db.Column(db.String(50), nullable=False)  # User's first name
    last_name = db.Column(db.String(50), nullable=False)  # User's last name
    unit_number = db.Column(db.String(10))  # Resident's unit number (optional)
    phone = db.Column(db.String(20))  # Contact phone number (optional)
    created_at = db.Column(db.DateTime, default=datetime.now)  # When account was created
    is_active = db.Column(db.Boolean, default=True)  # Whether account is enabled
    
    def check_password(self, password):
        """
        Verify if provided password matches the stored hash.
        
        Args:
            password: Plain text password to check
            
        Returns:
            bool: True if password matches, False otherwise
        """
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

class MaintenanceArea(db.Model):
    """
    MaintenanceArea Model - Lookup table for maintenance area options.
    
    This stores the available areas for maintenance requests (e.g., 'Roads',
    'Clubhouse', 'Buildings'). Admins can add/edit/deactivate areas.
    
    Table name: maintenance_area
    """
    __tablename__ = 'maintenance_area'
    id = db.Column(db.Integer, primary_key=True)  # Unique ID
    code = db.Column(db.String(50), unique=True, nullable=False)  # Internal code (e.g., 'roads')
    name = db.Column(db.String(100), nullable=False)  # Display name (e.g., 'Roads')
    display_order = db.Column(db.Integer, default=0)  # Sort order in dropdowns
    is_active = db.Column(db.Boolean, default=True)  # Whether area is currently available
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<MaintenanceArea {self.code}: {self.name}>'

class MaintenancePriority(db.Model):
    """
    MaintenancePriority Model - Lookup table for maintenance priority levels.
    
    This stores the available priority options (e.g., 'Urgent', 'High', 'Medium').
    Admins can add/edit/deactivate priority levels.
    
    Table name: maintenance_priority
    """
    __tablename__ = 'maintenance_priority'
    id = db.Column(db.Integer, primary_key=True)  # Unique ID
    code = db.Column(db.String(20), unique=True, nullable=False)  # Internal code (e.g., 'urgent')
    name = db.Column(db.String(50), nullable=False)  # Display name (e.g., 'Urgent')
    display_order = db.Column(db.Integer, default=0)  # Sort order in dropdowns
    is_active = db.Column(db.Boolean, default=True)  # Whether priority is currently available
    
    def __repr__(self):
        """String representation for debugging."""
        return f'<MaintenancePriority {self.code}: {self.name}>'

class MaintenanceLog(db.Model):
    """
    MaintenanceLog Model - Stores maintenance requests and work orders.
    
    This is the main table for tracking all maintenance issues reported
    by residents and council members.
    
    Table name: maintenance_log
    
    Status values:
    - 'open': Newly reported, not yet addressed
    - 'in_progress': Work is being done
    - 'completed': Issue has been resolved
    """
    __tablename__ = 'maintenance_log'
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each maintenance request
    area = db.Column(db.String(100), nullable=False)  # Which area (roads, clubhouse, etc.)
    description = db.Column(db.Text, nullable=False)  # Detailed description of the issue
    reported_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Who reported it (user ID)
    priority = db.Column(db.String(20), default='medium')  # Urgency level (medium, high, urgent)
    status = db.Column(db.String(20), default='open')  # Current status (open, in_progress, completed)
    reported_at = db.Column(db.DateTime, default=datetime.now)  # When it was reported
    completed_at = db.Column(db.DateTime)  # When work was completed (optional)
    cost = db.Column(db.Float)  # Cost of repairs (optional)
    year = db.Column(db.Integer, default=None)  # Year for historical tracking (optional)
    
    # Relationships - links to other tables
    # This creates a connection between MaintenanceLog and User
    # Usage: log.reporter will give you the User object who reported this issue
    reporter = db.relationship('User', backref='maintenance_reports')

# MaintenanceImage model for maintenance images  
class MaintenanceImage(db.Model):
    __tablename__ = 'maintenance_image'
    id = db.Column(db.Integer, primary_key=True)
    maintenance_log_id = db.Column(db.Integer, db.ForeignKey('maintenance_log.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.now)
    file_size = db.Column(db.Integer)
    
    # Relationship
    maintenance_log = db.relationship('MaintenanceLog', backref=db.backref('images', lazy=True, cascade='all, delete-orphan'))

# PropertyChangeImage model for property change images
class PropertyChangeImage(db.Model):
    __tablename__ = 'property_change_image'
    id = db.Column(db.Integer, primary_key=True)
    property_change_id = db.Column(db.Integer, db.ForeignKey('common_property_changes.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.now)
    file_size = db.Column(db.Integer)
    
    # Relationship
    property_change = db.relationship('CommonPropertyChanges', backref='images')

# Contact model with company_name
class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=True)
    company_name = db.Column(db.String(100), default='')
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    secondary_phone = db.Column(db.String(20))
    gate_code = db.Column(db.String(20))
    emergency_gate_code = db.Column(db.String(20))
    unit_number = db.Column(db.String(10))
    category = db.Column(db.String(50), default='')
    trade = db.Column(db.String(50), default='')
    notes = db.Column(db.Text, default='')
    is_emergency_contact = db.Column(db.Boolean, default=False)
    emergency_contact_info = db.Column(db.Text, default='')
    contact_type = db.Column(db.String(20), default='business')  # 'resident' or 'business'
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class ContactCategory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class ContactTrade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

# Maintenance model
class Maintenance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    priority = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), default='open')
    location = db.Column(db.String(100))
    contact_info = db.Column(db.String(200))
    requested_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_to = db.Column(db.String(100))
    estimated_cost = db.Column(db.Float)
    actual_cost = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    completed_at = db.Column(db.DateTime)
    
    requester = db.relationship('User', backref='maintenance_requests')

class ClubhouseBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(10), nullable=False)  # Store as string like "14:00"
    duration = db.Column(db.Integer, nullable=False)  # Duration in hours
    expected_guests = db.Column(db.Integer, nullable=False)
    event_type = db.Column(db.String(50), nullable=False)
    event_description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected, cancelled
    booked_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    booker = db.relationship('User', backref='clubhouse_bookings')

# Event model for community events
class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time)
    location = db.Column(db.String(100))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class ClubhouseTerm(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    term_number = db.Column(db.Integer, nullable=False, unique=True)
    content = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<ClubhouseTerm {self.term_number}: {self.content[:50]}...>'

class PaintColours(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    primary_colour_1 = db.Column(db.String(100))
    primary_colour_2 = db.Column(db.String(100))
    primary_colour_3 = db.Column(db.String(100))
    primary_colour_4 = db.Column(db.String(100))
    paint_notes = db.Column(db.Text)
    last_updated = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<PaintColours {self.id}>'

class PaintColor(db.Model):
    __tablename__ = 'paint_color'
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(100), nullable=False)
    color_name = db.Column(db.String(100), nullable=False)
    paint_formula = db.Column(db.Text)
    brand = db.Column(db.String(100))
    finish = db.Column(db.String(50))  # e.g., flat, satin, semi-gloss, gloss
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<PaintColor {self.area} - {self.color_name}>'

class CommunityInfo(db.Model):
    __tablename__ = 'community_info'
    id = db.Column(db.Integer, primary_key=True)
    community_name = db.Column(db.String(200), nullable=False, default="Avondale Strata")
    total_units = db.Column(db.Integer, default=24)
    total_residents = db.Column(db.Integer, default=18)
    pool_status = db.Column(db.String(50), default="Open")  # Open, Closed, Maintenance
    clubhouse_status = db.Column(db.String(50), default="Available")  # Available, Booked, Maintenance
    maintenance_pending = db.Column(db.Integer, default=0)
    property_manager_name = db.Column(db.String(200))
    property_manager_email = db.Column(db.String(200))
    property_manager_phone = db.Column(db.String(50))
    strata_corporation_number = db.Column(db.String(100))
    address = db.Column(db.Text)
    city = db.Column(db.String(100))
    province = db.Column(db.String(50))
    postal_code = db.Column(db.String(20))
    emergency_contact = db.Column(db.String(200))
    emergency_phone = db.Column(db.String(50))
    website = db.Column(db.String(200))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    def __repr__(self):
        return f'<CommunityInfo {self.community_name}>'

class CommunityActivity(db.Model):
    __tablename__ = 'community_activity'
    id = db.Column(db.Integer, primary_key=True)
    activity_type = db.Column(db.String(50), nullable=False)  # 'contact_added', 'maintenance_completed', 'bylaw_update', 'clubhouse_booking', etc.
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    related_id = db.Column(db.Integer)  # ID of related record (contact, maintenance, etc.)
    related_type = db.Column(db.String(50))  # Type of related record
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship to user
    user = db.relationship('User', backref='activities')
    
    def __repr__(self):
        return f'<CommunityActivity {self.activity_type}: {self.title}>'

class CommonPropertyChanges(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_code = db.Column(db.String(50), nullable=False)
    unit_number = db.Column(db.String(10), nullable=False)
    cp_code = db.Column(db.String(20), nullable=False)  # Common Property code
    improvement_description = db.Column(db.Text, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    cost = db.Column(db.Float)  # Optional cost tracking
    contractor = db.Column(db.String(100))  # Optional contractor info
    status = db.Column(db.String(20), default='completed')  # completed, in_progress, planned
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    creator = db.relationship('User', backref='common_property_changes')
    
    def __repr__(self):
        return f'<CommonPropertyChanges {self.project_code}: {self.unit_number}>'

class RVRental(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_number = db.Column(db.String(10))  # Required for residents
    resident_name = db.Column(db.String(100))  # Resident name for unit rentals
    name = db.Column(db.String(100))  # Required for non-residents
    address = db.Column(db.String(200))  # Required for non-residents
    email = db.Column(db.String(100))  # Required for non-residents
    phone = db.Column(db.String(20))  # Required for non-residents
    vehicle_type = db.Column(db.String(10), nullable=False)  # 'RV' or 'V'
    rental_date = db.Column(db.Date, nullable=False)
    rental_rate = db.Column(db.Float, nullable=False)
    length = db.Column(db.String(20))  # Vehicle length
    license_number = db.Column(db.String(20))  # License plate number
    stall_number = db.Column(db.String(4))  # 4-digit stall number
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    creator = db.relationship('User', backref='rv_rentals')
    
    def __repr__(self):
        return f'<RVRental {self.id}: {self.unit_number or self.name}>'

@login_manager.user_loader
def load_user(user_id):
    """
    Flask-Login callback to reload user object from user ID stored in session.
    
    This function is called automatically by Flask-Login to get the current user.
    It's used whenever you access 'current_user' in your code.
    
    Args:
        user_id: The user's ID stored in the session
        
    Returns:
        User: The User object, or None if not found
    """
    return db.session.get(User, int(user_id))

# ============================================================================
# WEB ROUTES - Functions that handle different web pages
# ============================================================================
# Each route is a function decorated with @app.route('/url-path')
# They handle HTTP requests (GET to view page, POST to submit forms)
# Routes return either:
# - render_template(): Display an HTML page
# - redirect(): Send user to different page
# - JSON data: For API endpoints

# HOME AND AUTHENTICATION ROUTES
# These handle the main landing page, login, logout, and registration

@app.route('/')
def index():
    """
    Home page / Landing page route.
    
    This is the first page users see when they visit the site.
    - If user is NOT logged in: redirect to login page
    - If user IS logged in: show welcome page
    
    Returns:
        redirect to login OR render index.html template
    """
    if not current_user.is_authenticated:
        # User not logged in - send them to login page
        return redirect(url_for('login'))
    else:
        # User is logged in - show welcome page
        return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        unit_number = request.form.get('unit_number')
        phone = request.form.get('phone')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists!', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'danger')
            return render_template('register.html')
        
        from werkzeug.security import generate_password_hash
        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            unit_number=unit_number,
            phone=phone
        )
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_or_email = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username_or_email).first()
        if not user:
            user = User.query.filter_by(email=username_or_email).first()
        
        if user and user.check_password(password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username/email or password', 'danger')
    
    return render_template('login.html')

@app.route('/dashboard')
@login_required
def dashboard():
    # Get community information
    community_info = CommunityInfo.query.first()
    if not community_info:
        # Create default community info if none exists
        community_info = CommunityInfo()
        db.session.add(community_info)
        db.session.commit()
    
    return render_template('dashboard.html', community_info=community_info)

@app.route('/contacts')
@login_required
def contacts():
    # Get residents sorted by unit number, then by name
    residents = Contact.query.filter_by(contact_type='resident').order_by(
        Contact.unit_number.asc().nullslast(),
        Contact.name.asc()
    ).all()
    
    # Get business contacts sorted by name
    business_contacts = Contact.query.filter_by(contact_type='business').order_by(Contact.name).all()
    
    # Get legacy contacts (without contact_type set) sorted by name
    legacy_contacts = Contact.query.filter(Contact.contact_type.is_(None)).order_by(Contact.name).all()
    
    # Get active categories and trades for dropdowns
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    
    return render_template('contacts.html', 
                         residents=residents, 
                         business_contacts=business_contacts,
                         legacy_contacts=legacy_contacts,
                         categories=categories,
                         trades=trades)

@app.route('/add_contact', methods=['POST'])
@login_required
def add_contact():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        name = request.form.get('name')
        role = request.form.get('role')
        company_name = request.form.get('company_name', '')
        email = request.form.get('email')
        phone = request.form.get('phone')
        secondary_phone = request.form.get('secondary_phone')
        gate_code = request.form.get('gate_code')
        emergency_gate_code = request.form.get('emergency_gate_code')
        unit_number = request.form.get('unit_number')
        category = request.form.get('category')
        trade = request.form.get('trade', '')
        notes = request.form.get('notes')
        is_emergency_contact = request.form.get('is_emergency_contact') == 'on'
        emergency_contact_info = request.form.get('emergency_contact_info', '')
        contact_type = request.form.get('contact_type', 'business')
        
        if not name:
            flash('Name is required.', 'danger')
            return redirect(url_for('contacts'))
        
        # Role is optional for both business contacts and residents
        
        contact = Contact(
            name=name,
            role=role,
            company_name=company_name,
            email=email,
            phone=phone,
            secondary_phone=secondary_phone,
            gate_code=gate_code,
            emergency_gate_code=emergency_gate_code,
            unit_number=unit_number,
            category=category,
            trade=trade,
            notes=notes,
            is_emergency_contact=is_emergency_contact,
            emergency_contact_info=emergency_contact_info,
            contact_type=contact_type
        )
        
        db.session.add(contact)
        db.session.commit()
        
        flash('Contact added successfully!', 'success')
        return redirect(url_for('contacts'))
        
    except Exception as e:
        print(f"Error adding contact: {e}")
        db.session.rollback()
        flash(f'Error adding contact: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/edit_contact/<int:contact_id>', methods=['GET', 'POST'])
@login_required
def edit_contact(contact_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    contact = Contact.query.get_or_404(contact_id)
    
    if request.method == 'POST':
        contact.name = request.form.get('name')
        contact.role = request.form.get('role')
        contact.company_name = request.form.get('company_name', '')
        contact.email = request.form.get('email')
        contact.phone = request.form.get('phone')
        contact.secondary_phone = request.form.get('secondary_phone')
        contact.gate_code = request.form.get('gate_code')
        contact.emergency_gate_code = request.form.get('emergency_gate_code')
        contact.unit_number = request.form.get('unit_number')
        contact.category = request.form.get('category')
        contact.trade = request.form.get('trade', '')
        contact.notes = request.form.get('notes')
        contact.is_emergency_contact = request.form.get('is_emergency_contact') == 'on'
        contact.emergency_contact_info = request.form.get('emergency_contact_info', '')
        contact.contact_type = request.form.get('contact_type', 'business')
        contact.updated_at = datetime.now()
        
        db.session.commit()
        flash('Contact updated successfully!', 'success')
        return redirect(url_for('contacts'))
    
    # Get active categories and trades for dropdowns
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    
    return render_template('edit_contact.html', contact=contact, categories=categories, trades=trades)

@app.route('/delete_contact/<int:contact_id>', methods=['POST'])
@login_required
def delete_contact(contact_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    contact = Contact.query.get_or_404(contact_id)
    contact_name = contact.name
    
    db.session.delete(contact)
    db.session.commit()
    
    flash(f'Contact "{contact_name}" deleted successfully!', 'success')
    return redirect(url_for('contacts'))

@app.route('/import_contacts', methods=['POST'])
@login_required
def import_contacts():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        
        if 'file' not in request.files:
            flash('No file selected', 'danger')
            return redirect(url_for('contacts'))
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(url_for('contacts'))
        
        if file and allowed_contacts_file(file.filename):
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, file.filename)
            file.save(temp_path)
            
            preview_data = parse_contacts_file(temp_path)
            session['import_preview'] = preview_data
            session['temp_file_path'] = temp_path
            
            flash(f'File uploaded successfully. Found {len(preview_data)} contacts to review.', 'success')
            return redirect(url_for('preview_contacts_import'))
        else:
            flash('Invalid file type. Please upload CSV or Excel files.', 'danger')
            return redirect(url_for('contacts'))
            
    except Exception as e:
        flash(f'Error processing file: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/preview_contacts_import')
@login_required
def preview_contacts_import():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    preview_data = session.get('import_preview', [])
    if not preview_data:
        flash('No import data found. Please upload a file first.', 'warning')
        return redirect(url_for('contacts'))
    
    duplicate_analysis = analyze_duplicates(preview_data)
    
    return render_template('preview_contacts_import.html', 
                         preview_data=preview_data, 
                         duplicate_analysis=duplicate_analysis)

@app.route('/confirm_contacts_import', methods=['POST'])
@login_required
def confirm_contacts_import():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        selected_contacts = request.form.getlist('selected_contacts')
        preview_data = session.get('import_preview', [])
        
        if not selected_contacts:
            flash('No contacts selected for import.', 'warning')
            return redirect(url_for('contacts'))
        
        imported_count = 0
        for contact_data in preview_data:
            if str(contact_data.get('row_id')) in selected_contacts:
                try:
                    # Determine contact type based on category or other indicators
                    contact_type = 'business'  # default
                    if contact_data.get('category', '').lower() == 'resident':
                        contact_type = 'resident'
                    
                    contact = Contact(
                        name=contact_data['name'],
                        role=contact_data['role'],
                        company_name=contact_data.get('company_name', ''),
                        email=contact_data.get('email', ''),
                        phone=contact_data.get('phone', ''),
                        secondary_phone=contact_data.get('secondary_phone', ''),
                        gate_code=contact_data.get('gate_code', ''),
                        unit_number=contact_data.get('unit_number', ''),
                        category=contact_data.get('category', ''),
                        trade=contact_data.get('trade', ''),
                        notes=contact_data.get('notes', ''),
                        is_emergency_contact=contact_data.get('is_emergency_contact', False),
                        emergency_contact_info=contact_data.get('emergency_contact_info', ''),
                        contact_type=contact_type
                    )
                    db.session.add(contact)
                    imported_count += 1
                except Exception as e:
                    flash(f'Error importing {contact_data.get("name", "Unknown")}: {str(e)}', 'danger')
        
        db.session.commit()
        flash(f'Successfully imported {imported_count} contacts!', 'success')
        
        # Clean up session data
        session.pop('import_preview', None)
        session.pop('temp_file_path', None)
        
        return redirect(url_for('contacts'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during import: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/export_contacts')
@login_required
def export_contacts():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        contacts = Contact.query.all()
        
        # Create CSV content
        csv_content = "Name,Role,Company,Trade,Email,Phone,Unit,Category,Emergency,Emergency Contact Info,Notes\n"
        for contact in contacts:
            csv_content += f'"{contact.name}","{contact.role}","{contact.company_name}","{contact.trade or ""}","{contact.email or ""}","{contact.phone or ""}","{contact.unit_number or ""}","{contact.category or ""}","{"Yes" if contact.is_emergency_contact else "No"}","{contact.emergency_contact_info or ""}","{contact.notes or ""}"\n'
        
        from flask import Response
        response = Response(csv_content, mimetype='text/csv')
        response.headers['Content-Disposition'] = 'attachment; filename=contacts_export.csv'
        return response
        
    except Exception as e:
        flash(f'Error exporting contacts: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/export_residents_xlsx')
@login_required
def export_residents_xlsx():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        if not PANDAS_AVAILABLE:
            flash('Excel export requires pandas and openpyxl. Please install them first.', 'danger')
            return redirect(url_for('contacts'))
        
        # Get only residential contacts
        residents = Contact.query.filter_by(contact_type='resident').order_by(
            Contact.unit_number.asc().nullslast(),
            Contact.name.asc()
        ).all()
        
        # Create DataFrame
        data = []
        for resident in residents:
            data.append({
                'Name': resident.name,
                'Unit Number': resident.unit_number or '',
                'Email': resident.email or '',
                'Phone': resident.phone or '',
                'Secondary Phone': resident.secondary_phone or '',
                'Gate Code': resident.gate_code or '',
                'Emergency Gate Code': resident.emergency_gate_code or '',
                'Emergency Contact': 'Yes' if resident.is_emergency_contact else 'No',
                'Emergency Contact Info': resident.emergency_contact_info or '',
                'Notes': resident.notes or '',
                'Created': resident.created_at.strftime('%Y-%m-%d') if resident.created_at else '',
                'Updated': resident.updated_at.strftime('%Y-%m-%d') if resident.updated_at else ''
            })
        
        df = pd.DataFrame(data)
        
        # Create Excel file in memory
        from io import BytesIO
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Residents', index=False)
            
            # Get the workbook and worksheet
            workbook = writer.book
            worksheet = writer.sheets['Residents']
            
            # Auto-adjust column widths
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        
        from flask import Response
        response = Response(
            output.getvalue(),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response.headers['Content-Disposition'] = 'attachment; filename=residents_export.xlsx'
        return response
        
    except Exception as e:
        flash(f'Error exporting residents: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/import_residents', methods=['POST'])
@login_required
def import_residents():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    import tempfile
    import json
    
    try:
        
        if not PANDAS_AVAILABLE:
            flash('Excel import requires pandas and openpyxl. Please install them first.', 'danger')
            return redirect(url_for('contacts'))
        
        if 'file' not in request.files:
            flash('No file selected', 'danger')
            return redirect(url_for('contacts'))
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(url_for('contacts'))
        
        if file and allowed_contacts_file(file.filename):
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, file.filename)
            file.save(temp_path)
            preview_data = parse_residents_file(temp_path)
            
            # Store preview data in a temporary file instead of session (session too large)
            # Create a temporary file to store the preview data
            temp_preview_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
            json.dump(preview_data, temp_preview_file)
            temp_preview_file.close()
            
            # Store the temp file paths in session instead of the data
            session['import_residents_temp_file'] = temp_preview_file.name
            session['temp_file_path'] = temp_path
            
            
            flash(f'File uploaded successfully. Found {len(preview_data)} residents to review.', 'success')
            return redirect(url_for('preview_residents_import'))
        else:
            flash('Invalid file type. Please upload CSV or Excel files.', 'danger')
            return redirect(url_for('contacts'))
            
    except Exception as e:
        flash(f'Error processing file: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/preview_residents_import')
@login_required
def preview_residents_import():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    # Read preview data from temporary file instead of session
    import json
    import os
    
    temp_file_path = session.get('import_residents_temp_file')
    if not temp_file_path or not os.path.exists(temp_file_path):
        flash('No import data found. Please upload a file first.', 'warning')
        return redirect(url_for('contacts'))
    
    try:
        with open(temp_file_path, 'r') as f:
            preview_data = json.load(f)
    except Exception as e:
        flash('Error loading import data. Please try again.', 'danger')
        return redirect(url_for('contacts'))
    
    duplicate_analysis = analyze_resident_duplicates(preview_data)
    
    return render_template('preview_residents_import.html', 
                         preview_data=preview_data, 
                         duplicate_analysis=duplicate_analysis)

@app.route('/confirm_residents_import', methods=['POST'])
@login_required
def confirm_residents_import():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        selected_residents = request.form.getlist('selected_residents')
        
        # Read preview data from temporary file instead of session
        import json
        import os
        
        temp_file_path = session.get('import_residents_temp_file')
        if not temp_file_path or not os.path.exists(temp_file_path):
            flash('No import data found. Please upload a file first.', 'warning')
            return redirect(url_for('contacts'))
        
        with open(temp_file_path, 'r') as f:
            preview_data = json.load(f)
        
        if not selected_residents:
            flash('No residents selected for import.', 'warning')
            return redirect(url_for('contacts'))
        
        imported_count = 0
        for resident_data in preview_data:
            if str(resident_data.get('row_id')) in selected_residents:
                try:
                    resident = Contact(
                        name=resident_data['name'],
                        role='',  # Residents typically don't have roles
                        company_name='',  # Residents don't have companies
                        email=resident_data.get('email', ''),
                        phone=resident_data.get('phone', ''),
                        secondary_phone=resident_data.get('secondary_phone', ''),
                        gate_code=resident_data.get('gate_code', ''),
                        emergency_gate_code=resident_data.get('emergency_gate_code', ''),
                        unit_number=resident_data.get('unit_number', ''),
                        category='resident',
                        trade='',
                        notes=resident_data.get('notes', ''),
                        is_emergency_contact=resident_data.get('is_emergency_contact', False),
                        emergency_contact_info=resident_data.get('emergency_contact_info', ''),
                        contact_type='resident'
                    )
                    db.session.add(resident)
                    imported_count += 1
                except Exception as e:
                    flash(f'Error importing {resident_data.get("name", "Unknown")}: {str(e)}', 'danger')
        
        db.session.commit()
        flash(f'Successfully imported {imported_count} residents!', 'success')
        
        # Clean up temporary files first
        import os
        temp_file_path = session.get('import_residents_temp_file')
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
            except Exception as e:
                pass
        
        # Clean up session data
        session.pop('import_residents_preview', None)
        session.pop('import_residents_temp_file', None)
        session.pop('temp_file_path', None)
        
        return redirect(url_for('contacts'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during import: {str(e)}', 'danger')
        return redirect(url_for('contacts'))


# Removed conflicting maintenance route - now handled by maintenance.py blueprint

@app.route('/add_maintenance', methods=['POST'])
@login_required
def add_maintenance():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    try:
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        priority = request.form.get('priority')
        location = request.form.get('location')
        contact_info = request.form.get('contact_info')
        
        maintenance = Maintenance(
            title=title,
            description=description,
            category=category,
            priority=priority,
            location=location,
            contact_info=contact_info,
            requested_by=current_user.id
        )
        
        db.session.add(maintenance)
        db.session.commit()
        
        flash('Maintenance request added successfully!', 'success')
        return redirect(url_for('maintenance.index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding maintenance request: {str(e)}', 'danger')
        return redirect(url_for('maintenance.index'))

@app.route('/edit_maintenance/<int:maintenance_id>', methods=['GET', 'POST'])
@login_required
def edit_maintenance(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    maintenance = Maintenance.query.get_or_404(maintenance_id)
    
    if request.method == 'POST':
        maintenance.title = request.form.get('title')
        maintenance.description = request.form.get('description')
        maintenance.category = request.form.get('category')
        maintenance.priority = request.form.get('priority')
        maintenance.status = request.form.get('status')
        maintenance.location = request.form.get('location')
        maintenance.contact_info = request.form.get('contact_info')
        maintenance.assigned_to = request.form.get('assigned_to')
        maintenance.estimated_cost = float(request.form.get('estimated_cost')) if request.form.get('estimated_cost') else None
        maintenance.actual_cost = float(request.form.get('actual_cost')) if request.form.get('actual_cost') else None
        maintenance.updated_at = datetime.now()
        
        if request.form.get('status') == 'completed':
            maintenance.completed_at = datetime.now()
        
        db.session.commit()
        flash('Maintenance request updated successfully!', 'success')
        return redirect(url_for('maintenance.index'))
    
    return render_template('edit_maintenance.html', maintenance=maintenance)

@app.route('/delete_maintenance/<int:maintenance_id>', methods=['POST'])
@login_required
def delete_maintenance(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    maintenance = Maintenance.query.get_or_404(maintenance_id)
    maintenance_title = maintenance.title
    
    db.session.delete(maintenance)
    db.session.commit()
    
    flash(f'Maintenance request "{maintenance_title}" deleted successfully!', 'success')
    return redirect(url_for('maintenance.index'))

@app.route('/update_maintenance_status/<int:maintenance_id>', methods=['POST'])
@login_required
def update_maintenance_status(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    maintenance = Maintenance.query.get_or_404(maintenance_id)
    new_status = request.form.get('status')
    
    maintenance.status = new_status
    maintenance.updated_at = datetime.now()
    
    if new_status == 'completed':
        maintenance.completed_at = datetime.now()
    
    db.session.commit()
    flash(f'Maintenance request status updated to {new_status}!', 'success')
    return redirect(url_for('maintenance.index'))

# Site Drawings Routes
@app.route('/site_drawings')
@login_required
def site_drawings():
    # Get paint colours data for the template
    paint_colours = PaintColours.query.first()
    return render_template('site_drawings.html', paint_colours=paint_colours)

@app.route('/download_drawing/<drawing_type>')
@login_required
def download_drawing(drawing_type):
    # Define the drawing files mapping
    drawing_files = {
        'water_shutoff': 'water_shutoff_valves.pdf',
        'bc_hydro': 'bc_hydro_site_plan.pdf',
        'bc_gas': 'bc_gas_site_plan.pdf'
    }
    
    if drawing_type not in drawing_files:
        flash('Invalid drawing type.', 'danger')
        return redirect(url_for('site_drawings'))
    
    filename = drawing_files[drawing_type]
    file_path = os.path.join('Uploads', filename)
    
    # Check if file exists
    if not os.path.exists(file_path):
        flash(f'Drawing file not found: {filename}', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Return file for download
    return send_file(file_path, as_attachment=True, download_name=filename)

@app.route('/preview_drawing/<drawing_type>')
@login_required
def preview_drawing(drawing_type):
    # Define the drawing files mapping
    drawing_files = {
        'water_shutoff': 'water_shutoff_valves.pdf',
        'bc_hydro': 'bc_hydro_site_plan.pdf',
        'bc_gas': 'bc_gas_site_plan.pdf'
    }
    
    if drawing_type not in drawing_files:
        flash('Invalid drawing type.', 'danger')
        return redirect(url_for('site_drawings'))
    
    filename = drawing_files[drawing_type]
    file_path = os.path.join('Uploads', filename)
    
    # Check if file exists
    if not os.path.exists(file_path):
        flash(f'Drawing file not found: {filename}', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Return file for inline viewing (not as attachment)
    return send_file(file_path, as_attachment=False, download_name=filename, mimetype='application/pdf')

@app.route('/upload_drawing', methods=['POST'])
@login_required
def upload_drawing():
    # Check if user has permission to upload
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied. Council or admin access required.'}, 403
    
    try:
        # Get form data
        drawing_type = request.form.get('drawing_type')
        file_description = request.form.get('file_description', '')
        
        # Check if file was uploaded
        if 'drawing_file' not in request.files:
            return {'success': False, 'message': 'No file uploaded'}
        
        file = request.files['drawing_file']
        
        # Check if file was selected
        if file.filename == '':
            return {'success': False, 'message': 'No file selected'}
        
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            return {'success': False, 'message': 'Only PDF files are allowed'}
        
        # Validate file size (10MB limit)
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > 10 * 1024 * 1024:  # 10MB
            return {'success': False, 'message': 'File size exceeds 10MB limit'}
        
        # Define target filename based on drawing type
        drawing_files = {
            'water_shutoff': 'water_shutoff_valves.pdf',
            'bc_hydro': 'bc_hydro_site_plan.pdf',
            'bc_gas': 'bc_gas_site_plan.pdf'
        }
        
        if drawing_type not in drawing_files:
            return {'success': False, 'message': 'Invalid drawing type'}
        
        filename = drawing_files[drawing_type]
        file_path = os.path.join('Uploads', filename)
        
        # Create Uploads directory if it doesn't exist
        os.makedirs('Uploads', exist_ok=True)
        
        # Save the file (this will overwrite existing file)
        file.save(file_path)
        
        # Log the upload
        print(f"Drawing uploaded: {filename} by {current_user.username} ({current_user.role})")
        if file_description:
            print(f"Description: {file_description}")
        
        return {
            'success': True, 
            'message': f'Drawing uploaded successfully as {filename}',
            'filename': filename,
            'description': file_description
        }
        
    except Exception as e:
        print(f"Error uploading drawing: {str(e)}")
        return {'success': False, 'message': f'Error uploading file: {str(e)}'}

# Paint Colours API Routes
@app.route('/api/paint_colours', methods=['GET', 'POST'])
@login_required
def api_paint_colours():
    if request.method == 'GET':
        # Get paint colours (only one record expected)
        paint_colours = PaintColours.query.first()
        if paint_colours:
            return {
                'success': True,
                'colours': {
                    'primary_colour_1': paint_colours.primary_colour_1,
                    'primary_colour_2': paint_colours.primary_colour_2,
                    'primary_colour_3': paint_colours.primary_colour_3,
                    'primary_colour_4': paint_colours.primary_colour_4,
                    'paint_notes': paint_colours.paint_notes,
                    'last_updated': paint_colours.last_updated.isoformat() if paint_colours.last_updated else None
                }
            }
        else:
            return {'success': False, 'message': 'No paint colour information found'}
    
    elif request.method == 'POST':
        # Check if user has permission to edit
        if current_user.role not in ['council', 'admin']:
            return {'success': False, 'message': 'Access denied. Council or admin access required.'}, 403
        
        try:
            data = request.get_json()
            
            # Get or create paint colours record
            paint_colours = PaintColours.query.first()
            if not paint_colours:
                paint_colours = PaintColours()
                db.session.add(paint_colours)
            
            # Update fields
            paint_colours.primary_colour_1 = data.get('primary_colour_1', '')
            paint_colours.primary_colour_2 = data.get('primary_colour_2', '')
            paint_colours.primary_colour_3 = data.get('primary_colour_3', '')
            paint_colours.primary_colour_4 = data.get('primary_colour_4', '')
            paint_colours.paint_notes = data.get('paint_notes', '')
            
            # Handle last_updated date
            last_updated = data.get('last_updated')
            if last_updated:
                paint_colours.last_updated = datetime.strptime(last_updated, '%Y-%m-%d').date()
            else:
                paint_colours.last_updated = datetime.now().date()
            
            paint_colours.updated_at = datetime.now()
            
            db.session.commit()
            return {'success': True, 'message': 'Paint colour details saved successfully'}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

# Common Property Changes Routes
@app.route('/common_property_changes')
@login_required
def common_property_changes():
    # Get all changes
    changes = CommonPropertyChanges.query.order_by(CommonPropertyChanges.year.asc(), CommonPropertyChanges.created_at.asc()).all()
    
    # Get unique years and units for filters
    years = sorted([change.year for change in changes], reverse=True)
    units = sorted(list(set([change.unit_number for change in changes])))
    
    return render_template('common_property_changes.html', changes=changes, years=years, units=units)

# RV Rentals Routes
@app.route('/rv_rentals')
@login_required
def rv_rentals():
    # Get all rentals sorted by vehicle type (RV first, then V) and stall number (lowest first)
    # NULL stall numbers will appear last in ASC order
    rentals = RVRental.query.order_by(
        RVRental.vehicle_type.asc(),  # RV comes before V alphabetically
        RVRental.stall_number.asc().nullslast(),  # Lowest stall numbers first, NULLs last
        RVRental.rental_date.desc()   # Then by rental date for records with same stall
    ).all()
    
    # Get all users for resident name lookup
    users = User.query.filter(User.unit_number.isnot(None)).all()
    
    # Get unique units for the dropdown from both rentals and users
    rental_units = set([rental.unit_number for rental in rentals if rental.unit_number])
    user_units = set([user.unit_number for user in users])
    all_units = sorted(list(rental_units.union(user_units)))
    
    return render_template('rv_rentals.html', rentals=rentals, units=all_units, users=users)

@app.route('/rv_rentals/print')
@login_required
def rv_rentals_print():
    # Get all rentals with the same sorting as the main page
    rentals = RVRental.query.order_by(
        RVRental.vehicle_type.asc(),  # RV comes before V alphabetically
        RVRental.stall_number.asc().nullslast(),  # Lowest stall numbers first, NULLs last
        RVRental.rental_date.desc()   # Then by rental date for records with same stall
    ).all()
    
    # Get current date for the report
    from datetime import datetime
    current_date = datetime.now().strftime('%B %d, %Y')
    
    return render_template('rv_rentals_print.html', rentals=rentals, current_date=current_date)

# API endpoint to get resident information by unit number
@app.route('/api/resident/<unit_number>')
def get_resident_info(unit_number):
    try:
        resident = User.query.filter_by(unit_number=unit_number).first()
        if resident:
            return {
                'success': True,
                'resident': {
                    'first_name': resident.first_name,
                    'last_name': resident.last_name,
                    'email': resident.email,
                    'phone': resident.phone,
                    'unit_number': resident.unit_number
                }
            }
        else:
            return {
                'success': False,
                'message': 'No resident found for unit ' + unit_number
            }
    except Exception as e:
        return {
            'success': False,
            'message': str(e)
        }

# RV Rentals API Routes
@app.route('/api/rv_rentals', methods=['GET', 'POST'])
@login_required
def api_rv_rentals():
    if request.method == 'GET':
        # Get all rentals sorted by vehicle type (RV first, then V) and stall number (lowest first)
        # NULL stall numbers will appear last in ASC order
        rentals = RVRental.query.order_by(
            RVRental.vehicle_type.asc(),  # RV comes before V alphabetically
            RVRental.stall_number.asc().nullslast(),  # Lowest stall numbers first, NULLs last
            RVRental.rental_date.desc()   # Then by rental date for records with same stall
        ).all()
        return {
            'success': True,
            'rentals': [{
                'id': rental.id,
                'unit_number': rental.unit_number,
                'resident_name': rental.resident_name,
                'name': rental.name,
                'address': rental.address,
                'email': rental.email,
                'phone': rental.phone,
                'vehicle_type': rental.vehicle_type,
                'rental_date': rental.rental_date.isoformat() if rental.rental_date else None,
                'rental_rate': rental.rental_rate,
                'length': rental.length,
                'license_number': rental.license_number,
                'stall_number': rental.stall_number,
                'notes': rental.notes,
                'status': rental.status,
                'created_at': rental.created_at.isoformat(),
                'updated_at': rental.updated_at.isoformat(),
                'created_by': rental.created_by
            } for rental in rentals]
        }
    
    elif request.method == 'POST':
        try:
            data = request.get_json()
            
            # Validate required fields
            if not data.get('vehicle_type'):
                return {'success': False, 'message': 'Vehicle type is required'}
            if not data.get('rental_date'):
                return {'success': False, 'message': 'Rental date is required'}
            if not data.get('rental_rate'):
                return {'success': False, 'message': 'Rental rate is required'}
            
            # Validate status type and required fields
            status_type = data.get('status_type', '').strip()
            if not status_type:
                return {'success': False, 'message': 'Status type is required'}
            
            if status_type == 'R':
                # Resident - require unit number and resident name
                unit_number = data.get('unit_number', '').strip()
                resident_name = data.get('resident_name', '').strip()
                if not unit_number:
                    return {'success': False, 'message': 'Unit number is required for resident rentals'}
                if not resident_name:
                    return {'success': False, 'message': 'Resident name is required for resident rentals'}
                
                # Create resident rental
                rental = RVRental(
                    unit_number=unit_number,
                    resident_name=resident_name,
                    name=None,
                    address=None,
                    email=None,
                    phone=None,
                    vehicle_type=data['vehicle_type'],
                    rental_date=datetime.strptime(data['rental_date'], '%Y-%m-%d').date(),
                    rental_rate=float(data['rental_rate']),
                    length=data.get('length', '').strip(),
                    license_number=data.get('license_number', '').strip(),
                    stall_number=data.get('stall_number', '').strip(),
                    notes=data.get('notes', '').strip(),
                    status=data.get('status', 'active'),
                    created_by=current_user.id
                )
            else:
                # Non-resident - require name, address, email, phone
                name = data.get('name', '').strip()
                address = data.get('address', '').strip()
                email = data.get('email', '').strip()
                phone = data.get('phone', '').strip()
                
                if not name or not address or not email or not phone:
                    return {'success': False, 'message': 'Name, address, email, and phone are required for non-resident rentals'}
                
                # Create non-resident rental
                rental = RVRental(
                    unit_number=None,
                    resident_name=None,
                    name=name,
                    address=address,
                    email=email,
                    phone=phone,
                    vehicle_type=data['vehicle_type'],
                    rental_date=datetime.strptime(data['rental_date'], '%Y-%m-%d').date(),
                    rental_rate=float(data['rental_rate']),
                    length=data.get('length', '').strip(),
                    license_number=data.get('license_number', '').strip(),
                    stall_number=data.get('stall_number', '').strip(),
                    notes=data.get('notes', '').strip(),
                    status=data.get('status', 'active'),
                    created_by=current_user.id
                )
            
            db.session.add(rental)
            db.session.commit()
            
            return {'success': True, 'message': 'RV rental added successfully', 'rental_id': rental.id}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

@app.route('/api/rv_rentals/<int:rental_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_rv_rental(rental_id):
    rental = RVRental.query.get_or_404(rental_id)
    
    if request.method == 'GET':
        return {
            'success': True,
            'rental': {
                'id': rental.id,
                'unit_number': rental.unit_number,
                'resident_name': rental.resident_name,
                'name': rental.name,
                'address': rental.address,
                'email': rental.email,
                'phone': rental.phone,
                'vehicle_type': rental.vehicle_type,
                'rental_date': rental.rental_date.isoformat() if rental.rental_date else None,
                'rental_rate': rental.rental_rate,
                'length': rental.length,
                'license_number': rental.license_number,
                'stall_number': rental.stall_number,
                'notes': rental.notes,
                'status': rental.status,
                'created_at': rental.created_at.isoformat(),
                'updated_at': rental.updated_at.isoformat(),
                'created_by': rental.created_by
            }
        }
    
    elif request.method == 'PUT':
        try:
            data = request.get_json()
            
            # Validate required fields
            if not data.get('vehicle_type'):
                return {'success': False, 'message': 'Vehicle type is required'}
            if not data.get('rental_date'):
                return {'success': False, 'message': 'Rental date is required'}
            if not data.get('rental_rate'):
                return {'success': False, 'message': 'Rental rate is required'}
            
            # Validate status type and required fields
            status_type = data.get('status_type', '').strip()
            if not status_type:
                return {'success': False, 'message': 'Status type is required'}
            
            if status_type == 'R':
                # Resident - require unit number
                unit_number = data.get('unit_number', '').strip()
                if not unit_number:
                    return {'success': False, 'message': 'Unit number is required for resident rentals'}
                
                # Update resident rental
                rental.unit_number = unit_number
                rental.resident_name = data.get('resident_name', '').strip()
                rental.name = None
                rental.address = None
                rental.email = None
                rental.phone = None
            else:
                # Non-resident - require name, address, email, phone
                name = data.get('name', '').strip()
                address = data.get('address', '').strip()
                email = data.get('email', '').strip()
                phone = data.get('phone', '').strip()
                
                if not name or not address or not email or not phone:
                    return {'success': False, 'message': 'Name, address, email, and phone are required for non-resident rentals'}
                
                # Update non-resident rental
                rental.unit_number = None
                rental.resident_name = None
                rental.name = name
                rental.address = address
                rental.email = email
                rental.phone = phone
            
            # Update common fields
            rental.vehicle_type = data['vehicle_type']
            rental.rental_date = datetime.strptime(data['rental_date'], '%Y-%m-%d').date()
            rental.rental_rate = float(data['rental_rate'])
            rental.length = data.get('length', '').strip()
            rental.license_number = data.get('license_number', '').strip()
            rental.stall_number = data.get('stall_number', '').strip()
            rental.notes = data.get('notes', '').strip()
            rental.status = data.get('status', 'active')
            rental.updated_at = datetime.now()
            
            db.session.commit()
            
            return {'success': True, 'message': 'RV rental updated successfully'}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    elif request.method == 'DELETE':
        try:
            rental_info = f"{rental.unit_number or rental.name or 'Unknown'}"
            db.session.delete(rental)
            db.session.commit()
            
            return {'success': True, 'message': f'RV rental "{rental_info}" deleted successfully'}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

# PDF Rental Merger Route
@app.route('/api/rv_rentals/merge_pdf', methods=['POST'])
@login_required
def merge_pdf_rental():
    """Merge PDF rental data with database rental data"""
    try:
        from pdf_rental_merger import extract_rental_data_from_pdf, merge_with_database_data, generate_rv_rental_form
        
        if 'pdf_file' not in request.files:
            return {'success': False, 'message': 'No PDF file provided'}
        
        pdf_file = request.files['pdf_file']
        rental_id = request.form.get('rental_id')
        
        if pdf_file.filename == '':
            return {'success': False, 'message': 'No file selected'}
        
        if not pdf_file.filename.lower().endswith('.pdf'):
            return {'success': False, 'message': 'File must be a PDF'}
        
        # Save uploaded file temporarily
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            pdf_file.save(tmp_file.name)
            temp_pdf_path = tmp_file.name
        
        try:
            # Extract data from PDF
            extracted_data = extract_rental_data_from_pdf(temp_pdf_path)
            if not extracted_data:
                return {'success': False, 'message': 'Failed to extract data from PDF'}
            
            # Get database data if rental_id provided
            db_data = None
            if rental_id:
                rental = RVRental.query.get(rental_id)
                if rental:
                    db_data = {
                        'id': rental.id,
                        'unit_number': rental.unit_number,
                        'resident_name': rental.resident_name,
                        'name': rental.name,
                        'address': rental.address,
                        'email': rental.email,
                        'phone': rental.phone,
                        'vehicle_type': rental.vehicle_type,
                        'rental_date': rental.rental_date.isoformat() if rental.rental_date else None,
                        'rental_rate': rental.rental_rate,
                        'length': rental.length,
                        'license_number': rental.license_number,
                        'stall_number': rental.stall_number,
                        'notes': rental.notes,
                        'status': rental.status
                    }
            
            # Merge data
            merged_data = merge_with_database_data(extracted_data, db_data)
            
            # Generate new PDF
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"merged_rv_rental_{timestamp}.pdf"
            
            generated_file = generate_rv_rental_form(merged_data, output_filename)
            
            if generated_file:
                return {
                    'success': True, 
                    'message': 'PDF merged successfully',
                    'filename': generated_file,
                    'extracted_data': extracted_data,
                    'merged_data': merged_data
                }
            else:
                return {'success': False, 'message': 'Failed to generate merged PDF'}
                
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_pdf_path)
            except:
                pass
        
    except Exception as e:
        return {'success': False, 'message': f'Error processing PDF: {str(e)}'}

# Common Property Changes API Routes
@app.route('/api/common_property_changes', methods=['GET', 'POST'])
@login_required
def api_common_property_changes():
    if request.method == 'GET':
        # Get all changes
        changes = CommonPropertyChanges.query.order_by(CommonPropertyChanges.year.asc(), CommonPropertyChanges.created_at.asc()).all()
        return {
            'success': True,
            'changes': [{
                'id': change.id,
                'project_code': change.project_code,
                'unit_number': change.unit_number,
                'cp_code': change.cp_code,
                'improvement_description': change.improvement_description,
                'year': change.year,
                'cost': change.cost,
                'contractor': change.contractor,
                'status': change.status,
                'notes': change.notes,
                'created_at': change.created_at.isoformat(),
                'updated_at': change.updated_at.isoformat(),
                'created_by': change.created_by,
                'images': [{
                    'id': img.id,
                    'filename': img.filename,
                    'original_filename': img.original_filename,
                    'upload_date': img.upload_date.isoformat(),
                    'file_size': img.file_size
                } for img in change.images]
            } for change in changes]
        }
    
    elif request.method == 'POST':
        # Check if user has permission to add
        if current_user.role not in ['council', 'admin']:
            return {'success': False, 'message': 'Access denied. Council or admin access required.'}, 403
        
        try:
            # Handle both form data (with files) and JSON data
            if request.content_type and 'application/json' in request.content_type:
                data = request.get_json()
            else:
                data = request.form.to_dict()
            
            # Validate required fields
            required_fields = ['project_code', 'unit_number', 'cp_code', 'improvement_description', 'year']
            for field in required_fields:
                if not data.get(field):
                    return {'success': False, 'message': f'{field.replace("_", " ").title()} is required'}
            
            # Check if project code already exists
            existing = CommonPropertyChanges.query.filter_by(project_code=data['project_code']).first()
            if existing:
                return {'success': False, 'message': 'Project code already exists'}
            
            # Create new change
            change = CommonPropertyChanges(
                project_code=data['project_code'],
                unit_number=data['unit_number'],
                cp_code=data['cp_code'],
                improvement_description=data['improvement_description'],
                year=int(data['year']),
                cost=float(data['cost']) if data.get('cost') else None,
                contractor=data.get('contractor', ''),
                status=data.get('status', 'completed'),
                notes=data.get('notes', ''),
                created_by=current_user.id
            )
            
            db.session.add(change)
            db.session.commit()
            
            # Handle image uploads if present
            uploaded_files = []
            if 'images' in request.files:
                images = request.files.getlist('images')
                for image in images:
                    if image and image.filename and allowed_file(image.filename):
                        # Generate unique filename
                        original_filename = secure_filename(image.filename)
                        file_extension = original_filename.rsplit('.', 1)[1].lower()
                        unique_filename = f"{uuid.uuid4()}.{file_extension}"
                        
                        # Save file
                        image_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                        image.save(image_path)
                        
                        # Get file size
                        file_size = os.path.getsize(image_path)
                        
                        # Create image record
                        property_image = PropertyChangeImage(
                            property_change_id=change.id,
                            filename=unique_filename,
                            original_filename=original_filename,
                            file_size=file_size
                        )
                        
                        db.session.add(property_image)
                        uploaded_files.append(original_filename)
                
                db.session.commit()
            
            message = 'Property change added successfully'
            if uploaded_files:
                message += f' with {len(uploaded_files)} image(s)'
            
            return {'success': True, 'message': message, 'change_id': change.id}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

@app.route('/api/common_property_changes/<int:change_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_common_property_change(change_id):
    change = CommonPropertyChanges.query.get_or_404(change_id)
    
    if request.method == 'GET':
        return {
            'success': True,
            'change': {
                'id': change.id,
                'project_code': change.project_code,
                'unit_number': change.unit_number,
                'cp_code': change.cp_code,
                'improvement_description': change.improvement_description,
                'year': change.year,
                'cost': change.cost,
                'contractor': change.contractor,
                'status': change.status,
                'notes': change.notes,
                'created_at': change.created_at.isoformat(),
                'updated_at': change.updated_at.isoformat(),
                'created_by': change.created_by,
                'images': [{
                    'id': img.id,
                    'filename': img.filename,
                    'original_filename': img.original_filename,
                    'upload_date': img.upload_date.isoformat(),
                    'file_size': img.file_size
                } for img in change.images]
            }
        }
    
    elif request.method == 'PUT':
        # Check if user has permission to edit
        if current_user.role not in ['council', 'admin']:
            return {'success': False, 'message': 'Access denied. Council or admin access required.'}, 403
        
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['project_code', 'unit_number', 'cp_code', 'improvement_description', 'year']
            for field in required_fields:
                if not data.get(field):
                    return {'success': False, 'message': f'{field.replace("_", " ").title()} is required'}
            
            # Check if project code already exists (excluding current record)
            existing = CommonPropertyChanges.query.filter(
                CommonPropertyChanges.project_code == data['project_code'],
                CommonPropertyChanges.id != change_id
            ).first()
            if existing:
                return {'success': False, 'message': 'Project code already exists'}
            
            # Update fields
            change.project_code = data['project_code']
            change.unit_number = data['unit_number']
            change.cp_code = data['cp_code']
            change.improvement_description = data['improvement_description']
            change.year = int(data['year'])
            change.cost = float(data['cost']) if data.get('cost') else None
            change.contractor = data.get('contractor', '')
            change.status = data.get('status', 'completed')
            change.notes = data.get('notes', '')
            change.updated_at = datetime.now()
            
            db.session.commit()
            
            return {'success': True, 'message': 'Property change updated successfully'}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}
    
    elif request.method == 'DELETE':
        # Check if user has permission to delete
        if current_user.role not in ['council', 'admin']:
            return {'success': False, 'message': 'Access denied. Council or admin access required.'}, 403
        
        try:
            project_code = change.project_code
            db.session.delete(change)
            db.session.commit()
            
            return {'success': True, 'message': f'Property change "{project_code}" deleted successfully'}
            
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}

# Contact Options Maintenance Routes
@app.route('/admin/contact_options')
@login_required
def contact_options_maintenance():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    categories = ContactCategory.query.order_by(ContactCategory.name).all()
    trades = ContactTrade.query.order_by(ContactTrade.name).all()
    return render_template('maintenance.html', categories=categories, trades=trades)

@app.route('/admin/contact_options/add_category', methods=['POST'])
@login_required
def add_category():
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', True))
        
        if not name:
            return {'success': False, 'message': 'Name is required'}
        
        # Check if category already exists
        existing = ContactCategory.query.filter_by(name=name).first()
        if existing:
            return {'success': False, 'message': 'Category already exists'}
        
        category = ContactCategory(
            name=name,
            description=description,
            is_active=is_active
        )
        
        db.session.add(category)
        db.session.commit()
        
        return {'success': True, 'message': 'Category added successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/add_trade', methods=['POST'])
@login_required
def add_trade():
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', True))
        
        if not name:
            return {'success': False, 'message': 'Name is required'}
        
        # Check if trade already exists
        existing = ContactTrade.query.filter_by(name=name).first()
        if existing:
            return {'success': False, 'message': 'Trade already exists'}
        
        trade = ContactTrade(
            name=name,
            description=description,
            is_active=is_active
        )
        
        db.session.add(trade)
        db.session.commit()
        
        return {'success': True, 'message': 'Trade added successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/edit_category/<int:category_id>', methods=['POST'])
@login_required
def edit_category(category_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        category = ContactCategory.query.get_or_404(category_id)
        data = request.get_json()
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', True))
        
        if not name:
            return {'success': False, 'message': 'Name is required'}
        
        # Check if another category with this name exists
        existing = ContactCategory.query.filter(ContactCategory.name == name, ContactCategory.id != category_id).first()
        if existing:
            return {'success': False, 'message': 'Category name already exists'}
        
        category.name = name
        category.description = description
        category.is_active = is_active
        category.updated_at = datetime.now()
        
        db.session.commit()
        
        return {'success': True, 'message': 'Category updated successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/edit_trade/<int:trade_id>', methods=['POST'])
@login_required
def edit_trade(trade_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        trade = ContactTrade.query.get_or_404(trade_id)
        data = request.get_json()
        
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', True))
        
        if not name:
            return {'success': False, 'message': 'Name is required'}
        
        # Check if another trade with this name exists
        existing = ContactTrade.query.filter(ContactTrade.name == name, ContactTrade.id != trade_id).first()
        if existing:
            return {'success': False, 'message': 'Trade name already exists'}
        
        trade.name = name
        trade.description = description
        trade.is_active = is_active
        trade.updated_at = datetime.now()
        
        db.session.commit()
        
        return {'success': True, 'message': 'Trade updated successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/toggle_category/<int:category_id>', methods=['POST'])
@login_required
def toggle_category(category_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        category = ContactCategory.query.get_or_404(category_id)
        category.is_active = not category.is_active
        category.updated_at = datetime.now()
        
        db.session.commit()
        
        return {'success': True, 'message': f'Category {"activated" if category.is_active else "deactivated"} successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/toggle_trade/<int:trade_id>', methods=['POST'])
@login_required
def toggle_trade(trade_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        trade = ContactTrade.query.get_or_404(trade_id)
        trade.is_active = not trade.is_active
        trade.updated_at = datetime.now()
        
        db.session.commit()
        
        return {'success': True, 'message': f'Trade {"activated" if trade.is_active else "deactivated"} successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/delete_category/<int:category_id>', methods=['POST'])
@login_required
def delete_category(category_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        category = ContactCategory.query.get_or_404(category_id)
        
        # Check if category is in use
        contacts_using = Contact.query.filter_by(category=category.name).count()
        if contacts_using > 0:
            return {'success': False, 'message': f'Cannot delete category. It is used by {contacts_using} contact(s).'}
        
        db.session.delete(category)
        db.session.commit()
        
        return {'success': True, 'message': 'Category deleted successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/delete_trade/<int:trade_id>', methods=['POST'])
@login_required
def delete_trade(trade_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        trade = ContactTrade.query.get_or_404(trade_id)
        
        # Check if trade is in use
        contacts_using = Contact.query.filter_by(trade=trade.name).count()
        if contacts_using > 0:
            return {'success': False, 'message': f'Cannot delete trade. It is used by {contacts_using} contact(s).'}
        
        db.session.delete(trade)
        db.session.commit()
        
        return {'success': True, 'message': 'Trade deleted successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

# Community Information Management Routes
@app.route('/admin/community_info')
@login_required
def community_info():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Get or create community info
    community_info = CommunityInfo.query.first()
    if not community_info:
        # Create default community info if none exists
        community_info = CommunityInfo()
        db.session.add(community_info)
        db.session.commit()
    
    return render_template('admin/community_info.html', community_info=community_info)

@app.route('/admin/community_info/edit', methods=['GET', 'POST'])
@login_required
def edit_community_info():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Get or create community info
    community_info = CommunityInfo.query.first()
    if not community_info:
        community_info = CommunityInfo()
        db.session.add(community_info)
        db.session.commit()
    
    if request.method == 'POST':
        try:
            # Update community info with form data
            community_info.community_name = request.form.get('community_name', community_info.community_name)
            community_info.total_units = int(request.form.get('total_units', community_info.total_units))
            community_info.total_residents = int(request.form.get('total_residents', community_info.total_residents))
            community_info.pool_status = request.form.get('pool_status', community_info.pool_status)
            community_info.clubhouse_status = request.form.get('clubhouse_status', community_info.clubhouse_status)
            community_info.maintenance_pending = int(request.form.get('maintenance_pending', community_info.maintenance_pending))
            community_info.property_manager_name = request.form.get('property_manager_name', '')
            community_info.property_manager_email = request.form.get('property_manager_email', '')
            community_info.property_manager_phone = request.form.get('property_manager_phone', '')
            community_info.strata_corporation_number = request.form.get('strata_corporation_number', '')
            community_info.address = request.form.get('address', '')
            community_info.city = request.form.get('city', '')
            community_info.province = request.form.get('province', '')
            community_info.postal_code = request.form.get('postal_code', '')
            community_info.emergency_contact = request.form.get('emergency_contact', '')
            community_info.emergency_phone = request.form.get('emergency_phone', '')
            community_info.website = request.form.get('website', '')
            community_info.notes = request.form.get('notes', '')
            community_info.updated_at = datetime.now()
            
            db.session.commit()
            flash('Community information updated successfully!', 'success')
            return redirect(url_for('community_info'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating community information: {str(e)}', 'danger')
    
    return render_template('admin/edit_community_info.html', community_info=community_info)

@app.route('/bylaws')
@login_required
def bylaws():
    # Get search parameters
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '').strip()
    
    # Build query
    query = Bylaw.query
    
    # Apply search filter
    if search_query:
        query = query.filter(
            db.or_(
                Bylaw.title.contains(search_query),
                Bylaw.content.contains(search_query),
                Bylaw.category.contains(search_query)
            )
        )
    
    # Apply category filter
    if category_filter:
        if category_filter == 'bylaws':
            query = query.filter(Bylaw.category.in_(['bylaws', 'rules']))
        else:
            query = query.filter(Bylaw.category == category_filter)
    
    # Get filtered documents
    documents = query.order_by(Bylaw.created_at.desc()).all()
    
    # Count documents by category
    bylaws_count = Bylaw.query.filter(Bylaw.category.in_(['bylaws', 'rules'])).count()
    minutes_count = Bylaw.query.filter_by(category='minutes').count()
    forms_count = Bylaw.query.filter_by(category='forms').count()
    finance_count = Bylaw.query.filter_by(category='finance').count()
    
    # Get the most recent bylaws/rules PDF (any PDF file, not requiring content)
    most_recent_bylaws = Bylaw.query.filter(
        Bylaw.category.in_(['bylaws', 'rules']),
        Bylaw.file_name.isnot(None),
        Bylaw.file_name.like('%.pdf')
    ).order_by(Bylaw.created_at.desc()).first()
    
    # Get the most recent minutes PDF (any PDF file, not requiring content)
    most_recent_minutes = Bylaw.query.filter(
        Bylaw.category == 'minutes',
        Bylaw.file_name.isnot(None),
        Bylaw.file_name.like('%.pdf')
    ).order_by(Bylaw.created_at.desc()).first()
    
    # Get the most recent forms PDF (any PDF file, not requiring content)
    most_recent_forms = Bylaw.query.filter(
        Bylaw.category == 'forms',
        Bylaw.file_name.isnot(None),
        Bylaw.file_name.like('%.pdf')
    ).order_by(Bylaw.created_at.desc()).first()
    
    # Get the most recent finance PDF (any PDF file, not requiring content)
    most_recent_finance = Bylaw.query.filter(
        Bylaw.category == 'finance',
        Bylaw.file_name.isnot(None),
        Bylaw.file_name.like('%.pdf')
    ).order_by(Bylaw.created_at.desc()).first()
    
    return render_template('bylaws.html', 
                         documents=documents,
                         bylaws_count=bylaws_count,
                         minutes_count=minutes_count,
                         forms_count=forms_count,
                         finance_count=finance_count,
                         most_recent_bylaws=most_recent_bylaws,
                         most_recent_minutes=most_recent_minutes,
                         most_recent_forms=most_recent_forms,
                         most_recent_finance=most_recent_finance,
                         search_query=search_query,
                         category_filter=category_filter)

@app.route('/add_document', methods=['POST'])
@login_required
def add_document():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    try:
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        category = request.form.get('category', '').strip()
        effective_date_str = request.form.get('effective_date', '').strip()
        
        if not title:
            flash('Document title is required.', 'danger')
            return redirect(url_for('bylaws'))
        
        # Parse effective date
        effective_date = None
        if effective_date_str:
            try:
                effective_date = datetime.strptime(effective_date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Invalid effective date format.', 'danger')
                return redirect(url_for('bylaws'))
        
        # Handle file upload
        file_name = None
        file_data = None
        file_size = None
        file_type = None
        
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename != '':
                if allowed_file(file.filename):
                    # Read file data into memory
                    file_data = file.read()
                    file_name = secure_filename(file.filename)
                    file_size = len(file_data)
                    file_type = file.content_type or 'application/octet-stream'
                else:
                    # Get the actual file extension for better error message
                    file_ext = get_file_extension(file.filename)
                    flash(f'File type not allowed. File: "{file.filename}" (extension: "{file_ext}"). Allowed types: txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, ppt, pptx, bmp, tiff, svg, webp, rtf, odt, ods, odp, csv, zip, rar, 7z', 'danger')
                    return redirect(url_for('bylaws'))
        
        # Validate that either content or file is provided
        if not content and not file_name:
            flash('Either document content or a file must be provided.', 'danger')
            return redirect(url_for('bylaws'))
        
        # Create new document
        document = Bylaw(
            title=title,
            content=content,
            category=category,
            effective_date=effective_date,
            file_name=file_name,
            file_data=file_data,
            file_size=file_size,
            file_type=file_type
        )
        
        db.session.add(document)
        db.session.commit()
        
        flash('Document added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding document: {str(e)}', 'danger')
    
    return redirect(url_for('bylaws'))

@app.route('/view_document/<int:document_id>')
@login_required
def view_document(document_id):
    """View a document within the app"""
    document = Bylaw.query.get_or_404(document_id)
    
    # Get search parameters to maintain them when returning
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '').strip()
    
    return render_template('view_document.html', 
                         document=document,
                         search_query=search_query,
                         category_filter=category_filter)

@app.route('/download_document/<int:document_id>')
@login_required
def download_document(document_id):
    """Download/view a document file"""
    document = Bylaw.query.get_or_404(document_id)
    
    # Check if file exists as BLOB data
    if document.file_data:
        try:
            from io import BytesIO
            return send_file(
                BytesIO(document.file_data),
                as_attachment=False,  # Display in browser instead of downloading
                download_name=document.file_name,
                mimetype=document.file_type
            )
        except Exception as e:
            flash(f'Error opening file: {str(e)}', 'danger')
            return redirect(url_for('bylaws'))
    
    # Fallback to file system for legacy files
    elif document.file_path and os.path.exists(document.file_path):
        try:
            return send_file(
                document.file_path,
                as_attachment=False,  # Display in browser instead of downloading
                download_name=document.file_name,
                mimetype=document.file_type
            )
        except Exception as e:
            flash(f'Error opening file: {str(e)}', 'danger')
            return redirect(url_for('bylaws'))
    
    else:
        flash('File not found.', 'danger')
        return redirect(url_for('bylaws'))

@app.route('/edit_document/<int:document_id>', methods=['GET', 'POST'])
@login_required
def edit_document(document_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    document = Bylaw.query.get_or_404(document_id)
    
    if request.method == 'POST':
        try:
            document.title = request.form.get('title', '').strip()
            document.content = request.form.get('content', '').strip()
            document.category = request.form.get('category', '').strip()
            
            if not document.title:
                flash('Document title is required.', 'danger')
                return redirect(url_for('bylaws'))
            
            effective_date_str = request.form.get('effective_date', '').strip()
            if effective_date_str:
                try:
                    document.effective_date = datetime.strptime(effective_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid effective date format.', 'danger')
                    return redirect(url_for('bylaws'))
            else:
                document.effective_date = None
            
            # Handle file upload if provided
            if 'file' in request.files:
                file = request.files['file']
                if file and file.filename != '':
                    if allowed_file(file.filename):
                        # Read file data into memory and update document
                        document.file_data = file.read()
                        document.file_name = secure_filename(file.filename)
                        document.file_size = len(document.file_data)
                        document.file_type = file.content_type or 'application/octet-stream'
                    else:
                        # Get the actual file extension for better error message
                        file_ext = get_file_extension(file.filename)
                        flash(f'File type not allowed. File: "{file.filename}" (extension: "{file_ext}"). Allowed types: txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, ppt, pptx, bmp, tiff, svg, webp, rtf, odt, ods, odp, csv, zip, rar, 7z', 'danger')
                        return redirect(url_for('bylaws'))
            
            # Validate that either content or file is provided
            if not document.content and not document.file_name:
                flash('Either document content or a file must be provided.', 'danger')
                return redirect(url_for('bylaws'))
            
            document.updated_at = datetime.now()
            
            db.session.commit()
            flash('Document updated successfully!', 'success')
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating document: {str(e)}', 'danger')
        
        return redirect(url_for('bylaws'))
    
    return render_template('edit_document.html', document=document)

@app.route('/delete_document/<int:document_id>', methods=['POST'])
@login_required
def delete_document(document_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    try:
        document = Bylaw.query.get_or_404(document_id)
        db.session.delete(document)
        db.session.commit()
        flash('Document deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting document: {str(e)}', 'danger')
    
    return redirect(url_for('bylaws'))

@app.route('/clubhouse')
@login_required
def clubhouse():
    # Get upcoming bookings for display
    upcoming_bookings = ClubhouseBooking.query.filter(
        ClubhouseBooking.event_date >= datetime.now().date(),
        ClubhouseBooking.status.in_(['pending', 'approved'])
    ).order_by(ClubhouseBooking.event_date, ClubhouseBooking.start_time).all()
    
    # Get residents for admin booking (if user is admin/council)
    residents = []
    if current_user.role in ['admin', 'council']:
        residents = Contact.query.filter_by(contact_type='resident').order_by(
            Contact.unit_number.asc().nullslast(),
            Contact.name.asc()
        ).all()
    
    return render_template('clubhouse.html', upcoming_bookings=upcoming_bookings, residents=residents)

@app.route('/book_clubhouse', methods=['POST'])
@login_required
def book_clubhouse():
    try:
        # Get form data
        event_date_str = request.form.get('event_date')
        start_time = request.form.get('start_time')
        duration = int(request.form.get('duration'))
        expected_guests = int(request.form.get('expected_guests'))
        event_type = request.form.get('event_type')
        event_description = request.form.get('event_description')
        
        # Validate required fields
        if not all([event_date_str, start_time, duration, expected_guests, event_type, event_description]):
            return {'success': False, 'message': 'All fields are required.'}
        
        # Parse event date
        try:
            event_date = datetime.strptime(event_date_str, '%Y-%m-%d').date()
        except ValueError:
            return {'success': False, 'message': 'Invalid date format.'}
        
        # Check if date is in the past
        if event_date < datetime.now().date():
            return {'success': False, 'message': 'Cannot book clubhouse for past dates.'}
        
        # Check for conflicting bookings
        end_time = datetime.strptime(start_time, '%H:%M').time()
        end_hour = end_time.hour + duration
        end_time_str = f"{end_hour:02d}:00"
        
        conflicting_booking = ClubhouseBooking.query.filter(
            ClubhouseBooking.event_date == event_date,
            ClubhouseBooking.status.in_(['pending', 'approved']),
            db.or_(
                # New booking starts during existing booking
                db.and_(
                    ClubhouseBooking.start_time <= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") > start_time
                ),
                # New booking ends during existing booking
                db.and_(
                    ClubhouseBooking.start_time < end_time_str,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") >= end_time_str
                ),
                # New booking contains existing booking
                db.and_(
                    ClubhouseBooking.start_time >= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") <= end_time_str
                )
            )
        ).first()
        
        if conflicting_booking:
            return {'success': False, 'message': 'Time slot is already booked. Please choose a different time.'}
        
        # Create new booking
        booking = ClubhouseBooking(
            event_date=event_date,
            start_time=start_time,
            duration=duration,
            expected_guests=expected_guests,
            event_type=event_type,
            event_description=event_description,
            booked_by=current_user.id
        )
        
        db.session.add(booking)
        db.session.commit()
        
        return {'success': True, 'message': 'Clubhouse booking submitted successfully! You will receive confirmation once approved.'}
        
    except Exception as e:
        db.session.rollback()
        print(f"Error booking clubhouse: {str(e)}")
        return {'success': False, 'message': f'Error processing booking: {str(e)}'}

@app.route('/get_booking/<int:booking_id>')
@login_required
def get_booking(booking_id):
    """Get booking details for viewing/editing"""
    try:
        booking = ClubhouseBooking.query.get_or_404(booking_id)
        
        # Check if user can view this booking
        if booking.booked_by != current_user.id and current_user.role not in ['admin', 'council'] and booking.booked_by >= 0:
            return {'success': False, 'message': 'Access denied.'}
        
        # Get booker name
        booker_name = 'Unknown'
        if booking.booked_by < 0:
            # Contact table resident
            contact_id = -booking.booked_by
            contact = Contact.query.get(contact_id)
            if contact:
                booker_name = contact.name
        else:
            # User table resident
            if booking.booker:
                booker_name = f"{booking.booker.first_name} {booking.booker.last_name}"
        
        return {
            'success': True,
            'booking': {
                'id': booking.id,
                'event_date': booking.event_date.strftime('%Y-%m-%d'),
                'start_time': booking.start_time,
                'duration': booking.duration,
                'expected_guests': booking.expected_guests,
                'event_type': booking.event_type,
                'event_description': booking.event_description,
                'status': booking.status,
                'booked_by': booking.booked_by,
                'booker_name': booker_name
            }
        }
    except Exception as e:
        return {'success': False, 'message': f'Error loading booking: {str(e)}'}

@app.route('/update_booking/<int:booking_id>', methods=['POST'])
@login_required
def update_booking(booking_id):
    """Update an existing booking"""
    try:
        booking = ClubhouseBooking.query.get_or_404(booking_id)
        
        # Check if user can edit this booking
        if booking.booked_by != current_user.id and current_user.role not in ['admin', 'council']:
            return {'success': False, 'message': 'Access denied.'}
        
        # Check if booking can be edited
        if booking.status not in ['pending', 'approved']:
            return {'success': False, 'message': 'This booking cannot be edited.'}
        
        # Get form data
        event_date_str = request.form.get('event_date')
        start_time = request.form.get('start_time')
        duration = int(request.form.get('duration'))
        expected_guests = int(request.form.get('expected_guests'))
        event_type = request.form.get('event_type')
        event_description = request.form.get('event_description')
        
        # Validate required fields
        if not all([event_date_str, start_time, duration, expected_guests, event_type, event_description]):
            return {'success': False, 'message': 'All fields are required.'}
        
        # Parse event date
        try:
            event_date = datetime.strptime(event_date_str, '%Y-%m-%d').date()
        except ValueError:
            return {'success': False, 'message': 'Invalid date format.'}
        
        # Check if date is in the past
        if event_date < datetime.now().date():
            return {'success': False, 'message': 'Cannot book clubhouse for past dates.'}
        
        # Check for conflicting bookings (excluding current booking)
        end_time = datetime.strptime(start_time, '%H:%M').time()
        end_hour = end_time.hour + duration
        end_time_str = f"{end_hour:02d}:00"
        
        conflicting_booking = ClubhouseBooking.query.filter(
            ClubhouseBooking.id != booking_id,
            ClubhouseBooking.event_date == event_date,
            ClubhouseBooking.status.in_(['pending', 'approved']),
            db.or_(
                # New booking starts during existing booking
                db.and_(
                    ClubhouseBooking.start_time <= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") > start_time
                ),
                # New booking ends during existing booking
                db.and_(
                    ClubhouseBooking.start_time < end_time_str,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") >= end_time_str
                ),
                # New booking contains existing booking
                db.and_(
                    ClubhouseBooking.start_time >= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") <= end_time_str
                )
            )
        ).first()
        
        if conflicting_booking:
            return {'success': False, 'message': 'Time slot is already booked. Please choose a different time.'}
        
        # Update booking
        booking.event_date = event_date
        booking.start_time = start_time
        booking.duration = duration
        booking.expected_guests = expected_guests
        booking.event_type = event_type
        booking.event_description = event_description
        booking.updated_at = datetime.now()
        
        # If booking was approved and being edited, reset to pending for re-approval
        if booking.status == 'approved':
            booking.status = 'pending'
        
        db.session.commit()
        
        return {'success': True, 'message': 'Booking updated successfully! It will need to be re-approved if it was previously approved.'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Error updating booking: {str(e)}'}

@app.route('/booking_action/<int:booking_id>', methods=['POST'])
@login_required
def booking_action(booking_id):
    """Handle booking actions (cancel, approve, reject)"""
    try:
        booking = ClubhouseBooking.query.get_or_404(booking_id)
        data = request.get_json()
        action = data.get('action')
        
        if action == 'cancel':
            # Check if user can cancel this booking
            # Allow if: user made the booking (and it's a user booking) OR user is admin/council
            can_cancel = False
            if current_user.role in ['admin', 'council']:
                can_cancel = True
            elif booking.booked_by == current_user.id and booking.booked_by > 0:
                can_cancel = True
            
            if not can_cancel:
                return {'success': False, 'message': 'Access denied.'}
            
            if booking.status not in ['pending', 'approved']:
                return {'success': False, 'message': 'This booking cannot be cancelled.'}
            
            booking.status = 'cancelled'
            booking.updated_at = datetime.now()
            db.session.commit()
            
            return {'success': True, 'message': 'Booking cancelled successfully!'}
        
        elif action in ['approve', 'reject']:
            # Check if user can approve/reject (admin/council only)
            if current_user.role not in ['admin', 'council']:
                return {'success': False, 'message': 'Access denied. Admin or council access required.'}
            
            if booking.status != 'pending':
                return {'success': False, 'message': 'Only pending bookings can be approved or rejected.'}
            
            booking.status = 'approved' if action == 'approve' else 'rejected'
            booking.updated_at = datetime.now()
            db.session.commit()
            
            status_text = 'approved' if action == 'approve' else 'rejected'
            return {'success': True, 'message': f'Booking {status_text} successfully!'}
        
        else:
            return {'success': False, 'message': 'Invalid action.'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Error processing action: {str(e)}'}

@app.route('/get_residents')
@login_required
def get_residents():
    """Get list of residents for admin booking from Contact table"""
    if current_user.role not in ['admin', 'council']:
        return {'success': False, 'message': 'Access denied.'}
    
    try:
        residents = Contact.query.filter_by(contact_type='resident').order_by(
            Contact.unit_number.asc().nullslast(),
            Contact.name.asc()
        ).all()
        residents_data = []
        for resident in residents:
            # Split name into first and last name
            name_parts = resident.name.split(' ', 1)
            first_name = name_parts[0] if name_parts else ''
            last_name = name_parts[1] if len(name_parts) > 1 else ''
            
            residents_data.append({
                'id': resident.id,
                'name': resident.name,
                'first_name': first_name,
                'last_name': last_name,
                'unit_number': resident.unit_number or 'N/A',
                'email': resident.email or '',
                'phone': resident.phone or ''
            })
        
        return {'success': True, 'residents': residents_data}
    except Exception as e:
        return {'success': False, 'message': f'Error loading residents: {str(e)}'}

@app.route('/admin_book_clubhouse', methods=['POST'])
@login_required
def admin_book_clubhouse():
    """Admin creates a booking for a resident"""
    if current_user.role not in ['admin', 'council']:
        return {'success': False, 'message': 'Access denied. Admin or council access required.'}
    
    try:
        # Get form data
        renter_id = int(request.form.get('renter_id'))
        event_date_str = request.form.get('event_date')
        start_time = request.form.get('start_time')
        duration = int(request.form.get('duration'))
        expected_guests = int(request.form.get('expected_guests'))
        event_type = request.form.get('event_type')
        event_description = request.form.get('event_description')
        booking_status = request.form.get('booking_status', 'pending')
        
        # Validate required fields
        if not all([renter_id, event_date_str, start_time, duration, expected_guests, event_type, event_description]):
            return {'success': False, 'message': 'All fields are required.'}
        
        # Check if renter exists in Contact table
        renter = Contact.query.get(renter_id)
        if not renter or renter.contact_type != 'resident':
            return {'success': False, 'message': 'Selected renter not found.'}
        
        # Parse event date
        try:
            event_date = datetime.strptime(event_date_str, '%Y-%m-%d').date()
        except ValueError:
            return {'success': False, 'message': 'Invalid date format.'}
        
        # Check if date is in the past
        if event_date < datetime.now().date():
            return {'success': False, 'message': 'Cannot book clubhouse for past dates.'}
        
        # Check for conflicting bookings
        end_time = datetime.strptime(start_time, '%H:%M').time()
        end_hour = end_time.hour + duration
        end_time_str = f"{end_hour:02d}:00"
        
        conflicting_booking = ClubhouseBooking.query.filter(
            ClubhouseBooking.event_date == event_date,
            ClubhouseBooking.status.in_(['pending', 'approved']),
            db.or_(
                # New booking starts during existing booking
                db.and_(
                    ClubhouseBooking.start_time <= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") > start_time
                ),
                # New booking ends during existing booking
                db.and_(
                    ClubhouseBooking.start_time < end_time_str,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") >= end_time_str
                ),
                # New booking contains existing booking
                db.and_(
                    ClubhouseBooking.start_time >= start_time,
                    db.func.time(ClubhouseBooking.start_time, f"+{ClubhouseBooking.duration} hours") <= end_time_str
                )
            )
        ).first()
        
        if conflicting_booking:
            return {'success': False, 'message': 'Time slot is already booked. Please choose a different time.'}
        
        # For admin bookings with Contact table residents, we need to handle this differently
        # Since ClubhouseBooking expects a User ID, we'll store the Contact ID in a special way
        # We'll use a negative ID to indicate it's a Contact table resident
        contact_booking_id = -renter_id  # Negative ID to indicate Contact table
        
        # Create new booking
        booking = ClubhouseBooking(
            event_date=event_date,
            start_time=start_time,
            duration=duration,
            expected_guests=expected_guests,
            event_type=event_type,
            event_description=event_description,
            status=booking_status,
            booked_by=contact_booking_id  # Store negative Contact ID
        )
        
        db.session.add(booking)
        db.session.commit()
        
        status_text = 'created and approved' if booking_status == 'approved' else 'created and pending approval'
        return {'success': True, 'message': f'Booking {status_text} for {renter.name} (Unit {renter.unit_number or "N/A"})!'}
        
    except Exception as e:
        db.session.rollback()
        print(f"Error in admin booking: {str(e)}")
        return {'success': False, 'message': f'Error creating booking: {str(e)}'}

@app.route('/download_rental_agreement/<int:booking_id>')
@login_required
def download_rental_agreement(booking_id):
    """Generate and download rental agreement PDF for a booking"""
    try:
        booking = ClubhouseBooking.query.get_or_404(booking_id)
        
        # Check if user can download this agreement
        if booking.booked_by != current_user.id and current_user.role not in ['admin', 'council'] and booking.booked_by >= 0:
            flash('Access denied.', 'danger')
            return redirect(url_for('clubhouse'))
        
        # Get renter information
        renter_info = None
        if booking.booked_by < 0:
            # Contact table resident
            contact_id = -booking.booked_by
            contact = Contact.query.get(contact_id)
            if contact:
                renter_info = {
                    'name': contact.name,
                    'unit_number': contact.unit_number or 'N/A',
                    'phone': contact.phone or '',
                    'email': contact.email or ''
                }
        
        # Get terms from database
        terms = None
        try:
            db_terms = ClubhouseTerm.query.filter_by(is_active=True).order_by(ClubhouseTerm.term_number.asc()).all()
            if db_terms:
                terms = [f"{term.term_number}. {term.content}" for term in db_terms]
        except Exception as e:
            print(f"Error fetching terms from database: {str(e)}")
            # terms will remain None and PDF will use fallback terms
        
        # Generate PDF
        try:
            # Try the advanced PDF generation first
            filename = generate_clubhouse_rental_agreement(booking, current_user, renter_info, terms)
        except Exception as e:
            print(f"Advanced PDF generation failed: {str(e)}")
            # Fallback to simple PDF generation
            filename = generate_simple_rental_form(booking, current_user, renter_info, terms)
        
        if not filename or not os.path.exists(filename):
            flash('Error generating rental agreement.', 'danger')
            return redirect(url_for('clubhouse'))
        
        # Create a proper filename for download
        date_str = booking.event_date.strftime('%Y%m%d')
        download_filename = f"Clubhouse_Rental_Agreement_{booking.id}_{date_str}.pdf"
        
        # Send the file
        return send_file(
            filename,
            as_attachment=True,
            download_name=download_filename,
            mimetype='application/pdf'
        )
        
    except Exception as e:
        print(f"Error in download_rental_agreement: {str(e)}")
        flash('Error generating rental agreement.', 'danger')
        return redirect(url_for('clubhouse'))

@app.route('/clubhouse_terms')
@login_required
def clubhouse_terms():
    """Manage clubhouse terms and conditions"""
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Admin or council access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    terms = ClubhouseTerm.query.filter_by(is_active=True).order_by(ClubhouseTerm.term_number.asc()).all()
    return render_template('clubhouse_terms.html', terms=terms)

@app.route('/edit_clubhouse_term/<int:term_id>', methods=['GET', 'POST'])
@login_required
def edit_clubhouse_term(term_id):
    """Edit a clubhouse term"""
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Admin or council access required.', 'danger')
        return redirect(url_for('clubhouse_terms'))
    
    term = ClubhouseTerm.query.get_or_404(term_id)
    
    if request.method == 'POST':
        try:
            term.content = request.form.get('content', '').strip()
            if not term.content:
                flash('Term content cannot be empty.', 'danger')
                return render_template('edit_clubhouse_term.html', term=term)
            
            db.session.commit()
            flash('Term updated successfully!', 'success')
            return redirect(url_for('clubhouse_terms'))
        except Exception as e:
            db.session.rollback()
            flash('Error updating term.', 'danger')
            return render_template('edit_clubhouse_term.html', term=term)
    
    return render_template('edit_clubhouse_term.html', term=term)

@app.route('/add_clubhouse_term', methods=['GET', 'POST'])
@login_required
def add_clubhouse_term():
    """Add a new clubhouse term"""
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Admin or council access required.', 'danger')
        return redirect(url_for('clubhouse_terms'))
    
    if request.method == 'POST':
        try:
            # Get the next term number
            last_term = ClubhouseTerm.query.filter_by(is_active=True).order_by(ClubhouseTerm.term_number.desc()).first()
            next_number = (last_term.term_number + 1) if last_term else 1
            
            term = ClubhouseTerm(
                term_number=next_number,
                content=request.form.get('content', '').strip()
            )
            
            if not term.content:
                flash('Term content cannot be empty.', 'danger')
                return render_template('add_clubhouse_term.html')
            
            db.session.add(term)
            db.session.commit()
            flash('Term added successfully!', 'success')
            return redirect(url_for('clubhouse_terms'))
        except Exception as e:
            db.session.rollback()
            flash('Error adding term.', 'danger')
            return render_template('add_clubhouse_term.html')
    
    return render_template('add_clubhouse_term.html')

@app.route('/delete_clubhouse_term/<int:term_id>', methods=['POST'])
@login_required
def delete_clubhouse_term(term_id):
    """Delete (deactivate) a clubhouse term"""
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Admin or council access required.', 'danger')
        return redirect(url_for('clubhouse_terms'))
    
    try:
        term = ClubhouseTerm.query.get_or_404(term_id)
        term.is_active = False
        db.session.commit()
        flash('Term deactivated successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error deactivating term.', 'danger')
    
    return redirect(url_for('clubhouse_terms'))

@app.route('/clubhouse_calendar')
@login_required
def clubhouse_calendar():
    """Display clubhouse bookings in calendar format"""
    # Get all approved and pending bookings
    bookings = ClubhouseBooking.query.filter(
        ClubhouseBooking.status.in_(['approved', 'pending'])
    ).order_by(ClubhouseBooking.event_date.asc(), ClubhouseBooking.start_time.asc()).all()
    
    # Get residents for display
    residents = Contact.query.filter_by(contact_type='resident').order_by(
        Contact.unit_number.asc().nullslast(),
        Contact.name.asc()
    ).all()
    
    # Organize bookings by date
    calendar_data = {}
    for booking in bookings:
        date_key = booking.event_date.strftime('%Y-%m-%d')
        if date_key not in calendar_data:
            calendar_data[date_key] = []
        
        # Get renter name
        renter_name = "Unknown"
        if booking.booked_by < 0:
            # Contact table resident
            contact_id = -booking.booked_by
            for resident in residents:
                if resident.id == contact_id:
                    renter_name = resident.name
                    break
        else:
            # User table resident
            if booking.booker:
                renter_name = f"{booking.booker.first_name} {booking.booker.last_name}"
        
        calendar_data[date_key].append({
            'id': booking.id,
            'start_time': booking.start_time,
            'duration': booking.duration,
            'event_type': booking.event_type,
            'renter_name': renter_name,
            'status': booking.status,
            'guests': booking.expected_guests
        })
    
    return render_template('clubhouse_calendar.html', calendar_data=calendar_data)

@app.route('/admin')
@login_required
def admin():
    if current_user.role != 'admin':
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Get contact options data for the admin page
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    
    return render_template('admin.html', categories=categories, trades=trades)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully!', 'info')
    return redirect(url_for('index'))

@app.route('/test_browser_import.html')
def test_browser_import():
    return render_template('test_browser_import.html')

# Helper functions
def allowed_contacts_file(filename):
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def parse_contacts_file(file_path):
    if not PANDAS_AVAILABLE:
        raise Exception("pandas is not available. Please install pandas and openpyxl for Excel support.")
    
    try:
        if file_path.endswith('.csv'):
            # Try different encodings for CSV files
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            df = None
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("Could not read CSV file with any supported encoding")
        else:
            df = pd.read_excel(file_path)
        
        column_mapping = {
            'Name': 'name', 'name': 'name', 'Full Name': 'name', 'full_name': 'name',
            'Role': 'role', 'role': 'role', 'Title': 'role', 'title': 'role', 'Job Title': 'role',
            'Company': 'company_name', 'company_name': 'company_name', 'Company Name': 'company_name', 'CompanyName': 'company_name',
            'Email': 'email', 'email': 'email', 'Email Address': 'email',
            'Phone': 'phone', 'phone': 'phone', 'Phone Number': 'phone', 'Telephone': 'phone',
            'Unit': 'unit_number', 'unit_number': 'unit_number', 'Unit Number': 'unit_number',
            'Category': 'category', 'category': 'category', 'Type': 'category',
            'Trade': 'trade', 'trade': 'trade', 'Service': 'trade', 'service': 'trade',
            'Emergency': 'is_emergency_contact', 'emergency': 'is_emergency_contact',
            'Emergency Contact Info': 'emergency_contact_info', 'emergency_contact_info': 'emergency_contact_info',
            'EmergencyContactInfo': 'emergency_contact_info', 'Emergency Info': 'emergency_contact_info',
            'Notes': 'notes', 'notes': 'notes', 'Description': 'notes', 'Comments': 'notes'
        }
        
        df.columns = [column_mapping.get(col, col.lower()) for col in df.columns]
        
        contacts_data = []
        for index, row in df.iterrows():
            contact = {
                'row_id': index,
                'name': str(row.get('name', '')).strip(),
                'role': str(row.get('role', '')).strip(),
                'company_name': str(row.get('company_name', '')).strip() if pd.notna(row.get('company_name')) else '',
                'email': str(row.get('email', '')).strip() if pd.notna(row.get('email')) else '',
                'phone': str(row.get('phone', '')).strip() if pd.notna(row.get('phone')) else '',
                'unit_number': str(row.get('unit_number', '')).strip() if pd.notna(row.get('unit_number')) else '',
                'category': str(row.get('category', '')).strip() if pd.notna(row.get('category')) else '',
                'trade': str(row.get('trade', '')).strip() if pd.notna(row.get('trade')) else '',
                'notes': str(row.get('notes', '')).strip() if pd.notna(row.get('notes')) else '',
                'is_emergency_contact': bool(row.get('is_emergency_contact', False)),
                'emergency_contact_info': str(row.get('emergency_contact_info', '')).strip() if pd.notna(row.get('emergency_contact_info')) else ''
            }
            
            if contact['name'] and contact['role']:
                contacts_data.append(contact)
        
        return contacts_data
        
    except Exception as e:
        raise Exception(f'Error parsing file: {str(e)}')

def analyze_duplicates(contacts_data):
    existing_contacts = Contact.query.all()
    duplicate_analysis = {
        'exact_matches': [],
        'similar_names': [],
        'same_email': [],
        'same_phone': []
    }
    
    for contact_data in contacts_data:
        name = contact_data['name'].lower()
        email = contact_data['email'].lower() if contact_data['email'] else ''
        phone = contact_data['phone'].lower() if contact_data['phone'] else ''
        
        for existing in existing_contacts:
            existing_name = existing.name.lower()
            existing_email = existing.email.lower() if existing.email else ''
            existing_phone = existing.phone.lower() if existing.phone else ''
            
            if (name == existing_name and 
                contact_data['role'].lower() == existing.role.lower()):
                duplicate_analysis['exact_matches'].append({
                    'import': contact_data,
                    'existing': existing
                })
            elif name in existing_name or existing_name in name:
                duplicate_analysis['similar_names'].append({
                    'import': contact_data,
                    'existing': existing
                })
            elif email and email == existing_email:
                duplicate_analysis['same_email'].append({
                    'import': contact_data,
                    'existing': existing
                })
            elif phone and phone == existing_phone:
                duplicate_analysis['same_phone'].append({
                    'import': contact_data,
                    'existing': existing
                })
    
    return duplicate_analysis

def parse_residents_file(file_path):
    """Parse residents file (CSV or Excel) and return structured data."""
    if not PANDAS_AVAILABLE:
        raise Exception("pandas is not available. Please install pandas and openpyxl for Excel support.")
    
    try:
        
        if file_path.endswith('.csv'):
            # Try different encodings for CSV files
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            df = None
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, keep_default_na=False)
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("Could not read CSV file with any supported encoding")
        else:
            df = pd.read_excel(file_path, keep_default_na=False)
        
        # Column mapping for residents - more flexible mapping
        column_mapping = {
            'Name': 'name', 'name': 'name', 'Full Name': 'name', 'full_name': 'name', 'FullName': 'name',
            'Unit': 'unit_number', 'unit_number': 'unit_number', 'Unit Number': 'unit_number', 'UnitNumber': 'unit_number',
            'Unit #': 'unit_number', 'Unit#': 'unit_number', 'Apt': 'unit_number', 'Apartment': 'unit_number',
            'Email': 'email', 'email': 'email', 'Email Address': 'email', 'EmailAddress': 'email',
            'Phone': 'phone', 'phone': 'phone', 'Phone Number': 'phone', 'PhoneNumber': 'phone', 'Primary Phone': 'phone',
            'Secondary Phone': 'secondary_phone', 'secondary_phone': 'secondary_phone', 'Alt Phone': 'secondary_phone',
            'SecondaryPhone': 'secondary_phone', 'AltPhone': 'secondary_phone', 'Phone 2': 'secondary_phone',
            'Gate Code': 'gate_code', 'gate_code': 'gate_code', 'Access Code': 'gate_code', 'GateCode': 'gate_code',
            'Emergency Gate Code': 'emergency_gate_code', 'emergency_gate_code': 'emergency_gate_code',
            'EmergencyGateCode': 'emergency_gate_code', 'Emergency Code': 'emergency_gate_code',
            'Emergency Contact': 'is_emergency_contact', 'emergency': 'is_emergency_contact', 'Emergency': 'is_emergency_contact',
            'EmergencyContact': 'is_emergency_contact', 'Is Emergency': 'is_emergency_contact',
            'Emergency Contact Info': 'emergency_contact_info', 'emergency_contact_info': 'emergency_contact_info',
            'EmergencyContactInfo': 'emergency_contact_info', 'Emergency Info': 'emergency_contact_info',
            'Notes': 'notes', 'notes': 'notes', 'Comments': 'notes', 'Description': 'notes', 'Comment': 'notes'
        }
        
        # Convert column names to lowercase and map them
        original_columns = list(df.columns)
        df.columns = [column_mapping.get(col.strip(), col.lower().strip()) for col in df.columns]
        
        residents_data = []
        for index, row in df.iterrows():
            # Only require name - unit_number is optional but recommended
            name = str(row.get('name', '')).strip()
            if not name or name == 'nan':  # Skip rows without names
                continue
                
            # Helper function to safely get string values, handling blanks as empty strings
            def safe_str(value, default=''):
                if pd.isna(value) or value == '' or str(value).lower() == 'nan':
                    return default
                return str(value).strip()
            
            resident = {
                'row_id': index,
                'name': name,
                'unit_number': safe_str(row.get('unit_number', '')),
                'email': safe_str(row.get('email', '')),
                'phone': safe_str(row.get('phone', '')),
                'secondary_phone': safe_str(row.get('secondary_phone', '')),
                'gate_code': safe_str(row.get('gate_code', '')),
                'emergency_gate_code': safe_str(row.get('emergency_gate_code', '')),
                'notes': safe_str(row.get('notes', '')),
                'is_emergency_contact': str(row.get('is_emergency_contact', '')).lower() in ['yes', 'true', '1', 'y'],
                'emergency_contact_info': safe_str(row.get('emergency_contact_info', ''))
            }
            
            residents_data.append(resident)
        return residents_data
        
    except Exception as e:
        raise Exception(f'Error parsing residents file: {str(e)}')

def analyze_resident_duplicates(residents_data):
    """Analyze potential duplicates in residents import data based on name and unit number only."""
    existing_residents = Contact.query.filter_by(contact_type='resident').all()
    duplicate_analysis = {
        'exact_matches': [],
        'similar_names': [],
        'same_unit': []
    }
    
    for resident_data in residents_data:
        name = resident_data['name'].lower().strip()
        unit = resident_data['unit_number'].lower().strip() if resident_data['unit_number'] else ''
        
        for existing in existing_residents:
            existing_name = existing.name.lower().strip()
            existing_unit = existing.unit_number.lower().strip() if existing.unit_number else ''
            
            # Check for exact matches (same name and same unit)
            if name == existing_name and unit == existing_unit:
                duplicate_analysis['exact_matches'].append({
                    'import': resident_data,
                    'existing': existing
                })
            # Check for similar names (partial match in name)
            elif name and existing_name and (name in existing_name or existing_name in name):
                duplicate_analysis['similar_names'].append({
                    'import': resident_data,
                    'existing': existing
                })
            # Check for same unit (different name but same unit)
            elif unit and existing_unit and unit == existing_unit:
                duplicate_analysis['same_unit'].append({
                    'import': resident_data,
                    'existing': existing
                })
    
    return duplicate_analysis

# Store models in app config for blueprints to access (avoids circular import issues)
app.config['MaintenanceLog'] = MaintenanceLog
app.config['MaintenanceImage'] = MaintenanceImage  
app.config['PropertyChangeImage'] = PropertyChangeImage
app.config['PaintColor'] = PaintColor
app.config['CommunityInfo'] = CommunityInfo
app.config['CommunityActivity'] = CommunityActivity
app.config['ClubhouseBooking'] = ClubhouseBooking
app.config['Event'] = Event
app.config['db'] = db
app.config['allowed_file'] = allowed_file
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Register blueprints
try:
    from maintenance import maintenance_bp
    app.register_blueprint(maintenance_bp)
except ImportError as e:
    pass

try:
    from clubhouse import clubhouse_bp
    app.register_blueprint(clubhouse_bp)
except ImportError as e:
    pass

@app.route('/uploads/<filename>')
@login_required
def serve_file(filename):
    """Serve uploaded files"""
    return send_from_directory(UPLOAD_FOLDER, filename)

# Maintenance lookup management routes
@app.route('/admin/maintenance_areas')
@login_required
def maintenance_areas():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    areas = MaintenanceArea.query.order_by(MaintenanceArea.display_order).all()
    return render_template('admin/maintenance_areas.html', areas=areas)

@app.route('/admin/maintenance_priorities')
@login_required
def maintenance_priorities():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    priorities = MaintenancePriority.query.order_by(MaintenancePriority.display_order).all()
    return render_template('admin/maintenance_priorities.html', priorities=priorities)

@app.route('/admin/maintenance_areas/add', methods=['POST'])
@login_required
def add_maintenance_area():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    code = request.form.get('code')
    name = request.form.get('name')
    display_order = int(request.form.get('display_order', 0))
    
    if MaintenanceArea.query.filter_by(code=code).first():
        flash('Area code already exists!', 'danger')
        return redirect(url_for('maintenance_areas'))
    
    area = MaintenanceArea(code=code, name=name, display_order=display_order)
    db.session.add(area)
    db.session.commit()
    
    flash('Maintenance area added successfully!', 'success')
    return redirect(url_for('maintenance_areas'))

@app.route('/admin/maintenance_priorities/add', methods=['POST'])
@login_required
def add_maintenance_priority():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    code = request.form.get('code')
    name = request.form.get('name')
    display_order = int(request.form.get('display_order', 0))
    
    if MaintenancePriority.query.filter_by(code=code).first():
        flash('Priority code already exists!', 'danger')
        return redirect(url_for('maintenance_priorities'))
    
    priority = MaintenancePriority(code=code, name=name, display_order=display_order)
    db.session.add(priority)
    db.session.commit()
    
    flash('Maintenance priority added successfully!', 'success')
    return redirect(url_for('maintenance_priorities'))

@app.route('/admin/maintenance_areas/toggle/<int:area_id>', methods=['POST'])
@login_required
def toggle_maintenance_area(area_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    area = MaintenanceArea.query.get_or_404(area_id)
    area.is_active = not area.is_active
    db.session.commit()
    
    flash(f'Area "{area.name}" {"activated" if area.is_active else "deactivated"} successfully!', 'success')
    return redirect(url_for('maintenance_areas'))

@app.route('/admin/maintenance_priorities/toggle/<int:priority_id>', methods=['POST'])
@login_required
def toggle_maintenance_priority(priority_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied.', 'danger')
        return redirect(url_for('index'))
    
    priority = MaintenancePriority.query.get_or_404(priority_id)
    priority.is_active = not priority.is_active
    db.session.commit()
    
    flash(f'Priority "{priority.name}" {"activated" if priority.is_active else "deactivated"} successfully!', 'success')
    return redirect(url_for('maintenance_priorities'))

if __name__ == '__main__':
    
    print("Starting Flask app...")
    app.run(debug=True, port=5001)
