# Deployment Guide - Student Management System

## 🚀 Deployment Instructions

### Prerequisites
- Python 3.8+
- Server/Hosting account
- Domain name (optional)

---

## 🌐 Deployment Options

### Option 1: Heroku (Easiest, Free Tier Available)

#### Step 1: Prepare for Heroku
```bash
# Create Procfile
echo "web: gunicorn app:create_app()" > Procfile

# Create runtime.txt
echo "python-3.10.12" > runtime.txt
```

#### Step 2: Update requirements.txt
Add gunicorn:
```
gunicorn==21.2.0
```

#### Step 3: Update app.py for Production
```python
if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app = create_app()
    app.run(host='0.0.0.0', port=port, debug=False)
```

#### Step 4: Deploy to Heroku
```bash
# Install Heroku CLI
# https://devcenter.heroku.com/articles/heroku-cli

# Login to Heroku
heroku login

# Create app
heroku create your-app-name

# Set environment variables
heroku config:set SECRET_KEY='your-secure-key'
heroku config:set FLASK_ENV='production'

# Deploy
git push heroku main

# Initialize database
heroku run python init_db.py

# View logs
heroku logs --tail
```

---

### Option 2: PythonAnywhere (Recommended for Beginners)

#### Step 1: Create Account
- Go to pythonanywheredotcom
- Sign up for free account
- Verify email

#### Step 2: Upload Code
- Use Web Tab
- Upload your StudentManagementSystem folder
- Or use Git integration

#### Step 3: Create Web App
1. Click "Web" tab
2. Click "Add a new web app"
3. Select Python 3.10
4. Select Flask
5. Choose a domain

#### Step 4: Configure Virtual Env
```bash
# In PythonAnywhere console
mkvirtualenv --python=/usr/bin/python3.10 mysms
pip install -r requirements.txt
python init_db.py
```

#### Step 5: Update WSGI File
Edit the WSGI configuration file:
```python
import sys
path = '/home/username/StudentManagementSystem'
if path not in sys.path:
    sys.path.append(path)

from app import create_app
app = create_app()
```

#### Step 6: Reload Web App
- Click "Reload" button

---

### Option 3: AWS (Scalable, Production-Grade)

#### Using AWS Elastic Beanstalk

#### Step 1: Prepare Application
```bash
# Install EB CLI
pip install awsebcli

# Create Procfile
echo "web: gunicorn app:create_app()" > Procfile

# Create .ebignore
echo ".git
venv/
*.pyc
.DS_Store" > .ebignore
```

#### Step 2: Initialize EB
```bash
# Initialize Elastic Beanstalk
eb init -p python-3.10 student-management-system --region us-east-1

# Create environment
eb create production

# Deploy
eb deploy

# View logs
eb logs
```

#### Step 3: Configure Environment Variables
```bash
eb setenv SECRET_KEY='your-secure-key'
eb setenv FLASK_ENV='production'
```

---

### Option 4: DigitalOcean (Complete Control)

#### Step 1: Create Droplet
- Create Ubuntu 22.04 LTS droplet
- Connect via SSH

#### Step 2: Install Dependencies
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python and tools
sudo apt install python3-pip python3-venv nginx supervisor -y

# Clone/upload your code
git clone <your-repo> /home/apps/sms
cd /home/apps/sms

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install requirements
pip install -r requirements.txt
pip install gunicorn

# Initialize database
python init_db.py
```

#### Step 3: Create Systemd Service
Create `/etc/systemd/system/sms.service`:
```
[Unit]
Description=Student Management System
After=network.target

[Service]
User=apps
WorkingDirectory=/home/apps/sms
ExecStart=/home/apps/sms/venv/bin/gunicorn \
    --workers 4 \
    --worker-class sync \
    --bind 127.0.0.1:8000 \
    "app:create_app()"

[Install]
WantedBy=multi-user.target
```

#### Step 4: Start Service
```bash
sudo systemctl daemon-reload
sudo systemctl start sms
sudo systemctl enable sms
```

#### Step 5: Configure Nginx
Create `/etc/nginx/sites-available/sms`:
```
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /home/apps/sms/static/;
    }
}
```

#### Step 6: Enable Nginx
```bash
sudo ln -s /etc/nginx/sites-available/sms /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## 🔒 Production Checklist

### Security Settings
- [ ] Change SECRET_KEY to random secure value
- [ ] Set DEBUG = False in app.py
- [ ] Use HTTPS with SSL certificate
- [ ] Set FLASK_ENV = 'production'
- [ ] Configure CORS if needed
- [ ] Set secure cookie flags
- [ ] Enable CSRF protection
- [ ] Configure allowed hosts

### Database
- [ ] Use production database (not SQLite)
- [ ] Set up database backups
- [ ] Enable database encryption
- [ ] Create database user with limited permissions
- [ ] Test database migrations

### Application
- [ ] Set up logging
- [ ] Configure error monitoring (Sentry)
- [ ] Set up alerts
- [ ] Test all features
- [ ] Load test application
- [ ] Document deployment

