# LearnBridge – SDG 4: Quality Education

A beginner-friendly full-stack learning resource and progress tracking web application built with Python Flask and SQLite. It includes student registration/login, subject and topic browsing, resources, quizzes, saved quiz attempts, topic completion, and an administrator page for adding content.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (optional but recommended):
   - Windows: `py -m venv venv` then `venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Start: `python app.py`
6. Open `http://127.0.0.1:5000`

The SQLite database is created automatically on first run.

## Demo accounts
- Admin: `admin@learnbridge.local` / `Admin@123`
- Student: `student@example.com` / `Student@123`

Change the Flask secret key and demo passwords before any public deployment. Demo credentials are for local evaluation only.

## Features
- Student registration and secure password hashing
- Login/logout and role-based admin access
- Subject and topic library
- Learning resource links
- Topic completion tracking
- Multiple-choice quizzes with score calculation
- Recent quiz results on dashboard
- Admin forms to add subjects, topics, resources and questions

## GitHub upload
Create a new repository in your own GitHub account (for example, `learnbridge-sdg4`). Upload the contents of this folder. Then copy the repository URL into your capstone PDF. A public repository URL cannot be created on your behalf without access to your GitHub account.

## Suggested evidence screenshots for final submission
Capture real screenshots from your running application:
1. Home page
2. Student registration/login
3. Student dashboard
4. Subject and topic page
5. Learning resources page
6. Quiz page and result
7. Admin content management page

## Project alignment
UN Sustainable Development Goal 4 – Quality Education. The project supports access to organised supplementary learning resources and self-paced practice.
