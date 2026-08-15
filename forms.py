from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, TextAreaField, DateField, SubmitField, FileField, BooleanField, IntegerField, FloatField, TimeField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, NumberRange, ValidationError
from wtforms.widgets import Input
from datetime import date, datetime
from flask import current_app


class MonthInput(Input):
    input_type = 'month'


def current_month_value():
    now = datetime.now()
    return f'{now.year:04d}-{now.month:02d}'


def parse_month_year(value):
    raw = (value or '').strip()
    if not raw:
        raise ValueError('Month and year are required')
    try:
        parsed = datetime.strptime(raw, '%Y-%m')
    except ValueError:
        raise ValueError('Enter a valid month and year')
    if parsed.year < 1990 or parsed.year > 2100:
        raise ValueError('Year must be between 1990 and 2100')
    return parsed.year, parsed.month


def period_from_log(log):
    year = getattr(log, 'year', None)
    month = getattr(log, 'month', None)
    if year and month:
        return f'{int(year):04d}-{int(month):02d}'
    if year:
        return f'{int(year):04d}-01'
    return current_month_value()


class MonthYearField(StringField):
    """YYYY-MM field. Defaults to the current month when omitted from a POST."""
    widget = MonthInput()

    def process_formdata(self, valuelist):
        if valuelist:
            self.data = valuelist[0]
        else:
            self.data = current_month_value()


def get_maintenance_area_choices():
    """Get maintenance area choices from database, sorted by display_order"""
    try:
        from app import MaintenanceArea
        areas = MaintenanceArea.query.filter_by(is_active=True).order_by(MaintenanceArea.display_order).all()
        return [(area.code, area.name) for area in areas]
    except:
        # Fallback to hardcoded choices if database is not available
        return [
            ('play_park', 'Play Park'),
            ('clubhouse', 'Clubhouse'),
            ('general', 'General'),
            ('parking', 'Parking'),
            ('landscaping', 'Landscaping'),
            ('security', 'Security'),
            ('roads', 'Roads'),
            ('main_gate', 'Main Gate'),
            ('buildings', 'Buildings')
        ]

def get_maintenance_priority_choices():
    """Get maintenance priority choices from database, sorted by display_order"""
    try:
        from app import MaintenancePriority
        priorities = MaintenancePriority.query.filter_by(is_active=True).order_by(MaintenancePriority.display_order).all()
        return [(priority.code, priority.name) for priority in priorities]
    except:
        # Fallback to hardcoded choices if database is not available
        return [
            ('medium', 'Medium'),
            ('high', 'High'),
            ('urgent', 'Urgent')
        ]

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember_me = BooleanField('Remember Me')
    submit = SubmitField('Sign In')

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    first_name = StringField('First Name', validators=[DataRequired(), Length(max=50)])
    last_name = StringField('Last Name', validators=[DataRequired(), Length(max=50)])
    unit_number = StringField('Unit Number', validators=[DataRequired(), Length(max=10)])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    submit = SubmitField('Register')

class RenovationApplicationForm(FlaskForm):
    unit_number = StringField('Unit Number', validators=[DataRequired(), Length(max=10)])
    description = TextAreaField('Description of Renovation', validators=[DataRequired(), Length(max=1000)])
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    submit = SubmitField('Submit Application')

class ContactForm(FlaskForm):
    name = StringField('Name', validators=[DataRequired(), Length(max=100)])
    role = StringField('Role', validators=[Optional(), Length(max=50)])
    ref = StringField('Ref', validators=[Optional(), Length(max=10)])
    email = StringField('Email', validators=[Optional(), Email()])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    unit_number = StringField('Unit Number', validators=[Optional(), Length(max=10)])
    is_emergency_contact = BooleanField('Emergency Contact')
    contact_type = SelectField('Contact Type', choices=[
        ('business', 'Business Contact'),
        ('resident', 'Resident')
    ], validators=[DataRequired()])
    submit = SubmitField('Add Contact')

class BylawForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('Content', validators=[DataRequired()])
    category = StringField('Category', validators=[Optional(), Length(max=50)])
    effective_date = DateField('Effective Date', validators=[Optional()])
    submit = SubmitField('Save Bylaw')

class CouncilMemberForm(FlaskForm):
    position = SelectField('Position', choices=[
        ('president', 'President'),
        ('vice_president', 'Vice President'),
        ('secretary', 'Secretary'),
        ('treasurer', 'Treasurer'),
        ('member', 'Council Member')
    ], validators=[DataRequired()])
    term_start = DateField('Term Start Date', validators=[DataRequired()])
    term_end = DateField('Term End Date', validators=[Optional()])
    submit = SubmitField('Save Member')

class NoteForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('Content', validators=[DataRequired()])
    category = StringField('Category', validators=[Optional(), Length(max=50)])
    submit = SubmitField('Save Note')

