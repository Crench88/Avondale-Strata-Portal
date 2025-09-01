from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import CouncilMember, Note, Duty, Budget, RenovationApp, User, db
from forms import CouncilMemberForm, NoteForm, DutyForm, BudgetForm
from datetime import datetime

council_bp = Blueprint('council', __name__)

def council_required(f):
    """Decorator to check if user is council member or admin"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ['council', 'admin']:
            flash('Access denied. Council access required.', 'danger')
            return redirect(url_for('dashboard.index'))
        return f(*args, **kwargs)
    return decorated_function

@council_bp.route('/council')
@login_required
@council_required
def index():
    # Get council members
    council_members = CouncilMember.query.filter_by(is_active=True).all()
    
    # Get pending renovation applications
    pending_apps = RenovationApp.query.filter_by(status='pending').order_by(RenovationApp.submitted_at.desc()).all()
    
    # Get recent notes
    recent_notes = Note.query.order_by(Note.updated_at.desc()).limit(5).all()
    
    return render_template('council/index.html',
                         council_members=council_members,
                         pending_apps=pending_apps,
                         recent_notes=recent_notes)

@council_bp.route('/council/members')
@login_required
@council_required
def members():
    council_members = CouncilMember.query.filter_by(is_active=True).all()
    return render_template('council/members.html', council_members=council_members)

@council_bp.route('/council/member/add', methods=['GET', 'POST'])
@login_required
@council_required
def add_member():
    form = CouncilMemberForm()
    if form.validate_on_submit():
        # Check if user exists
        user = User.query.filter_by(username=request.form.get('username')).first()
        if not user:
            flash('User not found. Please enter a valid username.', 'danger')
            return render_template('council/add_member.html', form=form)
        
        # Check if user is already a council member
        existing_member = CouncilMember.query.filter_by(user_id=user.id, is_active=True).first()
        if existing_member:
            flash('User is already an active council member.', 'danger')
            return render_template('council/add_member.html', form=form)
        
        council_member = CouncilMember(
            user_id=user.id,
            position=form.position.data,
            term_start=form.term_start.data,
            term_end=form.term_end.data
        )
        
        # Update user role to council
        user.role = 'council'
        
        db.session.add(council_member)
        db.session.commit()
        
        flash('Council member added successfully!', 'success')
        return redirect(url_for('council.members'))
    
    return render_template('council/add_member.html', form=form)

@council_bp.route('/council/notes')
@login_required
@council_required
def notes():
    category = request.args.get('category', '')
    if category:
        notes = Note.query.filter_by(category=category).order_by(Note.updated_at.desc()).all()
    else:
        notes = Note.query.order_by(Note.updated_at.desc()).all()
    
    categories = db.session.query(Note.category).distinct().all()
    categories = [cat[0] for cat in categories if cat[0]]
    
    return render_template('council/notes.html', notes=notes, categories=categories, selected_category=category)

@council_bp.route('/council/note/add', methods=['GET', 'POST'])
@login_required
@council_required
def add_note():
    form = NoteForm()
    if form.validate_on_submit():
        # Get current user's council member record
        council_member = CouncilMember.query.filter_by(user_id=current_user.id, is_active=True).first()
        if not council_member:
            flash('Council member record not found.', 'danger')
            return redirect(url_for('council.index'))
        
        note = Note(
            council_member_id=council_member.id,
            title=form.title.data,
            content=form.content.data,
            category=form.category.data
        )
        
        db.session.add(note)
        db.session.commit()
        
        flash('Note added successfully!', 'success')
        return redirect(url_for('council.notes'))
    
    return render_template('council/add_note.html', form=form)

@council_bp.route('/council/note/<int:note_id>')
@login_required
@council_required
def note_detail(note_id):
    note = Note.query.get_or_404(note_id)
    return render_template('council/note_detail.html', note=note)

@council_bp.route('/council/duties')
@login_required
@council_required
def duties():
    duties = Duty.query.order_by(Duty.position, Duty.title).all()
    return render_template('council/duties.html', duties=duties)

@council_bp.route('/council/duty/add', methods=['GET', 'POST'])
@login_required
@council_required
def add_duty():
    form = DutyForm()
    if form.validate_on_submit():
        duty = Duty(
            position=form.position.data,
            title=form.title.data,
            description=form.description.data,
            frequency=form.frequency.data
        )
        
        db.session.add(duty)
        db.session.commit()
        
        flash('Duty added successfully!', 'success')
        return redirect(url_for('council.duties'))
    
    return render_template('council/add_duty.html', form=form)

@council_bp.route('/council/budget')
@login_required
@council_required
def budget():
    fiscal_year = request.args.get('fiscal_year', datetime.now().year)
    budgets = Budget.query.filter_by(fiscal_year=int(fiscal_year)).order_by(Budget.category).all()
    
    # Get available fiscal years
    fiscal_years = db.session.query(Budget.fiscal_year).distinct().all()
    fiscal_years = [year[0] for year in fiscal_years]
    if not fiscal_years:
        fiscal_years = [datetime.now().year]
    
    return render_template('council/budget.html', budgets=budgets, fiscal_years=fiscal_years, selected_year=int(fiscal_year))

@council_bp.route('/council/budget/add', methods=['GET', 'POST'])
@login_required
@council_required
def add_budget():
    form = BudgetForm()
    if form.validate_on_submit():
        # Get current user's council member record
        council_member = CouncilMember.query.filter_by(user_id=current_user.id, is_active=True).first()
        if not council_member:
            flash('Council member record not found.', 'danger')
            return redirect(url_for('council.index'))
        
        budget = Budget(
            council_member_id=council_member.id,
            category=form.category.data,
            amount=form.amount.data,
            description=form.description.data,
            fiscal_year=form.fiscal_year.data
        )
        
        db.session.add(budget)
        db.session.commit()
        
        flash('Budget submitted successfully!', 'success')
        return redirect(url_for('council.budget'))
    
    # Pre-fill current fiscal year
    form.fiscal_year.data = datetime.now().year
    
    return render_template('council/add_budget.html', form=form)

@council_bp.route('/council/renovation/<int:app_id>', methods=['GET', 'POST'])
@login_required
@council_required
def review_renovation(app_id):
    app = RenovationApp.query.get_or_404(app_id)
    
    if request.method == 'POST':
        action = request.form.get('action')
        notes = request.form.get('council_notes', '')
        
        if action == 'approve':
            app.status = 'approved'
            flash('Renovation application approved!', 'success')
        elif action == 'reject':
            app.status = 'rejected'
            flash('Renovation application rejected!', 'danger')
        
        app.council_notes = notes
        app.reviewed_at = datetime.now()
        db.session.commit()
        
        return redirect(url_for('council.index'))
    
    return render_template('council/review_renovation.html', app=app)
