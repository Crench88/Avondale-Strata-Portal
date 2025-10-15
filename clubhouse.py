from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import datetime, timedelta
import calendar
import os
import uuid
from werkzeug.utils import secure_filename

# Use Flask current_app context to get models and avoid SQLAlchemy issues
def get_models():
    """Get models from current Flask app context to avoid SQLAlchemy context issues"""
    from flask import current_app
    
    # Get the models from the current app's globals to ensure we're using the same instances
    MaintenanceLog = current_app.config.get('MaintenanceLog')
    ActiveMaintenanceRequest = current_app.config.get('ActiveMaintenanceRequest')
    MaintenanceImage = current_app.config.get('MaintenanceImage')
    ClubhouseBooking = current_app.config.get('ClubhouseBooking')
    Event = current_app.config.get('Event')
    db = current_app.config.get('db')
    allowed_file = current_app.config.get('allowed_file')
    UPLOAD_FOLDER = current_app.config.get('UPLOAD_FOLDER')
    
    # If not in config, try to import them (fallback)
    if not all([MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, ClubhouseBooking, Event, db]):
        try:
            import sys
            app_module = sys.modules.get('app')
            if app_module:
                MaintenanceLog = getattr(app_module, 'MaintenanceLog', None)
                ActiveMaintenanceRequest = getattr(app_module, 'ActiveMaintenanceRequest', None)
                MaintenanceImage = getattr(app_module, 'MaintenanceImage', None)
                ClubhouseBooking = getattr(app_module, 'ClubhouseBooking', None)
                Event = getattr(app_module, 'Event', None)
                db = getattr(app_module, 'db', None)
                allowed_file = getattr(app_module, 'allowed_file', None)
                UPLOAD_FOLDER = getattr(app_module, 'UPLOAD_FOLDER', None)
        except Exception:
            pass
    
    return ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER

clubhouse_bp = Blueprint('clubhouse', __name__)

@clubhouse_bp.route('/clubhouse')
@login_required
def index():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Get upcoming events
    upcoming_events = Event.query.filter(Event.date >= datetime.now().date()).order_by(Event.date).limit(5).all()
    
    # Get user's bookings
    user_bookings = ClubhouseBooking.query.filter_by(user_id=current_user.id).order_by(ClubhouseBooking.start_datetime.desc()).limit(5).all()
    
    return render_template('clubhouse/index.html',
                         upcoming_events=upcoming_events,
                         user_bookings=user_bookings)

@clubhouse_bp.route('/clubhouse/calendar')
@login_required
def calendar_view():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)
    
    # Get all bookings for the month
    start_date = datetime(year, month, 1)
    if month == 12:
        end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = datetime(year, month + 1, 1) - timedelta(days=1)
    
    bookings = ClubhouseBooking.query.filter(
        ClubhouseBooking.start_datetime >= start_date,
        ClubhouseBooking.start_datetime <= end_date
    ).all()
    
    # Create calendar data
    cal = calendar.monthcalendar(year, month)
    
    # Get month name
    month_name = calendar.month_name[month]
    
    return render_template('clubhouse/calendar.html',
                         calendar=cal,
                         year=year,
                         month=month,
                         month_name=month_name,
                         bookings=bookings)

@clubhouse_bp.route('/clubhouse/book', methods=['GET', 'POST'])
@login_required
def book():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import ClubhouseBookingForm
    
    form = ClubhouseBookingForm()
    if form.validate_on_submit():
        # Check for conflicts
        start_datetime = datetime.combine(form.start_datetime.data, form.start_time.data)
        end_datetime = datetime.combine(form.end_datetime.data, form.end_time.data)
        
        # Check if end time is after start time
        if end_datetime <= start_datetime:
            flash('End time must be after start time.', 'danger')
            return render_template('clubhouse/book.html', form=form)
        
        # Check for booking conflicts
        conflicting_bookings = ClubhouseBooking.query.filter(
            db.or_(
                db.and_(
                    ClubhouseBooking.start_datetime < end_datetime,
                    ClubhouseBooking.end_datetime > start_datetime
                )
            )
        ).all()
        
        if conflicting_bookings:
            flash('The requested time slot conflicts with existing bookings. Please choose a different time.', 'danger')
            return render_template('clubhouse/book.html', form=form)
        
        booking = ClubhouseBooking(
            user_id=current_user.id,
            event_name=form.event_name.data,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
            attendees=form.attendees.data,
            purpose=form.purpose.data
        )
        
        db.session.add(booking)
        db.session.commit()
        
        flash('Clubhouse booking submitted successfully!', 'success')
        return redirect(url_for('clubhouse.index'))
    
    return render_template('clubhouse/book.html', form=form)

