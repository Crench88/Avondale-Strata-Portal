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

from flask import Flask, render_template, redirect, url_for, flash, request, session, send_file, abort, send_from_directory, jsonify
from flask_sqlalchemy import SQLAlchemy  # Database management
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin  # User session management
from datetime import datetime, timedelta  # Date and time handling
from sqlalchemy import text
import os  # Operating system functions (file paths, etc.)
import re
import io
import base64

try:
    import pyotp
    PYOTP_AVAILABLE = True
except ImportError:
    pyotp = None
    PYOTP_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except ImportError:
    qrcode = None
    QRCODE_AVAILABLE = False

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(BASE_DIR, '.env'))
except ImportError:
    pass

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape as html_escape
from urllib.parse import quote as url_quote, urlencode
from forms import AssumptionLetterForm, UtilityDocumentForm  # Form classes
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


def _mail_server_configured():
    """True when environment variables allow sending mail through SMTP."""
    return bool(
        app.config.get('MAIL_SERVER')
        and app.config.get('MAIL_USERNAME')
        and app.config.get('MAIL_PASSWORD') is not None
        and str(app.config.get('MAIL_PASSWORD') or '').strip() != ''
    )


def _mail_from_address():
    """Formatted From header, e.g. Avondale Strata <avondalestrata@gmail.com>."""
    name = (app.config.get('MAIL_FROM_NAME') or 'Avondale Strata').strip()
    addr = (app.config.get('MAIL_DEFAULT_SENDER') or app.config.get('MAIL_USERNAME') or '').strip()
    if not addr:
        return ''
    if name:
        return formataddr((name, addr))
    return addr


def _resident_bulk_reply_to_email():
    """
    Return / Reply-To for resident bulk email: BULK_EMAIL_REPLY_TO env, then
    Property Manager (community_info), then MAIL_DEFAULT_SENDER / MAIL_USERNAME,
    then DEFAULT_RESIDENT_BULK_REPLY_EMAIL, then logged-in user's email.
    """
    env_addr = (os.environ.get('BULK_EMAIL_REPLY_TO') or '').strip()
    if env_addr:
        return env_addr
    try:
        ci = CommunityInfo.query.first()
        if ci and (ci.property_manager_email or '').strip():
            return (ci.property_manager_email or '').strip()
    except Exception:
        pass
    for fallback in (
        os.environ.get('DEFAULT_RESIDENT_BULK_REPLY_EMAIL') or 'robertbow100@hotmail.com',
        os.environ.get('MAIL_DEFAULT_SENDER'),
        os.environ.get('MAIL_USERNAME'),
    ):
        s = (fallback or '').strip()
        if s:
            return s
    return (current_user.email or '').strip()


def _bulk_reply_signoff():
    return (os.environ.get('BULK_EMAIL_REPLY_SIGNOFF') or 'your Avondale Strata President.').strip()


def _bulk_reply_footer_line(reply_to_addr):
    """Plain-text footer, e.g. Please reply to: x@y.com your Avondale Strata President."""
    safe_reply = (reply_to_addr or '').strip()
    signoff = _bulk_reply_signoff()
    if not safe_reply:
        return 'Please reply to: (return address not configured)'
    return f'Please reply to: {safe_reply} {signoff}'


def _bulk_answer_request_append_plain():
    return (
        '\n\n'
        '============================================================\n'
        'YOUR ANSWER (please read)\n'
        '------------------------------------------------------------\n'
        'Use Reply in your email program. Leave the message above (our question or notice), '
        'then type your answer below this line before you send. Your reply will return to the council address on file.\n'
        '\n'
        '--- Type your answer below ---\n'
        '\n\n'
    )


def _bulk_answer_request_append_html():
    return (
        '<div style="margin-top:22px;padding:16px;border:2px solid #0d6efd;border-radius:10px;background:#f0f6ff;">'
        '<p style="margin:0 0 8px 0;font-size:16px;"><strong>Your answer</strong></p>'
        '<p style="margin:0 0 12px 0;font-size:14px;color:#333;line-height:1.45;">'
        'Use <strong>Reply</strong> in your email app. Keep our message above for reference, then '
        '<strong>type your answer below our text</strong> before sending. Your reply goes back to the return address for council.'
        '</p>'
        '<p style="margin:0;font-size:13px;color:#555;font-style:italic;">--- Type your answer under your quoted message (or at the top if your app clears the quote) ---</p>'
        '</div>'
    )


def _bulk_resident_email_parts(text_body, reply_to_addr, subject, include_answer_instructions=False):
    """
    Plain text + HTML (with reply button) for resident notices. reply_to_addr
    receives replies (mailto link matches Reply-To header).
    If include_answer_instructions, append a block asking residents to reply with an answer below the body question.
    """
    safe_reply = reply_to_addr.strip()
    qs = urlencode({'subject': 'Re: ' + subject})
    mailto_href = 'mailto:' + url_quote(safe_reply, safe='@+.-_') + '?' + qs
    extra_plain = _bulk_answer_request_append_plain() if include_answer_instructions else ''
    extra_html = _bulk_answer_request_append_html() if include_answer_instructions else ''
    # Two leading blank lines so the message clears client UI (e.g. Copilot / signatures).
    core_plain = (text_body or '').rstrip()
    footer_line = _bulk_reply_footer_line(safe_reply)
    plain = '\n\n' + core_plain + extra_plain + '\n---\n' + footer_line + '\n' + mailto_href + '\n'
    esc = html_escape(text_body or '')
    body_html = '<br><br>' + esc.replace('\n', '<br>\n')
    btn_label = 'Reply to council'
    signoff_html = html_escape(_bulk_reply_signoff())
    html = f'''<!DOCTYPE html>
<html><body style="font-family:Segoe UI,Roboto,Helvetica,Arial,sans-serif;font-size:15px;color:#222;">
<div>{body_html}</div>
{extra_html}
<hr style="margin:24px 0;border:none;border-top:1px solid #dee2e6;">
<p style="margin:0 0 8px 0;">Please reply to: <a href="{html_escape(mailto_href)}">{html_escape(safe_reply)}</a> {signoff_html}</p>
<p style="margin:0 0 8px 0;">Or use the button below to reply in your mail app.</p>
<p style="margin:0;"><a href="{html_escape(mailto_href)}" style="display:inline-block;padding:12px 22px;background:#0d6efd;color:#ffffff;text-decoration:none;border-radius:8px;font-weight:600;">{html_escape(btn_label)}</a></p>
</body></html>'''
    return plain, html


def _mailto_bcc_limit():
    """Max Bcc per mailto draft (Outlook); configurable via MAILTO_BCC_LIMIT in .env."""
    try:
        return max(5, min(50, int(app.config.get('MAILTO_BCC_LIMIT') or 15)))
    except (TypeError, ValueError):
        return 15


def _mailto_max_url_length():
    """Max mailto: URL length; long messages split into smaller Bcc batches below this."""
    try:
        return max(1500, min(12000, int(app.config.get('MAILTO_MAX_URL_LENGTH') or 8000)))
    except (TypeError, ValueError):
        return 8000


def _resident_unit_sort_key(unit_number):
    """Numeric unit order (1, 2, … 10, 11, 101) for resident lists and bulk email."""
    if not unit_number:
        return (1, 0, '')
    text = str(unit_number).strip()
    m = re.search(r'\d+', text)
    if m:
        return (0, int(m.group()), text.lower())
    return (0, 10**9, text.lower())


def _parse_extra_resident_email(raw):
    """Return a single trimmed address if it looks like an email, else None."""
    s = (raw or '').strip()
    if not s or len(s) > 120:
        return None
    if s.count('@') != 1:
        return None
    local, _, domain = s.partition('@')
    if not local or not domain or '.' not in domain:
        return None
    return s


def _send_resident_emails_via_smtp(
    contacts_with_email,
    subject,
    body,
    from_email,
    reply_to,
    include_answer_instructions=False,
    extra_email=None,
):
    """
    Send one message per resident Contact; optional extra_email sends the same
    message to one additional address (deduped against contact recipients).
    Returns (ok, err_message_or_None, messages_sent_count).
    """
    server_host = app.config.get('MAIL_SERVER')
    port = int(app.config.get('MAIL_PORT') or 587)
    user = app.config.get('MAIL_USERNAME')
    password = app.config.get('MAIL_PASSWORD')
    use_tls = app.config.get('MAIL_USE_TLS', True)
    default_from = from_email or _mail_from_address()
    if not server_host or not user or password is None or str(password).strip() == '':
        return False, 'Email sending is not configured (missing MAIL_SERVER / MAIL_USERNAME / MAIL_PASSWORD).', 0
    if not default_from:
        return False, 'MAIL_DEFAULT_SENDER or MAIL_USERNAME is required for the From address.', 0

    ctx = ssl.create_default_context()
    sent = 0
    errors = []
    sent_lower = set()

    def _send_one(smtp_conn, to_addr):
        nonlocal sent
        to_addr = (to_addr or '').strip()
        if not to_addr:
            return
        key = to_addr.lower()
        if key in sent_lower:
            return
        if not reply_to:
            errors.append(f'{to_addr}: no reply-to address configured')
            return
        plain_part, html_part = _bulk_resident_email_parts(
            body, reply_to, subject, include_answer_instructions=include_answer_instructions
        )
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = default_from
        msg['To'] = to_addr
        msg['Reply-To'] = reply_to
        msg.set_content(plain_part)
        msg.add_alternative(html_part, subtype='html')
        try:
            smtp_conn.send_message(msg)
            sent_lower.add(key)
            sent += 1
        except Exception as ex:
            errors.append(f'{to_addr}: {ex}')

    try:
        with smtplib.SMTP(server_host, port, timeout=90) as smtp:
            if use_tls:
                smtp.starttls(context=ctx)
            smtp.login(user, password)
            for contact in contacts_with_email:
                _send_one(smtp, (contact.email or '').strip())
            ex = _parse_extra_resident_email(extra_email)
            if ex:
                _send_one(smtp, ex)
        if errors:
            return (sent > 0), (f'Sent {sent} message(s). Failed: {"; ".join(errors[:5])}'), sent
        return True, None, sent
    except Exception as e:
        return False, str(e), sent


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

def _load_or_create_secret_key():
    key = (os.environ.get('SECRET_KEY') or '').strip()
    if key:
        return key
    secret_file = os.path.join(BASE_DIR, '.secret_key')
    if os.path.exists(secret_file):
        stored = open(secret_file, encoding='utf-8').read().strip()
        if stored:
            return stored
    import secrets
    key = secrets.token_hex(32)
    with open(secret_file, 'w', encoding='utf-8') as handle:
        handle.write(key)
    return key


ON_PYTHONANYWHERE = bool(os.environ.get('PYTHONANYWHERE_DOMAIN') or os.environ.get('PYTHONANYWHERE_SITE'))

# SECRET_KEY: Used for session encryption and security features
app.config['SECRET_KEY'] = _load_or_create_secret_key()
app.config['IDLE_TIMEOUT_SECONDS'] = 30 * 60
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = ON_PYTHONANYWHERE
if ON_PYTHONANYWHERE:
    app.config['PREFERRED_URL_SCHEME'] = 'https'
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

# DATABASE CONFIGURATION
# SQLite file next to this app, unless DATABASE_URL or DATABASE_PATH is set
_database_url = (os.environ.get('DATABASE_URL') or '').strip()
_database_path = (os.environ.get('DATABASE_PATH') or os.path.join(BASE_DIR, 'avondale_strata.db'))
app.config['SQLALCHEMY_DATABASE_URI'] = _database_url or f'sqlite:///{_database_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # Disable Flask-SQLAlchemy event system (improves performance)

# ============================================================================
# FILE UPLOAD CONFIGURATION
# ============================================================================

# Directory where uploaded files will be stored
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER') or os.path.join(BASE_DIR, 'Uploads')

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
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # Maximum file size: 500 megabytes

