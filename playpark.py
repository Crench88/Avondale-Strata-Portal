from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import PlayParkRule, MaintenanceLog, db
from forms import PlayParkRuleForm, MaintenanceLogForm

playpark_bp = Blueprint('playpark', __name__)

@playpark_bp.route('/playpark')
@login_required
def index():
    # Get play park rules
    rules = PlayParkRule.query.order_by(PlayParkRule.category, PlayParkRule.title).all()
    
    # Get recent maintenance logs for play park
    maintenance_logs = MaintenanceLog.query.filter_by(area='play_park').order_by(MaintenanceLog.reported_at.desc()).limit(5).all()
    
    return render_template('playpark/index.html',
                         rules=rules,
                         maintenance_logs=maintenance_logs)

@playpark_bp.route('/playpark/rules')
@login_required
def rules():
    category = request.args.get('category', '')
    if category:
        rules = PlayParkRule.query.filter_by(category=category).order_by(PlayParkRule.title).all()
    else:
        rules = PlayParkRule.query.order_by(PlayParkRule.title).all()
    
    categories = db.session.query(PlayParkRule.category).distinct().all()
    categories = [cat[0] for cat in categories if cat[0]]
    
    return render_template('playpark/rules.html', rules=rules, categories=categories, selected_category=category)

@playpark_bp.route('/playpark/rule/<int:rule_id>')
@login_required
def rule_detail(rule_id):
    rule = PlayParkRule.query.get_or_404(rule_id)
    return render_template('playpark/rule_detail.html', rule=rule)

@playpark_bp.route('/playpark/maintenance')
@login_required
def maintenance():
    maintenance_logs = MaintenanceLog.query.filter_by(area='play_park').order_by(MaintenanceLog.reported_at.desc()).all()
    return render_template('playpark/maintenance.html', maintenance_logs=maintenance_logs)

@playpark_bp.route('/playpark/maintenance/report', methods=['GET', 'POST'])
@login_required
def report_maintenance():
    form = MaintenanceLogForm()
    if form.validate_on_submit():
        maintenance_log = MaintenanceLog(
            area='play_park',
            description=form.description.data,
            reported_by=current_user.id,
            priority='medium',  # Default priority since we removed priority field
            status=form.status.data
        )
        
        db.session.add(maintenance_log)
        db.session.commit()
        
        flash('Maintenance issue reported successfully!', 'success')
        return redirect(url_for('playpark.maintenance'))
    
    return render_template('playpark/report_maintenance.html', form=form)

@playpark_bp.route('/playpark/maintenance/<int:log_id>')
@login_required
def maintenance_detail(log_id):
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('playpark/maintenance_detail.html', log=log)
