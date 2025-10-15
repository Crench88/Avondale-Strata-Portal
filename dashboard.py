from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import Contact, Bylaw, RenovationApp, MaintenanceLog, db
from forms import RenovationApplicationForm, ContactForm

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    # Get user's renovation applications
    renovation_apps = RenovationApp.query.filter_by(user_id=current_user.id).order_by(RenovationApp.submitted_at.desc()).all()
    
    # Get recent bylaws
    recent_bylaws = Bylaw.query.order_by(Bylaw.updated_at.desc()).limit(5).all()
    
    # Get maintenance logs for new request count
    maintenance_logs = MaintenanceLog.query.filter_by(area='clubhouse').order_by(MaintenanceLog.reported_at.desc()).all()
    
    return render_template('dashboard/index.html', 
                         renovation_apps=renovation_apps,
                         recent_bylaws=recent_bylaws,
                         maintenance_logs=maintenance_logs)

@dashboard_bp.route('/contacts')
@login_required
def contacts():
    contacts = Contact.query.order_by(Contact.name).all()
    return render_template('dashboard/contacts.html', contacts=contacts)

@dashboard_bp.route('/bylaws')
@login_required
def bylaws():
    category = request.args.get('category', '')
    if category:
        bylaws = Bylaw.query.filter_by(category=category).order_by(Bylaw.title).all()
    else:
        bylaws = Bylaw.query.order_by(Bylaw.title).all()
    
    categories = db.session.query(Bylaw.category).distinct().all()
    categories = [cat[0] for cat in categories if cat[0]]
    
    return render_template('dashboard/bylaws.html', bylaws=bylaws, categories=categories, selected_category=category)

@dashboard_bp.route('/bylaw/<int:bylaw_id>')
@login_required
def bylaw_detail(bylaw_id):
    bylaw = Bylaw.query.get_or_404(bylaw_id)
    return render_template('dashboard/bylaw_detail.html', bylaw=bylaw)

@dashboard_bp.route('/renovation/apply', methods=['GET', 'POST'])
@login_required
def renovation_apply():
    form = RenovationApplicationForm()
    if form.validate_on_submit():
        # Combine date and time for start and end datetime
        from datetime import datetime, time
        
        renovation_app = RenovationApp(
            user_id=current_user.id,
            unit_number=form.unit_number.data,
            description=form.description.data,
            start_date=form.start_date.data,
            end_date=form.end_date.data
        )
        
        db.session.add(renovation_app)
        db.session.commit()
        
        flash('Renovation application submitted successfully!', 'success')
        return redirect(url_for('dashboard'))
    
    # Pre-fill unit number if user has one
    if current_user.unit_number:
        form.unit_number.data = current_user.unit_number
    
    return render_template('dashboard/renovation_apply.html', form=form)

@dashboard_bp.route('/renovation/<int:app_id>')
@login_required
def renovation_detail(app_id):
    app = RenovationApp.query.get_or_404(app_id)
    # Ensure user can only view their own applications
    if app.user_id != current_user.id and current_user.role not in ['council', 'admin']:
        flash('Access denied.', 'danger')
        return redirect(url_for('dashboard'))
    
    return render_template('dashboard/renovation_detail.html', app=app)

@dashboard_bp.route('/profile')
@login_required
def profile():
    return render_template('dashboard/profile.html')
