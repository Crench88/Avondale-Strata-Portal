# Avondale Strata Portal - Project Information

## 🏢 Project Overview
A comprehensive web-based management system designed specifically for strata/condominium communities. This application streamlines community operations, contact management, and administrative tasks for property managers, council members, and residents.

## 🎯 Key Features

### 👥 Contact Management System
- **Full CRUD Operations**: Create, read, update, and delete community contacts
- **Import/Export Functionality**: Bulk import contacts from CSV/Excel files
- **Emergency Contact Designation**: Quick access to emergency contacts
- **Advanced Organization**: Company, trade, category, and unit-based organization
- **Smart Filtering**: Search and filter contacts by multiple criteria

### 🔐 Role-Based Access Control
- **Resident Access**: View community information and contacts
- **Council Member Access**: Manage contacts and community resources
- **Admin Access**: Full system administration and user management

### 📊 Community Management Modules
- **Clubhouse Management**: Booking and scheduling system
- **Play Park Section**: Equipment and maintenance tracking
- **Garbage & Recycling**: Collection schedules and management
- **Casual Labour Budget**: Expense tracking and budget management
- **Utilities Management**: Service provider and billing tracking
- **Security Logs**: Incident reporting and monitoring
- **General Maintenance**: Work order and repair tracking
- **Insurance Tracking**: Policy management and claims
- **Parking Registry**: Vehicle and space management

## 🛠️ Technology Stack

### Backend
- **Flask 3.0.0**: Modern Python web framework
- **SQLAlchemy 2.0.43**: Advanced ORM for database operations
- **Flask-Login**: Secure user authentication
- **Flask-WTF**: Form handling and validation

### Frontend
- **Bootstrap 5**: Responsive, mobile-first design
- **Bootstrap Icons**: Professional iconography
- **JavaScript**: Dynamic user interactions
- **HTML5/CSS3**: Modern web standards

### Database & Data Processing
- **SQLite**: Lightweight, embedded database
- **Pandas**: Data analysis and manipulation
- **OpenPyXL**: Excel file processing

## 🚀 Getting Started

### Prerequisites
- Python 3.13+
- pip (Python package manager)

### Installation
```bash
# Clone the repository
git clone https://github.com/BobBow99/Strata_Handbook.git
cd Strata_Handbook

# Install dependencies
pip install -r requirements.txt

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
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── README.md             # Project documentation
├── .gitignore           # Git ignore rules
├── templates/           # HTML templates
│   ├── base.html       # Base template
│   ├── contacts.html   # Contact management
│   ├── dashboard.html  # User dashboards
│   └── ...
├── static/             # Static assets
└── instance/           # Database files
```

## 🔧 Development Features

### Contact Management
- **Smart Import**: Handles multiple file formats and encodings
- **Duplicate Detection**: Identifies potential duplicate contacts
- **Data Validation**: Ensures data integrity and completeness
- **Export Options**: CSV export with customizable fields

### User Experience
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Intuitive Interface**: Clean, professional design
- **Real-time Updates**: Dynamic content without page refreshes
- **Error Handling**: Comprehensive error messages and validation

## 🎨 Design Philosophy
- **User-Centric**: Designed for non-technical users
- **Efficiency**: Streamlines common community management tasks
- **Scalability**: Handles communities of various sizes
- **Security**: Role-based access and secure authentication

## 📈 Future Enhancements
- **Mobile App**: Native iOS/Android applications
- **Advanced Reporting**: Analytics and reporting dashboard
- **Integration**: Third-party service integrations
- **Automation**: Automated notifications and reminders
- **Multi-tenant**: Support for multiple communities

## 🤝 Contributing
We welcome contributions! Please see our contributing guidelines for details on how to submit pull requests, report issues, or suggest new features.

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support
For support, questions, or feature requests, please:
- Create an issue in this repository
- Contact the development team
- Check the documentation in the README.md file

## 🏆 Project Status
- **Current Version**: 1.0.0
- **Status**: Active Development
- **Last Updated**: September 2025
- **Maintainer**: BobBow99

---

*Built with ❤️ for community management excellence*

