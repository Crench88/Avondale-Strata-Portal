# Avondale Strata Portal

A comprehensive Flask web application for managing strata/condominium community operations with role-based access control.

## Features

### 🔐 Authentication & Authorization
- User login system with Flask-Login
- Role-based access control (Resident, Council Member, Admin)
- Secure password hashing

### 👥 Contact Management
- Full CRUD operations for community contacts
- Import/Export functionality (CSV/Excel)
- Emergency contact designation
- Company, trade, and category organization
- Advanced filtering and sorting

### 🏢 Dashboard
- Resident dashboard with community information
- Council member dashboard with management tools
- Admin dashboard with full system access

### 📊 Additional Modules
- Clubhouse management
- Play park section
- Garbage & recycling tracking
- Casual labour budget tracker
- Utilities management
- Security logs
- General maintenance logs
- Insurance tracking
- Parking registry

## Technology Stack

- **Backend**: Flask 3.0.0
- **Database**: SQLite with SQLAlchemy ORM
- **Frontend**: Bootstrap 5, Bootstrap Icons
- **Forms**: Flask-WTF with WTForms
- **Data Processing**: Pandas, OpenPyXL
- **Authentication**: Flask-Login

## Installation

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
   - Default admin account: `BobAdmin` / `HappyDEV2025!`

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