# Optional SMTP for sending email from the portal (see /contacts residents bulk email)
app.config['MAIL_SERVER'] = os.environ.get('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.environ.get('MAIL_PORT') or '587')
_mail_tls = os.environ.get('MAIL_USE_TLS', 'true').lower()
app.config['MAIL_USE_TLS'] = _mail_tls not in ('0', 'false', 'no')
app.config['MAIL_USERNAME'] = os.environ.get('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.environ.get('MAIL_PASSWORD')
app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('MAIL_DEFAULT_SENDER') or os.environ.get('MAIL_USERNAME')
app.config['MAIL_FROM_NAME'] = os.environ.get('MAIL_FROM_NAME', 'Avondale Strata')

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

@app.template_filter('filled')
def filled_filter(value):
    """True when a contact field has real content, not a blank or placeholder."""
    if value is None:
        return False
    text = str(value).strip()
    return text.lower() not in ('', '-', '—', 'n/a', 'na', 'none', 'null')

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

def _is_public_or_static_request():
    endpoint = request.endpoint or ''
    path = request.path or ''
    return (
        endpoint in {'static', 'login', 'logout', 'register'}
        or endpoint.startswith('static')
        or path.startswith('/static')
    )


@app.before_request
def enforce_idle_timeout():
    if _is_public_or_static_request():
        return
    if not getattr(current_user, 'is_authenticated', False):
        return
    now = datetime.now().timestamp()
    last_activity = session.get('last_activity')
    timeout = int(app.config.get('IDLE_TIMEOUT_SECONDS') or 1800)
    if last_activity and (now - float(last_activity)) > timeout:
        log_security_event(
            'logout', 'info',
            username=current_user.username, user_id=current_user.id,
            details='Idle timeout (30 minutes)'
        )
        logout_user()
        session.pop('last_activity', None)
        flash('You were signed out after 30 minutes of inactivity.', 'info')
        return redirect(url_for('login'))
    session['last_activity'] = now
    session.permanent = True


@app.before_request
def enforce_2fa_setup():
    if not getattr(current_user, 'is_authenticated', False):
        return
    allowed = {
        'setup_2fa', 'setup_2fa_verify', 'setup_2fa_skip', 'setup_2fa_disable',
        'logout', 'static',
    }
    if request.endpoint in allowed or (request.endpoint or '').startswith('static'):
        return
    if request.path.startswith('/static'):
        return
    if bool(getattr(current_user, 'totp_required', False)) and not bool(getattr(current_user, 'totp_enabled', False)):
        return redirect(url_for('setup_2fa'))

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
    form_subcategory = db.Column(db.String(50))  # Subcategory for forms (e.g., 'clubhouse', 'rv_rental')
    effective_date = db.Column(db.Date)  # When the bylaw takes effect (optional)
    file_name = db.Column(db.String(255))  # Original filename when uploaded
    file_path = db.Column(db.String(500))  # Legacy: old file path (being phased out)
    file_size = db.Column(db.Integer)  # Size of file in bytes
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class FormCategory(db.Model):
    """
    FormCategory Model - Stores form categories/types.
    
    This model stores the different types of forms that can be managed
    (clubhouse, rv_rental, maintenance_request, etc.).
    
    Table name: form_category
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each category
    category_key = db.Column(db.String(50), nullable=False, unique=True)  # Internal key (e.g., 'clubhouse')
    category_name = db.Column(db.String(100), nullable=False)  # Display name (e.g., 'Clubhouse Forms')
    category_description = db.Column(db.Text)  # Description of what this category covers
    icon = db.Column(db.String(50), default='file-earmark')  # Bootstrap icon name
    sort_order = db.Column(db.Integer, default=0)  # Order for display
    is_active = db.Column(db.Boolean, default=True)  # Whether category is currently active
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class AssumptionLetterCategory(db.Model):
    """
    AssumptionLetterCategory Model - Stores assumption letter categories.
    
    This model stores the different categories of assumption letters
    that can be created for new property owners.
    
    Table name: assumption_letter_category
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each category
    category_key = db.Column(db.String(50), nullable=False, unique=True)  # Internal key (e.g., 'introduction')
    category_name = db.Column(db.String(100), nullable=False)  # Display name (e.g., '1. Introduction')
    category_description = db.Column(db.Text)  # Description of what this category covers
    sort_order = db.Column(db.Integer, default=0)  # Order for display
    is_active = db.Column(db.Boolean, default=True)  # Whether category is currently active
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class AssumptionLetter(db.Model):
    """
    AssumptionLetter Model - Stores assumption letters for new property owners.
    
    This model stores assumption letters that are provided to new owners
    when they purchase a unit in the strata community.
    
    Table name: assumption_letter
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each letter
    unit_number = db.Column(db.String(10))  # Unit number this assumption is for
    letter_title = db.Column(db.String(200), nullable=False)  # Title of the letter
    letter_category = db.Column(db.String(50), nullable=False)  # Category (introduction, property_info, etc.)
    letter_content = db.Column(db.Text, nullable=False)  # Full content of the letter
    description = db.Column(db.Text)  # Brief description of the assumption letter
    file_path = db.Column(db.String(500))  # Path to uploaded file
    file_name = db.Column(db.String(255))  # Original filename when uploaded
    file_size = db.Column(db.Integer)  # Size of file in bytes
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    effective_date = db.Column(db.Date)  # When the letter takes effect
    is_active = db.Column(db.Boolean, default=True)  # Whether letter is currently active
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class UtilityDocumentCategory(db.Model):
    """
    UtilityDocumentCategory Model - Stores utility document categories.
    
    This model stores the different categories of utility documentation
    that can be managed (BC Hydro, Telus, BC Gas, Water Shutoff locations).
    
    Table name: utility_document_category
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each category
    category_key = db.Column(db.String(50), nullable=False, unique=True)  # Internal key (e.g., 'bc_hydro')
    category_name = db.Column(db.String(100), nullable=False)  # Display name (e.g., 'BC Hydro')
    category_description = db.Column(db.Text)  # Description of what this category covers
    sort_order = db.Column(db.Integer, default=0)  # Order for display
    is_active = db.Column(db.Boolean, default=True)  # Whether category is currently active
    created_at = db.Column(db.DateTime, default=datetime.now)  # When record was created
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)  # Last modification time

class UtilityDocument(db.Model):
    """
    UtilityDocument Model - Stores utility documentation files.
    
    This model stores utility documentation that is provided for
    maintenance and operational purposes (BC Hydro, Telus, BC Gas, etc.).
    
    Table name: utility_document
    """
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each document
    document_title = db.Column(db.String(200), nullable=False)  # Title of the document
    document_category = db.Column(db.String(50), nullable=False)  # Category (bc_hydro, telus, etc.)
    document_description = db.Column(db.Text)  # Description of the document
    file_name = db.Column(db.String(255))  # Original filename when uploaded
    file_size = db.Column(db.Integer)  # Size of file in bytes
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    effective_date = db.Column(db.Date)  # When the document takes effect
    is_active = db.Column(db.Boolean, default=True)  # Whether document is currently active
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
    totp_secret = db.Column(db.String(64))
    totp_enabled = db.Column(db.Boolean, default=False)
    totp_required = db.Column(db.Boolean, default=False)
    last_login_at = db.Column(db.DateTime)
    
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

class SecurityLog(db.Model):
    """Audit trail for sign-in and other security events."""
    __tablename__ = 'security_log'
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False, index=True)
    event_type = db.Column(db.String(50), nullable=False, index=True)
    severity = db.Column(db.String(20), default='info', nullable=False)
    username = db.Column(db.String(120), default='')
    user_id = db.Column(db.Integer, nullable=True)
    ip_address = db.Column(db.String(64), default='')
    user_agent = db.Column(db.String(300), default='')
    details = db.Column(db.String(500), default='')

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
    - 'new': Newly reported, not yet addressed
    - 'completed': Issue has been resolved
    """
    __tablename__ = 'maintenance_log'
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each maintenance request
    area = db.Column(db.String(100), nullable=False)  # Which area (roads, clubhouse, etc.)
    description = db.Column(db.Text, nullable=False)  # Detailed description of the issue
    reported_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Who reported it (user ID)
    priority = db.Column(db.String(20), default='medium')  # Urgency level (medium, high, urgent)
    status = db.Column(db.String(20), default='new')  # Current status (new, in_progress, completed)
    reported_at = db.Column(db.DateTime, default=datetime.now)  # When it was reported
    completed_at = db.Column(db.DateTime)  # When work was completed (optional)
    cost = db.Column(db.Float)  # Estimated cost (optional)
    total_cost = db.Column(db.Float)  # Total / final cost (optional)
    year = db.Column(db.Integer, default=None)  # Period year for the maintenance item
    month = db.Column(db.Integer, default=None)  # Period month (1-12)

    @property
    def period_label(self):
        """Full month name and year, or year only if month is missing."""
        if self.year and self.month:
            try:
                return datetime(int(self.year), int(self.month), 1).strftime('%B %Y')
            except (ValueError, TypeError):
                return str(self.year)
        if self.year:
            return str(self.year)
        if self.reported_at:
            return str(self.reported_at.year)
        return ''

    # Relationships - links to other tables
    # This creates a connection between MaintenanceLog and User
    # Usage: log.reporter will give you the User object who reported this issue
    reporter = db.relationship('User', backref='maintenance_reports')

# ActiveMaintenanceRequest model for current/active maintenance requests
class ActiveMaintenanceRequest(db.Model):
    """
    ActiveMaintenanceRequest Model - Stores current/active maintenance requests.
    
    This table is separate from MaintenanceLog and only contains requests
    that are currently pending or in progress (not completed).
    
    Table name: active_maintenance_request
    """
    __tablename__ = 'active_maintenance_request'
    id = db.Column(db.Integer, primary_key=True)  # Unique ID for each active request
    area = db.Column(db.String(100), nullable=False)  # Which area (main_hall, kitchen, etc.)
    description = db.Column(db.Text, nullable=False)  # Detailed description of the issue
    reported_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Who reported it
    priority = db.Column(db.String(20), default='medium')  # Urgency level (low, medium, high, urgent)
    status = db.Column(db.String(20), default='pending')  # Current status (pending, in_progress)
    reported_at = db.Column(db.DateTime, default=datetime.now)  # When it was reported
    assigned_to = db.Column(db.String(100))  # Who is assigned to work on it
    contact_info = db.Column(db.String(200))  # Contact information for follow-up
    notes = db.Column(db.Text)  # Additional notes or updates
    
    # Relationships
    reporter = db.relationship('User', backref='active_maintenance_reports')

# MaintenanceImage model for maintenance images  
class MaintenanceImage(db.Model):
    __tablename__ = 'maintenance_image'
    id = db.Column(db.Integer, primary_key=True)
    maintenance_log_id = db.Column(db.Integer, db.ForeignKey('maintenance_log.id'), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'image/jpeg')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    upload_date = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship
    maintenance_log = db.relationship('MaintenanceLog', backref=db.backref('images', lazy=True, cascade='all, delete-orphan'))

# PropertyChangeImage model for property change images
class PropertyChangeImage(db.Model):
    __tablename__ = 'property_change_image'
    id = db.Column(db.Integer, primary_key=True)
    property_change_id = db.Column(db.Integer, db.ForeignKey('common_property_changes.id'), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'image/jpeg')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    upload_date = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship
    property_change = db.relationship('CommonPropertyChanges', backref='images')

# Contact model with company_name
class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=True)
    ref = db.Column(db.String(10), default='')  # Reference field (e.g., 'P' for preferred contractors)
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
    co_insurance_policy = db.Column(db.String(100), default='')  # Insurance company policy
    policy_number = db.Column(db.String(50), default='')  # Policy number
    worksafe_number = db.Column(db.String(50), default='')  # WorkSafe number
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

class ContactRef(db.Model):
    """Reference/status codes for contacts (e.g., 'P' for preferred contractor)"""
    __tablename__ = 'contact_ref'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)  # e.g., 'P'
    name = db.Column(db.String(50), nullable=False)  # e.g., 'Preferred Contractor'
    description = db.Column(db.String(200))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

# Contractor Contract model
class ContractorContract(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contact.id'), nullable=False)
    contract_name = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    filename = db.Column(db.String(255), nullable=False)  # Legacy field, kept for database compatibility
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    contact = db.relationship('Contact', backref=db.backref('contracts', lazy=True))
    uploader = db.relationship('User', backref=db.backref('uploaded_contracts', lazy=True))

class ResidentContract(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contact.id'), nullable=False)
    contract_name = db.Column(db.String(200), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(100))  # MIME type (e.g., 'application/pdf')
    file_data = db.Column(db.LargeBinary)  # Actual file content stored as binary data
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationships
    contact = db.relationship('Contact', backref=db.backref('resident_contracts', lazy=True))
    uploader = db.relationship('User', backref=db.backref('uploaded_resident_contracts', lazy=True))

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
    rental_fee = db.Column(db.Float)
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
    phase1_units = db.Column(db.Integer, default=40)
    phase2_units = db.Column(db.Integer, default=40)
    phase1_info = db.Column(db.Text)
    phase2_info = db.Column(db.Text)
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
    clubhouse_rental_fee = db.Column(db.Float, default=0)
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

class ImportantNotice(db.Model):
    """Model for important notices displayed on dashboard"""
    __tablename__ = 'important_notice'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notice_type = db.Column(db.String(20), default='info')  # info, warning, success, danger
    is_active = db.Column(db.Boolean, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    
    user = db.relationship('User', backref='notices')
    
    def __repr__(self):
        return f'<ImportantNotice {self.title}>'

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
    - If user IS logged in: redirect to dashboard (working screen)
    
    Returns:
        redirect to login OR redirect to dashboard
    """
    if not current_user.is_authenticated:
        # User not logged in - send them to login page
        return redirect(url_for('login'))
    else:
        # User is logged in - go directly to working screen (dashboard)
        return redirect(url_for('dashboard'))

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
            log_security_event('register_failure', 'warning', username=username, details='Username already exists')
            flash('Username already exists!', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            log_security_event('register_failure', 'warning', username=username, details='Email already registered')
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
        log_security_event('register', 'info', username=username, user_id=user.id, details='New account created')
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

def _clear_pending_2fa():
    session.pop('pending_2fa_user_id', None)
    session.pop('pending_2fa_attempts', None)

def _complete_login(user, used_2fa=False, send_to_wizard=None):
    login_user(user)
    session.permanent = True
    session['last_activity'] = datetime.now().timestamp()
    details = f'Role: {user.role}'
    if used_2fa:
        details += '; 2FA'
    log_security_event(
        'login_success', 'info',
        username=user.username, user_id=user.id,
        details=details
    )
    _clear_pending_2fa()
    if send_to_wizard == 'required':
        session['force_2fa_setup'] = True
        flash('Please set up your authenticator app to finish signing in.', 'info')
        return redirect(url_for('setup_2fa'))
    if send_to_wizard == 'optional':
        session['offer_2fa_setup'] = True
        return redirect(url_for('setup_2fa'))
    if not user.last_login_at:
        user.last_login_at = datetime.now()
        db.session.commit()
    else:
        user.last_login_at = datetime.now()
        db.session.commit()
    flash('Logged in successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    ensure_user_2fa_columns()
    if request.method == 'POST':
        if request.form.get('cancel_2fa'):
            _clear_pending_2fa()
            return redirect(url_for('login'))

        totp_code = (request.form.get('totp_code') or '').strip()
        pending_id = session.get('pending_2fa_user_id')
        if pending_id and totp_code and not request.form.get('password'):
            pending_user = User.query.get(pending_id)
            attempts = int(session.get('pending_2fa_attempts') or 0)
            if not pending_user or not pending_user.is_active or not pending_user.totp_enabled:
                _clear_pending_2fa()
                flash('Please sign in again.', 'warning')
                return render_template('login.html', show_2fa=False)
            if attempts >= 5:
                _clear_pending_2fa()
                log_security_event(
                    'login_failure', 'danger',
                    username=pending_user.username, user_id=pending_user.id,
                    details='Too many 2FA attempts'
                )
                flash('Too many incorrect codes. Sign in again.', 'danger')
                return render_template('login.html', show_2fa=False)
            if verify_totp(pending_user.totp_secret, totp_code):
                return _complete_login(pending_user, used_2fa=True)
            session['pending_2fa_attempts'] = attempts + 1
            log_security_event(
                'totp_verify_failure', 'warning',
                username=pending_user.username, user_id=pending_user.id,
                details='Invalid authenticator code'
            )
            flash('That code did not match. Try the newest code from your app.', 'danger')
            return render_template('login.html', show_2fa=True)

        username_or_email = (request.form.get('username') or '').strip()
        password = request.form.get('password')

        user = User.query.filter_by(username=username_or_email).first()
        if not user:
            user = User.query.filter_by(email=username_or_email).first()

        if user and user.check_password(password):
            if not user.is_active:
                log_security_event(
                    'login_failure', 'warning',
                    username=username_or_email, user_id=user.id,
                    details='Inactive account'
                )
                flash('This account is disabled. Contact an administrator.', 'danger')
                return render_template('login.html', show_2fa=False)
            if user.totp_enabled:
                if totp_code and verify_totp(user.totp_secret, totp_code):
                    return _complete_login(user, used_2fa=True)
                session['pending_2fa_user_id'] = user.id
                session['pending_2fa_attempts'] = 0
                return render_template('login.html', show_2fa=True)
            if user.totp_required and not user.totp_enabled:
                return _complete_login(user, send_to_wizard='required')
            if user.last_login_at is None and not user.totp_enabled:
                return _complete_login(user, send_to_wizard='optional')
            return _complete_login(user)

        log_security_event(
            'login_failure', 'danger',
            username=username_or_email,
            user_id=user.id if user else None,
            details='Invalid username/email or password'
        )
        flash('Invalid username/email or password', 'danger')

    return render_template('login.html', show_2fa=bool(session.get('pending_2fa_user_id')))

@app.route('/setup-2fa', methods=['GET'])
@login_required
def setup_2fa():
    ensure_user_2fa_columns()
    if not PYOTP_AVAILABLE or not QRCODE_AVAILABLE:
        flash('Authenticator setup is not available on this server yet.', 'danger')
        return redirect(url_for('dashboard'))
    required = bool(current_user.totp_required) and not bool(current_user.totp_enabled)
    can_skip = not required
    secret = session.get('pending_totp_secret')
    if not secret:
        secret = pyotp.random_base32()
        session['pending_totp_secret'] = secret
    uri = pyotp.TOTP(secret).provisioning_uri(
        name=current_user.username,
        issuer_name='Avondale Strata'
    )
    return render_template(
        'setup_2fa.html',
        qr_data_uri=totp_qr_data_uri(uri),
        secret=secret,
        can_skip=can_skip,
        already_enabled=bool(current_user.totp_enabled),
        required=required,
    )

@app.route('/setup-2fa/verify', methods=['POST'])
@login_required
def setup_2fa_verify():
    ensure_user_2fa_columns()
    secret = session.get('pending_totp_secret')
    code = (request.form.get('totp_code') or '').strip()
    if not secret or not verify_totp(secret, code):
        flash('That code did not match. Open the app, wait for a new code, and try again.', 'danger')
        return redirect(url_for('setup_2fa'))
    current_user.totp_secret = secret
    current_user.totp_enabled = True
    current_user.last_login_at = current_user.last_login_at or datetime.now()
    db.session.commit()
    session.pop('pending_totp_secret', None)
    session.pop('force_2fa_setup', None)
    session.pop('offer_2fa_setup', None)
    log_security_event(
        'totp_setup', 'info',
        username=current_user.username, user_id=current_user.id,
        details='Authenticator app confirmed'
    )
    flash('Your authenticator app is ready. You will need it the next time you sign in.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/setup-2fa/skip', methods=['POST'])
@login_required
def setup_2fa_skip():
    if current_user.totp_required and not current_user.totp_enabled:
        flash('This account requires an authenticator app. Please finish the steps below.', 'warning')
        return redirect(url_for('setup_2fa'))
    session.pop('pending_totp_secret', None)
    session.pop('offer_2fa_setup', None)
    if not current_user.last_login_at:
        current_user.last_login_at = datetime.now()
        db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/setup-2fa/disable', methods=['POST'])
@login_required
def setup_2fa_disable():
    ensure_user_2fa_columns()
    if current_user.totp_required:
        flash('An administrator requires two-factor authentication on this account.', 'warning')
        return redirect(url_for('setup_2fa'))
    code = (request.form.get('totp_code') or '').strip()
    if not current_user.totp_enabled or not verify_totp(current_user.totp_secret, code):
        flash('Enter a current authenticator code to turn this off.', 'danger')
        return redirect(url_for('setup_2fa'))
    current_user.totp_enabled = False
    current_user.totp_secret = None
    db.session.commit()
    session.pop('pending_totp_secret', None)
    log_security_event(
        'totp_disabled', 'info',
        username=current_user.username, user_id=current_user.id
    )
    flash('Two-factor authentication is turned off for your account.', 'info')
    return redirect(url_for('dashboard'))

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
    
    # Get active important notices
    important_notices = ImportantNotice.query.filter_by(is_active=True).order_by(
        ImportantNotice.created_at.desc()
    ).all()
    
    # Get recent community activities
    community_activities = CommunityActivity.query.order_by(
        CommunityActivity.created_at.desc()
    ).limit(10).all()
    
    return render_template('dashboard.html', 
                         community_info=community_info,
                         important_notices=important_notices,
                         community_activities=community_activities)

@app.route('/add_notice', methods=['POST'])
@login_required
def add_notice():
    """Add a new important notice"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        notice_type = request.form.get('notice_type', 'info').strip()
        
        if not title or not message:
            flash('Title and message are required.', 'danger')
            return redirect(url_for('dashboard'))
        
        notice = ImportantNotice(
            title=title,
            message=message,
            notice_type=notice_type,
            created_by=current_user.id,
            is_active=True
        )
        
        db.session.add(notice)
        db.session.commit()
        
        flash('Important notice added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding notice: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard'))

@app.route('/delete_notice/<int:notice_id>', methods=['GET', 'POST'])
@login_required
def delete_notice(notice_id):
    """Delete an important notice"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        notice = ImportantNotice.query.get_or_404(notice_id)
        db.session.delete(notice)
        db.session.commit()
        
        flash('Notice deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting notice: {str(e)}', 'danger')
    
    # Check if request came from manage_dashboard
    referrer = request.referrer
    if referrer and 'manage_dashboard' in referrer:
        return redirect(url_for('manage_dashboard'))
    return redirect(url_for('dashboard'))

@app.route('/update_community_info_dashboard', methods=['POST'])
@login_required
def update_community_info_dashboard():
    """Update community information from dashboard"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        community_info = CommunityInfo.query.first()
        if not community_info:
            community_info = CommunityInfo()
            db.session.add(community_info)
        
        # Update phase information
        phase1_units = request.form.get('phase1_units', '').strip()
        phase2_units = request.form.get('phase2_units', '').strip()
        
        if phase1_units:
            community_info.phase1_units = int(phase1_units)
        if phase2_units:
            community_info.phase2_units = int(phase2_units)
        
        community_info.phase1_info = request.form.get('phase1_info', '').strip()
        community_info.phase2_info = request.form.get('phase2_info', '').strip()
        
        # Update status fields
        community_info.clubhouse_status = request.form.get('clubhouse_status', 'Available')
        
        maintenance_pending = request.form.get('maintenance_pending', '').strip()
        if maintenance_pending:
            community_info.maintenance_pending = int(maintenance_pending)
        
        community_info.updated_at = datetime.now()
        
        db.session.commit()
        flash('Community information updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating community info: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard'))

@app.route('/add_activity', methods=['POST'])
@login_required
def add_activity():
    """Add a new community activity"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        activity_type = request.form.get('activity_type', 'general').strip()
        
        if not title:
            flash('Title is required.', 'danger')
            return redirect(url_for('dashboard'))
        
        activity = CommunityActivity(
            title=title,
            description=description,
            activity_type=activity_type,
            user_id=current_user.id
        )
        
        db.session.add(activity)
        db.session.commit()
        
        flash('Community activity added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding activity: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard'))

@app.route('/delete_activity/<int:activity_id>', methods=['GET', 'POST'])
@login_required
def delete_activity(activity_id):
    """Delete a community activity"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        activity = CommunityActivity.query.get_or_404(activity_id)
        db.session.delete(activity)
        db.session.commit()
        
        flash('Activity deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting activity: {str(e)}', 'danger')
    
    # Check if request came from manage_dashboard
    referrer = request.referrer
    if referrer and 'manage_dashboard' in referrer:
        return redirect(url_for('manage_dashboard'))
    return redirect(url_for('dashboard'))

@app.route('/manage_dashboard')
@login_required
def manage_dashboard():
    """Dashboard management page for editing notices and activities"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Get all notices and activities
    important_notices = ImportantNotice.query.filter_by(is_active=True).order_by(ImportantNotice.created_at.desc()).all()
    community_activities = CommunityActivity.query.order_by(CommunityActivity.created_at.desc()).all()
    
    return render_template('manage_dashboard.html',
                         important_notices=important_notices,
                         community_activities=community_activities)

@app.route('/edit_notice', methods=['POST'])
@login_required
def edit_notice():
    """Edit an existing important notice"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        notice_id = request.form.get('notice_id')
        title = request.form.get('title', '').strip()
        message = request.form.get('message', '').strip()
        notice_type = request.form.get('notice_type', 'info').strip()
        
        if not title or not message:
            flash('Title and message are required.', 'danger')
            return redirect(url_for('manage_dashboard'))
        
        notice = ImportantNotice.query.get_or_404(notice_id)
        notice.title = title
        notice.message = message
        notice.notice_type = notice_type
        notice.updated_at = datetime.now()
        
        db.session.commit()
        
        flash('Notice updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating notice: {str(e)}', 'danger')
    
    return redirect(url_for('manage_dashboard'))

@app.route('/edit_activity', methods=['POST'])
@login_required
def edit_activity():
    """Edit an existing community activity"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    try:
        activity_id = request.form.get('activity_id')
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        
        if not title:
            flash('Title is required.', 'danger')
            return redirect(url_for('manage_dashboard'))
        
        activity = CommunityActivity.query.get_or_404(activity_id)
        activity.title = title
        activity.description = description
        
        db.session.commit()
        
        flash('Activity updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating activity: {str(e)}', 'danger')
    
    return redirect(url_for('manage_dashboard'))

@app.route('/contacts')
@login_required
def contacts():
    # Get residents sorted by unit number, then by name
    residents = Contact.query.filter_by(contact_type='resident').order_by(
        Contact.unit_number.asc().nullslast(),
        Contact.name.asc()
    ).all()
    
    # Get business contacts sorted by company name alphabetically
    business_contacts = Contact.query.filter_by(contact_type='business').order_by(Contact.company_name.asc().nullslast()).all()
    
    # Get contract counts for business contacts
    from sqlalchemy import func
    contract_counts = db.session.query(
        ContractorContract.contact_id,
        func.count(ContractorContract.id).label('count')
    ).group_by(ContractorContract.contact_id).all()
    contract_count_dict = {contact_id: count for contact_id, count in contract_counts}
    
    # Get legacy contacts (without contact_type set) sorted by name
    legacy_contacts = Contact.query.filter(Contact.contact_type.is_(None)).order_by(Contact.name).all()
    
    # Get emergency contacts (all contacts marked as emergency, regardless of type)
    emergency_contacts = Contact.query.filter_by(is_emergency_contact=True).order_by(Contact.name).all()
    
    # Get active categories, trades, and ref codes for dropdowns
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    refs = ContactRef.query.filter_by(is_active=True).order_by(ContactRef.code).all()
    
    return render_template('contacts.html', 
                         residents=residents, 
                         business_contacts=business_contacts,
                         legacy_contacts=legacy_contacts,
                         emergency_contacts=emergency_contacts,
                         categories=categories,
                         trades=trades,
                         refs=refs,
                         contract_count_dict=contract_count_dict)

@app.route('/contacts/residents/compose-email', methods=['GET', 'POST'])
@login_required
def compose_resident_email():
    """Separate screen to compose bulk email to selected residents (council/admin)."""
    if current_user.role not in ('council', 'admin'):
        flash('Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))

    if request.method == 'POST':
        ids_raw = (request.form.get('ids') or '').strip()
        id_list = []
        for part in ids_raw.split(','):
            part = part.strip()
            if part.isdigit():
                id_list.append(int(part))
        if len(id_list) > 5000:
            flash('Too many recipients in one request.', 'warning')
            return redirect(url_for('contacts'))
        if not id_list:
            flash('Select at least one resident on the Contacts page, then open this screen again.', 'warning')
            return redirect(url_for('contacts'))
        session['resident_compose_id_list'] = id_list
        return redirect(url_for('compose_resident_email'))

    id_list = []
    extra_q = (request.args.get('extra') or '').strip()
    ids_raw_query = (request.args.get('ids') or '').strip()
    if ids_raw_query:
        session.pop('resident_compose_id_list', None)
        for part in ids_raw_query.split(','):
            part = part.strip()
            if part.isdigit():
                id_list.append(int(part))
    else:
        sess_ids = session.pop('resident_compose_id_list', None)
        if isinstance(sess_ids, list) and sess_ids:
            try:
                id_list = [int(x) for x in sess_ids]
            except (TypeError, ValueError):
                id_list = []
    contacts_preview = []
    if id_list:
        rows = Contact.query.filter(
            Contact.id.in_(id_list),
            Contact.contact_type == 'resident',
        ).all()
        by_id = {c.id: c for c in rows}
        for cid in id_list:
            c = by_id.get(cid)
            if c and (c.email or '').strip():
                contacts_preview.append(c)
        contacts_preview.sort(key=lambda c: (_resident_unit_sort_key(c.unit_number), (c.name or '').lower()))
    extra_valid = _parse_extra_resident_email(extra_q) if extra_q else None
    email_contact_ids = [c.id for c in contacts_preview]
    ids_requested_count = len(id_list)
    return render_template(
        'resident_email_compose.html',
        contacts_preview=contacts_preview,
        email_contact_ids=email_contact_ids,
        ids_requested_count=ids_requested_count,
        extra_prefill=extra_valid or '',
        mail_server_configured=_mail_server_configured(),
        resident_bulk_reply_email=_resident_bulk_reply_to_email(),
        resident_bulk_reply_signoff=_bulk_reply_signoff(),
        mail_from_address=_mail_from_address(),
        mail_from_name=app.config.get('MAIL_FROM_NAME', 'Avondale Strata'),
        mailto_bcc_limit=_mailto_bcc_limit(),
        mailto_max_url_length=_mailto_max_url_length(),
    )

@app.route('/contacts/residents/email', methods=['POST'])
@login_required
def send_residents_bulk_email():
    """Send the same message to selected resident contacts (council/admin). Replies go to Reply-To."""
    if current_user.role not in ('council', 'admin'):
        return jsonify({'ok': False, 'error': 'Access denied.'}), 403
    data = request.get_json(silent=True) or {}
    raw_ids = data.get('contact_ids')
    subject = (data.get('subject') or '').strip()
    body = (data.get('body') or '').strip()
    extra_email = _parse_extra_resident_email(data.get('extra_email'))
    if raw_ids is None:
        raw_ids = []
    if not isinstance(raw_ids, list):
        return jsonify({'ok': False, 'error': 'Invalid contact selection.'}), 400
    try:
        ids = [int(x) for x in raw_ids] if raw_ids else []
    except (TypeError, ValueError):
        return jsonify({'ok': False, 'error': 'Invalid contact selection.'}), 400
    if not subject:
        return jsonify({'ok': False, 'error': 'Subject is required.'}), 400
    if not body:
        return jsonify({'ok': False, 'error': 'Message is required.'}), 400
    if len(subject) > 500 or len(body) > 50000:
        return jsonify({'ok': False, 'error': 'Subject or message is too long.'}), 400

    include_answer_instructions = convert_to_boolean(data.get('include_answer_instructions'))

    contacts = []
    if ids:
        contacts = Contact.query.filter(
            Contact.id.in_(ids),
            Contact.contact_type == 'resident',
        ).all()
        if not contacts:
            return jsonify({'ok': False, 'error': 'No matching residents found.'}), 400

    seen = set()
    contacts_out = []
    for c in contacts:
        e = (c.email or '').strip()
        if not e:
            continue
        key = e.lower()
        if key in seen:
            continue
        seen.add(key)
        contacts_out.append(c)
    contacts_out.sort(key=lambda c: (_resident_unit_sort_key(c.unit_number), (c.name or '').lower()))
    if not contacts_out and not extra_email:
        return jsonify({
            'ok': False,
            'error': 'Select residents from the list (with email on file) or enter one additional address in the extra box.',
        }), 400
    raw_extra = data.get('extra_email')
    if isinstance(raw_extra, str) and raw_extra.strip() and not extra_email:
        return jsonify({'ok': False, 'error': 'Extra email address does not look valid. Use one address like name@example.com.'}), 400

    reply_to = _resident_bulk_reply_to_email()
    if not reply_to:
        return jsonify({
            'ok': False,
            'error': 'No reply address: set BULK_EMAIL_REPLY_TO, Property Manager email in Admin → Community Info, DEFAULT_RESIDENT_BULK_REPLY_EMAIL, or your portal account email.',
        }), 400

    if not _mail_server_configured():
        return jsonify({
            'ok': False,
            'error': 'Server email is not configured. Use “Open in email app” instead, or set MAIL_SERVER, MAIL_USERNAME, and MAIL_PASSWORD.',
        }), 400

    contact_emails_lower = {(c.email or '').strip().lower() for c in contacts_out}
    extra_parsed = _parse_extra_resident_email(extra_email) if extra_email else None
    planned_recipients = len(contacts_out)
    duplicate_extra_note = None
    if extra_parsed:
        if extra_parsed.lower() in contact_emails_lower:
            duplicate_extra_note = (
                'The optional extra address is the same as a selected resident. '
                'Only one message is sent to that inbox (not two).'
            )
        else:
            planned_recipients += 1

    ok, err, n_sent = _send_resident_emails_via_smtp(
        contacts_out,
        subject,
        body,
        None,
        reply_to,
        include_answer_instructions=include_answer_instructions,
        extra_email=extra_email,
    )
    response_body = {
        'ok': ok,
        'sent': n_sent,
        'planned_recipients': planned_recipients,
    }
    if duplicate_extra_note:
        response_body['info'] = duplicate_extra_note
    if err:
        response_body['warning'] = err
    if not ok:
        response_body['error'] = err or 'Failed to send email.'
        return jsonify(response_body), 500
    add_community_activity(
        'email',
        f'Bulk resident email: {subject[:80]}',
        f'Sent to {n_sent} address(es) by {current_user.username}',
        user_id=current_user.id,
    )
    return jsonify(response_body)

@app.route('/add_contact', methods=['POST'])
@login_required
def add_contact():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        name = request.form.get('name')
        role = request.form.get('role')
        ref = request.form.get('ref', '')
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
        co_insurance_policy = request.form.get('co_insurance_policy', '')
        policy_number = request.form.get('policy_number', '')
        worksafe_number = request.form.get('worksafe_number', '')
        
        if not name:
            flash('Name is required.', 'danger')
            return redirect(url_for('contacts'))
        
        # Role is optional for both business contacts and residents
        
        contact = Contact(
            name=name,
            role=role,
            ref=ref,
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
            contact_type=contact_type,
            co_insurance_policy=co_insurance_policy,
            policy_number=policy_number,
            worksafe_number=worksafe_number
        )
        
        db.session.add(contact)
        db.session.commit()
        
        # Handle contract upload if ref is 'P' and file is provided
        if ref == 'P':
            contract_file = request.files.get('contract_file')
            contract_name = request.form.get('contract_name', '')
            
            if contract_file and contract_file.filename:
                try:
                    # Read file data
                    file_data = contract_file.read()
                    
                    # Create database record
                    if not contract_name:
                        contract_name = f"Contract for {name}"
                    
                    contract = ContractorContract(
                        contact_id=contact.id,
                        contract_name=contract_name,
                        original_filename=contract_file.filename,
                        filename=contract_file.filename,  # Legacy field
                        file_size=len(file_data),
                        file_type=contract_file.content_type or 'application/octet-stream',
                        file_data=file_data,
                        uploaded_by=current_user.id
                    )
                    
                    db.session.add(contract)
                    db.session.commit()
                    
                    flash('Contact and contract added successfully!', 'success')
                except Exception as e:
                    print(f"Error uploading contract: {e}")
                    flash(f'Contact added, but error uploading contract: {str(e)}', 'warning')
            else:
                flash('Contact added successfully!', 'success')
        else:
            flash('Contact added successfully!', 'success')
        
        return redirect(url_for('contacts'))
        
    except Exception as e:
        print(f"Error adding contact: {e}")
        db.session.rollback()
        flash(f'Error adding contact: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

@app.route('/view_contact/<int:contact_id>')
@login_required
def view_contact(contact_id):
    """View a contact's details"""
    contact = Contact.query.get_or_404(contact_id)
    return render_template('view_contact.html', contact=contact)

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
        ref = request.form.get('ref', '')
        contact.ref = ref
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
        contact.co_insurance_policy = request.form.get('co_insurance_policy', '')
        contact.policy_number = request.form.get('policy_number', '')
        contact.worksafe_number = request.form.get('worksafe_number', '')
        contact.updated_at = datetime.now()
        
        db.session.commit()
        
        # Handle contract/assumption letter upload if ref is 'P' or 'A' and file is provided
        if ref == 'P':
            contract_file = request.files.get('contract_file')
            contract_name = request.form.get('contract_name', '')
            
            if contract_file and contract_file.filename:
                try:
                    # Read file data
                    file_data = contract_file.read()
                    
                    # Create database record
                    if not contract_name:
                        contract_name = f"Contract for {contact.name}"
                    
                    contract = ContractorContract(
                        contact_id=contact.id,
                        contract_name=contract_name,
                        original_filename=contract_file.filename,
                        filename=contract_file.filename,  # Legacy field
                        file_size=len(file_data),
                        file_type=contract_file.content_type or 'application/octet-stream',
                        file_data=file_data,
                        uploaded_by=current_user.id
                    )
                    
                    db.session.add(contract)
                    db.session.commit()
                    
                    flash('Contact and contract updated successfully!', 'success')
                except Exception as e:
                    print(f"Error uploading contract: {e}")
                    flash(f'Contact updated, but error uploading contract: {str(e)}', 'warning')
            else:
                flash('Contact updated successfully!', 'success')
        elif ref == 'A':
            # Handle assumption letter upload for residents
            contract_file = request.files.get('contract_file')
            contract_name = request.form.get('contract_name', '')
            
            if contract_file and contract_file.filename:
                try:
                    # Read file data
                    file_data = contract_file.read()
                    
                    # Create database record
                    if not contract_name:
                        contract_name = f"Assumption Letter for {contact.name}"
                    
                    contract = ResidentContract(
                        contact_id=contact.id,
                        contract_name=contract_name,
                        original_filename=contract_file.filename,
                        file_size=len(file_data),
                        file_type=contract_file.content_type or 'application/octet-stream',
                        file_data=file_data,
                        uploaded_by=current_user.id
                    )
                    
                    db.session.add(contract)
                    db.session.commit()
                    
                    flash('Contact and assumption letter updated successfully!', 'success')
                except Exception as e:
                    print(f"Error uploading assumption letter: {e}")
                    flash(f'Contact updated, but error uploading assumption letter: {str(e)}', 'warning')
            else:
                flash('Contact updated successfully!', 'success')
        else:
            flash('Contact updated successfully!', 'success')
        
        return redirect(url_for('contacts'))
    
    # Get active categories, trades, and ref codes for dropdowns
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    refs = ContactRef.query.filter_by(is_active=True).order_by(ContactRef.code).all()
    
    return render_template('edit_contact.html', contact=contact, categories=categories, trades=trades, refs=refs)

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
        csv_content = "Name,Role,Ref,Company,Trade,Email,Phone,Unit,Category,Emergency,Emergency Contact Info,Notes\n"
        for contact in contacts:
            csv_content += f'"{contact.name}","{contact.role}","{contact.ref or ""}","{contact.company_name}","{contact.trade or ""}","{contact.email or ""}","{contact.phone or ""}","{contact.unit_number or ""}","{contact.category or ""}","{"Yes" if contact.is_emergency_contact else "No"}","{contact.emergency_contact_info or ""}","{contact.notes or ""}"\n'
        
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
    # Define the drawing titles mapping
    drawing_titles = {
        'water_shutoff': 'Water Shut Off Valve Locations',
        'bc_hydro': 'BC Hydro Site Plan',
        'bc_gas': 'BC Gas Site Plan'
    }
    
    if drawing_type not in drawing_titles:
        flash('Invalid drawing type.', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Find the site drawing in the database
    drawing = UtilityDocument.query.filter_by(
        document_category='site_drawing',
        document_title=drawing_titles[drawing_type]
    ).first()
    
    if not drawing or not drawing.file_data:
        flash(f'Drawing file not found: {drawing_titles[drawing_type]}', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Create a temporary file to serve the blob data
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(drawing.file_data)
    temp_file.close()
    
    # Return file for download
    return send_file(temp_file.name, as_attachment=True, download_name=drawing.file_name or f'{drawing_type}.pdf', mimetype=drawing.file_type or 'application/pdf')

@app.route('/preview_drawing/<drawing_type>')
@login_required
def preview_drawing(drawing_type):
    # Define the drawing titles mapping
    drawing_titles = {
        'water_shutoff': 'Water Shut Off Valve Locations',
        'bc_hydro': 'BC Hydro Site Plan',
        'bc_gas': 'BC Gas Site Plan'
    }
    
    if drawing_type not in drawing_titles:
        flash('Invalid drawing type.', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Find the site drawing in the database
    drawing = UtilityDocument.query.filter_by(
        document_category='site_drawing',
        document_title=drawing_titles[drawing_type]
    ).first()
    
    if not drawing or not drawing.file_data:
        flash(f'Drawing file not found: {drawing_titles[drawing_type]}', 'danger')
        return redirect(url_for('site_drawings'))
    
    # Create a temporary file to serve the blob data
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(drawing.file_data)
    temp_file.close()
    
    # Return file for inline viewing (not as attachment)
    return send_file(temp_file.name, as_attachment=False, download_name=drawing.file_name or f'{drawing_type}.pdf', mimetype=drawing.file_type or 'application/pdf')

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
        
        # Read file data
        file_data = file.read()
        file_size = len(file_data)
        
        # Validate file size (10MB limit)
        if file_size > 10 * 1024 * 1024:  # 10MB
            return {'success': False, 'message': 'File size exceeds 10MB limit'}
        
        # Define drawing titles and categories
        drawing_info = {
            'water_shutoff': {
                'title': 'Water Shut Off Valve Locations',
                'category': 'site_drawing',
                'filename': 'water_shutoff_valves.pdf'
            },
            'bc_hydro': {
                'title': 'BC Hydro Site Plan',
                'category': 'site_drawing',
                'filename': 'bc_hydro_site_plan.pdf'
            },
            'bc_gas': {
                'title': 'BC Gas Site Plan',
                'category': 'site_drawing',
                'filename': 'bc_gas_site_plan.pdf'
            }
        }
        
        if drawing_type not in drawing_info:
            return {'success': False, 'message': 'Invalid drawing type'}
        
        info = drawing_info[drawing_type]
        
        # Check if a site drawing of this type already exists
        existing_drawing = UtilityDocument.query.filter_by(
            document_category='site_drawing',
            document_title=info['title']
        ).first()
        
        if existing_drawing:
            # Update existing drawing
            existing_drawing.file_data = file_data
            existing_drawing.file_name = secure_filename(file.filename)
            existing_drawing.file_size = file_size
            existing_drawing.file_type = file.content_type or 'application/pdf'
            existing_drawing.document_description = file_description or existing_drawing.document_description
            existing_drawing.updated_at = datetime.now()
            db.session.commit()
            
            print(f"Site drawing updated: {info['title']} by {current_user.username} ({current_user.role})")
        else:
            # Create new drawing record
            new_drawing = UtilityDocument(
                document_title=info['title'],
                document_category='site_drawing',
                document_description=file_description,
                file_name=secure_filename(file.filename),
                file_size=file_size,
                file_type=file.content_type or 'application/pdf',
                file_data=file_data,
                is_active=True
            )
            db.session.add(new_drawing)
            db.session.commit()
            
            print(f"Site drawing uploaded: {info['title']} by {current_user.username} ({current_user.role})")
        
        if file_description:
            print(f"Description: {file_description}")
        
        return {
            'success': True, 
            'message': f'Drawing uploaded successfully as {info["filename"]}',
            'filename': info['filename'],
            'description': file_description
        }
        
    except Exception as e:
        db.session.rollback()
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

def _stall_number_sort_key(stall_number):
    """Natural sort key for alphanumeric stall numbers (e.g. 1, 2, 10, A001, B25)."""
    if not stall_number or not str(stall_number).strip():
        return (1, ())
    parts = re.split(r'(\d+)', str(stall_number).strip().upper())
    key = []
    for part in parts:
        if not part:
            continue
        if part.isdigit():
            key.append((0, int(part)))
        else:
            key.append((1, part))
    return (0, tuple(key))


def _sorted_rv_rentals():
    """Return RV rentals sorted by vehicle type, stall number (natural), then rental date."""
    rentals = RVRental.query.all()
    rentals.sort(key=lambda r: (
        r.vehicle_type or '',
        _stall_number_sort_key(r.stall_number),
        -(r.rental_date.toordinal() if r.rental_date else 0),
    ))
    return rentals


# RV Rentals Routes
@app.route('/rv_rentals')
@login_required
def rv_rentals():
    rentals = _sorted_rv_rentals()
    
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
    rentals = _sorted_rv_rentals()
    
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
        rentals = _sorted_rv_rentals()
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
                        # Read file data
                        original_filename = secure_filename(image.filename)
                        file_data = image.read()
                        
                        # Create image record
                        property_image = PropertyChangeImage(
                            property_change_id=change.id,
                            original_filename=original_filename,
                            file_size=len(file_data),
                            file_type=image.content_type or 'application/octet-stream',
                            file_data=file_data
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

# Contractor Contract Routes
@app.route('/contractor/<int:contact_id>/contracts')
@login_required
def view_contractor_contracts(contact_id):
    contact = Contact.query.get_or_404(contact_id)
    contracts = ContractorContract.query.filter_by(contact_id=contact_id).order_by(ContractorContract.uploaded_at.desc()).all()
    return render_template('contractor_contracts.html', contact=contact, contracts=contracts)

@app.route('/contractor/<int:contact_id>/upload_contract', methods=['POST'])
@login_required
def upload_contractor_contract(contact_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Only admins and council members can upload contracts.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))
    
    contact = Contact.query.get_or_404(contact_id)
    
    contract_name = request.form.get('contract_name')
    file = request.files.get('contract_file')
    
    if not contract_name or not file:
        flash('Contract name and file are required.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))
    
    if file.filename == '':
        flash('No file selected.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))
    
    try:
        # Read file data
        file_data = file.read()
        
        # Create database record
        contract = ContractorContract(
            contact_id=contact_id,
            contract_name=contract_name,
            original_filename=file.filename,
            filename=file.filename,  # Legacy field
            file_size=len(file_data),
            file_type=file.content_type or 'application/octet-stream',
            file_data=file_data,
            uploaded_by=current_user.id
        )
        
        db.session.add(contract)
        db.session.commit()
        
        flash('Contract uploaded successfully!', 'success')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))
        
    except Exception as e:
        flash(f'Error uploading contract: {str(e)}', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))

@app.route('/contractor/contract/<int:contract_id>/view')
@login_required
def view_contractor_contract(contract_id):
    contract = ContractorContract.query.get_or_404(contract_id)
    
    if not contract.file_data:
        flash('Contract file not found.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contract.contact_id))
    
    # Create a temporary file to serve the blob data
    import tempfile
    
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    temp_file.write(contract.file_data)
    temp_file.close()
    
    # Determine MIME type - default to PDF if not set
    mimetype = contract.file_type or 'application/pdf'
    if not mimetype or mimetype == 'application/octet-stream':
        mimetype = 'application/pdf'
    
    # Send file with proper headers for inline viewing in iframe
    response = send_file(temp_file.name, as_attachment=False, mimetype=mimetype)
    
    # Add headers to allow PDF viewing in iframe
    response.headers['Content-Type'] = mimetype
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # Allow iframe embedding for PDF viewer
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['Content-Disposition'] = f'inline; filename="{contract.original_filename}"'
    
    return response

@app.route('/contractor/contract/<int:contract_id>/download')
@login_required
def download_contractor_contract(contract_id):
    contract = ContractorContract.query.get_or_404(contract_id)
    
    if not contract.file_data:
        flash('Contract file not found.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contract.contact_id))
    
    # Create a temporary file to serve the blob data
    import tempfile
    
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(contract.file_data)
    temp_file.close()
    
    return send_file(temp_file.name, as_attachment=True, download_name=contract.original_filename, mimetype=contract.file_type or 'application/octet-stream')

@app.route('/contractor/contract/<int:contract_id>/print')
@login_required
def print_contractor_contract(contract_id):
    contract = ContractorContract.query.get_or_404(contract_id)
    
    if not contract.file_data:
        flash('Contract file not found.', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contract.contact_id))
    
    # Create a temporary file to serve the blob data
    import tempfile
    
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(contract.file_data)
    temp_file.close()
    
    # Return the file for printing (same as view but with print-friendly headers)
    response = send_file(temp_file.name, as_attachment=False, mimetype=contract.file_type or 'application/octet-stream')
    response.headers['Content-Disposition'] = f'inline; filename="{contract.original_filename}"'
    return response

@app.route('/delete_contractor_contract/<int:contract_id>', methods=['POST'])
@login_required
def delete_contractor_contract(contract_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Only admins and council members can delete contracts.', 'danger')
        return redirect(url_for('contacts'))
    
    contract = ContractorContract.query.get_or_404(contract_id)
    contact_id = contract.contact_id
    
    try:
        # Delete database record (file data is stored in the blob, so no filesystem cleanup needed)
        db.session.delete(contract)
        db.session.commit()
        
        flash('Contract deleted successfully!', 'success')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))
        
    except Exception as e:
        flash(f'Error deleting contract: {str(e)}', 'danger')
        return redirect(url_for('view_contractor_contracts', contact_id=contact_id))

# Resident Contract Routes
@app.route('/resident/<int:contact_id>/contracts')
@login_required
def view_resident_contracts(contact_id):
    contact = Contact.query.get_or_404(contact_id)
    contracts = ResidentContract.query.filter_by(contact_id=contact_id).order_by(ResidentContract.uploaded_at.desc()).all()
    return render_template('resident_contracts.html', contact=contact, contracts=contracts)

@app.route('/resident/<int:contact_id>/upload_contract', methods=['POST'])
@login_required
def upload_resident_contract(contact_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Only admins and council members can upload contracts.', 'danger')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))
    
    contact = Contact.query.get_or_404(contact_id)
    
    contract_name = request.form.get('contract_name')
    file = request.files.get('contract_file')
    
    if not contract_name or not file:
        flash('Contract name and file are required.', 'danger')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))
    
    if file.filename == '':
        flash('No file selected.', 'danger')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))
    
    try:
        # Read file data
        file_data = file.read()
        
        # Create database record
        contract = ResidentContract(
            contact_id=contact_id,
            contract_name=contract_name,
            original_filename=file.filename,
            file_size=len(file_data),
            file_type=file.content_type or 'application/octet-stream',
            file_data=file_data,
            uploaded_by=current_user.id
        )
        
        db.session.add(contract)
        db.session.commit()
        
        flash('Contract uploaded successfully!', 'success')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))
        
    except Exception as e:
        flash(f'Error uploading contract: {str(e)}', 'danger')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))

