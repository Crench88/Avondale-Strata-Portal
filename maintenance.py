from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime
import os
import uuid
from werkzeug.utils import secure_filename

# Use Flask current_app context to get models and avoid SQLAlchemy issues
def get_models():
    """Get models from current Flask app context to avoid SQLAlchemy context issues"""
    from flask import current_app
    
    # Get the models from the current app's config
    MaintenanceLog = current_app.config.get('MaintenanceLog')
    MaintenanceImage = current_app.config.get('MaintenanceImage')
    db = current_app.config.get('db')
    allowed_file = current_app.config.get('allowed_file')
    UPLOAD_FOLDER = current_app.config.get('UPLOAD_FOLDER')
    
    return MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER

maintenance_bp = Blueprint('maintenance', __name__)

@maintenance_bp.route('/maintenance')
@login_required
def index():
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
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
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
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

@maintenance_bp.route('/maintenance/<int:log_id>')
@login_required
def detail(log_id):
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('maintenance/detail.html', log=log)

@maintenance_bp.route('/maintenance/update/<int:log_id>', methods=['POST'])
@login_required
def update_status(log_id):
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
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
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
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
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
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
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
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
    MaintenanceLog, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('maintenance/print.html', log=log)
