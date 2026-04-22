from flask import Flask, render_template, request, redirect, url_for, session, flash
from functools import wraps
import sqlite3
import hashlib
import os

app = Flask(__name__)
app.secret_key = 'your-secret-key-here-change-in-production'

# Database configuration
DATABASE = 'students.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Create admin table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Create student table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            roll_no TEXT NOT NULL,
            email TEXT
        )
    ''')
    
    # Create subject table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subject (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id TEXT UNIQUE NOT NULL,
            subject_name TEXT NOT NULL
        )
    ''')
    
    # Create result table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS result (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            marks REAL NOT NULL,
            total_marks REAL DEFAULT 100,
            grade TEXT,
            percentage REAL,
            FOREIGN KEY (student_id) REFERENCES student(student_id),
            FOREIGN KEY (subject_id) REFERENCES subject(subject_id),
            UNIQUE(student_id, subject_id)
        )
    ''')
    
    # Insert default admin if not exists
    cursor.execute("SELECT * FROM admin WHERE username='admin'")
    if not cursor.fetchone():
        hashed_password = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute(
            "INSERT INTO admin (username, password) VALUES (?, ?)",
            ('admin', hashed_password)
        )
    
    conn.commit()
    conn.close()

# Login decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first!', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Grade calculation function
def calculate_grade(percentage):
    if percentage >= 90:
        return 'A+'
    elif percentage >= 80:
        return 'A'
    elif percentage >= 70:
        return 'B'
    elif percentage >= 60:
        return 'C'
    elif percentage >= 50:
        return 'D'
    else:
        return 'F'

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed = hashlib.sha256(password.encode()).hexdigest()
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM admin WHERE username=? AND password=?",
            (username, hashed)
        )
        admin = cursor.fetchone()
        conn.close()
        
        if admin:
            session['user_id'] = admin['id']
            session['username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    cursor = conn.cursor()
    
    total_students = cursor.execute("SELECT COUNT(*) FROM student").fetchone()[0]
    total_subjects = cursor.execute("SELECT COUNT(*) FROM subject").fetchone()[0]
    total_results = cursor.execute("SELECT COUNT(*) FROM result").fetchone()[0]
    
    conn.close()
    
    return render_template('dashboard.html', 
                         total_students=total_students,
                         total_subjects=total_subjects,
                         total_results=total_results)

@app.route('/students')
@login_required
def students():
    conn = get_db()
    cursor = conn.cursor()
    students = cursor.execute("SELECT * FROM student ORDER BY class_name, roll_no").fetchall()
    conn.close()
    return render_template('students.html', students=students)

@app.route('/add-student', methods=['GET', 'POST'])
@login_required
def add_student():
    if request.method == 'POST':
        student_id = request.form['student_id']
        name = request.form['name']
        class_name = request.form['class_name']
        roll_no = request.form['roll_no']
        email = request.form.get('email', '')
        
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO student (student_id, name, class_name, roll_no, email) VALUES (?, ?, ?, ?, ?)",
                (student_id, name, class_name, roll_no, email)
            )
            conn.commit()
            flash('Student added successfully!', 'success')
            return redirect(url_for('students'))
        except sqlite3.IntegrityError:
            flash('Student ID already exists!', 'danger')
        finally:
            conn.close()
    
    return render_template('add_student.html')

@app.route('/delete-student/<student_id>')
@login_required
def delete_student(student_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM student WHERE student_id=?", (student_id,))
    cursor.execute("DELETE FROM result WHERE student_id=?", (student_id,))
    conn.commit()
    conn.close()
    flash('Student deleted successfully!', 'success')
    return redirect(url_for('students'))

@app.route('/add-result', methods=['GET', 'POST'])
@login_required
def add_result():
    conn = get_db()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        student_id = request.form['student_id']
        subject_id = request.form['subject_id']
        marks = float(request.form['marks'])
        total_marks = float(request.form.get('total_marks', 100))
        
        percentage = (marks / total_marks) * 100
        grade = calculate_grade(percentage)
        
        try:
            cursor.execute(
                """INSERT INTO result (student_id, subject_id, marks, total_marks, grade, percentage) 
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (student_id, subject_id, marks, total_marks, grade, percentage)
            )
            conn.commit()
            flash('Result added successfully!', 'success')
        except sqlite3.IntegrityError:
            flash('Result already exists for this student and subject!', 'danger')
        finally:
            conn.close()
            return redirect(url_for('dashboard'))
    
    students = cursor.execute("SELECT * FROM student").fetchall()
    subjects = cursor.execute("SELECT * FROM subject").fetchall()
    conn.close()
    
    return render_template('add_result.html', students=students, subjects=subjects)

@app.route('/view-result', methods=['GET', 'POST'])
def view_result():
    if request.method == 'POST':
        roll_no = request.form['roll_no']
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Get student
        student = cursor.execute(
            "SELECT * FROM student WHERE roll_no=?", (roll_no,)
        ).fetchone()
        
        if student:
            # Get results
            results = cursor.execute("""
                SELECT r.*, s.subject_name 
                FROM result r 
                JOIN subject s ON r.subject_id = s.subject_id 
                WHERE r.student_id=?
            """, (student['student_id'],)).fetchall()
            
            if results:
                total_obtained = sum(r['marks'] for r in results)
                total_max = sum(r['total_marks'] for r in results)
                percentage = (total_obtained / total_max) * 100
                overall_grade = calculate_grade(percentage)
                
                result_data = {
                    'student': student,
                    'results': results,
                    'total_obtained': total_obtained,
                    'total_max': total_max,
                    'percentage': round(percentage, 2),
                    'overall_grade': overall_grade
                }
                conn.close()
                return render_template('view_result.html', result_data=result_data)
            else:
                flash('No results found for this student!', 'warning')
        else:
            flash('Student not found!', 'danger')
        
        conn.close()
    
    return render_template('view_result.html', result_data=None)

# Initialize database on startup
init_db()

if __name__ == '__main__':
    app.run(debug=True)