@app.route('/view_resident_contract/<int:contract_id>')
@login_required
def view_resident_contract(contract_id):
    contract = ResidentContract.query.get_or_404(contract_id)
    
    # Return the file data directly from memory
    from io import BytesIO
    
    file_data = BytesIO(contract.file_data)
    response = send_file(file_data, as_attachment=False, mimetype=contract.file_type or 'application/octet-stream')
    response.headers['Content-Disposition'] = f'inline; filename="{contract.original_filename}"'
    return response

@app.route('/download_resident_contract/<int:contract_id>')
@login_required
def download_resident_contract(contract_id):
    contract = ResidentContract.query.get_or_404(contract_id)
    
    # Return the file data directly from memory
    from io import BytesIO
    
    file_data = BytesIO(contract.file_data)
    response = send_file(file_data, as_attachment=True, mimetype=contract.file_type or 'application/octet-stream')
    response.headers['Content-Disposition'] = f'attachment; filename="{contract.original_filename}"'
    return response

@app.route('/print_resident_contract/<int:contract_id>')
@login_required
def print_resident_contract(contract_id):
    contract = ResidentContract.query.get_or_404(contract_id)
    
    # Return the file data directly from memory
    from io import BytesIO
    
    file_data = BytesIO(contract.file_data)
    response = send_file(file_data, as_attachment=False, mimetype=contract.file_type or 'application/octet-stream')
    response.headers['Content-Disposition'] = f'inline; filename="{contract.original_filename}"'
    return response

