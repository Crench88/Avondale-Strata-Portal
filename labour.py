from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db

labour_bp = Blueprint('labour', __name__)

@labour_bp.route('/labour')
@login_required
def index():
    return render_template('labour/index.html')

@labour_bp.route('/labour/tracker')
@login_required
def tracker():
    return render_template('labour/tracker.html')

@labour_bp.route('/labour/requests')
@login_required
def requests():
    return render_template('labour/requests.html')