class DutyForm(FlaskForm):
    position = StringField('Position', validators=[DataRequired(), Length(max=50)])
    title = StringField('Duty Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[DataRequired()])
    frequency = SelectField('Frequency', choices=[
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('annually', 'Annually')
    ], validators=[Optional()])
    submit = SubmitField('Save Duty')

class BudgetForm(FlaskForm):
    category = StringField('Category', validators=[DataRequired(), Length(max=100)])
    amount = FloatField('Amount', validators=[DataRequired(), NumberRange(min=0)])
    description = TextAreaField('Description', validators=[Optional()])
    fiscal_year = IntegerField('Fiscal Year', validators=[DataRequired()])
    submit = SubmitField('Submit Budget')

class ClubhouseBookingForm(FlaskForm):
    event_name = StringField('Event Name', validators=[DataRequired(), Length(max=200)])
    start_datetime = DateField('Start Date', validators=[DataRequired()])
    start_time = TimeField('Start Time', validators=[DataRequired()])
    end_datetime = DateField('End Date', validators=[DataRequired()])
    end_time = TimeField('End Time', validators=[DataRequired()])
    attendees = IntegerField('Number of Attendees', validators=[Optional(), NumberRange(min=1)])
    purpose = TextAreaField('Purpose', validators=[Optional()])
    submit = SubmitField('Book Clubhouse')

class EventForm(FlaskForm):
    title = StringField('Event Title', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Description', validators=[Optional()])
    date = DateField('Date', validators=[DataRequired()])
    time = TimeField('Time', validators=[Optional()])
    location = StringField('Location', validators=[Optional(), Length(max=100)])
    submit = SubmitField('Create Event')

class PlayParkRuleForm(FlaskForm):
    title = StringField('Rule Title', validators=[DataRequired(), Length(max=200)])
    content = TextAreaField('Rule Content', validators=[DataRequired()])
    category = StringField('Category', validators=[Optional(), Length(max=50)])
    submit = SubmitField('Save Rule')

class MaintenanceLogForm(FlaskForm):
    area = SelectField('Area', choices=get_maintenance_area_choices, validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    priority = SelectField('Priority', choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ], validators=[DataRequired()], default='medium')
    status = SelectField('Status', choices=[
        ('new', 'New'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed')
    ], validators=[DataRequired()])
    period = MonthYearField(
        'Month and Year',
        validators=[DataRequired(message='Month and year are required')],
        default=current_month_value
    )
    cost = FloatField('Estimated Cost (Optional)', validators=[Optional(), NumberRange(min=0)])
    total_cost = FloatField('Total Cost (Optional)', validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField('Add Record')

    def validate_period(self, field):
        try:
            parse_month_year(field.data)
        except ValueError as exc:
            raise ValidationError(str(exc))

class GarbageToteForm(FlaskForm):
    unit_number = StringField('Unit Number', validators=[DataRequired(), Length(max=10)])
    type = SelectField('Type', choices=[
        ('garbage', 'Garbage'),
        ('recycling', 'Recycling'),
        ('compost', 'Compost')
    ], validators=[DataRequired()])
    size = SelectField('Size', choices=[
        ('small', 'Small'),
        ('medium', 'Medium'),
        ('large', 'Large')
    ], validators=[Optional()])
    serial_number = StringField('Serial Number', validators=[Optional(), Length(max=50)])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Tote')

class UtilityForm(FlaskForm):
    name = StringField('Utility Name', validators=[DataRequired(), Length(max=100)])
    type = SelectField('Type', choices=[
        ('water', 'Water'),
        ('electricity', 'Electricity'),
        ('gas', 'Gas'),
        ('internet', 'Internet'),
        ('cable', 'Cable TV')
    ], validators=[DataRequired()])
    supplier = StringField('Supplier', validators=[Optional(), Length(max=100)])
    account_number = StringField('Account Number', validators=[Optional(), Length(max=50)])
    contact_info = TextAreaField('Contact Information', validators=[Optional()])
    emergency_contact = TextAreaField('Emergency Contact', validators=[Optional()])
    submit = SubmitField('Save Utility')

class SecurityForm(FlaskForm):
    type = SelectField('Type', choices=[
        ('gate', 'Gate'),
        ('camera', 'Camera'),
        ('intercom', 'Intercom'),
        ('alarm', 'Alarm System')
    ], validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Description', validators=[Optional()])
    status = SelectField('Status', choices=[
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance')
    ], validators=[DataRequired()])
    access_codes = TextAreaField('Access Codes', validators=[Optional()])
    submit = SubmitField('Save Security')

class InsuranceForm(FlaskForm):
    policy_number = StringField('Policy Number', validators=[DataRequired(), Length(max=100)])
    provider = StringField('Provider', validators=[DataRequired(), Length(max=100)])
    type = StringField('Type', validators=[DataRequired(), Length(max=100)])
    coverage_amount = FloatField('Coverage Amount', validators=[Optional(), NumberRange(min=0)])
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    premium = FloatField('Premium', validators=[Optional(), NumberRange(min=0)])
    submit = SubmitField('Save Insurance')

class ParkingForm(FlaskForm):
    unit_number = StringField('Unit Number', validators=[DataRequired(), Length(max=10)])
    spot_number = StringField('Spot Number', validators=[DataRequired(), Length(max=20)])
    type = SelectField('Type', choices=[
        ('standard', 'Standard'),
        ('visitor', 'Visitor'),
        ('handicap', 'Handicap')
    ], validators=[DataRequired()])
    vehicle_info = TextAreaField('Vehicle Information', validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Parking')

class PaintColorForm(FlaskForm):
    area = SelectField('Area/Location', choices=[
        ('', 'Select Area'),
        ('Main Building Exterior', 'Main Building Exterior'),
        ('Main Building Interior', 'Main Building Interior'),
        ('Common Hallways', 'Common Hallways'),
        ('Stairwells', 'Stairwells'),
        ('Elevator', 'Elevator'),
        ('Parking Garage', 'Parking Garage'),
        ('Storage Rooms', 'Storage Rooms'),
        ('Laundry Room', 'Laundry Room'),
        ('Clubhouse', 'Clubhouse'),
        ('Pool Area', 'Pool Area'),
        ('Playground', 'Playground'),
        ('Landscaping', 'Landscaping'),
        ('Exterior Lighting', 'Exterior Lighting'),
        ('Roof', 'Roof'),
        ('Balconies', 'Balconies'),
        ('Unit Exterior', 'Unit Exterior'),
        ('Clubhouse Exterior', 'Clubhouse Exterior'),
        ('Old Fence', 'Old Fence'),
        ('New Fence', 'New Fence'),
        ('Clubhouse Inside', 'Clubhouse Inside'),
        ('Other', 'Other')
    ], validators=[DataRequired()])
    color_name = StringField('Color Name', validators=[DataRequired(), Length(max=100)], 
                            render_kw={"placeholder": "e.g., Cloud White, Swiss Coffee"})
    paint_formula = TextAreaField('Paint Formula', validators=[Optional()], 
                                 render_kw={"placeholder": "Enter paint formula or color codes", "rows": 3})
    brand = SelectField('Brand', choices=[
        ('', 'Select Brand'),
        ('Benjamin Moore', 'Benjamin Moore'),
        ('Sherwin Williams', 'Sherwin Williams'),
        ('Behr', 'Behr'),
        ('Valspar', 'Valspar'),
        ('PPG', 'PPG'),
        ('Dulux', 'Dulux'),
        ('Other', 'Other')
    ], validators=[Optional()])
    finish = SelectField('Finish', choices=[
        ('', 'Select Finish'),
        ('flat', 'Flat'),
        ('eggshell', 'Eggshell'),
        ('satin', 'Satin'),
        ('semi-gloss', 'Semi-Gloss'),
        ('gloss', 'Gloss'),
        ('high-gloss', 'High-Gloss')
    ], validators=[Optional()])
    notes = TextAreaField('Notes', validators=[Optional()], 
                         render_kw={"placeholder": "Additional notes about this paint color", "rows": 3})
    submit = SubmitField('Save Paint Color')

class AssumptionLetterForm(FlaskForm):
    letter_title = StringField('Letter Title', validators=[DataRequired(), Length(max=200)])
    letter_category = SelectField('Category', choices=[], validators=[DataRequired()])
    letter_content = TextAreaField('Letter Content', validators=[DataRequired()], 
                                  render_kw={"rows": 8, "placeholder": "Enter the full content of the assumption letter..."})
    letter_file = FileField('Upload Document (Optional)', validators=[Optional()])
    effective_date = DateField('Effective Date', validators=[Optional()])
    is_active = SelectField('Status', choices=[
        ('true', 'Active'),
        ('false', 'Inactive')
    ], default='true')
    submit = SubmitField('Add Letter')
    
    def __init__(self, categories=None, *args, **kwargs):
        super(AssumptionLetterForm, self).__init__(*args, **kwargs)
        if categories:
            self.letter_category.choices = [(cat.category_key, cat.category_name) for cat in categories]
        else:
            self.letter_category.choices = [('', 'Select Category')]

class UtilityDocumentForm(FlaskForm):
    document_title = StringField('Document Title', validators=[DataRequired(), Length(max=200)])
    document_category = SelectField('Category', choices=[], validators=[DataRequired()])
    document_description = TextAreaField('Document Description', validators=[Optional()], 
                                        render_kw={"rows": 4, "placeholder": "Enter a description of the utility document..."})
    document_file = FileField('Upload Document', validators=[DataRequired()])
    effective_date = DateField('Effective Date', validators=[Optional()])
    is_active = SelectField('Status', choices=[
        ('true', 'Active'),
        ('false', 'Inactive')
    ], default='true')
    submit = SubmitField('Add Document')
    
    def __init__(self, categories=None, *args, **kwargs):
        super(UtilityDocumentForm, self).__init__(*args, **kwargs)
        if categories:
            self.document_category.choices = [(cat.category_key, cat.category_name) for cat in categories]
        else:
            self.document_category.choices = [('', 'Select Category')]
