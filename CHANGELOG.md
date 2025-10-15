# 📝 Changelog

All notable changes to the Avondale Strata Portal will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Complete blob storage migration for all document uploads
- New image serving routes for blob storage (`/maintenance/image/<id>`, `/property/image/<id>`)
- Enhanced Insurance Provider column with better spacing
- Alphabetical sorting for business contacts by company name
- Comprehensive file type detection and MIME type support

### Changed
- **BREAKING**: All document uploads now use blob storage instead of filesystem
- Updated MaintenanceImage and PropertyChangeImage models to use blob storage
- Enhanced business contacts table layout and column spacing
- Improved file serving with temporary file creation for blob data
- Updated all upload/download routes for blob compatibility

### Fixed
- Column spacing issues on business contacts table
- Insurance Provider column now properly displays company names
- File integrity issues by moving to database storage
- Orphaned file problems with filesystem storage

### Security
- Enhanced file security by storing all documents in database
- Eliminated direct filesystem access to uploaded files
- Improved data integrity and backup consistency

### Technical Details
- Migrated 27 existing files to blob storage
- Added `file_type` and `file_data` columns to image tables
- Updated database models with proper blob storage support
- Enhanced error handling and data validation
- Maintained backward compatibility with legacy routes

## [Previous Releases]

### Features from Earlier Versions
- Contact management system with import/export functionality
- Role-based access control (Resident, Council, Admin)
- Maintenance tracking with image support
- Clubhouse booking system
- Document management system
- Community dashboard with role-specific views
- PDF generation for forms and agreements
- Bulk data import/export capabilities
- Advanced search and filtering
- Duplicate contact detection
- Emergency contact management
- Multi-format file support (PDF, images, documents)

---

For detailed information about features and usage, see the [README.md](README.md) and [PROJECT_INFO.md](PROJECT_INFO.md) files.
