from flask_login import UserMixin
from datetime import datetime

# Get db instance from app
def get_db():
    from app import db
    return db

# Use a property to get db dynamically
class _DB:
    @property
    def db(self):
        return get_db()
    
    def __getattr__(self, name):
        return getattr(get_db(), name)

db = _DB()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='resident')  # resident, council, admin
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    unit_number = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.now)
    is_active = db.Column(db.Boolean, default=True)
    
    def check_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), nullable=False)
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

    def __init__(self, **kwargs):
        super(Contact, self).__init__(**kwargs)
        # Set defaults for new columns if they don't exist
        if not hasattr(self, 'category'):
            self.category = ''
        if not hasattr(self, 'company_name'):
            self.company_name = ''
        if not hasattr(self, 'notes'):
            self.notes = ''
        if not hasattr(self, 'trade'):
            self.trade = ''
        if not hasattr(self, 'emergency_contact_info'):
            self.emergency_contact_info = ''
        if not hasattr(self, 'contact_type'):
            self.contact_type = 'business'
        if not hasattr(self, 'updated_at'):
            self.updated_at = self.created_at

class Bylaw(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    effective_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class RenovationApp(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    unit_number = db.Column(db.String(10), nullable=False)
    description = db.Column(db.Text, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    council_notes = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime, default=datetime.now)
    reviewed_at = db.Column(db.DateTime)

class CouncilMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    position = db.Column(db.String(50), nullable=False)  # president, vice_president, secretary, treasurer, member
    term_start = db.Column(db.Date, nullable=False)
    term_end = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    council_member_id = db.Column(db.Integer, db.ForeignKey('council_member.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class Duty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    position = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    frequency = db.Column(db.String(50))  # daily, weekly, monthly, quarterly, annually
    created_at = db.Column(db.DateTime, default=datetime.now)

class Budget(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    council_member_id = db.Column(db.Integer, db.ForeignKey('council_member.id'), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    fiscal_year = db.Column(db.Integer, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.now)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected

class ClubhouseBooking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_name = db.Column(db.String(200), nullable=False)
    start_datetime = db.Column(db.DateTime, nullable=False)
    end_datetime = db.Column(db.DateTime, nullable=False)
    attendees = db.Column(db.Integer)
    purpose = db.Column(db.Text)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.now)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time)
    location = db.Column(db.String(100))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

class PlayParkRule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.now)

class MaintenanceLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    area = db.Column(db.String(100), nullable=False)  # play_park, general, clubhouse, etc.
    description = db.Column(db.Text, nullable=False)
    reported_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, urgent
    status = db.Column(db.String(20), default='open')  # open, in_progress, completed
    reported_at = db.Column(db.DateTime, default=datetime.now)
    completed_at = db.Column(db.DateTime)
    cost = db.Column(db.Float)
    
    # Relationships
    reporter = db.relationship('User', backref='maintenance_reports')
    images = db.relationship('MaintenanceImage', backref='maintenance_log', lazy=True, cascade='all, delete-orphan')

class MaintenanceImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    maintenance_log_id = db.Column(db.Integer, db.ForeignKey('maintenance_log.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, default=datetime.now)
    file_size = db.Column(db.Integer)  # Size in bytes

class GarbageTote(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_number = db.Column(db.String(10), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # garbage, recycling, compost
    size = db.Column(db.String(20))  # small, medium, large
    serial_number = db.Column(db.String(50))
    assigned_date = db.Column(db.Date)
    notes = db.Column(db.Text)

class Utility(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)  # water, electricity, gas, internet
    supplier = db.Column(db.String(100))
    account_number = db.Column(db.String(50))
    contact_info = db.Column(db.Text)
    emergency_contact = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Security(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(50), nullable=False)  # gate, camera, intercom
    location = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')  # active, inactive, maintenance
    access_codes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Insurance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    policy_number = db.Column(db.String(100), nullable=False)
    provider = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(100), nullable=False)
    coverage_amount = db.Column(db.Float)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    premium = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.now)

class Parking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_number = db.Column(db.String(10), nullable=False)
    spot_number = db.Column(db.String(20), nullable=False)
    type = db.Column(db.String(20), default='standard')  # standard, visitor, handicap
    vehicle_info = db.Column(db.Text)
    assigned_date = db.Column(db.Date)
    notes = db.Column(db.Text)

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
