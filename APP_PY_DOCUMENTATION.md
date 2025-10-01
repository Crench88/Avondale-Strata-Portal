# app.py - Developer Documentation

## Table of Contents
1. [File Overview](#file-overview)
2. [Imports and Dependencies](#imports-and-dependencies)
3. [Helper Functions](#helper-functions)
4. [Flask App Configuration](#flask-app-configuration)
5. [Database Models](#database-models)
6. [Routes (Web Pages)](#routes-web-pages)
7. [Authentication System](#authentication-system)
8. [Common Patterns](#common-patterns)

---

## File Overview

**app.py** is the main application file for the Avondale Strata Portal. It contains:
- All web routes (functions that handle different web pages)
- Database models (Python classes representing database tables)
- Configuration and initialization code
- Helper functions used throughout the application

**Total Lines:** ~3500 lines
**Main Framework:** Flask (Python web framework)
**Database:** SQLite with SQLAlchemy ORM

---

## Imports and Dependencies

### Core Libraries
```python
from flask import Flask, render_template, redirect, url_for, flash, request
```
- `Flask`: Main web framework
- `render_template`: Displays HTML templates
- `redirect`: Sends user to different page
- `url_for`: Generates URLs for routes
- `flash`: Shows temporary messages to user
- `request`: Accesses form data and URL parameters

### Database
```python
from flask_sqlalchemy import SQLAlchemy
```
- SQLAlchemy is an ORM (Object-Relational Mapping) tool
- Lets us work with database tables as Python objects
- No need to write SQL queries directly

### User Authentication
```python
from flask_login import LoginManager, login_user, logout_user, current_user
```
- Handles user sessions and login/logout functionality
- `current_user`: Access the logged-in user's information

---

## Helper Functions

### `format_phone_number(phone)`
**Purpose:** Converts various phone formats to standard (XXX) XXX-XXXX format

**Example:**
```python
format_phone_number('5551234567')  # Returns: (555) 123-4567
```

### `allowed_file(filename)`
**Purpose:** Security function to check if uploaded file type is safe

**Example:**
```python
allowed_file('document.pdf')  # Returns: True
allowed_file('virus.exe')      # Returns: False
```

### `convert_to_boolean(value)`
**Purpose:** Converts HTML form values to Python boolean

**Why needed:** HTML forms send 'on'/'off' instead of True/False

---

## Flask App Configuration

### Database Setup
```python
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///avondale_strata.db'
```
- Using SQLite database (simple, file-based)
- Database file: `avondale_strata.db`
- For production, consider PostgreSQL or MySQL

### File Uploads
```python
UPLOAD_FOLDER = 'Uploads'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max
ALLOWED_EXTENSIONS = {'pdf', 'jpg', 'png', 'doc', 'docx', ...}
```
- Files stored in `/Uploads` directory
- Maximum file size: 16 megabytes
- Only safe file types allowed (prevents malware uploads)

---

## Database Models

### Understanding Models
Each model is a Python class that represents a database table.
Each class variable is a column in that table.

### User Model
**Purpose:** Stores user accounts

**Key Fields:**
- `username`: Login name (must be unique)
- `email`: Email address (must be unique)
- `password_hash`: Encrypted password (NEVER store plain text!)
- `role`: Permission level ('admin', 'council', 'resident')
- `first_name`, `last_name`: User's name
- `unit_number`: Resident's unit (optional)

**Example Usage:**
```python
# Create a new user
new_user = User(
    username='john_doe',
    email='john@example.com',
    password_hash=generate_password_hash('secretpass'),
    first_name='John',
    last_name='Doe',
    role='resident'
)
db.session.add(new_user)
db.session.commit()

# Find a user
user = User.query.filter_by(username='john_doe').first()
```

### MaintenanceLog Model
**Purpose:** Tracks maintenance requests and issues

**Key Fields:**
- `area`: Which area (roads, clubhouse, buildings, etc.)
- `description`: What's wrong
- `reported_by`: User ID who reported it
- `priority`: Urgency (medium, high, urgent)
- `status`: Current state (open, in_progress, completed)
- `year`: Optional year for historical tracking

**Relationships:**
```python
log.reporter  # Gets the User object who reported this issue
user.maintenance_reports  # Gets all MaintenanceLogs for this user
```

### MaintenanceArea Model
**Purpose:** Lookup table for area options in dropdowns

**Why separate table?**
- Easy to add/remove/edit areas without code changes
- Admins can manage through web interface
- Can sort and activate/deactivate options

### Other Key Models
- **Contact**: Emergency contacts and service providers
- **ClubhouseBooking**: Clubhouse rental reservations
- **Event**: Community events and activities
- **Bylaw**: Community rules and regulations documents
- **PaintColor**: Paint colors for different areas
- **CommunityInfo**: General community information

---

## Routes (Web Pages)

### What is a Route?
A route is a function that handles requests to a specific URL.
Routes are decorated with `@app.route('/url-path')`

### Route Pattern Example
```python
@app.route('/contacts')
@login_required
def contacts():
    """
    Displays the contacts page.
    This page shows emergency contacts and service providers.
    """
    # Get data from database
    contacts = Contact.query.all()
    
    # Render HTML template with data
    return render_template('contacts.html', contacts=contacts)
```

### Common Route Types

#### 1. Display Routes (GET)
```python
@app.route('/dashboard')
@login_required  # Must be logged in
def dashboard():
    # Shows the dashboard page
    return render_template('dashboard.html')
```

#### 2. Form Handling Routes (GET and POST)
```python
@app.route('/maintenance/report', methods=['GET', 'POST'])
@login_required
def report_maintenance():
    if request.method == 'POST':
        # User submitted the form - save data
        maintenance = MaintenanceLog(
            area=request.form['area'],
            description=request.form['description'],
            reported_by=current_user.id
        )
        db.session.add(maintenance)
        db.session.commit()
        flash('Maintenance request submitted!', 'success')
        return redirect(url_for('maintenance_index'))
    
    # GET request - show the form
    return render_template('maintenance/report.html')
```

#### 3. Data Processing Routes (POST only)
```python
@app.route('/contact/delete/<int:contact_id>', methods=['POST'])
@login_required
def delete_contact(contact_id):
    # Only admins can delete
    if current_user.role not in ['admin', 'council']:
        flash('Access denied!', 'danger')
        return redirect(url_for('contacts'))
    
    contact = Contact.query.get_or_404(contact_id)
    db.session.delete(contact)
    db.session.commit()
    flash('Contact deleted!', 'success')
    return redirect(url_for('contacts'))
```

### Route Organization

Routes are organized by feature area:

1. **Authentication Routes** (lines ~460-540)
   - `/login` - User login page
   - `/logout` - Log out current user
   - `/register` - Create new account

2. **Dashboard Routes** (lines ~550-600)
   - `/` - Home page
   - `/dashboard` - Main dashboard

3. **Contact Routes** (lines ~700-1200)
   - `/contacts` - View contacts
   - `/contact/add` - Add new contact
   - `/contact/edit/<id>` - Edit contact
   - `/contact/delete/<id>` - Delete contact

4. **Maintenance Routes** (in maintenance.py blueprint)
   - `/maintenance` - List maintenance requests
   - `/maintenance/request` - Submit new request
   - `/maintenance/by-area` - View by area

5. **Clubhouse Routes** (in clubhouse.py blueprint)
   - `/clubhouse` - Booking page
   - `/clubhouse/book` - Make booking
   - `/clubhouse/calendar` - View calendar

6. **Admin Routes** (lines ~2000-3000)
   - `/admin` - Admin control panel
   - `/admin/users` - Manage users
   - `/admin/maintenance_areas` - Manage areas
   - `/admin/maintenance_priorities` - Manage priorities

---

## Authentication System

### How Login Works

1. **User visits `/login`**
   - Shows login form (templates/login.html)

2. **User submits username and password**
   ```python
   username = request.form['username']
   password = request.form['password']
   ```

3. **Find user in database**
   ```python
   user = User.query.filter_by(username=username).first()
   ```

4. **Check password**
   ```python
   if user and user.check_password(password):
       login_user(user)  # Creates session
   ```

5. **Redirect to dashboard**
   ```python
   return redirect(url_for('dashboard'))
   ```

### Protecting Routes

Use `@login_required` decorator:
```python
@app.route('/protected-page')
@login_required  # User must be logged in
def protected_page():
    # current_user is automatically available
    return f"Hello {current_user.first_name}!"
```

### Role-Based Access

```python
@app.route('/admin')
@login_required
def admin_panel():
    # Check if user has admin or council role
    if current_user.role not in ['admin', 'council']:
        flash('Access denied!', 'danger')
        return redirect(url_for('dashboard'))
    
    # User has permission, show admin page
    return render_template('admin.html')
```

---

## Common Patterns

### Pattern 1: Create, Read, Update, Delete (CRUD)

#### Create
```python
new_record = Model(field1='value1', field2='value2')
db.session.add(new_record)
db.session.commit()
```

#### Read (Query)
```python
all_records = Model.query.all()  # Get all
one_record = Model.query.get(id)  # Get by ID
filtered = Model.query.filter_by(field='value').all()  # Filter
```

#### Update
```python
record = Model.query.get(id)
record.field = 'new value'
db.session.commit()
```

#### Delete
```python
record = Model.query.get(id)
db.session.delete(record)
db.session.commit()
```

### Pattern 2: Flash Messages

Show temporary messages to users:
```python
flash('Operation successful!', 'success')  # Green message
flash('Error occurred!', 'danger')  # Red message
flash('Warning!', 'warning')  # Yellow message
flash('Info message', 'info')  # Blue message
```

Messages appear at top of next page, then disappear.

### Pattern 3: Form Handling

```python
@app.route('/form-page', methods=['GET', 'POST'])
def form_page():
    if request.method == 'POST':
        # Process form submission
        data = request.form['field_name']
        # Save to database
        db.session.add(...)
        db.session.commit()
        flash('Saved!', 'success')
        return redirect(url_for('success_page'))
    
    # GET request - show form
    return render_template('form.html')
```

### Pattern 4: File Uploads

```python
if 'file' in request.files:
    file = request.files['file']
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(UPLOAD_FOLDER, filename))
```

### Pattern 5: Relationships

```python
# One-to-Many: One User can have many MaintenanceLogs
class User(db.Model):
    maintenance_reports = db.relationship('MaintenanceLog', backref='reporter')

class MaintenanceLog(db.Model):
    reported_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    
# Usage:
user = User.query.get(1)
for log in user.maintenance_reports:
    print(log.description)
    
log = MaintenanceLog.query.get(1)
print(f"Reported by: {log.reporter.first_name}")
```

---

## Tips for New Developers

1. **Start Small**: Focus on understanding one route at a time
2. **Use Print Statements**: Add `print()` to see what's happening
3. **Check Flask Logs**: Terminal shows errors and debug info
4. **Database Browser**: Use DB Browser for SQLite to view data
5. **Template Variables**: Use `{{ variable }}` in HTML templates
6. **Test Changes**: Make small changes and test immediately
7. **Read Error Messages**: Flask gives helpful error pages
8. **Use the Debugger**: Flask debug mode shows interactive debugger

---

## Common Tasks

### Add a New Field to a Model
1. Add column to model class
2. Create database migration or recreate database
3. Update forms and templates

### Add a New Route
1. Create function with @app.route decorator
2. Add logic to fetch/save data
3. Create HTML template
4. Add navigation link

### Add User Role Check
```python
if current_user.role in ['admin', 'council']:
    # User has permission
else:
    flash('Access denied', 'danger')
    return redirect(url_for('dashboard'))
```

### Query with Filters
```python
# Simple filter
results = Model.query.filter_by(field='value').all()

# Multiple conditions
from sqlalchemy import and_, or_
results = Model.query.filter(
    and_(
        Model.field1 == 'value1',
        Model.field2 > 10
    )
).all()

# Order by
results = Model.query.order_by(Model.created_at.desc()).all()
```

---

## Debugging Checklist

✓ Is the route decorator correct? (@app.route('/path'))
✓ Are methods specified if POST? (methods=['GET', 'POST'])
✓ Is @login_required needed?
✓ Does template file exist?
✓ Are all variables passed to template?
✓ Is database session committed? (db.session.commit())
✓ Are flash messages used for user feedback?
✓ Is error handling in place?
✓ Are foreign keys correctly set?
✓ Is the database up to date?

---

## Further Reading

- Flask Documentation: https://flask.palletsprojects.com/
- SQLAlchemy Documentation: https://docs.sqlalchemy.org/
- Flask-Login Documentation: https://flask-login.readthedocs.io/
- Jinja2 Templates: https://jinja.palletsprojects.com/

---

**Last Updated:** 2025
**Maintainer:** Development Team
**Questions?** Check existing routes for examples or ask the team!

