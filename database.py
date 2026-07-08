import sqlite3

def create_database():
    conn = sqlite3.connect("clinic.db")
    cursor = conn.cursor()

    # Enable Foreign Key support in SQLite
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Patients Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER NOT NULL,
        gender TEXT NOT NULL,
        phone TEXT UNIQUE NOT NULL
    )
    """)

    # 2. Appointments Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        appointment_date TEXT NOT NULL,
        doctor TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Pending Review',
        FOREIGN KEY (patient_id) REFERENCES patients(id) ON DELETE CASCADE
    )
    """)

    # 3. Intake Forms Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS intake_forms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        appointment_id INTEGER UNIQUE NOT NULL,
        symptoms TEXT NOT NULL,
        medical_history TEXT,
        allergies TEXT,
        current_medications TEXT,
        ai_summary TEXT,
        missing_fields TEXT,
        follow_up_draft TEXT,
        FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE
    )
    """)

    # 4. Follow-ups Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS followups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        appointment_id INTEGER UNIQUE NOT NULL,
        draft_email TEXT NOT NULL,
        sent_status TEXT NOT NULL DEFAULT 'Draft',
        FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE CASCADE
    )
    """)

    conn.commit()
    conn.close()
    print("Database and Tables Created Successfully!")

if __name__ == "__main__":
    create_database()