# Scorer AI - Academic Intelligence & Education Portal

A Flask + SQLite prototype for a Web Development × Integrated AI academic management and scoring system.

## Features

- Home, Courses and Contact pages
- Student, Teacher and Admin login
- Student academic dashboard
- Attendance, assignments and exam performance
- AI-style academic risk analysis
- Weak-subject detection
- Personalized recommendations
- Teacher class performance view
- Admin analytics dashboard
- SQLite demo database

## Demo accounts

Student:
- Email: student@demo.com
- Password: student123

Teacher:
- Email: teacher@demo.com
- Password: teacher123

Admin:
- Email: admin@demo.com
- Password: admin123

## Run in VS Code

1. Open this folder in VS Code.
2. Open Terminal.
3. Create a virtual environment:
   `python -m venv venv`
4. Activate it on Windows:
   `venv\Scripts\activate`
5. Install:
   `pip install -r requirements.txt`
6. Run:
   `python app.py`
7. Open:
   `http://127.0.0.1:5000`

The database is created automatically on first run.

## Important

The AI module in this prototype is a transparent rule-based academic intelligence engine. It is intentionally lightweight so the project can run locally without external AI APIs. It can later be replaced by a trained scikit-learn model or an LLM service.
