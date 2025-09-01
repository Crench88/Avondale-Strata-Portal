# 🏢 Avondale Strata Portal

[![Python](https://img.shields.io/badge/Python-3.13+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0.0-green.svg)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![GitHub](https://img.shields.io/badge/GitHub-BobBow99%2FStrata__Handbook-black.svg)](https://github.com/BobBow99/Strata_Handbook)

A comprehensive Flask web application for managing strata/condominium community operations with role-based access control. Streamline your community management with powerful contact management, resource tracking, and administrative tools.

## ✨ Key Features

### 🔐 **Authentication & Authorization**
- **Secure Login System**: Flask-Login integration with password hashing
- **Role-Based Access**: Resident, Council Member, and Admin roles
- **Session Management**: Secure user sessions and logout functionality

### 👥 **Advanced Contact Management**
- **Full CRUD Operations**: Create, read, update, and delete contacts
- **Bulk Import/Export**: CSV and Excel file support with encoding detection
- **Emergency Contacts**: Dedicated emergency contact management
- **Smart Organization**: Company, trade, category, and unit-based organization
- **Advanced Search**: Filter and sort contacts by multiple criteria
- **Duplicate Detection**: Intelligent duplicate contact identification

### 🏢 **Community Dashboards**
- **Resident Dashboard**: Community information and contact access
- **Council Dashboard**: Management tools and administrative functions
- **Admin Dashboard**: Full system administration and user management

### 📊 **Comprehensive Modules**
- **Clubhouse Management**: Booking and scheduling system
- **Play Park Section**: Equipment and maintenance tracking
- **Garbage & Recycling**: Collection schedules and management
- **Casual Labour Budget**: Expense tracking and budget management
- **Utilities Management**: Service provider and billing tracking
- **Security Logs**: Incident reporting and monitoring
- **General Maintenance**: Work order and repair tracking
- **Insurance Tracking**: Policy management and claims
- **Parking Registry**: Vehicle and space management

## Technology Stack

- **Backend**: Flask 3.0.0
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: Bootstrap 5, Bootstrap Icons
- **Forms**: Flask-WTF with WTForms
- **Data Processing**: Pandas, OpenPyXL
- **Authentication**: Flask-Login

## 🚀 Quick Start

### Prerequisites
- Python 3.13 or higher
- pip (Python package manager)

### Installation & Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/BobBow99/Strata_Handbook.git
   cd Strata_Handbook
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the application**
   - Open your browser and go to `http://127.0.0.1:5001`
   - **Default admin account**: `BobAdmin` / `HappyDEV2025!`

### 🎯 First Steps
1. Login with the admin credentials
2. Navigate to the Contacts page
3. Add your first community contact
4. Explore the dashboard and other features

## Project Structure

```
Strata_Handbook/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .gitignore           # Git ignore rules
├── README.md            # Project documentation
├── templates/           # HTML templates
│   ├── base.html       # Base template
│   ├── contacts.html   # Contacts management
│   ├── edit_contact.html # Contact editing
│   └── ...
├── static/             # Static files (CSS, JS, images)
└── instance/           # Database files (created automatically)
```

## Usage

### Adding Contacts
1. Navigate to the Contacts page
2. Click "Add New Contact"
3. Fill in the contact information
4. Mark as emergency contact if needed
5. Save the contact

### Importing Contacts
1. Prepare a CSV or Excel file with contact data
2. Go to Contacts page
3. Click "Import Contacts"
4. Select your file
5. Preview and confirm the import

### Managing Emergency Contacts
- Emergency contacts are displayed in a dedicated section at the top
- Use the emergency contact checkbox when adding/editing contacts
- Emergency contacts appear in a red-highlighted list for quick access

## Database Schema

### Contact Model
- `id`: Primary key
- `name`: Contact name (required)
- `role`: Job title/role (optional)
- `company_name`: Company name
- `email`: Email address
- `phone`: Phone number
- `unit_number`: Unit/apartment number
- `category`: Contact category (Vendor, Service, etc.)
- `trade`: Trade/service type
- `notes`: Additional notes
- `is_emergency_contact`: Emergency contact flag
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support or questions, please contact the development team or create an issue in the GitHub repository.

---
**Repository Status**: ✅ Active | **Last Updated**: September 2025