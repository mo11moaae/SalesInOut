# Sales Management Application

## Overview
A Flask-based sales management web application imported from GitHub. The app provides:
- Sales and purchase data management per store and item
- User authentication with role-based access (SuperAdmin, Purchase User, Sales User, Viewer)
- Dashboard with sales summaries and per-salesman statistics
- SQLite database for local data storage

## Recent Changes
- **2025-09-22**: Imported GitHub repository and configured for Replit environment
- Updated Flask app to use port 5000 (from 8080) for Replit compatibility
- Moved application files to root directory structure
- Installed Python 3.11 and Flask dependencies via uv package manager

## Project Architecture
- **Backend**: Flask (Python)
- **Database**: SQLite3 (file-based, auto-initializes)
- **Frontend**: Jinja2 templates with basic HTML/CSS
- **Main Entry**: `app.py` - Flask application with all routes and database logic
- **Templates**: HTML files in `/templates/` directory for UI rendering

## Default Access
- **Username**: admin
- **Password**: admin123
- **Role**: superadmin

## User Preferences
- Maintain existing Indonesian language interface and functionality
- Keep simple HTML/CSS styling approach
- Preserve role-based access control system