from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime
import os
import uuid
from werkzeug.utils import secure_filename
from sqlalchemy import case

# Use Flask current_app context to get models and avoid SQLAlchemy issues
def get_models():
    """Get models from current Flask app context to avoid SQLAlchemy context issues"""
    from flask import current_app
    
    # Get the models from the current app's config
    MaintenanceLog = current_app.config.get('MaintenanceLog')
    MaintenanceImage = current_app.config.get('MaintenanceImage')
    PaintColor = current_app.config.get('PaintColor')
    db = current_app.config.get('db')
    allowed_file = current_app.config.get('allowed_file')
    UPLOAD_FOLDER = current_app.config.get('UPLOAD_FOLDER')
    
    return MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER

maintenance_bp = Blueprint('maintenance', __name__)

@maintenance_bp.route('/maintenance')
@login_required
def categories():
    """Main maintenance page with category boxes"""
    return render_template('maintenance_categories.html')

@maintenance_bp.route('/maintenance/history')
@login_required
def index():
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    area = request.args.get('area', '')
    if area:
        logs = MaintenanceLog.query.filter_by(area=area).order_by(MaintenanceLog.reported_at.desc()).all()
    else:
        logs = MaintenanceLog.query.order_by(MaintenanceLog.reported_at.desc()).all()
    
    # Get areas from database lookup table, sorted by display_order
    try:
        from app import MaintenanceArea
        areas = MaintenanceArea.query.filter_by(is_active=True).order_by(MaintenanceArea.display_order).all()
        areas = [(area.code, area.name) for area in areas]
    except:
        # Fallback to existing areas from maintenance logs
        areas = db.session.query(MaintenanceLog.area).distinct().all()
        areas = [area[0] for area in areas if area[0]]
    
    return render_template('maintenance/index.html', logs=logs, areas=areas, selected_area=area)

@maintenance_bp.route('/maintenance/report', methods=['GET', 'POST'])
@login_required
def report():
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import MaintenanceLogForm
    
    form = MaintenanceLogForm()
    if form.validate_on_submit():
        maintenance_log = MaintenanceLog(
            area=form.area.data,
            description=form.description.data,
            reported_by=current_user.id,
            priority=form.priority.data,
            status=form.status.data,
            year=form.year.data,
            cost=form.cost.data
        )
        
        db.session.add(maintenance_log)
        db.session.flush()  # Get the ID without committing
        
        # Handle image uploads
        uploaded_files = request.files.getlist('images')
        for file in uploaded_files:
            if file and file.filename != '' and allowed_file(file.filename):
                # Generate unique filename
                file_extension = file.filename.rsplit('.', 1)[1].lower()
                unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                
                # Read file data
                file_data = file.read()
                
                # Create database record using the relationship
                image = MaintenanceImage(
                    original_filename=file.filename,
                    file_size=len(file_data),
                    file_type=file.content_type or 'application/octet-stream',
                    file_data=file_data
                )
                # Add the image to the log's images collection
                maintenance_log.images.append(image)
        
        db.session.commit()
        
        flash('Maintenance issue reported successfully!', 'success')
        return redirect(url_for('maintenance.index'))
    
    return render_template('maintenance/report.html', form=form)

