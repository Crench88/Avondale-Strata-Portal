from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import GarbageTote, db
from forms import GarbageToteForm

garbage_bp = Blueprint('garbage', __name__)

@garbage_bp.route('/garbage')
@login_required
def index():
    # Get user's totes
    user_totes = GarbageTote.query.filter_by(unit_number=current_user.unit_number).all()
    
    # Get all totes for council/admin
    if current_user.role in ['council', 'admin']:
        all_totes = GarbageTote.query.order_by(GarbageTote.unit_number, GarbageTote.type).all()
    else:
        all_totes = []
    
    return render_template('garbage/index.html',
                         user_totes=user_totes,
                         all_totes=all_totes)

@garbage_bp.route('/garbage/totes')
@login_required
def totes():
    if current_user.role in ['council', 'admin']:
        totes = GarbageTote.query.order_by(GarbageTote.unit_number, GarbageTote.type).all()
    else:
        totes = GarbageTote.query.filter_by(unit_number=current_user.unit_number).all()
    
    return render_template('garbage/totes.html', totes=totes)

@garbage_bp.route('/garbage/tote/add', methods=['GET', 'POST'])
@login_required
def add_tote():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council access required.', 'danger')
        return redirect(url_for('garbage.index'))
    
    form = GarbageToteForm()
    if form.validate_on_submit():
        tote = GarbageTote(
            unit_number=form.unit_number.data,
            type=form.type.data,
            size=form.size.data,
            serial_number=form.serial_number.data,
            notes=form.notes.data
        )
        
        db.session.add(tote)
        db.session.commit()
        
        flash('Garbage tote added successfully!', 'success')
        return redirect(url_for('garbage.totes'))
    
    return render_template('garbage/add_tote.html', form=form)

@garbage_bp.route('/garbage/recycling-guide')
@login_required
def recycling_guide():
    return render_template('garbage/recycling_guide.html')

@garbage_bp.route('/garbage/schedule')
@login_required
def schedule():
    return render_template('garbage/schedule.html')
