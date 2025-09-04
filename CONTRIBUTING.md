# 🤝 Contributing to Avondale Strata Portal

Thank you for your interest in contributing to the Avondale Strata Portal! This document provides guidelines and information for contributors.

## 📋 Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Contributing Process](#contributing-process)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Documentation](#documentation)
- [Issue Reporting](#issue-reporting)
- [Pull Request Process](#pull-request-process)

## 📜 Code of Conduct

### Our Pledge

We are committed to providing a welcoming and inclusive environment for all contributors. By participating in this project, you agree to:

- Be respectful and inclusive
- Welcome newcomers and help them learn
- Focus on what's best for the community
- Show empathy towards other community members
- Accept constructive criticism gracefully
- Use welcoming and inclusive language

### Unacceptable Behavior

- Harassment, discrimination, or inappropriate comments
- Personal attacks or trolling
- Public or private harassment
- Publishing private information without permission
- Other unprofessional conduct

## 🚀 Getting Started

### Prerequisites

- Python 3.13+ (or 3.8+ minimum)
- Git
- pip or conda
- Basic knowledge of Flask, SQLAlchemy, and web development

### Fork and Clone

1. **Fork the repository**
   - Click the "Fork" button on GitHub
   - This creates your own copy of the project

2. **Clone your fork**
   ```bash
   git clone https://github.com/YOUR_USERNAME/Strata_Handbook.git
   cd Strata_Handbook
   ```

3. **Add upstream remote**
   ```bash
   git remote add upstream https://github.com/BobBow99/Strata_Handbook.git
   ```

## 🔧 Development Setup

### 1. Create Development Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-flask black flake8 mypy
```

### 2. Initialize Database

```bash
# Create admin user
python create_admin.py

# Verify installation
python app.py
```

### 3. Verify Setup

1. Open browser to `http://localhost:5001`
2. Login with `BobAdmin` / `HappyDEV2025!`
3. Test basic functionality

## 🔄 Contributing Process

### 1. Choose an Issue

- Look for issues labeled `good first issue` for beginners
- Check `help wanted` for areas needing assistance
- Create a new issue if you have a feature request

### 2. Create Feature Branch

```bash
# Update main branch
git checkout main
git pull upstream main

# Create feature branch
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-description
```

### 3. Make Changes

- Write clean, readable code
- Follow coding standards (see below)
- Add tests for new functionality
- Update documentation as needed

### 4. Test Your Changes

```bash
# Run tests
python -m pytest

# Run linting
flake8 app.py
black --check app.py

# Type checking
mypy app.py
```

### 5. Commit Changes

```bash
# Stage changes
git add .

# Commit with descriptive message
git commit -m "Add feature: brief description

- Detailed explanation of changes
- Reference issue number if applicable
- Breaking changes if any"
```

### 6. Push and Create PR

```bash
# Push to your fork
git push origin feature/your-feature-name

# Create Pull Request on GitHub
```

## 📝 Coding Standards

### Python Style

Follow [PEP 8](https://pep8.org/) style guidelines:

```python
# Good
def create_contact(name: str, email: str = None) -> Contact:
    """Create a new contact with the given name and email.
    
    Args:
        name: The contact's full name
        email: Optional email address
        
    Returns:
        Contact: The created contact object
        
    Raises:
        ValueError: If name is empty
    """
    if not name.strip():
        raise ValueError("Name cannot be empty")
    
    contact = Contact(name=name, email=email)
    db.session.add(contact)
    db.session.commit()
    return contact

# Bad
def create_contact(name,email=None):
    if not name:
        raise ValueError("Name required")
    c=Contact(name=name,email=email)
    db.session.add(c)
    db.session.commit()
    return c
```

### Naming Conventions

- **Variables**: `snake_case` (e.g., `user_name`, `contact_list`)
- **Functions**: `snake_case` (e.g., `get_contact_by_id`)
- **Classes**: `PascalCase` (e.g., `ContactManager`)
- **Constants**: `UPPER_SNAKE_CASE` (e.g., `MAX_CONTACTS`)
- **Files**: `snake_case.py` (e.g., `contact_manager.py`)

### Documentation

#### Docstrings
Use Google-style docstrings:

```python
def process_contact_import(file_path: str, validate: bool = True) -> List[Contact]:
    """Process and import contacts from a file.
    
    Args:
        file_path: Path to the import file
        validate: Whether to validate data before import
        
    Returns:
        List of created Contact objects
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValidationError: If validation fails
    """
    pass
```

#### Comments
```python
# Good: Explain why, not what
# Check for duplicate contacts to prevent data inconsistency
if existing_contact:
    return existing_contact

# Bad: Obvious comments
# Add contact to database
db.session.add(contact)
```

### Error Handling

```python
# Good: Specific error handling
try:
    contact = Contact.query.get(contact_id)
    if not contact:
        raise ValueError(f"Contact with ID {contact_id} not found")
    return contact
except SQLAlchemyError as e:
    logger.error(f"Database error retrieving contact {contact_id}: {e}")
    raise

# Bad: Generic error handling
try:
    contact = Contact.query.get(contact_id)
    return contact
except:
    pass
```

## 🧪 Testing Guidelines

### Test Structure

```python
# tests/test_contacts.py
import pytest
from app import app, db, Contact
from flask import url_for

class TestContactManagement:
    """Test contact management functionality."""
    
    @pytest.fixture
    def client(self):
        """Create test client."""
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        
        with app.test_client() as client:
            with app.app_context():
                db.create_all()
                yield client
                db.drop_all()
    
    def test_create_contact_success(self, client):
        """Test successful contact creation."""
        response = client.post('/add_contact', data={
            'name': 'John Doe',
            'email': 'john@example.com',
            'contact_type': 'business'
        })
        
        assert response.status_code == 302  # Redirect after success
        assert Contact.query.filter_by(name='John Doe').first() is not None
    
    def test_create_contact_validation_error(self, client):
        """Test contact creation with validation error."""
        response = client.post('/add_contact', data={
            'name': '',  # Empty name should fail
            'email': 'john@example.com',
            'contact_type': 'business'
        })
        
        assert b'Name is required' in response.data
```

### Test Categories

- **Unit Tests**: Test individual functions/methods
- **Integration Tests**: Test component interactions
- **API Tests**: Test HTTP endpoints
- **UI Tests**: Test user interface (optional)

### Running Tests

```bash
# Run all tests
python -m pytest

# Run specific test file
python -m pytest tests/test_contacts.py

# Run with coverage
python -m pytest --cov=app

# Run with verbose output
python -m pytest -v
```

## 📚 Documentation

### Code Documentation

- Add docstrings to all public functions and classes
- Include type hints for better code clarity
- Update README.md for significant changes
- Document API changes in API_DOCUMENTATION.md

### Commit Messages

Use conventional commit format:

```
type(scope): brief description

Detailed explanation of changes
- Bullet point for specific changes
- Reference issue numbers

BREAKING CHANGE: description of breaking changes
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes
- `refactor`: Code refactoring
- `test`: Test additions/changes
- `chore`: Maintenance tasks

**Examples**:
```
feat(contacts): add bulk import functionality

- Add CSV/Excel import support
- Implement duplicate detection
- Add import preview page
- Closes #123

BREAKING CHANGE: Contact model now requires contact_type field
```

## 🐛 Issue Reporting

### Before Creating an Issue

1. **Search existing issues** to avoid duplicates
2. **Check documentation** for solutions
3. **Test with latest version**

### Issue Template

```markdown
**Describe the bug**
A clear description of what the bug is.

**To Reproduce**
Steps to reproduce the behavior:
1. Go to '...'
2. Click on '....'
3. Scroll down to '....'
4. See error

**Expected behavior**
What you expected to happen.

**Screenshots**
If applicable, add screenshots.

**Environment:**
- OS: [e.g. Windows 10]
- Python version: [e.g. 3.13.0]
- Browser: [e.g. Chrome 91]

**Additional context**
Any other context about the problem.
```

### Feature Requests

```markdown
**Feature description**
Clear description of the feature.

**Use case**
Why is this feature needed?

**Proposed solution**
How should this feature work?

**Alternatives considered**
Other solutions you've considered.

**Additional context**
Any other context or screenshots.
```

## 🔄 Pull Request Process

### Before Submitting

- [ ] Code follows style guidelines
- [ ] Tests pass locally
- [ ] Documentation updated
- [ ] No merge conflicts
- [ ] Commit messages are clear

### PR Template

```markdown
## Description
Brief description of changes.

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No new warnings

## Related Issues
Closes #123
```

### Review Process

1. **Automated checks** must pass
2. **Code review** by maintainers
3. **Testing** on different environments
4. **Approval** from at least one maintainer

## 🏷️ Labels

We use labels to categorize issues and PRs:

- `bug`: Something isn't working
- `enhancement`: New feature or request
- `documentation`: Documentation improvements
- `good first issue`: Good for newcomers
- `help wanted`: Extra attention needed
- `priority: high`: High priority
- `priority: low`: Low priority
- `status: in progress`: Currently being worked on
- `status: blocked`: Blocked by something else

## 🎯 Development Focus Areas

### High Priority
- Security improvements
- Performance optimization
- Bug fixes
- Documentation updates

### Medium Priority
- New features
- UI/UX improvements
- Code refactoring
- Test coverage

### Low Priority
- Nice-to-have features
- Code style improvements
- Minor optimizations

## 📞 Getting Help

### Community Support

- **GitHub Discussions**: For questions and general discussion
- **GitHub Issues**: For bug reports and feature requests
- **Email**: Contact maintainers directly

### Development Resources

- [Flask Documentation](https://flask.palletsprojects.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Python Style Guide](https://pep8.org/)
- [Git Best Practices](https://git-scm.com/book)

## 🏆 Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes
- GitHub contributors page

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

**Thank you for contributing to Avondale Strata Portal!** 🎉

**Last Updated**: September 2025  
**Maintainer**: [BobBow99](https://github.com/BobBow99)
