# 🏢 Avondale Strata Portal - Project Information

## 📋 Project Overview
A comprehensive web-based management system designed specifically for strata/condominium communities. This application streamlines community operations, contact management, and administrative tasks for property managers, council members, and residents.

## 🎯 Key Features

### 👥 Contact Management System
- **Full CRUD Operations**: Create, read, update, and delete community contacts
- **Import/Export Functionality**: Bulk import contacts from CSV/Excel files with encoding detection
- **Emergency Contact Designation**: Quick access to emergency contacts with visual highlighting
- **Advanced Organization**: Company, trade, category, and unit-based organization
- **Smart Filtering**: Search and filter contacts by multiple criteria
- **Duplicate Detection**: Intelligent duplicate contact identification and analysis

### 🔐 Role-Based Access Control
- **Resident Access**: View community information and contacts
- **Council Member Access**: Manage contacts and community resources
- **Admin Access**: Full system administration and user management
- **Secure Authentication**: Flask-Login integration with password hashing

### 📊 Community Management Modules
- **Dashboard System**: Role-specific dashboards for different user types
- **Maintenance Management**: Work order tracking and status management with image support
- **Clubhouse Management**: Booking and scheduling system
- **Play Park Section**: Equipment and maintenance tracking
- **Garbage & Recycling**: Collection schedules and tote management
- **Utilities Management**: Service provider and billing tracking
- **Security Logs**: Incident reporting and monitoring
- **Insurance Tracking**: Policy management and claims
- **Parking Registry**: Vehicle and space management
- **Bylaws Management**: Community rules and regulations
- **Document Management**: Secure blob storage for all uploaded files

### 💾 Advanced File Storage
- **Blob Storage System**: All documents and images stored securely in database
- **Document Upload**: Support for PDF, images, and various document formats
- **File Integrity**: Automatic file validation and MIME type detection
- **Backup Safety**: All files included in database backups
- **Security**: Files not directly accessible via filesystem

## 🛠️ Technology Stack

### Backend
- **Flask 3.0.0**: Modern Python web framework
- **SQLAlchemy 2.0.43**: Advanced ORM for database operations
- **Flask-Login 0.6.3**: Secure user authentication and session management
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
- Python 3.13+ (recommended) or Python 3.8+
- pip (Python package manager)
- Git (for cloning the repository)

### Installation
```bash
# Clone the repository
git clone https://github.com/BobBow99/Strata_Handbook.git
cd Strata_Handbook

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python create_admin.py

# Run the application
python app.py
```

### Default Access
- **URL**: http://127.0.0.1:5001
- **Admin Username**: BobAdmin
- **Admin Password**: HappyDEV2025!

## 📁 Project Structure
```
Strata_Handbook/
├── app.py                      # Main Flask application
├── models.py                   # Database models and schemas
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── .gitignore                 # Git ignore rules
├── README.md                  # Main project documentation
├── INSTALLATION.md            # Detailed installation guide
├── API_DOCUMENTATION.md       # API reference
├── CONTRIBUTING.md            # Contribution guidelines
├── LICENSE                    # MIT License
├── PROJECT_INFO.md            # This file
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

## 🔧 Development Features

### Contact Management
- **Smart Import**: Handles multiple file formats and encodings
- **Duplicate Detection**: Identifies potential duplicate contacts
- **Data Validation**: Ensures data integrity and completeness
- **Export Options**: CSV export with customizable fields
- **Preview System**: Review imports before confirmation

### User Experience
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Intuitive Interface**: Clean, professional design
- **Real-time Updates**: Dynamic content without page refreshes
- **Error Handling**: Comprehensive error messages and validation
- **Accessibility**: WCAG compliant design elements

### Security Features
- **Password Hashing**: Secure password storage using Werkzeug
- **CSRF Protection**: Flask-WTF CSRF tokens on all forms
- **Session Security**: Secure session management
- **Role-Based Access**: Granular permission system
- **Input Validation**: Comprehensive data validation
- **SQL Injection Prevention**: SQLAlchemy ORM protection

## 🎨 Design Philosophy
- **User-Centric**: Designed for non-technical users
- **Efficiency**: Streamlines common community management tasks
- **Scalability**: Handles communities of various sizes
- **Security**: Role-based access and secure authentication
- **Maintainability**: Clean, well-documented code
- **Performance**: Optimized for speed and responsiveness

## 📊 Database Schema

### Core Models
- **User**: User accounts and authentication
- **Contact**: Community contacts and service providers
- **Maintenance**: Work orders and maintenance requests
- **Bylaw**: Community rules and regulations
- **RenovationApp**: Renovation applications
- **CouncilMember**: Council member information
- **Note**: Council notes and documentation
- **Duty**: Council position duties
- **Budget**: Budget tracking and management
- **ClubhouseBooking**: Event bookings
- **Event**: Community events
- **PlayParkRule**: Play park rules
- **MaintenanceLog**: Maintenance history
- **GarbageTote**: Garbage and recycling management
- **Utility**: Utility service tracking
- **Security**: Security system management
- **Insurance**: Insurance policy tracking
- **Parking**: Parking space management

## 📈 Future Enhancements
- **Mobile App**: Native iOS/Android applications
- **Advanced Reporting**: Analytics and reporting dashboard
- **Integration**: Third-party service integrations
- **Automation**: Automated notifications and reminders
- **Multi-tenant**: Support for multiple communities
- **API Development**: RESTful API for third-party integrations
- **Advanced Search**: Full-text search capabilities
- **Document Management**: File upload and management
- **Financial Tracking**: Budget and expense management
- **Communication Tools**: Community messaging system

## 🧪 Testing & Quality Assurance
- **Unit Tests**: Comprehensive test coverage
- **Integration Tests**: Component interaction testing
- **API Tests**: Endpoint testing
- **Code Quality**: Linting and type checking
- **Performance Testing**: Load and stress testing

## 📚 Documentation
- **README.md**: Main project documentation
- **INSTALLATION.md**: Detailed installation guide
- **API_DOCUMENTATION.md**: Complete API reference
- **CONTRIBUTING.md**: Contribution guidelines
- **Code Comments**: Inline documentation
- **Type Hints**: Python type annotations

## 🤝 Contributing
We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details on:
- How to submit pull requests
- Code style guidelines
- Testing requirements
- Issue reporting process

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support
For support, questions, or feature requests:
- **GitHub Issues**: [Create an issue](https://github.com/BobBow99/Strata_Handbook/issues)
- **Documentation**: Check README.md and other documentation files
- **Community**: Join our discussions

## 🏆 Project Status
- **Current Version**: 1.0.0
- **Status**: Active Development
- **Last Updated**: September 2025
- **Maintainer**: [BobBow99](https://github.com/BobBow99)
- **Contributors**: See [GitHub Contributors](https://github.com/BobBow99/Strata_Handbook/graphs/contributors)

## 🎯 Roadmap
- **Q4 2025**: Mobile app development
- **Q1 2026**: Advanced reporting features
- **Q2 2026**: Multi-tenant support
- **Q3 2026**: API development
- **Q4 2026**: Integration marketplace

---

*Built with ❤️ for community management excellence*

**Repository**: [https://github.com/BobBow99/Strata_Handbook](https://github.com/BobBow99/Strata_Handbook)  
**Issues**: [https://github.com/BobBow99/Strata_Handbook/issues](https://github.com/BobBow99/Strata_Handbook/issues)  
**Discussions**: [https://github.com/BobBow99/Strata_Handbook/discussions](https://github.com/BobBow99/Strata_Handbook/discussions)

