# 📚 API Documentation

This document provides comprehensive API documentation for the Avondale Strata Portal, including all endpoints, request/response formats, and usage examples.

## 🔗 Base URL

- **Development**: `http://localhost:5001`
- **Production**: `https://your-domain.com`

## 🔐 Authentication

The API uses session-based authentication with Flask-Login. All protected endpoints require a valid user session.

### Login
```http
POST /login
Content-Type: application/x-www-form-urlencoded

username=BobAdmin&password=HappyDEV2025!
```

### Logout
```http
GET /logout
```

## 📋 API Endpoints

### 🏠 Public Endpoints

#### Home Page
```http
GET /
```
**Response**: HTML page with application landing page

---

### 🔐 Authentication Endpoints

#### User Registration
```http
POST /register
Content-Type: application/x-www-form-urlencoded

username=john_doe&email=john@example.com&password=securepass&first_name=John&last_name=Doe&unit_number=101&phone=555-1234
```

**Response**: Redirect to login page with success message

#### User Login
```http
POST /login
Content-Type: application/x-www-form-urlencoded

username=BobAdmin&password=HappyDEV2025!
```

**Response**: Redirect to dashboard with success message

---

### 👥 Contact Management

#### Get All Contacts
```http
GET /contacts
Authorization: Session required
```

**Response**: HTML page with contacts list

**Query Parameters**:
- `type`: Filter by contact type (`resident`, `business`)
- `category`: Filter by category
- `search`: Search by name or company

#### Add New Contact
```http
POST /add_contact
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

name=John Smith&role=Property Manager&company_name=ABC Properties&email=john@abc.com&phone=555-1234&category=management&contact_type=business
```

**Required Fields**:
- `name`: Contact name

**Optional Fields**:
- `role`: Job title/position
- `company_name`: Company name
- `email`: Email address
- `phone`: Phone number
- `secondary_phone`: Additional phone
- `gate_code`: Building access code
- `emergency_gate_code`: Emergency access code
- `unit_number`: Unit/apartment number
- `category`: Contact category
- `trade`: Service type
- `notes`: Additional notes
- `is_emergency_contact`: Emergency contact flag (on/off)
- `contact_type`: Type (`resident` or `business`)

#### Edit Contact
```http
GET /edit_contact/<contact_id>
Authorization: Session required (Council/Admin)
```

**Response**: HTML form for editing contact

```http
POST /edit_contact/<contact_id>
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

name=John Smith Updated&role=Senior Property Manager&email=john.updated@abc.com
```

#### Delete Contact
```http
POST /delete_contact/<contact_id>
Authorization: Session required (Council/Admin)
```

**Response**: Redirect to contacts page with success message

#### Import Contacts
```http
POST /import_contacts
Content-Type: multipart/form-data
Authorization: Session required (Council/Admin)

file: [CSV/Excel file]
```

**Supported File Types**:
- CSV (.csv)
- Excel (.xlsx, .xls)

**Response**: Redirect to preview page

#### Preview Import
```http
GET /preview_contacts_import
Authorization: Session required (Council/Admin)
```

**Response**: HTML page with import preview and duplicate analysis

#### Confirm Import
```http
POST /confirm_contacts_import
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

selected_contacts: [array of row IDs]
```

#### Export Contacts
```http
GET /export_contacts
Authorization: Session required (Council/Admin)
```

**Response**: CSV file download

#### Create Sample Contacts
```http
GET /create_sample_contacts
Authorization: Session required (Council/Admin)
```

**Response**: Redirect to contacts page with sample data created

---

### 🔧 Maintenance Management

#### Get Maintenance Requests
```http
GET /maintenance
Authorization: Session required
```

**Response**: HTML page with maintenance requests list

#### Add Maintenance Request
```http
POST /add_maintenance
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

title=Broken Elevator&description=Elevator not working on 3rd floor&category=electrical&priority=high&location=Building A&contact_info=Call maintenance
```

**Required Fields**:
- `title`: Request title
- `description`: Detailed description
- `category`: Maintenance category
- `priority`: Priority level (`low`, `medium`, `high`, `urgent`)

**Optional Fields**:
- `location`: Problem location
- `contact_info`: Contact information

#### Edit Maintenance Request
```http
GET /edit_maintenance/<maintenance_id>
Authorization: Session required (Council/Admin)
```

**Response**: HTML form for editing maintenance request

```http
POST /edit_maintenance/<maintenance_id>
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

title=Fixed Elevator&status=completed&assigned_to=Maintenance Team&actual_cost=500.00
```

#### Delete Maintenance Request
```http
POST /delete_maintenance/<maintenance_id>
Authorization: Session required (Council/Admin)
```

#### Update Maintenance Status
```http
POST /update_maintenance_status/<maintenance_id>
Content-Type: application/x-www-form-urlencoded
Authorization: Session required (Council/Admin)

status=in_progress
```

**Status Values**:
- `open`: New request
- `in_progress`: Being worked on
- `completed`: Finished

---

### 🏢 Community Modules

#### Dashboard
```http
GET /dashboard
Authorization: Session required
```

**Response**: HTML page with role-specific dashboard

