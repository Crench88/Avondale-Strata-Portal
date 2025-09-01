from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import MaintenanceLog, db
from forms import MaintenanceLogForm
from datetime import datetime

maintenance_bp = Blueprint('maintenance', __name__)

@maintenance_bp.route('/maintenance')
@login_required
def index():
    area = request.args.get('area', '')
    if area:
        logs = MaintenanceLog.query.filter_by(area=area).order_by(MaintenanceLog.reported_at.desc()).all()
    else:
        logs = MaintenanceLog.query.order_by(MaintenanceLog.reported_at.desc()).all()
    
    areas = db.session.query(MaintenanceLog.area).distinct().all()
    areas = [area[0] for area in areas if area[0]]
    
    return render_template('maintenance/index.html', logs=logs, areas=areas, selected_area=area)

@maintenance_bp.route('/maintenance/report', methods=['GET', 'POST'])
@login_required
def report():
    form = MaintenanceLogForm()
    if form.validate_on_submit():
        maintenance_log = MaintenanceLog(
            area=form.area.data,
            description=form.description.data,
            reported_by=current_user.id,
            priority=form.priority.data
        )
        
        db.session.add(maintenance_log)
        db.session.commit()
        
        flash('Maintenance issue reported successfully!', 'success')
        return redirect(url_for('maintenance.index'))
    
    return render_template('maintenance/report.html', form=form)

@maintenance_bp.route('/maintenance/<int:log_id>')
@login_required
def detail(log_id):
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('maintenance/detail.html', log=log)

@maintenance_bp.route('/maintenance/update/<int:log_id>', methods=['POST'])
@login_required
def update_status(log_id):
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council access required.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    log = MaintenanceLog.query.get_or_404(log_id)
    status = request.form.get('status')
    
    if status in ['open', 'in_progress', 'completed']:
        log.status = status
        if status == 'completed':
            log.completed_at = datetime.now()
        db.session.commit()
        flash(f'Maintenance status updated to {status}.', 'success')
    
    return redirect(url_for('maintenance.detail', log_id=log_id))
