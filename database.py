import sqlite3

def init_db():
    """Initialize database with tables"""
    conn = sqlite3.connect('students.db')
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
    
    # Insert default admin
    import hashlib
    hashed = hashlib.sha256('admin123'.encode()).hexdigest()
    try:
        cursor.execute(
            "INSERT INTO admin (username, password) VALUES (?, ?)",
            ('admin', hashed)
        )
    except:
        pass
    
    conn.commit()
    conn.close()
    print("Database initialized!")

if __name__ == '__main__':
    init_db()