# 🏢 Avondale Strata Portal

[![Python](https://img.shields.io/badge/Python-3.13+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)](https://flask.palletsprojects.com)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0.43-red.svg)](https://sqlalchemy.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-BobBow99%2FStrata__Handbook-black.svg)](https://github.com/BobBow99/Strata_Handbook)

A comprehensive Flask web application designed specifically for strata/condominium community management. Streamline your community operations with powerful contact management, resource tracking, and administrative tools built with modern web technologies.

## ✨ Key Features

### 🔐 **Authentication & Authorization**
- **Secure Login System**: Flask-Login integration with password hashing
- **Role-Based Access Control**: Resident, Council Member, and Admin roles
- **Session Management**: Secure user sessions with configurable timeouts
- **User Registration**: Self-service user registration with validation

### 👥 **Advanced Contact Management**
- **Full CRUD Operations**: Create, read, update, and delete contacts
- **Bulk Import/Export**: CSV and Excel file support with automatic encoding detection
- **Emergency Contacts**: Dedicated emergency contact management and highlighting
- **Smart Organization**: Company, trade, category, and unit-based organization
- **Advanced Search & Filtering**: Filter contacts by multiple criteria
- **Duplicate Detection**: Intelligent duplicate contact identification and analysis
- **Data Validation**: Comprehensive input validation and error handling

### 🏢 **Community Management Modules**
- **Dashboard System**: Role-specific dashboards for different user types
- **Maintenance Management**: Work order tracking and status management
- **Clubhouse Booking**: Event scheduling and resource management
- **Play Park Management**: Equipment tracking and maintenance logs
- **Garbage & Recycling**: Collection schedules and tote management
- **Utilities Tracking**: Service provider and billing management
- **Security Logs**: Incident reporting and monitoring
- **Insurance Management**: Policy tracking and claims management
- **Parking Registry**: Vehicle and space assignment tracking
- **Bylaws Management**: Community rules and regulations

### 📊 **Data Management**
- **Import/Export**: Bulk data operations with preview functionality
- **Data Validation**: Comprehensive input validation and sanitization
- **Backup Support**: Database backup and restoration capabilities
- **Audit Trails**: Track changes and user activities

## 🛠️ Technology Stack

### Backend
- **Flask 3.0.0**: Modern Python web framework
- **SQLAlchemy 2.0.43**: Advanced ORM for database operations
- **Flask-Login 0.6.3**: User authentication and session management
- **Flask-WTF 1.2.1**: Form handling and CSRF protection
- **Werkzeug 3.0.1**: WSGI toolkit and security utilities

### Frontend
- **Bootstrap 5**: Responsive, mobile-first CSS framework
- **Bootstrap Icons**: Professional iconography
- **JavaScript**: Dynamic user interactions and AJAX
- **HTML5/CSS3**: Modern web standards and responsive design

### Database & Data Processing
- **SQLite**: Lightweight, embedded database
- **Pandas 2.3.2**: Data analysis and manipulation
- **OpenPyXL 3.1.2**: Excel file processing and generation

## 🚀 Quick Start

### Prerequisites
- **Python 3.13+** (recommended)
- **pip** (Python package manager)
- **Git** (for cloning the repository)

### Installation & Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/BobBow99/Strata_Handbook.git
   cd Strata_Handbook
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database**
   ```bash
   python create_admin.py
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   - Open your browser and navigate to `http://127.0.0.1:5001`
   - **Default admin credentials**:
     - Username: `BobAdmin`
     - Password: `HappyDEV2025!`

### 🎯 First Steps After Installation

1. **Login** with the admin credentials
2. **Navigate to Contacts** to add your first community contact
3. **Explore the Dashboard** to familiarize yourself with the interface
4. **Add Sample Data** using the "Create Sample Contacts" feature
5. **Test Import/Export** functionality with your own data

## 📁 Project Structure

```
Strata_Handbook/
├── app.py                      # Main Flask application
├── models.py                   # Database models and schemas
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── .gitignore                 # Git ignore rules
├── README.md                  # Project documentation
├── PROJECT_INFO.md            # Detailed project information
├── create_admin.py            # Admin user creation script
├── create_db.py               # Database initialization
├── templates/                 # HTML templates
│   ├── base.html             # Base template with navigation
│   ├── dashboard.html        # Main dashboard
│   ├── contacts.html         # Contact management
│   ├── edit_contact.html     # Contact editing form
│   ├── maintenance.html      # Maintenance management
│   ├── clubhouse.html        # Clubhouse booking
│   ├── bylaws.html           # Bylaws management
│   ├── admin.html            # Admin panel
│   └── auth/                 # Authentication templates
│       ├── login.html        # Login form
│       └── register.html     # Registration form
├── static/                   # Static assets (CSS, JS, images)
├── instance/                 # Database files (auto-created)
└── venv/                     # Virtual environment (if created)
```

## 🔧 Configuration

### Environment Variables
Create a `.env` file in the project root for production settings:

```env
SECRET_KEY=your-secret-key-here
DATABASE_URL=sqlite:///avondale_strata.db
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
```

### Database Configuration
The application uses SQLite by default, but can be configured for other databases:

```python
# For PostgreSQL
SQLALCHEMY_DATABASE_URI = 'postgresql://user:password@localhost/strata_db'

# For MySQL
SQLALCHEMY_DATABASE_URI = 'mysql://user:password@localhost/strata_db'
```

## 📖 Usage Guide

### Contact Management

#### Adding Contacts
1. Navigate to the **Contacts** page
2. Click **"Add New Contact"**
3. Fill in the required information:
   - Name (required)
   - Role/Title
   - Company Name
   - Email and Phone
   - Unit Number (for residents)
   - Category and Trade
   - Emergency Contact checkbox
4. Click **"Save Contact"**

#### Importing Contacts
1. Prepare a CSV or Excel file with contact data
2. Go to the **Contacts** page
3. Click **"Import Contacts"**
4. Select your file and upload
5. **Preview** the data and select contacts to import
6. Click **"Confirm Import"**

#### Exporting Contacts
1. Navigate to the **Contacts** page
2. Click **"Export Contacts"**
3. Download the generated CSV file

### Maintenance Management

#### Creating Maintenance Requests
1. Go to the **Maintenance** page
2. Click **"Add New Request"**
3. Fill in the details:
   - Title and Description
   - Category and Priority
   - Location and Contact Info
4. Submit the request

#### Managing Requests
- **View All Requests**: See all maintenance requests in one place
- **Update Status**: Change status (Open, In Progress, Completed)
- **Assign Tasks**: Assign requests to specific personnel
- **Track Costs**: Record estimated and actual costs

### User Roles & Permissions

#### Resident
- View community contacts
- Access basic community information
- Submit maintenance requests
- View bylaws and community rules

#### Council Member
- All resident permissions
- Manage contacts (add, edit, delete)
- Manage maintenance requests
- Access administrative functions
- Import/export data

#### Admin
- All council member permissions
- User management
- System configuration
- Full administrative access
- Database management

## 🗄️ Database Schema

### Core Models

#### User Model
```python
- id: Primary key
- username: Unique username
- email: Unique email address
- password_hash: Hashed password
- role: 'resident', 'council', or 'admin'
- first_name, last_name: User's name
- unit_number: Apartment/unit number
- phone: Contact phone number
- created_at: Account creation timestamp
- is_active: Account status
```

#### Contact Model
```python
- id: Primary key
- name: Contact name (required)
- role: Job title/position
- company_name: Company name
- email: Email address
- phone: Primary phone number
- secondary_phone: Additional phone
- gate_code: Building access code
- emergency_gate_code: Emergency access
- unit_number: Unit/apartment number
- category: Contact category
- trade: Service type
- notes: Additional information
- is_emergency_contact: Emergency flag
- contact_type: 'resident' or 'business'
- created_at, updated_at: Timestamps
```

#### Maintenance Model
```python
- id: Primary key
- title: Request title
- description: Detailed description
- category: Maintenance category
- priority: 'low', 'medium', 'high', 'urgent'
- status: 'open', 'in_progress', 'completed'
- location: Problem location
- contact_info: Contact information
- requested_by: User who submitted
- assigned_to: Assigned personnel
- estimated_cost, actual_cost: Cost tracking
- created_at, updated_at, completed_at: Timestamps
```

## 🔒 Security Features

- **Password Hashing**: Secure password storage using Werkzeug
- **CSRF Protection**: Flask-WTF CSRF tokens on all forms
- **Session Security**: Secure session management
- **Role-Based Access**: Granular permission system
- **Input Validation**: Comprehensive data validation
- **SQL Injection Prevention**: SQLAlchemy ORM protection

## 🚀 Deployment

### Production Deployment

1. **Set Environment Variables**
   ```bash
   export SECRET_KEY="your-production-secret-key"
   export DATABASE_URL="your-production-database-url"
   ```

2. **Install Production Dependencies**
   ```bash
   pip install gunicorn
   ```

3. **Run with Gunicorn**
   ```bash
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

### Docker Deployment

Create a `Dockerfile`:
```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

## 🧪 Testing

### Running Tests
```bash
# Install test dependencies
pip install pytest pytest-flask

# Run tests
pytest
```

### Test Coverage
```bash
# Install coverage
pip install coverage

# Run with coverage
coverage run -m pytest
coverage report
coverage html
```

## 🤝 Contributing

We welcome contributions! Please follow these steps:

1. **Fork the repository**
2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes**
4. **Add tests** for new functionality
5. **Run tests** to ensure everything works
6. **Commit your changes**
   ```bash
   git commit -m "Add your feature description"
   ```
7. **Push to your branch**
   ```bash
   git push origin feature/your-feature-name
   ```
8. **Create a Pull Request**

### Development Guidelines

- Follow PEP 8 style guidelines
- Add docstrings to all functions and classes
- Write tests for new features
- Update documentation as needed
- Use meaningful commit messages

## 📝 Changelog

### Version 1.0.0 (September 2025)
- Initial release
- Contact management system
- Role-based authentication
- Maintenance tracking
- Import/export functionality
- Responsive web interface

## 🐛 Known Issues

- Excel import requires pandas and openpyxl
- Large file imports may timeout (increase timeout settings)
- Some browsers may cache old versions (hard refresh recommended)

## 🔮 Future Enhancements

- **Mobile App**: Native iOS/Android applications
- **Advanced Reporting**: Analytics and reporting dashboard
- **Email Notifications**: Automated email alerts
- **Calendar Integration**: Google Calendar/Outlook sync
- **Multi-tenant Support**: Multiple community management
- **API Development**: RESTful API for third-party integrations
- **Advanced Search**: Full-text search capabilities
- **Document Management**: File upload and management
- **Financial Tracking**: Budget and expense management
- **Communication Tools**: Community messaging system

## 📞 Support

For support, questions, or feature requests:

- **Create an Issue**: [GitHub Issues](https://github.com/BobBow99/Strata_Handbook/issues)
- **Contact Developer**: [BobBow99](https://github.com/BobBow99)
- **Documentation**: Check this README and PROJECT_INFO.md

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Flask Community** for the excellent web framework
- **Bootstrap Team** for the responsive CSS framework
- **SQLAlchemy Team** for the powerful ORM
- **Contributors** who help improve this project

---

**Repository Status**: ✅ Active Development  
**Last Updated**: September 2025  
**Maintainer**: [BobBow99](https://github.com/BobBow99)  
**Version**: 1.0.0

*Built with ❤️ for community management excellence*