@app.route('/delete_resident_contract/<int:contract_id>', methods=['POST'])
@login_required
def delete_resident_contract(contract_id):
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Only admins and council members can delete contracts.', 'danger')
        return redirect(url_for('contacts'))
    
    contract = ResidentContract.query.get_or_404(contract_id)
    contact_id = contract.contact_id
    
    try:
        # Delete database record (file data is stored in the blob, so no filesystem cleanup needed)
        db.session.delete(contract)
        db.session.commit()
        
        flash('Contract deleted successfully!', 'success')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))
        
    except Exception as e:
        flash(f'Error deleting contract: {str(e)}', 'danger')
        return redirect(url_for('view_resident_contracts', contact_id=contact_id))

# Contact Options Maintenance Routes
@app.route('/admin/contact_options')
@login_required
def contact_options_maintenance():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    categories = ContactCategory.query.order_by(ContactCategory.name).all()
    trades = ContactTrade.query.order_by(ContactTrade.name).all()
    refs = ContactRef.query.order_by(ContactRef.code).all()
    return render_template('maintenance.html', categories=categories, trades=trades, refs=refs)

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

# Ref Code Management Routes
@app.route('/admin/contact_options/add_ref', methods=['POST'])
@login_required
def add_ref():
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        data = request.get_json()
        code = data.get('code', '').strip().upper()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', True))
        
        if not code or not name:
            return {'success': False, 'message': 'Code and name are required'}
        
        # Check if ref already exists
        existing = ContactRef.query.filter_by(code=code).first()
        if existing:
            return {'success': False, 'message': 'Ref code already exists'}
        
        ref = ContactRef(
            code=code,
            name=name,
            description=description,
            is_active=is_active
        )
        
        db.session.add(ref)
        db.session.commit()
        
        return {'success': True, 'message': 'Ref code added successfully', 'ref': {
            'id': ref.id,
            'code': ref.code,
            'name': ref.name,
            'description': ref.description,
            'is_active': ref.is_active
        }}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/edit_ref/<int:ref_id>', methods=['POST'])