### Infrastructure
- [ ] Set up firewall
- [ ] Configure CDN for static files
- [ ] Set up monitoring
- [ ] Configure backups
- [ ] Plan disaster recovery

---

## 📝 Production Configuration

### Update app.py
```python
import os

class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///database.db')
    SECRET_KEY = os.getenv('SECRET_KEY', 'change-me')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    SESSION_COOKIE_SECURE = not DEBUG
    SESSION_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours

if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=int(os.getenv('PORT', 5000)),
        debug=False
    )
```

### Environment Variables
Set these on your hosting platform:
```
SECRET_KEY=your-secure-random-key
FLASK_ENV=production
DEBUG=False
DATABASE_URL=your-database-url
```

---

## 🗄️ Database Migration for Production

### PostgreSQL (Recommended for Production)

#### Update requirements.txt
```
psycopg2-binary==2.9.6
```

#### Update DATABASE_URL
```python
DATABASE_URL = 'postgresql://user:password@host:5432/dbname'
```

#### Create Database
```bash
# In your database admin
CREATE DATABASE sms_production;
CREATE USER sms_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE sms_production TO sms_user;
```

---

## 🔄 Continuous Deployment

### GitHub Actions Example
Create `.github/workflows/deploy.yml`:
```yaml
name: Deploy to Heroku

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Deploy to Heroku
        uses: akhileshns/heroku-deploy@v3.12.12
        with:
          heroku_api_key: ${{secrets.HEROKU_API_KEY}}
          heroku_app_name: "your-app-name"
          heroku_email: "your-email@example.com"
```

---

## 📊 Monitoring & Logging

### Enable Application Logging
```python
import logging
from logging.handlers import RotatingFileHandler

if not app.debug:
    if not os.path.exists('logs'):
        os.mkdir('logs')
    
    file_handler = RotatingFileHandler(
        'logs/student_management.log',
        maxBytes=10240000,
        backupCount=10
    )
    
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s '
        '[in %(pathname)s:%(lineno)d]'
    ))
    
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
```

### Error Monitoring (Sentry)
```bash
pip install sentry-sdk

# In app.py
import sentry_sdk
from sentry_sdk.integrations.flask import FlaskIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[FlaskIntegration()],
    traces_sample_rate=1.0
)
```

---

## 🎯 SSL/HTTPS Setup

### Let's Encrypt (Free)
```bash
# On DigitalOcean or VPS
sudo apt install certbot python3-certbot-nginx -y
sudo certbot certonly --nginx -d your-domain.com
sudo certbot renew --dry-run  # Test renewal
```

---

## 🔧 Troubleshooting Deployment

### Issue: 500 Error on Deployment
**Solution**: Check logs for actual error
```bash
# Heroku
heroku logs --tail

# PythonAnywhere
Check error log in Web tab

# DigitalOcean
sudo tail -f /var/log/nginx/error.log
systemctl status sms
```

### Issue: Database Connection Error
**Solution**: Verify DATABASE_URL and credentials
```bash
# Test connection locally first
python -c "from models import db; db.create_all()"
```

### Issue: Static Files Not Serving
**Solution**: Collect static files
```bash
# Create static files directory
mkdir -p static
# For production, use CDN or serve with Nginx
```

---

## 📈 Performance Optimization

### Database Indexing
```python
# In models.py
class User(UserMixin, db.Model):
    email = db.Column(db.String(100), unique=True, index=True)
```

### Caching
```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route('/api/stats')
@cache.cached(timeout=300)
def get_stats():
    return stats_data
```

### Compression
```bash
pip install flask-compress

# In app.py
from flask_compress import Compress
Compress(app)
```

---

## 🚨 Backup Strategy

### Database Backups
```bash
# PostgreSQL
pg_dump sms_production > backup.sql

# Restore
psql sms_production < backup.sql
```

### File Backups
```bash
# Backup uploads
tar -czf uploads_backup.tar.gz static/uploads/
```

### Automated Backups
Use cron for automatic backups:
```bash
0 2 * * * /path/to/backup-script.sh
```

---

## ✅ Post-Deployment Checklist

- [ ] Test login functionality
- [ ] Test student registration
- [ ] Test teacher approvals
- [ ] Test marks entry
- [ ] Test file uploads
- [ ] Verify HTTPS working
- [ ] Check error logging
- [ ] Monitor performance
- [ ] Verify email (if configured)
- [ ] Test mobile responsiveness

---

## 🎓 Deployment Complete!

Your Student Management System is now live and accessible to users!

### Key Reminders:
1. Keep dependencies updated
2. Monitor for errors
3. Regular backups
4. Update SECRET_KEY periodically
5. Check logs regularly
6. Keep Python updated

### Support:
- Check logs for errors
- Review documentation
- Monitor performance metrics
- Scale resources as needed

---

**Congratulations! Your application is now in production! 🚀**
