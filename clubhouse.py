from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import ClubhouseBooking, Event, db
from forms import ClubhouseBookingForm, EventForm
from datetime import datetime, timedelta
import calendar

clubhouse_bp = Blueprint('clubhouse', __name__)

@clubhouse_bp.route('/clubhouse')
@login_required
def index():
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
    booking = ClubhouseBooking.query.get_or_404(booking_id)
    
    # Ensure user can only view their own bookings
    if booking.user_id != current_user.id and current_user.role not in ['council', 'admin']:
        flash('Access denied.', 'danger')
        return redirect(url_for('clubhouse.index'))
    
    return render_template('clubhouse/booking_detail.html', booking=booking)

@clubhouse_bp.route('/clubhouse/events')
@login_required
def events():
    events = Event.query.order_by(Event.date).all()
    return render_template('clubhouse/events.html', events=events)

@clubhouse_bp.route('/clubhouse/event/add', methods=['GET', 'POST'])
@login_required
def add_event():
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
    event = Event.query.get_or_404(event_id)
    return render_template('clubhouse/event_detail.html', event=event)

@clubhouse_bp.route('/clubhouse/bookings')
@login_required
def all_bookings():
    if current_user.role in ['council', 'admin']:
        # Council and admin can see all bookings
        bookings = ClubhouseBooking.query.order_by(ClubhouseBooking.start_datetime.desc()).all()
    else:
        # Regular users can only see their own bookings
        bookings = ClubhouseBooking.query.filter_by(user_id=current_user.id).order_by(ClubhouseBooking.start_datetime.desc()).all()
    
    return render_template('clubhouse/all_bookings.html', bookings=bookings)
