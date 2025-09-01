from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import Insurance, Parking, User, Contact, db
from forms import InsuranceForm, ParkingForm, ContactForm

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    """Decorator to check if user is admin"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied. Admin access required.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/admin')
@login_required
@admin_required
def index():
    # Get counts for admin dashboard
    total_users = User.query.count()
    total_contacts = Contact.query.count()
    total_insurance = Insurance.query.count()
    total_parking = Parking.query.count()
    
    return render_template('admin/index.html',
                         total_users=total_users,
                         total_contacts=total_contacts,
                         total_insurance=total_insurance,
                         total_parking=total_parking)

@admin_bp.route('/admin/users')
@login_required
@admin_required
def users():
    users = User.query.order_by(User.username).all()
    return render_template('admin/users.html', users=users)

@admin_bp.route('/admin/contacts')
@login_required
@admin_required
def contacts():
    contacts = Contact.query.order_by(Contact.name).all()
    return render_template('admin/contacts.html', contacts=contacts)

@admin_bp.route('/admin/contact/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_contact():
    form = ContactForm()
    if form.validate_on_submit():
        contact = Contact(
            name=form.name.data,
            role=form.role.data,
            email=form.email.data,
            phone=form.phone.data,
            unit_number=form.unit_number.data,
            is_emergency_contact=form.is_emergency_contact.data
        )
        
        db.session.add(contact)
        db.session.commit()
        
        flash('Contact added successfully!', 'success')
        return redirect(url_for('admin.contacts'))
    
    return render_template('admin/add_contact.html', form=form)

@admin_bp.route('/admin/insurance')
@login_required
@admin_required
def insurance():
    insurance_policies = Insurance.query.order_by(Insurance.end_date.desc()).all()
    return render_template('admin/insurance.html', insurance_policies=insurance_policies)

@admin_bp.route('/admin/insurance/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_insurance():
    form = InsuranceForm()
    if form.validate_on_submit():
        insurance = Insurance(
            policy_number=form.policy_number.data,
            provider=form.provider.data,
            type=form.type.data,
            coverage_amount=form.coverage_amount.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data,
            premium=form.premium.data
        )
        
        db.session.add(insurance)
        db.session.commit()
        
        flash('Insurance policy added successfully!', 'success')
        return redirect(url_for('admin.insurance'))
    
    return render_template('admin/add_insurance.html', form=form)

@admin_bp.route('/admin/parking')
@login_required
@admin_required
def parking():
    parking_spots = Parking.query.order_by(Parking.unit_number, Parking.spot_number).all()
    return render_template('admin/parking.html', parking_spots=parking_spots)

@admin_bp.route('/admin/parking/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_parking():
    form = ParkingForm()
    if form.validate_on_submit():
        parking = Parking(
            unit_number=form.unit_number.data,
            spot_number=form.spot_number.data,
            type=form.type.data,
            vehicle_info=form.vehicle_info.data,
            notes=form.notes.data
        )
        
        db.session.add(parking)
        db.session.commit()
        
        flash('Parking spot added successfully!', 'success')
        return redirect(url_for('admin.parking'))
    
    return render_template('admin/add_parking.html', form=form)
