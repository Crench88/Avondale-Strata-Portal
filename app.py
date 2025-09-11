from flask import Flask, render_template, redirect, url_for, flash, request, session, send_file, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from datetime import datetime
import os
import tempfile
import uuid
from werkzeug.utils import secure_filename

# Try to import pandas for Excel support, but don't fail if it's not available
try:
    import pandas as pd
    PANDAS_AVAILABLE = True
    print("DEBUG: pandas imported successfully")
except ImportError:
    PANDAS_AVAILABLE = False
    pd = None
    print("Warning: pandas not available. Excel import will not work.")

# Helper function to convert form data to boolean
def convert_to_boolean(value):
    """Convert various string/boolean values to proper boolean"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ['true', 'on', '1', 'yes']
    return bool(value)

# Phone number formatting function
def format_phone_number(phone):
    """Format phone number to (XXX) XXX-XXXX format"""
    if not phone:
        return phone
    
    # Remove all non-digit characters
    digits = ''.join(filter(str.isdigit, str(phone)))
    
    # Handle different lengths
    if len(digits) == 10:
        # Format as (XXX) XXX-XXXX
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 11 and digits[0] == '1':
        # Format as 1 (XXX) XXX-XXXX
        return f"1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
    elif len(digits) == 7:
        # Format as XXX-XXXX
        return f"{digits[:3]}-{digits[3:]}"
    else:
        # Return original if can't format
        return phone

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(os.getcwd(), "avondale_strata.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# File upload configuration
UPLOAD_FOLDER = os.path.join(os.getcwd(), 'Uploads')
ALLOWED_EXTENSIONS = {
    'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'bmp', 'tiff', 'tif', 'svg', 'webp',  # Additional image formats
    'rtf', 'odt', 'ods', 'odp',  # OpenDocument formats
    'csv',  # CSV files
    'zip', 'rar', '7z'  # Archive formats
}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Helper functions for file handling
def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_extension(filename):
    """Get file extension from filename"""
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

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Bylaw model definition (moved from models.py to avoid SQLAlchemy instance conflicts)
class Bylaw(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    effective_date = db.Column(db.Date)
    file_name = db.Column(db.String(255))  # Original filename
    file_path = db.Column(db.String(500))  # Path to stored file (legacy, for migration)
    file_size = db.Column(db.Integer)      # File size in bytes
    file_type = db.Column(db.String(100))  # MIME type
    file_data = db.Column(db.LargeBinary)  # File content as BLOB
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

# Make phone formatting function available in templates
@app.template_filter('format_phone')
def format_phone_filter(phone):
    return format_phone_number(phone)

# Make file size formatting function available in templates
@app.template_filter('format_file_size')
def format_file_size_filter(size_bytes):
    return format_file_size(size_bytes)

# Make format_file_size available globally in templates
@app.context_processor
def inject_format_file_size():
    return dict(format_file_size=format_file_size)

# Initialize LoginManager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), default='resident')
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    unit_number = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active = db.Column(db.Boolean, default=True)
    
    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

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

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Routes
@app.route('/')
def index():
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
    return render_template('dashboard.html')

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
        print(f"DEBUG: Import request received. Files: {request.files}")
        print(f"DEBUG: PANDAS_AVAILABLE: {PANDAS_AVAILABLE}")
        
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
        print(f"DEBUG: Error in import_contacts: {str(e)}")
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
        print(f"DEBUG: Import residents request received. Files: {request.files}")
        print(f"DEBUG: PANDAS_AVAILABLE: {PANDAS_AVAILABLE}")
        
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
            print(f"DEBUG: File accepted: {file.filename}")
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, file.filename)
            file.save(temp_path)
            print(f"DEBUG: File saved to: {temp_path}")
            
            preview_data = parse_residents_file(temp_path)
            print(f"DEBUG: Parsed data length: {len(preview_data)}")
            print(f"DEBUG: Preview data: {preview_data}")
            
            # Store preview data in a temporary file instead of session (session too large)
            # Create a temporary file to store the preview data
            temp_preview_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
            json.dump(preview_data, temp_preview_file)
            temp_preview_file.close()
            
            # Store the temp file paths in session instead of the data
            session['import_residents_temp_file'] = temp_preview_file.name
            session['temp_file_path'] = temp_path
            
            print(f"DEBUG: Temp preview file created: {temp_preview_file.name}")
            print(f"DEBUG: Preview data length: {len(preview_data)}")
            
            flash(f'File uploaded successfully. Found {len(preview_data)} residents to review.', 'success')
            return redirect(url_for('preview_residents_import'))
        else:
            flash('Invalid file type. Please upload CSV or Excel files.', 'danger')
            return redirect(url_for('contacts'))
            
    except Exception as e:
        print(f"DEBUG: Error in import_residents: {str(e)}")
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
    print(f"DEBUG: Preview route - temp file path: {temp_file_path}")
    
    if not temp_file_path or not os.path.exists(temp_file_path):
        print("DEBUG: No temp file found or file doesn't exist")
        flash('No import data found. Please upload a file first.', 'warning')
        return redirect(url_for('contacts'))
    
    try:
        with open(temp_file_path, 'r') as f:
            preview_data = json.load(f)
        print(f"DEBUG: Preview route - loaded data length: {len(preview_data)}")
    except Exception as e:
        print(f"DEBUG: Error loading temp file: {str(e)}")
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
                print(f"DEBUG: Cleaned up temp file: {temp_file_path}")
            except Exception as e:
                print(f"DEBUG: Error cleaning up temp file: {str(e)}")
        
        # Clean up session data
        session.pop('import_residents_preview', None)
        session.pop('import_residents_temp_file', None)
        session.pop('temp_file_path', None)
        
        return redirect(url_for('contacts'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error during import: {str(e)}', 'danger')
        return redirect(url_for('contacts'))


@app.route('/maintenance')
@login_required
def maintenance():
    maintenance_list = Maintenance.query.order_by(Maintenance.created_at.desc()).all()
    return render_template('maintenance.html', maintenance_list=maintenance_list)

@app.route('/add_maintenance', methods=['POST'])
@login_required
def add_maintenance():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance'))
    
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
        return redirect(url_for('maintenance'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding maintenance request: {str(e)}', 'danger')
        return redirect(url_for('maintenance'))

@app.route('/edit_maintenance/<int:maintenance_id>', methods=['GET', 'POST'])
@login_required
def edit_maintenance(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance'))
    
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
        return redirect(url_for('maintenance'))
    
    return render_template('edit_maintenance.html', maintenance=maintenance)

@app.route('/delete_maintenance/<int:maintenance_id>', methods=['POST'])
@login_required
def delete_maintenance(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance'))
    
    maintenance = Maintenance.query.get_or_404(maintenance_id)
    maintenance_title = maintenance.title
    
    db.session.delete(maintenance)
    db.session.commit()
    
    flash(f'Maintenance request "{maintenance_title}" deleted successfully!', 'success')
    return redirect(url_for('maintenance'))

@app.route('/update_maintenance_status/<int:maintenance_id>', methods=['POST'])
@login_required
def update_maintenance_status(maintenance_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('maintenance'))
    
    maintenance = Maintenance.query.get_or_404(maintenance_id)
    new_status = request.form.get('status')
    
    maintenance.status = new_status
    maintenance.updated_at = datetime.now()
    
    if new_status == 'completed':
        maintenance.completed_at = datetime.now()
    
    db.session.commit()
    flash(f'Maintenance request status updated to {new_status}!', 'success')
    return redirect(url_for('maintenance'))

# Contact Options Maintenance Routes
@app.route('/maintenance/contact_options')
@login_required
def contact_options_maintenance():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council or admin access required.', 'danger')
        return redirect(url_for('contacts'))
    
    categories = ContactCategory.query.order_by(ContactCategory.name).all()
    trades = ContactTrade.query.order_by(ContactTrade.name).all()
    return render_template('maintenance.html', categories=categories, trades=trades)

@app.route('/maintenance/add_category', methods=['POST'])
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

@app.route('/maintenance/add_trade', methods=['POST'])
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

@app.route('/maintenance/edit_category/<int:category_id>', methods=['POST'])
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

@app.route('/maintenance/edit_trade/<int:trade_id>', methods=['POST'])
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

@app.route('/maintenance/toggle_category/<int:category_id>', methods=['POST'])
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

@app.route('/maintenance/toggle_trade/<int:trade_id>', methods=['POST'])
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

@app.route('/maintenance/delete_category/<int:category_id>', methods=['POST'])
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

@app.route('/maintenance/delete_trade/<int:trade_id>', methods=['POST'])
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
    return render_template('clubhouse.html')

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
                    print(f"DEBUG: Successfully read CSV with encoding: {encoding}")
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
        print(f"DEBUG: Parsing file: {file_path}")
        
        if file_path.endswith('.csv'):
            # Try different encodings for CSV files
            encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
            df = None
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, keep_default_na=False)
                    print(f"DEBUG: Successfully read CSV with encoding: {encoding}")
                    print(f"DEBUG: CSV columns: {list(df.columns)}")
                    print(f"DEBUG: CSV shape: {df.shape}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise Exception("Could not read CSV file with any supported encoding")
        else:
            df = pd.read_excel(file_path, keep_default_na=False)
            print(f"DEBUG: Excel columns: {list(df.columns)}")
            print(f"DEBUG: Excel shape: {df.shape}")
        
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
        print(f"DEBUG: Mapped columns: {list(df.columns)}")
        
        residents_data = []
        for index, row in df.iterrows():
            print(f"DEBUG: Processing row {index}: {dict(row)}")
            
            # Only require name - unit_number is optional but recommended
            name = str(row.get('name', '')).strip()
            if not name or name == 'nan':  # Skip rows without names
                print(f"DEBUG: Skipping row {index} - no name")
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
            
            print(f"DEBUG: Created resident: {resident}")
            residents_data.append(resident)
        
        print(f"DEBUG: Total residents parsed: {len(residents_data)}")
        return residents_data
        
    except Exception as e:
        print(f"DEBUG: Error in parse_residents_file: {str(e)}")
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

if __name__ == '__main__':
    print(f"DEBUG: App starting...")
    print(f"DEBUG: PANDAS_AVAILABLE: {PANDAS_AVAILABLE}")
    if PANDAS_AVAILABLE:
        print(f"DEBUG: pandas version: {pd.__version__}")
    
    print("Starting Flask app...")
    app.run(debug=True, port=5001)
