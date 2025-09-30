from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, TextAreaField, DateField, SubmitField, FileField, BooleanField, IntegerField, FloatField, TimeField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, NumberRange
from datetime import date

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
    area = SelectField('Area', choices=[
        ('play_park', 'Play Park'),
        ('clubhouse', 'Clubhouse'),
        ('general', 'General'),
        ('parking', 'Parking'),
        ('landscaping', 'Landscaping'),
        ('security', 'Security')
    ], validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    priority = SelectField('Priority', choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ], validators=[DataRequired()])
    year = IntegerField('Year (Optional - for historical items)', validators=[Optional(), NumberRange(min=1990, max=2030)])
    submit = SubmitField('Add Record')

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