@login_required
def edit_ref(ref_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        ref = ContactRef.query.get_or_404(ref_id)
        data = request.get_json()
        
        code = data.get('code', '').strip().upper()
        name = data.get('name', '').strip()
        description = data.get('description', '').strip()
        is_active = convert_to_boolean(data.get('is_active', ref.is_active))
        
        if not code or not name:
            return {'success': False, 'message': 'Code and name are required'}
        
        # Check if code already exists (except for current ref)
        existing = ContactRef.query.filter(ContactRef.code == code, ContactRef.id != ref_id).first()
        if existing:
            return {'success': False, 'message': 'Ref code already exists'}
        
        ref.code = code
        ref.name = name
        ref.description = description
        ref.is_active = is_active
        
        db.session.commit()
        
        return {'success': True, 'message': 'Ref code updated successfully'}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/toggle_ref/<int:ref_id>', methods=['POST'])
@login_required
def toggle_ref(ref_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        ref = ContactRef.query.get_or_404(ref_id)
        ref.is_active = not ref.is_active
        db.session.commit()
        
        return {'success': True, 'is_active': ref.is_active}
        
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@app.route('/admin/contact_options/delete_ref/<int:ref_id>', methods=['POST'])
@login_required
def delete_ref(ref_id):
    if current_user.role not in ['council', 'admin']:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        ref = ContactRef.query.get_or_404(ref_id)
        
        # Check if ref is in use
        contacts_using = Contact.query.filter_by(ref=ref.code).count()
        if contacts_using > 0:
            return {'success': False, 'message': f'Cannot delete ref code. It is used by {contacts_using} contact(s).'}
        
        db.session.delete(ref)
        db.session.commit()
        
        return {'success': True, 'message': 'Ref code deleted successfully'}
        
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
    
    # Get assumption letters by category
    assumption_letters = AssumptionLetter.query.filter_by(is_active=True).order_by(AssumptionLetter.letter_category, AssumptionLetter.created_at.desc()).all()
    
    # Get assumption letter categories
    assumption_categories = AssumptionLetterCategory.query.filter_by(is_active=True).order_by(AssumptionLetterCategory.sort_order).all()
    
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
                         assumption_letters=assumption_letters,
                         assumption_categories=assumption_categories,
                         search_query=search_query,
                         category_filter=category_filter)

@app.route('/minutes')
@login_required
def minutes_index():
    """Display all meeting minutes"""
    # Get search parameters
    search_query = request.args.get('search', '').strip()
    
    # Build query for minutes only
    query = Bylaw.query.filter_by(category='minutes')
    
    # Apply search filter
    if search_query:
        query = query.filter(
            db.or_(
                Bylaw.title.contains(search_query),
                Bylaw.content.contains(search_query)
            )
        )
    
    # Get all minutes documents
    minutes = query.order_by(Bylaw.created_at.desc()).all()
    
    return render_template('minutes_index.html',
                         minutes=minutes,
                         search_query=search_query)

@app.route('/finance')
@login_required
def finance_index():
    """Display all financial documents"""
    # Get search parameters
    search_query = request.args.get('search', '').strip()
    
    # Build query for finance documents only
    query = Bylaw.query.filter_by(category='finance')
    
    # Apply search filter
    if search_query:
        query = query.filter(
            db.or_(
                Bylaw.title.contains(search_query),
                Bylaw.content.contains(search_query)
            )
        )
    
    # Get all finance documents
    finance_docs = query.order_by(Bylaw.created_at.desc()).all()
    
    return render_template('finance_index.html',
                         finance_docs=finance_docs,
                         search_query=search_query)

@app.route('/add_document', methods=['POST'])
@login_required
def add_document():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    # Get form data first (outside try block so it's always available)
    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    category = request.form.get('category', '').strip()
    form_subcategory = request.form.get('form_subcategory', '').strip()
    effective_date_str = request.form.get('effective_date', '').strip()
    redirect_to = request.form.get('redirect_to', '').strip()
    
    try:
        
        if not title:
            flash('Document title is required.', 'danger')
            if redirect_to == 'minutes':
                return redirect(url_for('minutes_index'))
            return redirect(url_for('bylaws'))
        
        # Parse effective date
        effective_date = None
        if effective_date_str:
            try:
                effective_date = datetime.strptime(effective_date_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Invalid effective date format.', 'danger')
                if redirect_to == 'minutes':
                    return redirect(url_for('minutes_index'))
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
                    if redirect_to == 'minutes':
                        return redirect(url_for('minutes_index'))
                    return redirect(url_for('bylaws'))
        
        # Validate that either content or file is provided
        if not content and not file_name:
            flash('Either document content or a file must be provided.', 'danger')
            if redirect_to == 'minutes':
                return redirect(url_for('minutes_index'))
            return redirect(url_for('bylaws'))
        
        # Create new document
        document = Bylaw(
            title=title,
            content=content,
            category=category,
            form_subcategory=form_subcategory if form_subcategory else None,
            effective_date=effective_date,
            file_name=file_name,
            file_data=file_data,
            file_size=file_size,
            file_type=file_type
        )
        
        db.session.add(document)
        db.session.commit()
        
        flash('Document added successfully!', 'success')
        
        # Redirect based on redirect_to parameter or category
        if redirect_to == 'minutes':
            return redirect(url_for('minutes_index'))
        elif redirect_to == 'finance':
            return redirect(url_for('finance_index'))
        elif category == 'forms':
            return redirect(url_for('forms_index'))
        elif category == 'finance':
            return redirect(url_for('finance_index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding document: {str(e)}', 'danger')
    
    # Redirect based on redirect_to parameter or category
    if redirect_to == 'minutes':
        return redirect(url_for('minutes_index'))
    elif redirect_to == 'finance':
        return redirect(url_for('finance_index'))
    elif category == 'forms':
        return redirect(url_for('forms_index'))
    elif category == 'finance':
        return redirect(url_for('finance_index'))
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

@app.route('/add_assumption_letter', methods=['POST'])
@login_required
def add_assumption_letter():
    """Add a new assumption letter"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        # Get form data
        unit_number = request.form.get('unit_number', '').strip()
        letter_title = request.form.get('letter_title', '').strip()
        letter_category = request.form.get('letter_category', 'general').strip()
        letter_content = request.form.get('letter_content', '').strip()
        description = request.form.get('description', '').strip()
        
        # Validation
        if not unit_number or not letter_title or not letter_content:
            flash('Unit number, title, and content are required.', 'danger')
            return redirect(url_for('view_unit_assumptions', unit_number=unit_number) if unit_number else url_for('contacts'))
        
        # Handle file upload
        file_name = None
        file_data = None
        file_size = None
        file_type = None
        
        if 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                if allowed_file(file.filename):
                    # Read file data into memory
                    file_data = file.read()
                    file_name = secure_filename(file.filename)
                    file_size = len(file_data)
                    file_type = file.content_type or 'application/pdf'
                else:
                    flash(f'File type not allowed. Please upload a PDF file.', 'danger')
                    return redirect(url_for('view_unit_assumptions', unit_number=unit_number))
        
        # Create new assumption letter
        assumption_letter = AssumptionLetter(
            unit_number=unit_number,
            letter_title=letter_title,
            letter_category=letter_category,
            letter_content=letter_content,
            description=description,
            is_active=True,
            file_name=file_name,
            file_data=file_data,
            file_size=file_size,
            file_type=file_type
        )
        
        db.session.add(assumption_letter)
        db.session.commit()
        
        flash('Assumption letter added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding assumption letter: {str(e)}', 'danger')
    
    return redirect(url_for('view_unit_assumptions', unit_number=unit_number))

@app.route('/view_assumption_letter/<int:letter_id>')
@login_required
def view_assumption_letter(letter_id):
    """View an assumption letter"""
    letter = AssumptionLetter.query.get_or_404(letter_id)
    assumption_categories = AssumptionLetterCategory.query.filter_by(is_active=True).order_by(AssumptionLetterCategory.sort_order).all()
    return render_template('view_assumption_letter.html', letter=letter, assumption_categories=assumption_categories)

@app.route('/edit_assumption_letter/<int:letter_id>', methods=['GET', 'POST'])
@login_required
def edit_assumption_letter(letter_id):
    """Edit an assumption letter"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    letter = AssumptionLetter.query.get_or_404(letter_id)
    
    if request.method == 'POST':
        try:
            letter.letter_title = request.form.get('letter_title', '').strip()
            letter.letter_category = request.form.get('letter_category', '').strip()
            letter.letter_content = request.form.get('letter_content', '').strip()
            letter.is_active = request.form.get('is_active', 'true').strip().lower() == 'true'
            
            # Handle effective date
            effective_date_str = request.form.get('effective_date', '').strip()
            if effective_date_str:
                try:
                    letter.effective_date = datetime.strptime(effective_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid effective date format.', 'danger')
                    return redirect(url_for('edit_assumption_letter', letter_id=letter_id))
            else:
                letter.effective_date = None
            
            # Handle file upload
            if 'letter_file' in request.files:
                file = request.files['letter_file']
                if file and file.filename != '':
                    if allowed_file(file.filename):
                        letter.file_data = file.read()
                        letter.file_name = secure_filename(file.filename)
                        letter.file_size = len(letter.file_data)
                        letter.file_type = file.content_type or 'application/octet-stream'
                    else:
                        flash('File type not allowed.', 'danger')
                        return redirect(url_for('edit_assumption_letter', letter_id=letter_id))
            
            db.session.commit()
            flash('Assumption letter updated successfully!', 'success')
            return redirect(url_for('bylaws'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating assumption letter: {str(e)}', 'danger')
    
    assumption_categories = AssumptionLetterCategory.query.filter_by(is_active=True).order_by(AssumptionLetterCategory.sort_order).all()
    return render_template('edit_assumption_letter.html', letter=letter, assumption_categories=assumption_categories)

@app.route('/download_assumption_letter/<int:letter_id>')
@login_required
def download_assumption_letter(letter_id):
    """View an assumption letter file inline"""
    letter = AssumptionLetter.query.get_or_404(letter_id)
    
    if letter.file_data:
        try:
            from flask import Response
            
            # Ensure mimetype defaults to PDF if not set
            mimetype = letter.file_type or 'application/pdf'
            if not mimetype or mimetype == 'application/octet-stream':
                mimetype = 'application/pdf'
            
            # Serve inline for PDF viewing with iframe support
            response = Response(
                letter.file_data,
                mimetype=mimetype
            )
            response.headers['Content-Type'] = mimetype
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'SAMEORIGIN'
            response.headers['Content-Disposition'] = f'inline; filename="{letter.file_name}"'
            response.headers['Content-Length'] = str(len(letter.file_data))
            
            return response
        except Exception as e:
            flash(f'Error accessing file: {str(e)}', 'danger')
            return redirect(url_for('view_assumption_letter', letter_id=letter_id))
    else:
        flash('No file attached to this letter.', 'danger')
        return redirect(url_for('view_assumption_letter', letter_id=letter_id))

@app.route('/delete_assumption_letter/<int:letter_id>', methods=['POST'])
@login_required
def delete_assumption_letter(letter_id):
    """Delete an assumption letter"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    try:
        letter = AssumptionLetter.query.get_or_404(letter_id)
        letter_title = letter.letter_title
        unit_number = letter.unit_number  # Save unit number before deleting
        
        db.session.delete(letter)
        db.session.commit()
        
        flash(f'Assumption letter "{letter_title}" deleted successfully!', 'success')
        
        # Redirect back to the unit's assumptions page
        if unit_number:
            return redirect(url_for('view_unit_assumptions', unit_number=unit_number))
        else:
            return redirect(url_for('contacts'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting assumption letter: {str(e)}', 'danger')
        return redirect(url_for('contacts'))

# ============================================================================
# UTILITY DOCUMENT ROUTES - Routes for managing utility documentation
# ============================================================================

@app.route('/add_utility_document', methods=['POST'])
@login_required
def add_utility_document():
    """Add a new utility document"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    # Get categories for form validation
    categories = UtilityDocumentCategory.query.filter_by(is_active=True).order_by(UtilityDocumentCategory.sort_order).all()
    form = UtilityDocumentForm(categories=categories)
    
    if form.validate_on_submit():
        try:
            # Parse effective date
            effective_date = None
            if form.effective_date.data:
                effective_date = form.effective_date.data
            
            # Parse is_active
            is_active = form.is_active.data == 'true'
            
            # Handle file upload
            file_name = None
            file_data = None
            file_size = None
            file_type = None
            
            if form.document_file.data and form.document_file.data.filename:
                file = form.document_file.data
                if allowed_file(file.filename):
                    # Read file data into memory
                    file_data = file.read()
                    file_name = secure_filename(file.filename)
                    file_size = len(file_data)
                    file_type = file.content_type or 'application/octet-stream'
                else:
                    file_ext = get_file_extension(file.filename)
                    flash(f'File type not allowed. File: "{file.filename}" (extension: "{file_ext}"). Allowed types: txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, ppt, pptx, bmp, tiff, svg, webp, rtf, odt, ods, odp, csv, zip, rar, 7z', 'danger')
                    return redirect(url_for('maintenance.index'))
            
            # Create new utility document
            utility_document = UtilityDocument(
                document_title=form.document_title.data,
                document_category=form.document_category.data,
                document_description=form.document_description.data,
                effective_date=effective_date,
                is_active=is_active,
                file_name=file_name,
                file_data=file_data,
                file_size=file_size,
                file_type=file_type
            )
            
            db.session.add(utility_document)
            db.session.commit()
            
            flash('Utility document added successfully!', 'success')
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding utility document: {str(e)}', 'danger')
    else:
        # Form validation failed
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{field}: {error}', 'danger')
    
    return redirect(url_for('maintenance.index'))

@app.route('/view_utility_document/<int:document_id>')
@login_required
def view_utility_document(document_id):
    """View a utility document"""
    document = UtilityDocument.query.get_or_404(document_id)
    utility_categories = UtilityDocumentCategory.query.filter_by(is_active=True).order_by(UtilityDocumentCategory.sort_order).all()
    return render_template('view_utility_document.html', document=document, utility_categories=utility_categories)

@app.route('/edit_utility_document/<int:document_id>', methods=['GET', 'POST'])
@login_required
def edit_utility_document(document_id):
    """Edit an existing utility document"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    document = UtilityDocument.query.get_or_404(document_id)
    
    if request.method == 'POST':
        try:
            document.document_title = request.form.get('document_title', '').strip()
            document.document_category = request.form.get('document_category', '').strip()
            document.document_description = request.form.get('document_description', '').strip()
            effective_date_str = request.form.get('effective_date', '').strip()
            is_active_str = request.form.get('is_active', 'true').strip()
            
            if not document.document_title or not document.document_category:
                flash('Document title and category are required.', 'danger')
                return redirect(url_for('edit_utility_document', document_id=document.id))
            
            # Parse effective date
            if effective_date_str:
                try:
                    document.effective_date = datetime.strptime(effective_date_str, '%Y-%m-%d').date()
                except ValueError:
                    flash('Invalid effective date format.', 'danger')
                    return redirect(url_for('edit_utility_document', document_id=document.id))
            else:
                document.effective_date = None
            
            # Parse is_active
            document.is_active = is_active_str.lower() == 'true'
            
            # Handle file upload (if new file is provided)
            if 'document_file' in request.files:
                file = request.files['document_file']
                if file and file.filename != '':
                    if allowed_file(file.filename):
                        document.file_data = file.read()
                        document.file_name = secure_filename(file.filename)
                        document.file_size = len(document.file_data)
                        document.file_type = file.content_type or 'application/octet-stream'
                    else:
                        file_ext = get_file_extension(file.filename)
                        flash(f'File type not allowed. File: "{file.filename}" (extension: "{file_ext}"). Allowed types: txt, pdf, png, jpg, jpeg, gif, doc, docx, xls, xlsx, ppt, pptx, bmp, tiff, svg, webp, rtf, odt, ods, odp, csv, zip, rar, 7z', 'danger')
                        return redirect(url_for('edit_utility_document', document_id=document.id))
            
            db.session.commit()
            flash('Utility document updated successfully!', 'success')
            return redirect(url_for('maintenance.index'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating utility document: {str(e)}', 'danger')
    
    utility_categories = UtilityDocumentCategory.query.filter_by(is_active=True).order_by(UtilityDocumentCategory.sort_order).all()
    return render_template('edit_utility_document.html', document=document, utility_categories=utility_categories)

@app.route('/download_utility_document/<int:document_id>')
@login_required
def download_utility_document(document_id):
    """View a utility document file inline"""
    document = UtilityDocument.query.get_or_404(document_id)
    
    if document.file_data:
        try:
            from flask import Response
            
            # Serve inline for PDF viewing
            return Response(
                document.file_data,
                mimetype=document.file_type,
                headers={
                    'Content-Disposition': f'inline; filename="{document.file_name}"',
                    'Content-Length': str(len(document.file_data))
                }
            )
        except Exception as e:
            flash(f'Error accessing file: {str(e)}', 'danger')
            return redirect(url_for('view_utility_document', document_id=document_id))
    else:
        flash('No file attached to this document.', 'danger')
        return redirect(url_for('view_utility_document', document_id=document_id))

@app.route('/delete_utility_document/<int:document_id>', methods=['POST'])
@login_required
def delete_utility_document(document_id):
    """Delete a utility document"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    try:
        document = UtilityDocument.query.get_or_404(document_id)
        document_title = document.document_title
        
        db.session.delete(document)
        db.session.commit()
        
        flash(f'Utility document "{document_title}" deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting utility document: {str(e)}', 'danger')
    
    return redirect(url_for('maintenance.index'))

# Assumption Letter Category Management Routes
@app.route('/manage_assumption_categories')
@login_required
def manage_assumption_categories():
    """Manage assumption letter categories"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    categories = AssumptionLetterCategory.query.order_by(AssumptionLetterCategory.sort_order).all()
    return render_template('manage_assumption_categories.html', categories=categories)

@app.route('/add_assumption_category', methods=['POST'])
@login_required
def add_assumption_category():
    """Add a new assumption letter category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_assumption_categories'))
    
    try:
        category_key = request.form.get('category_key', '').strip()
        category_name = request.form.get('category_name', '').strip()
        category_description = request.form.get('category_description', '').strip()
        sort_order = request.form.get('sort_order', '0').strip()
        
        if not category_key or not category_name:
            flash('Category key and name are required.', 'danger')
            return redirect(url_for('manage_assumption_categories'))
        
        # Check if category key already exists
        existing = AssumptionLetterCategory.query.filter_by(category_key=category_key).first()
        if existing:
            flash('Category key already exists. Please choose a different one.', 'danger')
            return redirect(url_for('manage_assumption_categories'))
        
        try:
            sort_order = int(sort_order)
        except ValueError:
            sort_order = 0
        
        category = AssumptionLetterCategory(
            category_key=category_key,
            category_name=category_name,
            category_description=category_description,
            sort_order=sort_order
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash('Assumption letter category added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding category: {str(e)}', 'danger')
    
    return redirect(url_for('manage_assumption_categories'))

@app.route('/edit_assumption_category/<int:category_id>', methods=['GET', 'POST'])
@login_required
def edit_assumption_category(category_id):
    """Edit an assumption letter category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_assumption_categories'))
    
    category = AssumptionLetterCategory.query.get_or_404(category_id)
    
    if request.method == 'POST':
        try:
            category.category_key = request.form.get('category_key', '').strip()
            category.category_name = request.form.get('category_name', '').strip()
            category.category_description = request.form.get('category_description', '').strip()
            sort_order = request.form.get('sort_order', '0').strip()
            
            if not category.category_key or not category.category_name:
                flash('Category key and name are required.', 'danger')
                return redirect(url_for('edit_assumption_category', category_id=category.id))
            
            # Check if category key already exists (excluding current category)
            existing = AssumptionLetterCategory.query.filter(
                AssumptionLetterCategory.category_key == category.category_key,
                AssumptionLetterCategory.id != category.id
            ).first()
            if existing:
                flash('Category key already exists. Please choose a different one.', 'danger')
                return redirect(url_for('edit_assumption_category', category_id=category.id))
            
            try:
                category.sort_order = int(sort_order)
            except ValueError:
                category.sort_order = 0
            
            db.session.commit()
            flash('Assumption letter category updated successfully!', 'success')
            return redirect(url_for('manage_assumption_categories'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating category: {str(e)}', 'danger')
    
    return render_template('edit_assumption_category.html', category=category)

@app.route('/delete_assumption_category/<int:category_id>', methods=['POST'])
@login_required
def delete_assumption_category(category_id):
    """Delete an assumption letter category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_assumption_categories'))
    
    try:
        category = AssumptionLetterCategory.query.get_or_404(category_id)
        category_name = category.category_name
        
        # Check if any letters use this category
        letters_count = AssumptionLetter.query.filter_by(letter_category=category.category_key).count()
        if letters_count > 0:
            flash(f'Cannot delete category "{category_name}" because {letters_count} letter(s) are using it.', 'danger')
            return redirect(url_for('manage_assumption_categories'))
        
        db.session.delete(category)
        db.session.commit()
        
        flash(f'Assumption letter category "{category_name}" deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting category: {str(e)}', 'danger')
    
    return redirect(url_for('manage_assumption_categories'))

@app.route('/forms')
@login_required
def forms_index():
    """Display all forms organized by category"""
    # Get all form categories
    form_categories = FormCategory.query.filter_by(is_active=True).order_by(FormCategory.sort_order).all()
    
    # Get all forms (documents with category='forms')
    all_forms = Bylaw.query.filter_by(category='forms').order_by(Bylaw.created_at.desc()).all()
    
    # Group forms by subcategory
    forms_by_category = {}
    for form in all_forms:
        subcat = form.form_subcategory or 'general'
        if subcat not in forms_by_category:
            forms_by_category[subcat] = []
        forms_by_category[subcat].append(form)
    
    return render_template('forms_index.html',
                         form_categories=form_categories,
                         forms_by_category=forms_by_category,
                         all_forms=all_forms)

@app.route('/manage_form_categories')
@login_required
def manage_form_categories():
    """Manage form categories"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('forms_index'))
    
    categories = FormCategory.query.order_by(FormCategory.sort_order).all()
    return render_template('manage_form_categories.html', categories=categories)

@app.route('/add_form_category', methods=['POST'])
@login_required
def add_form_category():
    """Add a new form category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_form_categories'))
    
    try:
        category_key = request.form.get('category_key', '').strip()
        category_name = request.form.get('category_name', '').strip()
        category_description = request.form.get('category_description', '').strip()
        icon = request.form.get('icon', 'file-earmark').strip()
        sort_order = request.form.get('sort_order', '0').strip()
        
        if not category_key or not category_name:
            flash('Category key and name are required.', 'danger')
            return redirect(url_for('manage_form_categories'))
        
        # Check if category key already exists
        existing = FormCategory.query.filter_by(category_key=category_key).first()
        if existing:
            flash('Category key already exists. Please choose a different one.', 'danger')
            return redirect(url_for('manage_form_categories'))
        
        try:
            sort_order = int(sort_order)
        except ValueError:
            sort_order = 0
        
        category = FormCategory(
            category_key=category_key,
            category_name=category_name,
            category_description=category_description,
            icon=icon,
            sort_order=sort_order
        )
        
        db.session.add(category)
        db.session.commit()
        
        flash('Form category added successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding category: {str(e)}', 'danger')
    
    return redirect(url_for('manage_form_categories'))

@app.route('/delete_form_category/<int:category_id>', methods=['POST'])
@login_required
def delete_form_category(category_id):
    """Delete a form category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_form_categories'))
    
    try:
        category = FormCategory.query.get_or_404(category_id)
        category_name = category.category_name
        
        # Check if any forms use this category
        forms_count = Bylaw.query.filter_by(category='forms', form_subcategory=category.category_key).count()
        if forms_count > 0:
            flash(f'Cannot delete category "{category_name}" because {forms_count} form(s) are using it.', 'danger')
            return redirect(url_for('manage_form_categories'))
        
        db.session.delete(category)
        db.session.commit()
        
        flash(f'Form category "{category_name}" deleted successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting category: {str(e)}', 'danger')
    
    return redirect(url_for('manage_form_categories'))

@app.route('/edit_form_category/<int:category_id>', methods=['POST'])
@login_required
def edit_form_category(category_id):
    """Edit a form category"""
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('manage_form_categories'))
    
    try:
        category = FormCategory.query.get_or_404(category_id)
        
        category.category_key = request.form.get('category_key', '').strip()
        category.category_name = request.form.get('category_name', '').strip()
        category.category_description = request.form.get('category_description', '').strip()
        category.icon = request.form.get('icon', 'file-earmark').strip()
        sort_order = request.form.get('sort_order', '0').strip()
        
        if not category.category_key or not category.category_name:
            flash('Category key and name are required.', 'danger')
            return redirect(url_for('manage_form_categories'))
        
        # Check if category key already exists (excluding current category)
        existing = FormCategory.query.filter(
            FormCategory.category_key == category.category_key,
            FormCategory.id != category.id
        ).first()
        if existing:
            flash('Category key already exists. Please choose a different one.', 'danger')
            return redirect(url_for('manage_form_categories'))
        
        try:
            category.sort_order = int(sort_order)
        except ValueError:
            category.sort_order = 0
        
        db.session.commit()
        flash('Form category updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating category: {str(e)}', 'danger')
    
    return redirect(url_for('manage_form_categories'))

@app.route('/assumptions/<unit_number>')
@login_required
def view_unit_assumptions(unit_number):
    """View assumptions for a specific unit"""
    # Get all assumption letters for this unit
    assumption_letters = AssumptionLetter.query.filter_by(
        unit_number=unit_number,
        is_active=True
    ).order_by(AssumptionLetter.created_at.desc()).all()
    
    # Get resident info for this unit
    resident = Contact.query.filter_by(
        contact_type='resident',
        unit_number=unit_number
    ).first()
    
    return render_template('view_unit_assumptions.html',
                         assumption_letters=assumption_letters,
                         unit_number=unit_number,
                         resident=resident)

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
            document.form_subcategory = request.form.get('form_subcategory', '').strip() or None
            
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
            
            # Redirect based on category
            if document.category == 'minutes':
                return redirect(url_for('minutes_index'))
            elif document.category == 'finance':
                return redirect(url_for('finance_index'))
            elif document.category == 'forms':
                return redirect(url_for('forms_index'))
            return redirect(url_for('bylaws'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating document: {str(e)}', 'danger')
        
        # Redirect based on category
        if document.category == 'minutes':
            return redirect(url_for('minutes_index'))
        elif document.category == 'finance':
            return redirect(url_for('finance_index'))
        elif document.category == 'forms':
            return redirect(url_for('forms_index'))
        return redirect(url_for('bylaws'))
    
    return render_template('edit_document.html', document=document)

@app.route('/delete_document/<int:document_id>', methods=['POST'])
@login_required
def delete_document(document_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('bylaws'))
    
    # Get redirect_to parameter from form data
    redirect_to = request.form.get('redirect_to', '').strip()
    
    try:
        document = Bylaw.query.get_or_404(document_id)
        was_form = document.category == 'forms'  # Check before deleting
        was_minutes = document.category == 'minutes'  # Check if it's minutes
        was_finance = document.category == 'finance'  # Check if it's finance
        db.session.delete(document)
        db.session.commit()
        flash('Document deleted successfully!', 'success')
        
        # Redirect based on redirect_to parameter or document category
        if redirect_to == 'minutes' or was_minutes:
            return redirect(url_for('minutes_index'))
        elif redirect_to == 'finance' or was_finance:
            return redirect(url_for('finance_index'))
        elif was_form:
            return redirect(url_for('forms_index'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting document: {str(e)}', 'danger')
    
    # Default redirect based on redirect_to or bylaws
    if redirect_to == 'minutes':
        return redirect(url_for('minutes_index'))
    elif redirect_to == 'finance':
        return redirect(url_for('finance_index'))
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


def clubhouse_booker_details(booking):
    """Name and unit for a booking, including admin bookings stored as negative contact IDs."""
    if booking.booked_by is not None and booking.booked_by < 0:
        contact = Contact.query.get(-booking.booked_by)
        if contact:
            return {
                'name': contact.name or 'Unknown',
                'unit': contact.unit_number or '',
            }
        return {'name': 'Unknown', 'unit': ''}
    if booking.booker:
        name = f"{booking.booker.first_name or ''} {booking.booker.last_name or ''}".strip() or booking.booker.username
        return {'name': name, 'unit': booking.booker.unit_number or ''}
    return {'name': 'Unknown', 'unit': ''}


def clubhouse_default_fee():
    ensure_clubhouse_fee_columns()
    info = CommunityInfo.query.first()
    if info and info.clubhouse_rental_fee is not None:
        return float(info.clubhouse_rental_fee)
    return 0.0


def clubhouse_booking_fee(booking, default_fee=None):
    if default_fee is None:
        default_fee = clubhouse_default_fee()
    if booking.rental_fee is not None:
        return float(booking.rental_fee)
    return float(default_fee or 0)


def parse_money(value):
    try:
        amount = float(str(value or '0').replace(',', '').replace('$', '').strip() or 0)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, round(amount, 2))


def parse_report_year(raw_year):
    try:
        year = int(raw_year or datetime.now().year)
    except (TypeError, ValueError):
        year = datetime.now().year
    return max(2000, min(year, 2100))


def build_clubhouse_revenue_report(year):
    ensure_clubhouse_fee_columns()
    year_start = datetime(year, 1, 1).date()
    year_end = datetime(year, 12, 31).date()
    default_fee = clubhouse_default_fee()

    bookings = ClubhouseBooking.query.filter(
        ClubhouseBooking.event_date >= year_start,
        ClubhouseBooking.event_date <= year_end,
    ).order_by(ClubhouseBooking.event_date, ClubhouseBooking.start_time).all()

    months = []
    year_totals = {
        'bookings': 0,
        'approved': 0,
        'pending': 0,
        'cancelled': 0,
        'rejected': 0,
        'guests': 0,
        'hours': 0,
        'revenue': 0.0,
        'pending_revenue': 0.0,
    }

    for month_num in range(1, 13):
        month_bookings = []
        month_totals = {
            'bookings': 0,
            'approved': 0,
            'pending': 0,
            'cancelled': 0,
            'rejected': 0,
            'guests': 0,
            'hours': 0,
            'revenue': 0.0,
            'pending_revenue': 0.0,
        }
        for booking in bookings:
            if booking.event_date.month != month_num:
                continue
            booker = clubhouse_booker_details(booking)
            fee = clubhouse_booking_fee(booking, default_fee)
            counts_as_revenue = booking.status == 'approved'
            is_pending = booking.status == 'pending'
            row = {
                'booking': booking,
                'name': booker['name'],
                'unit': booker['unit'],
                'fee': fee,
                'counts_as_revenue': counts_as_revenue,
            }
            month_bookings.append(row)
            month_totals['bookings'] += 1
            month_totals['hours'] += booking.duration or 0
            month_totals['guests'] += booking.expected_guests or 0
            if booking.status in month_totals:
                month_totals[booking.status] += 1
            if counts_as_revenue:
                month_totals['revenue'] += fee
            elif is_pending:
                month_totals['pending_revenue'] += fee

        for key in year_totals:
            year_totals[key] += month_totals[key]

        months.append({
            'number': month_num,
            'name': datetime(year, month_num, 1).strftime('%B'),
            'bookings': month_bookings,
            'totals': month_totals,
        })

    existing_years = [
        row[0].year for row in db.session.query(ClubhouseBooking.event_date).distinct().all()
        if row[0]
    ]
    year_options = sorted(set(existing_years + [year, datetime.now().year]), reverse=True)
    return {
        'year': year,
        'year_end': year_end,
        'months': months,
        'year_totals': year_totals,
        'default_fee': default_fee,
        'year_options': year_options,
    }


@app.route('/clubhouse/revenue-report', methods=['GET', 'POST'])
@login_required
def clubhouse_revenue_report():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('clubhouse'))

    ensure_clubhouse_fee_columns()
    info = CommunityInfo.query.first()
    if not info:
        info = CommunityInfo()
        db.session.add(info)
        db.session.commit()

    if request.method == 'POST':
        fee = parse_money(request.form.get('clubhouse_rental_fee'))
        info.clubhouse_rental_fee = fee
        db.session.commit()
        flash(f'Standard clubhouse rental fee set to ${fee:,.2f}. New bookings will use this amount.', 'success')
        year_after = request.form.get('year') or datetime.now().year
        return redirect(url_for('clubhouse_revenue_report', year=year_after))

    report = build_clubhouse_revenue_report(parse_report_year(request.args.get('year')))
    return render_template('clubhouse_revenue_report.html', **report)


@app.route('/clubhouse/revenue-report/pdf')
@login_required
def clubhouse_revenue_report_pdf():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('clubhouse'))

    from pdf_generator import generate_clubhouse_revenue_report_pdf

    year = parse_report_year(request.args.get('year'))
    report = build_clubhouse_revenue_report(year)
    filename = f"Clubhouse_Revenue_Report_{year}.pdf"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    temp_file.close()
    generate_clubhouse_revenue_report_pdf(
        year,
        report['months'],
        report['year_totals'],
        report['default_fee'],
        temp_file.name,
    )
    response = send_file(
        temp_file.name,
        as_attachment=False,
        download_name=filename,
        mimetype='application/pdf',
    )
    response.headers['Content-Disposition'] = f'inline; filename="{filename}"'
    return response


def build_revenue_vs_cost_report(year):
    from maintenance import build_maintenance_yearly_report

    clubhouse = build_clubhouse_revenue_report(year)
    maintenance = build_maintenance_yearly_report(year)
    months = []
    year_totals = {
        'revenue': 0.0,
        'pending_revenue': 0.0,
        'estimated_cost': 0.0,
        'actual_cost': 0.0,
        'net': 0.0,
        'approved_bookings': 0,
        'jobs': 0,
    }

    for clubhouse_month, maintenance_month in zip(clubhouse['months'], maintenance['months']):
        revenue = float(clubhouse_month['totals'].get('revenue') or 0)
        pending_revenue = float(clubhouse_month['totals'].get('pending_revenue') or 0)
        estimated_cost = float(maintenance_month['totals'].get('cost') or 0)
        actual_cost = float(maintenance_month['totals'].get('actual_cost') or 0)
        net = revenue - actual_cost
        months.append({
            'number': clubhouse_month['number'],
            'name': clubhouse_month['name'],
            'revenue': revenue,
            'pending_revenue': pending_revenue,
            'estimated_cost': estimated_cost,
            'actual_cost': actual_cost,
            'net': net,
            'approved_bookings': clubhouse_month['totals'].get('approved') or 0,
            'jobs': maintenance_month['totals'].get('jobs') or 0,
        })
        year_totals['revenue'] += revenue
        year_totals['pending_revenue'] += pending_revenue
        year_totals['estimated_cost'] += estimated_cost
        year_totals['actual_cost'] += actual_cost
        year_totals['approved_bookings'] += clubhouse_month['totals'].get('approved') or 0
        year_totals['jobs'] += maintenance_month['totals'].get('jobs') or 0

    year_totals['net'] = year_totals['revenue'] - year_totals['actual_cost']
    year_options = sorted(set(clubhouse['year_options']) | set(maintenance['year_options']), reverse=True)
    return {
        'year': year,
        'year_end': datetime(year, 12, 31).date(),
        'months': months,
        'year_totals': year_totals,
        'year_options': year_options,
    }


@app.route('/reports')
@login_required
def reports_index():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    return render_template('reports_index.html', year=datetime.now().year)


@app.route('/reports/revenue-vs-cost')
@login_required
def revenue_vs_cost_report():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    report = build_revenue_vs_cost_report(parse_report_year(request.args.get('year')))
    return render_template('revenue_vs_cost_report.html', **report)


@app.route('/reports/revenue-vs-cost/pdf')
@login_required
def revenue_vs_cost_report_pdf():
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('dashboard'))

    from pdf_generator import generate_revenue_vs_cost_report_pdf

    year = parse_report_year(request.args.get('year'))
    report = build_revenue_vs_cost_report(year)
    filename = f"Revenue_vs_Cost_Report_{year}.pdf"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
    temp_file.close()
    generate_revenue_vs_cost_report_pdf(
        year,
        report['months'],
        report['year_totals'],
        temp_file.name,
    )
    response = send_file(
        temp_file.name,
        as_attachment=False,
        download_name=filename,
        mimetype='application/pdf',
    )
    response.headers['Content-Disposition'] = f'inline; filename="{filename}"'
    return response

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
            booked_by=current_user.id,
            rental_fee=clubhouse_default_fee(),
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
            booked_by=contact_booking_id,  # Store negative Contact ID
            rental_fee=parse_money(request.form.get('rental_fee')) if request.form.get('rental_fee') not in (None, '') else clubhouse_default_fee(),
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
        log_security_event(
            'access_denied', 'warning',
            username=current_user.username, user_id=current_user.id,
            details='Attempted to open Admin'
        )
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    
    # Get contact options data for the admin page
    ensure_user_2fa_columns()
    categories = ContactCategory.query.filter_by(is_active=True).order_by(ContactCategory.name).all()
    trades = ContactTrade.query.filter_by(is_active=True).order_by(ContactTrade.name).all()
    users = User.query.order_by(User.last_name, User.first_name, User.username).all()
    
    return render_template('admin.html', categories=categories, trades=trades, users=users)

@app.route('/admin/users/add', methods=['POST'])
@login_required
def admin_add_user():
    if current_user.role != 'admin':
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    ensure_user_2fa_columns()
    username = (request.form.get('username') or '').strip()
    email = (request.form.get('email') or '').strip()
    password = request.form.get('password') or ''
    first_name = (request.form.get('first_name') or '').strip()
    last_name = (request.form.get('last_name') or '').strip()
    role = (request.form.get('role') or 'resident').strip()
    unit_number = (request.form.get('unit_number') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    totp_required = request.form.get('totp_required') in ('on', '1', 'true', 'yes')
    if role not in ('resident', 'council', 'admin'):
        role = 'resident'
    if not username or not email or not password or not first_name or not last_name:
        flash('First name, last name, username, email, and password are required.', 'danger')
        return redirect(url_for('admin'))
    if User.query.filter_by(username=username).first():
        flash('That username is already in use.', 'danger')
        return redirect(url_for('admin'))
    if User.query.filter_by(email=email).first():
        flash('That email is already in use.', 'danger')
        return redirect(url_for('admin'))
    from werkzeug.security import generate_password_hash
    user = User(
        username=username,
        email=email,
        password_hash=generate_password_hash(password),
        first_name=first_name,
        last_name=last_name,
        role=role,
        unit_number=unit_number or None,
        phone=phone or None,
        is_active=True,
        totp_required=totp_required,
        totp_enabled=False,
    )
    db.session.add(user)
    db.session.commit()
    log_security_event(
        'user_created', 'info',
        username=current_user.username, user_id=current_user.id,
        details=f'Created {username}; 2FA required={totp_required}'
    )
    flash(
        f'Account created for {first_name}. They will be guided through authenticator setup on first sign-in.'
        if totp_required else f'Account created for {first_name}.',
        'success'
    )
    return redirect(url_for('admin'))

@app.route('/admin/users/<int:user_id>/edit', methods=['POST'])
@login_required
def admin_edit_user(user_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    ensure_user_2fa_columns()
    user = User.query.get_or_404(user_id)
    username = (request.form.get('username') or '').strip()
    email = (request.form.get('email') or '').strip()
    first_name = (request.form.get('first_name') or '').strip()
    last_name = (request.form.get('last_name') or '').strip()
    role = (request.form.get('role') or user.role).strip()
    unit_number = (request.form.get('unit_number') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    password = request.form.get('password') or ''
    totp_required = request.form.get('totp_required') in ('on', '1', 'true', 'yes')
    is_active = request.form.get('is_active') in ('on', '1', 'true', 'yes')
    if role not in ('resident', 'council', 'admin'):
        role = user.role
    if not username or not email or not first_name or not last_name:
        flash('First name, last name, username, and email are required.', 'danger')
        return redirect(url_for('admin'))
    other_name = User.query.filter(User.username == username, User.id != user.id).first()
    other_email = User.query.filter(User.email == email, User.id != user.id).first()
    if other_name:
        flash('That username is already in use.', 'danger')
        return redirect(url_for('admin'))
    if other_email:
        flash('That email is already in use.', 'danger')
        return redirect(url_for('admin'))
    if user.id == current_user.id and not is_active:
        flash('You cannot disable your own account.', 'danger')
        return redirect(url_for('admin'))
    user.username = username
    user.email = email
    user.first_name = first_name
    user.last_name = last_name
    user.role = role
    user.unit_number = unit_number or None
    user.phone = phone or None
    user.totp_required = totp_required
    user.is_active = is_active
    if password.strip():
        from werkzeug.security import generate_password_hash
        user.password_hash = generate_password_hash(password)
    db.session.commit()
    log_security_event(
        'user_updated', 'info',
        username=current_user.username, user_id=current_user.id,
        details=f'Updated {user.username}; 2FA required={totp_required}'
    )
    flash(f'Updated {user.first_name} {user.last_name}.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/users/<int:user_id>/reset-2fa', methods=['POST'])
@login_required
def admin_reset_user_2fa(user_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    ensure_user_2fa_columns()
    user = User.query.get_or_404(user_id)
    user.totp_enabled = False
    user.totp_secret = None
    db.session.commit()
    log_security_event(
        'totp_reset', 'warning',
        username=current_user.username, user_id=current_user.id,
        details=f'Reset authenticator for {user.username}'
    )
    flash(f'Authenticator was reset for {user.first_name}. They will set it up again on next sign-in if 2FA is required.', 'info')
    return redirect(url_for('admin'))


@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if current_user.role != 'admin':
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'danger')
        return redirect(url_for('admin'))
    display_name = f'{user.first_name} {user.last_name}'.strip() or user.username
    username = user.username
    try:
        SecurityLog.query.filter_by(user_id=user.id).update({'user_id': None})
        db.session.delete(user)
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash(
            f'{display_name} could not be deleted because they still have linked records. Disable the account instead.',
            'danger'
        )
        return redirect(url_for('admin'))
    log_security_event(
        'user_deleted', 'warning',
        username=current_user.username, user_id=current_user.id,
        details=f'Deleted {username}'
    )
    flash(f'Deleted {display_name}.', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/security-log')
@login_required
def security_log():
    if current_user.role != 'admin':
        log_security_event(
            'access_denied', 'warning',
            username=current_user.username, user_id=current_user.id,
            details='Attempted to open Security Log'
        )
        flash('Access denied. Admin access required.', 'danger')
        return redirect(url_for('dashboard'))

    ensure_security_log_table()

    event_filter = (request.args.get('event') or '').strip()
    search = (request.args.get('q') or '').strip()
    try:
        page = max(1, int(request.args.get('page', 1)))
    except (TypeError, ValueError):
        page = 1
    per_page = 50

    query = SecurityLog.query.order_by(SecurityLog.created_at.desc())
    if event_filter:
        query = query.filter(SecurityLog.event_type == event_filter)
    if search:
        like = f'%{search}%'
        query = query.filter(db.or_(
            SecurityLog.username.ilike(like),
            SecurityLog.ip_address.ilike(like),
            SecurityLog.details.ilike(like),
        ))

    total = query.count()
    logs = query.offset((page - 1) * per_page).limit(per_page).all()
    total_pages = max(1, (total + per_page - 1) // per_page)

    event_types = [row[0] for row in db.session.query(SecurityLog.event_type).distinct().order_by(SecurityLog.event_type).all()]

    return render_template(
        'admin/security_log.html',
        logs=logs,
        event_filter=event_filter,
        search=search,
        page=page,
        total=total,
        total_pages=total_pages,
        event_types=event_types,
    )

@app.route('/logout')
@login_required
def logout():
    idle = request.args.get('reason') == 'idle'
    log_security_event(
        'logout', 'info',
        username=current_user.username, user_id=current_user.id,
        details='Idle timeout (30 minutes)' if idle else ''
    )
    logout_user()
    session.pop('last_activity', None)
    flash(
        'You were signed out after 30 minutes of inactivity.' if idle else 'Logged out successfully!',
        'info'
    )
    return redirect(url_for('login') if idle else url_for('index'))

@app.route('/test_browser_import.html')
def test_browser_import():
    return render_template('test_browser_import.html')

# Helper functions
_security_log_table_ready = False
_user_2fa_columns_ready = False
_clubhouse_fee_columns_ready = False
_maintenance_cost_columns_ready = False

def ensure_maintenance_cost_columns():
    """Add total_cost/month to existing maintenance_log tables and backfill period."""
    global _maintenance_cost_columns_ready
    if _maintenance_cost_columns_ready:
        return
    try:
        with db.engine.connect() as conn:
            cols = {row[1] for row in conn.execute(text('PRAGMA table_info(maintenance_log)')).fetchall()}
            if 'total_cost' not in cols:
                conn.execute(text('ALTER TABLE maintenance_log ADD COLUMN total_cost FLOAT'))
            if 'month' not in cols:
                conn.execute(text('ALTER TABLE maintenance_log ADD COLUMN month INTEGER'))
            conn.execute(text(
                'UPDATE maintenance_log SET month = 1 WHERE year IS NOT NULL AND month IS NULL'
            ))
            conn.execute(text(
                "UPDATE maintenance_log "
                "SET year = CAST(strftime('%Y', reported_at) AS INTEGER), "
                "month = CAST(strftime('%m', reported_at) AS INTEGER) "
                "WHERE year IS NULL AND reported_at IS NOT NULL"
            ))
            conn.commit()
        _maintenance_cost_columns_ready = True
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass

def ensure_clubhouse_fee_columns():
    """Add rental fee columns used by the clubhouse revenue report."""
    global _clubhouse_fee_columns_ready
    if _clubhouse_fee_columns_ready:
        return
    try:
        with db.engine.connect() as conn:
            booking_cols = {row[1] for row in conn.execute(text('PRAGMA table_info(clubhouse_booking)')).fetchall()}
            if 'rental_fee' not in booking_cols:
                conn.execute(text('ALTER TABLE clubhouse_booking ADD COLUMN rental_fee FLOAT'))
            info_cols = {row[1] for row in conn.execute(text('PRAGMA table_info(community_info)')).fetchall()}
            if 'clubhouse_rental_fee' not in info_cols:
                conn.execute(text('ALTER TABLE community_info ADD COLUMN clubhouse_rental_fee FLOAT DEFAULT 0'))
            conn.commit()
        _clubhouse_fee_columns_ready = True
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass

def ensure_user_2fa_columns():
    """Add optional 2FA columns to existing SQLite user tables."""
    global _user_2fa_columns_ready
    if _user_2fa_columns_ready:
        return
    try:
        with db.engine.connect() as conn:
            rows = conn.execute(text('PRAGMA table_info(user)')).fetchall()
            existing = {row[1] for row in rows}
            needed = (
                ('totp_secret', 'VARCHAR(64)'),
                ('totp_enabled', 'BOOLEAN DEFAULT 0'),
                ('totp_required', 'BOOLEAN DEFAULT 0'),
                ('last_login_at', 'DATETIME'),
            )
            added_last_login = False
            for name, decl in needed:
                if name not in existing:
                    conn.execute(text(f'ALTER TABLE user ADD COLUMN {name} {decl}'))
                    if name == 'last_login_at':
                        added_last_login = True
            if added_last_login:
                conn.execute(text('UPDATE user SET last_login_at = created_at WHERE last_login_at IS NULL'))
            conn.commit()
        _user_2fa_columns_ready = True
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass

def verify_totp(secret, code):
    if not PYOTP_AVAILABLE or not secret or not code:
        return False
    digits = ''.join(ch for ch in str(code) if ch.isdigit())
    if len(digits) != 6:
        return False
    try:
        return bool(pyotp.TOTP(secret).verify(digits, valid_window=1))
    except Exception:
        return False

def totp_qr_data_uri(uri):
    if not QRCODE_AVAILABLE:
        return ''
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii')

def ensure_security_log_table():
    global _security_log_table_ready
    if _security_log_table_ready:
        return
    SecurityLog.__table__.create(bind=db.engine, checkfirst=True)
    _security_log_table_ready = True

def client_ip_address():
    forwarded = (request.headers.get('X-Forwarded-For') or '').strip()
    if forwarded:
        return forwarded.split(',')[0].strip()[:64]
    return (request.remote_addr or '')[:64]

def log_security_event(event_type, severity='info', username=None, user_id=None, details=''):
    """Write a security audit row. Never raises to the caller."""
    try:
        ensure_security_log_table()
        entry = SecurityLog(
            event_type=event_type,
            severity=severity or 'info',
            username=(username or '')[:120],
            user_id=user_id,
            ip_address=client_ip_address(),
            user_agent=(request.user_agent.string or '')[:300],
            details=(details or '')[:500],
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()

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
app.config['ActiveMaintenanceRequest'] = ActiveMaintenanceRequest
app.config['MaintenanceImage'] = MaintenanceImage  
app.config['PropertyChangeImage'] = PropertyChangeImage
app.config['PaintColor'] = PaintColor
app.config['CommunityInfo'] = CommunityInfo
app.config['CommunityActivity'] = CommunityActivity
app.config['ClubhouseBooking'] = ClubhouseBooking
app.config['Event'] = Event
app.config['AssumptionLetter'] = AssumptionLetter
app.config['AssumptionLetterCategory'] = AssumptionLetterCategory
app.config['UtilityDocument'] = UtilityDocument
app.config['UtilityDocumentCategory'] = UtilityDocumentCategory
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

# Register utilities blueprint
try:
    from utilities import utilities_bp
    app.register_blueprint(utilities_bp)
except ImportError as e:
    pass

@app.route('/uploads/<filename>')
@login_required
def serve_file(filename):
    """Serve uploaded files (legacy route for backwards compatibility)"""
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/maintenance/image/<int:image_id>')
@login_required
def serve_maintenance_image(image_id):
    """Serve maintenance images from blob storage"""
    image = MaintenanceImage.query.get_or_404(image_id)
    
    if not image.file_data:
        abort(404)
    
    # Create a temporary file to serve the blob data
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(image.file_data)
    temp_file.close()
    
    return send_file(temp_file.name, as_attachment=False, mimetype=image.file_type or 'application/octet-stream')

@app.route('/property/image/<int:image_id>')
@login_required
def serve_property_image(image_id):
    """Serve property change images from blob storage"""
    image = PropertyChangeImage.query.get_or_404(image_id)
    
    if not image.file_data:
        abort(404)
    
    # Create a temporary file to serve the blob data
    temp_file = tempfile.NamedTemporaryFile(delete=False)
    temp_file.write(image.file_data)
    temp_file.close()
    
    return send_file(temp_file.name, as_attachment=False, mimetype=image.file_type or 'application/octet-stream')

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

with app.app_context():
    try:
        ensure_user_2fa_columns()
        ensure_clubhouse_fee_columns()
        ensure_maintenance_cost_columns()
    except Exception:
        pass

if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG', '1').lower() in ('1', 'true', 'yes')
    port = int(os.environ.get('PORT') or '5001')
    print("Starting Flask app...")
    app.run(debug=debug, port=port)