@maintenance_bp.route('/maintenance/<int:log_id>')
@login_required
def detail(log_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('maintenance/detail.html', log=log)

@maintenance_bp.route('/maintenance/update/<int:log_id>', methods=['POST'])
@login_required
def update_status(log_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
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

@maintenance_bp.route('/maintenance/edit/<int:log_id>', methods=['GET', 'POST'])
@login_required
def edit(log_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import MaintenanceLogForm
    
    log = MaintenanceLog.query.get_or_404(log_id)
    
    # Check if user has permission to edit (admin, council, or the original reporter)
    if current_user.role not in ['admin', 'council'] and log.reported_by != current_user.id:
        flash('Access denied. You can only edit your own maintenance reports.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    form = MaintenanceLogForm(obj=log)
    
    if form.validate_on_submit():
        try:
            # Update the maintenance log fields
            log.area = form.area.data
            log.description = form.description.data
            log.priority = form.priority.data
            log.status = form.status.data
            log.year = form.year.data
            log.cost = form.cost.data
            
            # Handle image uploads
            uploaded_files = request.files.getlist('images')
            for file in uploaded_files:
                if file and file.filename != '' and allowed_file(file.filename):
                    # Generate unique filename
                    file_extension = file.filename.rsplit('.', 1)[1].lower()
                    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
                    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                    
                    # Read file data
                    file_data = file.read()
                    
                    # Create database record using the relationship
                    image = MaintenanceImage(
                        original_filename=file.filename,
                        file_size=len(file_data),
                        file_type=file.content_type or 'application/octet-stream',
                        file_data=file_data
                    )
                    # Add the image to the log's images collection
                    log.images.append(image)
            
            # Commit all changes
            db.session.commit()
            
            flash('Maintenance record updated successfully!', 'success')
            return redirect(url_for('maintenance.detail', log_id=log.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating maintenance record: {str(e)}', 'danger')
            return render_template('maintenance/edit.html', form=form, log=log)
    
    return render_template('maintenance/edit.html', form=form, log=log)

@maintenance_bp.route('/maintenance/delete/<int:log_id>', methods=['POST'])
@login_required
def delete(log_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    
    # Check if user has permission to delete (admin, council, or the original reporter)
    if current_user.role not in ['admin', 'council'] and log.reported_by != current_user.id:
        flash('Access denied. You can only delete your own maintenance reports.', 'danger')
        return redirect(url_for('maintenance.index'))
    
    # Delete associated images (file data is stored in blob, so no filesystem cleanup needed)
    
    # Delete the maintenance log (images will be deleted due to cascade)
    db.session.delete(log)
    db.session.commit()
    
    flash('Maintenance record deleted successfully!', 'success')
    return redirect(url_for('maintenance.index'))

@maintenance_bp.route('/maintenance/delete_image/<int:image_id>', methods=['POST'])
@login_required
def delete_image(image_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    image = MaintenanceImage.query.get_or_404(image_id)
    log = image.maintenance_log
    
    # Check if user has permission to delete (admin, council, or the original reporter)
    if current_user.role not in ['admin', 'council'] and log.reported_by != current_user.id:
        return {'success': False, 'message': 'Access denied'}, 403
    
    try:
        # Delete image record from database (file data is stored in blob, so no filesystem cleanup needed)
        db.session.delete(image)
        db.session.commit()
        
        return {'success': True, 'message': 'Image deleted successfully'}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}

@maintenance_bp.route('/maintenance/print/<int:log_id>')
@login_required
def print_record(log_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('maintenance/print.html', log=log)

# Paint Colors Routes
@maintenance_bp.route('/maintenance/paint-colors')
@login_required
def paint_colors_index():
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    area_filter = request.args.get('area', '')
    if area_filter:
        paint_colors = PaintColor.query.filter_by(area=area_filter).order_by(PaintColor.area, PaintColor.color_name).all()
    else:
        paint_colors = PaintColor.query.order_by(PaintColor.area, PaintColor.color_name).all()
    
    # Get unique areas for filter dropdown
    areas = db.session.query(PaintColor.area).distinct().all()
    areas = [area[0] for area in areas if area[0]]
    
    return render_template('maintenance/paint_colors/index.html', 
                         paint_colors=paint_colors, 
                         areas=areas, 
                         selected_area=area_filter)

@maintenance_bp.route('/maintenance/paint-colors/add', methods=['GET', 'POST'])
@login_required
def paint_colors_add():
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import PaintColorForm
    
    form = PaintColorForm()
    if form.validate_on_submit():
        paint_color = PaintColor(
            area=form.area.data,
            color_name=form.color_name.data,
            paint_formula=form.paint_formula.data,
            brand=form.brand.data,
            finish=form.finish.data,
            notes=form.notes.data
        )
        
        db.session.add(paint_color)
        db.session.commit()
        
        flash('Paint color added successfully!', 'success')
        return redirect(url_for('maintenance.paint_colors_index'))
    
    return render_template('maintenance/paint_colors/add.html', form=form)

@maintenance_bp.route('/maintenance/paint-colors/edit/<int:paint_id>', methods=['GET', 'POST'])
@login_required
def paint_colors_edit(paint_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import PaintColorForm
    
    paint_color = PaintColor.query.get_or_404(paint_id)
    
    # Handle JSON requests for inline editing
    if request.is_json:
        try:
            data = request.get_json()
            paint_color.area = data.get('area', paint_color.area)
            paint_color.color_name = data.get('color_name', paint_color.color_name)
            paint_color.paint_formula = data.get('paint_formula', paint_color.paint_formula)
            paint_color.brand = data.get('brand', paint_color.brand)
            paint_color.finish = data.get('finish', paint_color.finish)
            paint_color.notes = data.get('notes', paint_color.notes)
            
            db.session.commit()
            return {'success': True, 'message': 'Paint color updated successfully!'}
        except Exception as e:
            db.session.rollback()
            return {'success': False, 'message': str(e)}, 400
    
    # Handle regular form requests
    form = PaintColorForm(obj=paint_color)
    
    if form.validate_on_submit():
        paint_color.area = form.area.data
        paint_color.color_name = form.color_name.data
        paint_color.paint_formula = form.paint_formula.data
        paint_color.brand = form.brand.data
        paint_color.finish = form.finish.data
        paint_color.notes = form.notes.data
        
        db.session.commit()
        flash('Paint color updated successfully!', 'success')
        return redirect(url_for('maintenance.paint_colors_index'))
    
    return render_template('maintenance/paint_colors/edit.html', form=form, paint_color=paint_color)

@maintenance_bp.route('/maintenance/paint-colors/delete/<int:paint_id>', methods=['POST'])
@login_required
def paint_colors_delete(paint_id):
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    paint_color = PaintColor.query.get_or_404(paint_id)
    
    if current_user.role not in ['admin', 'council']:
        flash('Access denied. Only admins and council members can delete paint colors.', 'danger')
        return redirect(url_for('maintenance.paint_colors_index'))
    
    db.session.delete(paint_color)
    db.session.commit()
    
    flash('Paint color deleted successfully!', 'success')
    return redirect(url_for('maintenance.paint_colors_index'))

@maintenance_bp.route('/maintenance/monthly-report')
@login_required
def monthly_report():
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from collections import defaultdict
    from sqlalchemy import extract, func
    
    # Get selected year from query parameter, default to current year
    selected_year = request.args.get('year', datetime.now().year, type=int)
    
    # Get all available years from the database
    years_query = db.session.query(
        extract('year', MaintenanceLog.reported_at).label('year')
    ).distinct().order_by(extract('year', MaintenanceLog.reported_at).desc()).all()
    available_years = [int(year[0]) for year in years_query if year[0]]
    
    # If no years available, add current year
    if not available_years:
        available_years = [datetime.now().year]
    
    # Get all maintenance logs for the selected year
    logs = MaintenanceLog.query.filter(
        extract('year', MaintenanceLog.reported_at) == selected_year
    ).order_by(MaintenanceLog.reported_at).all()
    
    # Organize data by month
    monthly_data = defaultdict(lambda: {
        'total_jobs': 0,
        'completed': 0,
        'in_progress': 0,
        'new': 0,
        'total_cost': 0,
        'jobs': []
    })
    
    for log in logs:
        month = log.reported_at.month
        monthly_data[month]['total_jobs'] += 1
        monthly_data[month]['jobs'].append(log)
        
        # Count by status
        if log.status == 'completed':
            monthly_data[month]['completed'] += 1
        elif log.status == 'in_progress':
            monthly_data[month]['in_progress'] += 1
        elif log.status == 'new':
            monthly_data[month]['new'] += 1
        
        # Add cost if available
        if log.cost:
            monthly_data[month]['total_cost'] += log.cost
    
    # Calculate yearly totals
    yearly_totals = {
        'total_jobs': len(logs),
        'completed': sum(1 for log in logs if log.status == 'completed'),
        'in_progress': sum(1 for log in logs if log.status == 'in_progress'),
        'new': sum(1 for log in logs if log.status == 'new'),
        'total_cost': sum(log.cost for log in logs if log.cost)
    }
    
    # Month names for display
    month_names = {
        1: 'January', 2: 'February', 3: 'March', 4: 'April',
        5: 'May', 6: 'June', 7: 'July', 8: 'August',
        9: 'September', 10: 'October', 11: 'November', 12: 'December'
    }
    
    return render_template('maintenance/monthly_report.html',
                         monthly_data=monthly_data,
                         month_names=month_names,
                         selected_year=selected_year,
                         available_years=available_years,
                         yearly_totals=yearly_totals)
