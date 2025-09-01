from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import Security, db
from forms import SecurityForm

security_bp = Blueprint('security', __name__)

@security_bp.route('/security')
@login_required
def index():
    security_systems = Security.query.order_by(Security.type, Security.location).all()
    return render_template('security/index.html', security_systems=security_systems)

@security_bp.route('/security/add', methods=['GET', 'POST'])
@login_required
def add_security():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council access required.', 'danger')
        return redirect(url_for('security.index'))
    
    form = SecurityForm()
    if form.validate_on_submit():
        security = Security(
            type=form.type.data,
            location=form.location.data,
            description=form.description.data,
            status=form.status.data,
            access_codes=form.access_codes.data
        )
        
        db.session.add(security)
        db.session.commit()
        
        flash('Security system added successfully!', 'success')
        return redirect(url_for('security.index'))
    
    return render_template('security/add_security.html', form=form)

@security_bp.route('/security/gate-access')
@login_required
def gate_access():
    gates = Security.query.filter_by(type='gate').all()
    return render_template('security/gate_access.html', gates=gates)

@security_bp.route('/security/cameras')
@login_required
def cameras():
    cameras = Security.query.filter_by(type='camera').all()
    return render_template('security/cameras.html', cameras=cameras)

@security_bp.route('/security/incidents')
@login_required
def incidents():
    return render_template('security/incidents.html')