#### Bylaws
```http
GET /bylaws
Authorization: Session required
```

**Response**: HTML page with community bylaws

#### Clubhouse
```http
GET /clubhouse
Authorization: Session required
```

**Response**: HTML page with clubhouse information

#### Admin Panel
```http
GET /admin
Authorization: Session required (Admin only)
```

**Response**: HTML page with admin controls

---

## 📊 Data Models

### User Model
```json
{
  "id": 1,
  "username": "bobadmin",
  "email": "bob@example.com",
  "role": "admin",
  "first_name": "Bob",
  "last_name": "Admin",
  "unit_number": "Admin",
  "phone": "555-1234",
  "created_at": "2025-01-01T00:00:00Z",
  "is_active": true
}
```

### Contact Model
```json
{
  "id": 1,
  "name": "John Smith",
  "role": "Property Manager",
  "company_name": "ABC Properties",
  "email": "john@abc.com",
  "phone": "555-1234",
  "secondary_phone": "555-5678",
  "gate_code": "1234",
  "emergency_gate_code": "9999",
  "unit_number": "101",
  "category": "management",
  "trade": "property_management",
  "notes": "Main property manager",
  "is_emergency_contact": true,
  "contact_type": "business",
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T00:00:00Z"
}
```

### Maintenance Model
```json
{
  "id": 1,
  "title": "Broken Elevator",
  "description": "Elevator not working on 3rd floor",
  "category": "electrical",
  "priority": "high",
  "status": "open",
  "location": "Building A",
  "contact_info": "Call maintenance",
  "requested_by": 1,
  "assigned_to": "Maintenance Team",
  "estimated_cost": 500.00,
  "actual_cost": null,
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T00:00:00Z",
  "completed_at": null
}
```

## 🔒 Error Handling

### HTTP Status Codes

- `200 OK`: Request successful
- `302 Found`: Redirect (after form submission)
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

### Error Response Format

```json
{
  "error": "Error message",
  "code": 400,
  "details": "Additional error details"
}
```

### Common Error Messages

- `"Access denied. Council or admin access required."`
- `"Username already exists!"`
- `"Email already registered!"`
- `"Invalid username/email or password"`
- `"Name is required."`
- `"No file selected"`
- `"Invalid file type. Please upload CSV or Excel files."`

## 📝 Request Examples

### cURL Examples

#### Login
```bash
curl -X POST http://localhost:5001/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=BobAdmin&password=HappyDEV2025!" \
  -c cookies.txt
```

#### Add Contact
```bash
curl -X POST http://localhost:5001/add_contact \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -b cookies.txt \
  -d "name=John Smith&role=Manager&email=john@example.com&contact_type=business"
```

#### Import Contacts
```bash
curl -X POST http://localhost:5001/import_contacts \
  -b cookies.txt \
  -F "file=@contacts.csv"
```

### Python Examples

#### Using requests library
```python
import requests

# Login
session = requests.Session()
login_data = {
    'username': 'BobAdmin',
    'password': 'HappyDEV2025!'
}
response = session.post('http://localhost:5001/login', data=login_data)

# Add contact
contact_data = {
    'name': 'Jane Doe',
    'role': 'Maintenance',
    'email': 'jane@example.com',
    'contact_type': 'business'
}
response = session.post('http://localhost:5001/add_contact', data=contact_data)
```

#### Using Flask test client
```python
from app import app, db
import json

def test_add_contact():
    with app.test_client() as client:
        # Login
        response = client.post('/login', data={
            'username': 'BobAdmin',
            'password': 'HappyDEV2025!'
        })
        
        # Add contact
        response = client.post('/add_contact', data={
            'name': 'Test Contact',
            'email': 'test@example.com',
            'contact_type': 'business'
        })
        
        assert response.status_code == 302  # Redirect after success
```

## 🔧 Configuration

### Environment Variables

```bash
# Required
SECRET_KEY=your-secret-key-here

# Database
DATABASE_URL=sqlite:///avondale_strata.db

# Optional
FLASK_ENV=development
DEBUG=True
```

### CORS Configuration

For cross-origin requests, add CORS headers:

```python
from flask_cors import CORS
CORS(app, origins=['http://localhost:3000'])
```

## 📈 Rate Limiting

Currently, the API does not implement rate limiting. For production deployment, consider adding:

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@limiter.limit("10 per minute")
@app.route('/add_contact', methods=['POST'])
def add_contact():
    # Contact creation logic
```

## 🔍 Testing

### Unit Tests
```bash
python -m pytest tests/
```

### API Tests
```bash
python -m pytest tests/test_api.py
```

### Load Testing
```bash
# Using Apache Bench
ab -n 1000 -c 10 http://localhost:5001/

# Using wrk
wrk -t12 -c400 -d30s http://localhost:5001/
```

## 📚 Additional Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Flask-Login Documentation](https://flask-login.readthedocs.io/)
- [Bootstrap Documentation](https://getbootstrap.com/docs/)

---

**API Version**: 1.0.0  
**Last Updated**: September 2025  
**Maintainer**: [BobBow99](https://github.com/BobBow99)