@clubhouse_bp.route('/clubhouse/booking/<int:booking_id>')
@login_required
def booking_detail(booking_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    booking = ClubhouseBooking.query.get_or_404(booking_id)
    
    # Ensure user can only view their own bookings
    if booking.user_id != current_user.id and current_user.role not in ['council', 'admin']:
        flash('Access denied.', 'danger')
        return redirect(url_for('clubhouse.index'))
    
    return render_template('clubhouse/booking_detail.html', booking=booking)

@clubhouse_bp.route('/clubhouse/events')
@login_required
def events():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    events = Event.query.order_by(Event.date).all()
    return render_template('clubhouse/events.html', events=events)

@clubhouse_bp.route('/clubhouse/event/add', methods=['GET', 'POST'])
@login_required
def add_event():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import EventForm
    
    form = EventForm()
    if form.validate_on_submit():
        event = Event(
            title=form.title.data,
            description=form.description.data,
            date=form.date.data,
            time=form.time.data,
            location=form.location.data,
            created_by=current_user.id
        )
        
        db.session.add(event)
        db.session.commit()
        
        flash('Event created successfully!', 'success')
        return redirect(url_for('clubhouse.events'))
    
    return render_template('clubhouse/add_event.html', form=form)

@clubhouse_bp.route('/clubhouse/event/<int:event_id>')
@login_required
def event_detail(event_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    event = Event.query.get_or_404(event_id)
    return render_template('clubhouse/event_detail.html', event=event)

@clubhouse_bp.route('/clubhouse/bookings')
@login_required
def all_bookings():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    if current_user.role in ['council', 'admin']:
        # Council and admin can see all bookings
        bookings = ClubhouseBooking.query.order_by(ClubhouseBooking.start_datetime.desc()).all()
    else:
        # Regular users can only see their own bookings
        bookings = ClubhouseBooking.query.filter_by(user_id=current_user.id).order_by(ClubhouseBooking.start_datetime.desc()).all()
    
    return render_template('clubhouse/all_bookings.html', bookings=bookings)

@clubhouse_bp.route('/clubhouse/maintenance')
@login_required
def maintenance():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    area = request.args.get('area', '')
    if area:
        logs = MaintenanceLog.query.filter_by(area=area).order_by(MaintenanceLog.reported_at.desc()).all()
    else:
        logs = MaintenanceLog.query.filter_by(area='clubhouse').order_by(MaintenanceLog.reported_at.desc()).all()
    
    areas = ['main_hall', 'kitchen', 'bathroom', 'storage', 'exterior', 'electrical', 'plumbing', 'hvac', 'other']
    
    return render_template('clubhouse/maintenance.html', logs=logs, areas=areas, selected_area=area)

@clubhouse_bp.route('/clubhouse/maintenance/report-screen')
@login_required
def maintenance_report_screen():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Get all maintenance logs for the report screen
    logs = MaintenanceLog.query.filter_by(area='clubhouse').order_by(MaintenanceLog.reported_at.desc()).all()
    
    return render_template('clubhouse/maintenance_report_screen.html', logs=logs)

@clubhouse_bp.route('/clubhouse/maintenance/report', methods=['GET', 'POST'])
@login_required
def maintenance_report():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    from forms import MaintenanceLogForm
    
    form = MaintenanceLogForm()
    # Pre-populate the area field for clubhouse
    form.area.data = 'clubhouse'
    
    if request.method == 'POST':
        print(f"DEBUG: Form submitted. Validation errors: {form.errors}")
        print(f"DEBUG: Form data: area={form.area.data}, description={form.description.data}, status={form.status.data}")
    
    if form.validate_on_submit():
        # Create new maintenance log with selected status
        maintenance_log = MaintenanceLog(
            area=form.area.data,
            description=form.description.data,
            reported_by=current_user.id,
            priority='medium',  # Default priority since we removed priority field
            status=form.status.data  # Use selected status from form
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
                
                # Create database record
                image = MaintenanceImage(
                    maintenance_log_id=maintenance_log.id,
                    filename=unique_filename,
                    original_filename=file.filename,
                    file_size=os.path.getsize(file_path)
                )
                db.session.add(image)
        
        db.session.commit()
        
        flash('Clubhouse maintenance issue reported successfully!', 'success')
        return redirect(url_for('clubhouse.maintenance'))
    
    return render_template('clubhouse/maintenance_report.html', form=form)

@clubhouse_bp.route('/clubhouse/maintenance/<int:log_id>')
@login_required
def maintenance_detail(log_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    log = MaintenanceLog.query.get_or_404(log_id)
    return render_template('clubhouse/maintenance_detail.html', log=log)

@clubhouse_bp.route('/clubhouse/maintenance/update/<int:log_id>', methods=['POST'])
@login_required
def maintenance_update_status(log_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council access required.', 'danger')
        return redirect(url_for('clubhouse.maintenance'))
    
    log = MaintenanceLog.query.get_or_404(log_id)
    status = request.form.get('status')
    
    if status in ['new', 'in_progress', 'completed']:
        log.status = status
        if status == 'completed':
            log.completed_at = datetime.now()
        db.session.commit()
        flash(f'Maintenance status updated to {status}.', 'success')
    
    return redirect(url_for('clubhouse.maintenance_detail', log_id=log_id))

@clubhouse_bp.route('/clubhouse/maintenance/print')
@login_required
def maintenance_print():
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Get all clubhouse maintenance logs with the same filtering as the main page
    area = request.args.get('area', '')
    if area:
        logs = MaintenanceLog.query.filter_by(area=area).order_by(MaintenanceLog.reported_at.desc()).all()
    else:
        logs = MaintenanceLog.query.filter_by(area='clubhouse').order_by(MaintenanceLog.reported_at.desc()).all()
    
    # Get current date for the report
    from datetime import datetime
    current_date = datetime.now().strftime('%B %d, %Y')
    
    return render_template('clubhouse/maintenance_print.html', logs=logs, current_date=current_date, selected_area=area)

@clubhouse_bp.route('/clubhouse/maintenance/edit/<int:log_id>', methods=['POST'])
@login_required
def maintenance_edit(log_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Only admin and council can edit
    if current_user.role not in ['admin', 'council']:
        flash('You do not have permission to edit maintenance requests.', 'error')
        return redirect(url_for('clubhouse.maintenance_detail', log_id=log_id))
    
    log = MaintenanceLog.query.get_or_404(log_id)
    
    # Update the maintenance log
    log.priority = request.form.get('priority')
    log.status = request.form.get('status')
    log.description = request.form.get('description')
    
    # Update cost if provided
    cost = request.form.get('cost')
    if cost:
        try:
            log.cost = float(cost)
        except ValueError:
            log.cost = None
    else:
        log.cost = None
    
    # Handle new image uploads
    uploaded_files = request.files.getlist('images')
    for file in uploaded_files:
        if file and file.filename != '' and allowed_file(file.filename):
            # Generate unique filename
            file_extension = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
            file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
            
            # Save file
            file.save(file_path)
            
            # Create database record
            image = MaintenanceImage(
                maintenance_log_id=log.id,
                filename=unique_filename,
                original_filename=file.filename,
                file_size=os.path.getsize(file_path)
            )
            db.session.add(image)
    
    db.session.commit()
    
    flash('Maintenance request updated successfully!', 'success')
    return redirect(url_for('clubhouse.maintenance_detail', log_id=log_id))

@clubhouse_bp.route('/clubhouse/maintenance/delete/<int:log_id>', methods=['POST'])
@login_required
def maintenance_delete(log_id):
    ClubhouseBooking, Event, MaintenanceLog, ActiveMaintenanceRequest, MaintenanceImage, db, allowed_file, UPLOAD_FOLDER = get_models()
    
    # Only admin and council can delete
    if current_user.role not in ['admin', 'council']:
        flash('You do not have permission to delete maintenance requests.', 'error')
        return redirect(url_for('clubhouse.maintenance_detail', log_id=log_id))
    
    log = MaintenanceLog.query.get_or_404(log_id)
    
    # Delete associated images from filesystem and database
    for image in log.images:
        file_path = os.path.join(UPLOAD_FOLDER, image.filename)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass  # File might already be deleted
        db.session.delete(image)
    
    # Delete the maintenance log
    db.session.delete(log)
    db.session.commit()
    
    flash('Maintenance request deleted successfully!', 'success')
    return redirect(url_for('clubhouse.maintenance'))
