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
            year=form.year.data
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
                
                # Save file
                file.save(file_path)
                
                # Create database record using the relationship
                image = MaintenanceImage(
                    filename=unique_filename,
                    original_filename=file.filename,
                    file_size=os.path.getsize(file_path)
                )
                # Add the image to the log's images collection
                maintenance_log.images.append(image)
        
        db.session.commit()
        
        flash('Maintenance issue reported successfully!', 'success')
        return redirect(url_for('maintenance.index'))
    
    return render_template('maintenance/report.html', form=form)

@maintenance_bp.route('/maintenance/request', methods=['GET', 'POST'])
@login_required
def request_maintenance():
    """Dedicated maintenance request screen with area-specific display"""
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import MaintenanceLogForm
    
    # Get the selected area from query parameter
    selected_area = request.args.get('area', '')
    
    # Get all areas for the dropdown
    try:
        from app import MaintenanceArea
        areas = MaintenanceArea.query.filter_by(is_active=True).order_by(MaintenanceArea.display_order).all()
        areas = [(area.code, area.name) for area in areas]
    except:
        areas = []
    
    form = MaintenanceLogForm()
    
    # Pre-select the area if specified
    if selected_area:
        form.area.data = selected_area
    
    if form.validate_on_submit():
        maintenance_log = MaintenanceLog(
            area=form.area.data,
            description=form.description.data,
            reported_by=current_user.id,
            priority=form.priority.data,
            year=form.year.data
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
                
                # Save file
                file.save(file_path)
                
                # Create database record using the relationship
                image = MaintenanceImage(
                    filename=unique_filename,
                    original_filename=file.filename,
                    file_size=os.path.getsize(file_path)
                )
                # Add the image to the log's images collection
                maintenance_log.images.append(image)
        
        db.session.commit()
        flash('Maintenance request submitted successfully!', 'success')
        return redirect(url_for('maintenance.request_maintenance', area=selected_area))
    
    # Get recent maintenance requests for the selected area
    if selected_area:
        recent_requests = MaintenanceLog.query.filter_by(area=selected_area)\
            .order_by(MaintenanceLog.reported_at.desc()).limit(10).all()
    else:
        recent_requests = MaintenanceLog.query.order_by(MaintenanceLog.reported_at.desc()).limit(10).all()
    
    return render_template('maintenance/request.html', 
                         form=form, 
                         areas=areas, 
                         selected_area=selected_area,
                         recent_requests=recent_requests)

@maintenance_bp.route('/maintenance/by-area', methods=['GET', 'POST'])
@login_required
def by_area():
    """Dedicated screen to select an area and display sorted maintenance requests"""
    MaintenanceLog, MaintenanceImage, PaintColor, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Get all areas for the dropdown
    try:
        from app import MaintenanceArea
        areas = MaintenanceArea.query.filter_by(is_active=True).order_by(MaintenanceArea.display_order).all()
        areas = [(area.code, area.name) for area in areas]
    except:
        areas = []
    
    selected_area = request.form.get('area') or request.args.get('area', '')
    sort_by = request.form.get('sort_by') or request.args.get('sort_by', 'reported_at')
    sort_order = request.form.get('sort_order') or request.args.get('sort_order', 'desc')
    
    # Get maintenance requests for the selected area
    if selected_area:
        query = MaintenanceLog.query.filter_by(area=selected_area)
        
        # Apply sorting
        if sort_by == 'reported_at':
            query = query.order_by(MaintenanceLog.reported_at.desc() if sort_order == 'desc' else MaintenanceLog.reported_at.asc())
        elif sort_by == 'priority':
            # Custom priority sorting: urgent > high > medium > low
            priority_order = case(
                (MaintenanceLog.priority == 'urgent', 1),
                (MaintenanceLog.priority == 'high', 2),
                (MaintenanceLog.priority == 'medium', 3),
                (MaintenanceLog.priority == 'low', 4),
                else_=5
            )
            query = query.order_by(priority_order.asc() if sort_order == 'asc' else priority_order.desc())
        elif sort_by == 'year':
            query = query.order_by(MaintenanceLog.year.desc() if sort_order == 'desc' else MaintenanceLog.year.asc())
        elif sort_by == 'description':
            query = query.order_by(MaintenanceLog.description.asc() if sort_order == 'asc' else MaintenanceLog.description.desc())
        
        requests = query.all()
        
        # Get area display name
        area_display_name = selected_area.replace('_', ' ').title()
        for area_code, area_name in areas:
            if area_code == selected_area:
                area_display_name = area_name
                break
    else:
        requests = []
        area_display_name = ""
    
    return render_template('maintenance/by_area.html', 
                         areas=areas, 
                         selected_area=selected_area,
                         area_display_name=area_display_name,
                         requests=requests,
                         sort_by=sort_by,
                         sort_order=sort_order)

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
            log.year = form.year.data
            
            # Handle image uploads
            uploaded_files = request.files.getlist('images')
            for file in uploaded_files:
                if file and file.filename != '' and allowed_file(file.filename):
                    # Generate unique filename
                    file_extension = file.filename.rsplit('.', 1)[1].lower()
                    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
                    file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                    
                    # Save file
                    file.save(file_path)
                    
                    # Create database record using the relationship
                    image = MaintenanceImage(
                        filename=unique_filename,
                        original_filename=file.filename,
                        file_size=os.path.getsize(file_path)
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
    
    # Delete associated images from filesystem
    for image in log.images:
        image_path = os.path.join(UPLOAD_FOLDER, image.filename)
        if os.path.exists(image_path):
            os.remove(image_path)
    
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
        # Delete image file from filesystem
        image_path = os.path.join(UPLOAD_FOLDER, image.filename)
        if os.path.exists(image_path):
            os.remove(image_path)
        
        # Delete image record from database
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
