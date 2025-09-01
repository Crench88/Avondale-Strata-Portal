from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import Utility, db
from forms import UtilityForm

utilities_bp = Blueprint('utilities', __name__)

@utilities_bp.route('/utilities')
@login_required
def index():
    utilities = Utility.query.order_by(Utility.type, Utility.name).all()
    return render_template('utilities/index.html', utilities=utilities)

@utilities_bp.route('/utilities/add', methods=['GET', 'POST'])
@login_required
def add_utility():
    if current_user.role not in ['council', 'admin']:
        flash('Access denied. Council access required.', 'danger')
        return redirect(url_for('utilities.index'))
    
    form = UtilityForm()
    if form.validate_on_submit():
        utility = Utility(
            name=form.name.data,
            type=form.type.data,
            supplier=form.supplier.data,
            account_number=form.account_number.data,
            contact_info=form.contact_info.data,
            emergency_contact=form.emergency_contact.data
        )
        
        db.session.add(utility)
        db.session.commit()
        
        flash('Utility added successfully!', 'success')
        return redirect(url_for('utilities.index'))
    
    return render_template('utilities/add_utility.html', form=form)

@utilities_bp.route('/utilities/water-map')
@login_required
def water_map():
    return render_template('utilities/water_map.html')

@utilities_bp.route('/utilities/emergency')
@login_required
def emergency():
    return render_template('utilities/emergency.html')
