# 🚀 Installation Guide

This guide provides detailed installation instructions for the Avondale Strata Portal on different operating systems and deployment scenarios.

## 📋 Prerequisites

### System Requirements
- **Python 3.13+** (recommended) or Python 3.8+
- **pip** (Python package manager)
- **Git** (for cloning the repository)
- **4GB RAM** minimum (8GB recommended)
- **1GB free disk space**

### Supported Operating Systems
- ✅ Windows 10/11
- ✅ macOS 10.15+
- ✅ Linux (Ubuntu 18.04+, CentOS 7+, Debian 9+)

## 🖥️ Windows Installation

### Method 1: Using Python from python.org

1. **Download Python**
   - Go to [python.org](https://python.org/downloads/)
   - Download Python 3.13+ for Windows
   - **Important**: Check "Add Python to PATH" during installation

2. **Verify Installation**
   ```cmd
   python --version
   pip --version
   ```

3. **Clone the Repository**
   ```cmd
   git clone https://github.com/BobBow99/Strata_Handbook.git
   cd Strata_Handbook
   ```

4. **Create Virtual Environment**
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```

5. **Install Dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

6. **Initialize Database**
   ```cmd
   python create_admin.py
   ```

7. **Run the Application**
   ```cmd
   python app.py
   ```

### Method 2: Using Anaconda

1. **Install Anaconda**
   - Download from [anaconda.com](https://anaconda.com/download)
   - Install with default settings

2. **Create Environment**
   ```cmd
   conda create -n strata python=3.13
   conda activate strata
   ```

3. **Install Dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

4. **Run Application**
   ```cmd
   python app.py
   ```

## 🍎 macOS Installation

### Method 1: Using Homebrew (Recommended)

1. **Install Homebrew**
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```

2. **Install Python**
   ```bash
   brew install python@3.13
   ```

3. **Clone and Setup**
   ```bash
   git clone https://github.com/BobBow99/Strata_Handbook.git
   cd Strata_Handbook
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python create_admin.py
   python app.py
   ```

### Method 2: Using Python.org

1. **Download Python**
   - Go to [python.org](https://python.org/downloads/)
   - Download Python 3.13+ for macOS

2. **Follow steps 3-7** from Windows Method 1

## 🐧 Linux Installation

### Ubuntu/Debian

1. **Update System**
   ```bash
   sudo apt update
   sudo apt upgrade
   ```

2. **Install Python and Dependencies**
   ```bash
   sudo apt install python3.13 python3.13-venv python3-pip git
   ```

3. **Clone and Setup**
   ```bash
   git clone https://github.com/BobBow99/Strata_Handbook.git
   cd Strata_Handbook
   python3.13 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python create_admin.py
   python app.py
   ```

### CentOS/RHEL

1. **Install Python**
   ```bash
   sudo yum install python3.13 python3-pip git
   ```

2. **Follow steps 3-7** from Ubuntu installation

## 🐳 Docker Installation

### Using Docker Compose (Recommended)

1. **Create docker-compose.yml**
   ```yaml
   version: '3.8'
   services:
     strata-portal:
       build: .
       ports:
         - "5000:5000"
       environment:
         - FLASK_ENV=production
         - SECRET_KEY=your-secret-key-here
       volumes:
         - ./data:/app/data
   ```

2. **Create Dockerfile**
   ```dockerfile
   FROM python:3.13-slim
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install -r requirements.txt
   COPY . .
   EXPOSE 5000
   CMD ["python", "app.py"]
   ```

3. **Run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

### Using Docker Directly

1. **Build Image**
   ```bash
   docker build -t strata-portal .
   ```

2. **Run Container**
   ```bash
   docker run -p 5000:5000 -e SECRET_KEY=your-secret-key strata-portal
   ```

## ☁️ Cloud Deployment

### Heroku

1. **Install Heroku CLI**
   ```bash
   # Windows
   winget install Heroku.HerokuCLI
   
   # macOS
   brew install heroku/brew/heroku
   
   # Linux
   curl https://cli-assets.heroku.com/install.sh | sh
   ```

2. **Create Heroku App**
   ```bash
   heroku create your-strata-portal
   ```

3. **Set Environment Variables**
   ```bash
   heroku config:set SECRET_KEY=your-secret-key
   heroku config:set DATABASE_URL=postgresql://...
   ```

4. **Deploy**
   ```bash
   git push heroku main
   ```

### DigitalOcean App Platform

1. **Connect GitHub Repository**
2. **Set Environment Variables**
3. **Configure Build Settings**
4. **Deploy**

### AWS Elastic Beanstalk

1. **Install EB CLI**
   ```bash
   pip install awsebcli
   ```

2. **Initialize Application**
   ```bash
   eb init
   eb create production
   ```

3. **Deploy**
   ```bash
   eb deploy
   ```

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Required
SECRET_KEY=your-super-secret-key-here

# Database
DATABASE_URL=sqlite:///avondale_strata.db

# Email (Optional)
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_USE_TLS=True

# Application Settings
FLASK_ENV=development
DEBUG=True
```

### Database Configuration

#### SQLite (Default)
```python
SQLALCHEMY_DATABASE_URI = 'sqlite:///avondale_strata.db'
```

#### PostgreSQL
```python
SQLALCHEMY_DATABASE_URI = 'postgresql://user:password@localhost/strata_db'
```

#### MySQL
```python
SQLALCHEMY_DATABASE_URI = 'mysql://user:password@localhost/strata_db'
```

## 🚀 Production Setup

### Security Checklist

- [ ] Change default SECRET_KEY
- [ ] Use HTTPS in production
- [ ] Set secure session cookies
- [ ] Configure proper database permissions
- [ ] Set up regular backups
- [ ] Enable logging
- [ ] Configure firewall rules

### Performance Optimization

1. **Use Production WSGI Server**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

2. **Configure Reverse Proxy (Nginx)**
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

3. **Enable SSL with Let's Encrypt**
   ```bash
   sudo apt install certbot python3-certbot-nginx
   sudo certbot --nginx -d your-domain.com
   ```

## 🔍 Troubleshooting

### Common Issues

#### Python Not Found
```bash
# Windows
python --version
# If not found, reinstall Python with "Add to PATH" checked

# macOS/Linux
python3 --version
# If not found, install Python 3.13+
```

#### Permission Denied
```bash
# Linux/macOS
sudo chmod +x create_admin.py
python3 create_admin.py
```

#### Port Already in Use
```bash
# Find process using port 5000
lsof -i :5000
# Kill process
kill -9 <PID>
```

#### Database Errors
```bash
# Delete database and recreate
rm avondale_strata.db
python create_admin.py
```

#### Import Errors
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Getting Help

1. **Check Logs**
   ```bash
   # Application logs
   tail -f app.log
   
   # System logs
   journalctl -u your-service-name
   ```

2. **Debug Mode**
   ```python
   # In app.py, set debug=True
   app.run(debug=True, port=5001)
   ```

3. **Community Support**
   - GitHub Issues: [Create an issue](https://github.com/BobBow99/Strata_Handbook/issues)
   - Documentation: Check README.md and PROJECT_INFO.md

## ✅ Verification

After installation, verify everything works:

1. **Access Application**
   - Open browser to `http://localhost:5001`
   - Should see login page

2. **Test Login**
   - Username: `BobAdmin`
   - Password: `HappyDEV2025!`

3. **Test Features**
   - Add a contact
   - Create maintenance request
   - Test import/export

4. **Check Database**
   - Verify `avondale_strata.db` exists
   - Check tables are created

## 📞 Support

If you encounter issues:

1. **Check this guide** for common solutions
2. **Search GitHub Issues** for similar problems
3. **Create a new issue** with detailed information
4. **Include system information**:
   - Operating System
   - Python version
   - Error messages
   - Steps to reproduce

---

**Installation Status**: ✅ Tested on Windows, macOS, and Linux  
**Last Updated**: September 2025  
**Maintainer**: [BobBow99](https://github.com/BobBow99)
