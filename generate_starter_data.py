import os
import sqlite3
import csv
import random
import json
from datetime import datetime, timedelta

# All valid 30-minute time slots (Mon-Fri, 10:00 AM – 4:30 PM)
TIME_SLOTS = [
    "10:00", "10:30", "11:00", "11:30", "12:00", "12:30",
    "13:00", "13:30", "14:00", "14:30", "15:00", "15:30", "16:00", "16:30"
]

def random_weekday(base_date, max_days=30):
    """Return a random weekday date within max_days of base_date."""
    for _ in range(200):
        d = base_date + timedelta(days=random.randint(0, max_days))
        if d.weekday() < 5:  # Monday=0 ... Friday=4
            return d
    return base_date
import database
import ai

# Sample names, schedules, and medical scenarios to synthesize 40 realistic records
first_names = [
    "Aarav", "Aanya", "Aditya", "Ananya", "Amit", "Diya", "Kabir", "Neha", "Rohan", "Priya",
    "John", "Sarah", "Michael", "Emily", "David", "Jessica", "James", "Ashley", "Robert", "Linda",
    "William", "Elizabeth", "Joseph", "Barbara", "Thomas", "Susan", "Charles", "Jessica", "Daniel", "Karen",
    "Matthew", "Nancy", "Anthony", "Lisa", "Mark", "Betty", "Donald", "Sandra", "Steven", "Donna"
]

last_names = [
    "Sharma", "Mehta", "Patel", "Singh", "Joshi", "Verma", "Sen", "Nair", "Rao", "Gupta",
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson",
    "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White",
    "Lopez", "Lee", "Gonzalez", "Harris", "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen"
]

doctors = [
    "Dr. Anil Sharma – General Physician",
    "Dr. Priya Nair – General Physician",
    "Dr. Rajesh Mehta – Cardiologist",
    "Dr. Sunita Kapoor – Cardiologist",
    "Dr. Harpreet Singh – Orthopedic Surgeon",
    "Dr. Kavita Joshi – Orthopedic Surgeon",
    "Dr. Sneha Patel – Dermatologist",
    "Dr. Vikram Rao – Neurologist",
    "Dr. Meena Iyer – Pediatrician",
    "Dr. Arjun Verma – Dentist"
]

statuses = ["Pending Review", "Confirmed", "Completed", "Cancelled"]

scenarios = [
    {
        "symptoms": "Persistent dry cough and mild fever of 100.2F for the past 5 days. Sore throat is getting worse.",
        "history": "Hypertension, mild childhood asthma.",
        "allergies": "Penicillin (causes severe skin rashes)",
        "medications": "Lisinopril 10mg daily",
        "doctor": "Dr. Anil Sharma – General Physician"
    },
    {
        "symptoms": "Red itchy patches on the elbows and behind knees since last week. Flaking and dry skin.",
        "history": "Childhood eczema, seasonal allergies.",
        "allergies": "Peanuts (anaphylaxis reaction)",
        "medications": "Over-the-counter hydrocortisone cream occasionally",
        "doctor": "Dr. Sneha Patel – Dermatologist"
    },
    {
        "symptoms": "Mild shortness of breath and chest pressure when climbing stairs. Settles after 5 minutes of rest.",
        "history": "Type 2 Diabetes, high cholesterol.",
        "allergies": "None",
        "medications": "Metformin 500mg twice daily, Atorvastatin 20mg at night",
        "doctor": "Dr. Rajesh Mehta – Cardiologist"
    },
    {
        "symptoms": "Severe pain and swelling in the left knee after twisting it while running. Unstable to walk on.",
        "history": "Torn meniscus in right knee 3 years ago.",
        "allergies": "Aspirin (induces stomach upset)",
        "medications": "None",
        "doctor": "Dr. Harpreet Singh – Orthopedic Surgeon"
    },
    {
        "symptoms": "Frequent migraines over the last 3 weeks, occurring 3-4 times a week. Throbbing pain behind left eye.",
        "history": "Migraines since teenage years.",
        "allergies": "Sulfa drugs",
        "medications": "Ibuprofen 400mg as needed for headaches",
        "doctor": "Dr. Priya Nair – General Physician"
    },
    {
        "symptoms": "New mole appearing on the upper back. It has irregular borders and has grown in size over two months.",
        "history": "No major history, family history of skin cancer (uncle).",
        "allergies": "Adhesive tape (rash)",
        "medications": "None",
        "doctor": "Dr. Sneha Patel – Dermatologist"
    },
    {
        "symptoms": "Palpitations and irregular heartbeats. Feels like my heart skips a beat. Occurs mostly at night.",
        "history": "Anxiety disorder.",
        "allergies": "None",
        "medications": "Sertraline 50mg daily",
        "doctor": "Dr. Sunita Kapoor – Cardiologist"
    },
    {
        "symptoms": "Chronic lower back pain for 6 months. Radiates down to right buttock. Worse after sitting for long.",
        "history": "Sedentary job, lumbar strain in 2021.",
        "allergies": "None",
        "medications": "Acetaminophen 500mg occasionally",
        "doctor": "Dr. Kavita Joshi – Orthopedic Surgeon"
    },
    {
        "symptoms": "Stomach burning sensation after eating, accompanied by occasional acid reflux and nausea.",
        "history": "GERD diagnosed in 2024.",
        "allergies": "Latex",
        "medications": "Omeprazole 20mg daily",
        "doctor": "Dr. Vikram Rao – Neurologist"
    },
    {
        "symptoms": "Acne flare-up on cheeks and jawline for the past 3 months. Not responding to OTC washes.",
        "history": "Polycystic Ovary Syndrome (PCOS).",
        "allergies": "None",
        "medications": "Spironolactone 50mg daily",
        "doctor": "Dr. Meena Iyer – Pediatrician"
    }
]

def generate_records():
    # Remove the existing database to clean out old schemas
    if os.path.exists("clinic.db"):
        os.remove("clinic.db")
        print("Removed existing clinic.db to update schema.")
        
    # Ensure tables exist
    database.create_database()
    
    conn = sqlite3.connect("clinic.db")
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Reset tables to prevent duplicates
    cursor.execute("DELETE FROM followups")
    cursor.execute("DELETE FROM intake_forms")
    cursor.execute("DELETE FROM appointments")
    cursor.execute("DELETE FROM patients")
    conn.commit()

    print("Generating starter records...")
    
    random.seed(42)  # For reproducible records

    start_date = datetime.now() - timedelta(days=15)

    for i in range(1, 41):
        # 1. Patient details
        first = random.choice(first_names)
        last = random.choice(last_names)
        name = f"{first} {last}"
        age = random.randint(18, 78)
        gender = random.choice(["Male", "Female", "Other"])
        phone = f"+91-{random.randint(70000, 99999)}-{random.randint(10000, 99999)}"
        
        # Check uniqueness of phone
        cursor.execute("SELECT id FROM patients WHERE phone=?", (phone,))
        if cursor.fetchone():
            phone = f"+91-{random.randint(70000, 99999)}-{random.randint(10000, 99999)}"

        cursor.execute(
            "INSERT INTO patients (name, age, gender, phone) VALUES (?, ?, ?, ?)",
            (name, age, gender, phone)
        )
        patient_id = cursor.lastrowid

        # 2. Appointment details
        scenario = random.choice(scenarios)
        doctor = scenario["doctor"]
        status = random.choice(statuses)
        # Pick a random weekday and a random 30-minute slot
        weekday_date = random_weekday(start_date, max_days=30)
        time_slot = random.choice(TIME_SLOTS)
        app_date = weekday_date.strftime(f"%Y-%m-%d {time_slot}")

        cursor.execute(
            "INSERT INTO appointments (patient_id, appointment_date, doctor, status) VALUES (?, ?, ?, ?)",
            (patient_id, app_date, doctor, status)
        )
        app_id = cursor.lastrowid

        # 3. Intake Form details
        # Add some random missing info to make local parser missing flags realistic
        symptoms = scenario["symptoms"]
        if random.random() < 0.3:  # 30% chance to omit duration details to test missing flags
            symptoms = symptoms.split("for the past")[0].split("since")[0].split("over")[0].strip()

        history = scenario["history"]
        if random.random() < 0.2:
            history = "None"

        allergies = scenario["allergies"]
        if random.random() < 0.4:
            allergies = "None"

        meds = scenario["medications"]
        if random.random() < 0.3:
            meds = "None"
        elif random.random() < 0.2:  # Omit dosage to trigger missing dosage flags
            meds = meds.split("10mg")[0].split("500mg")[0].split("50mg")[0].split("400mg")[0].strip()

        # Run analysis (will run in fallback local mode since GEMINI_API_KEY is not in shell environment)
        analysis = ai.analyze_intake(symptoms, history, allergies, meds)

        cursor.execute(
            """
            INSERT INTO intake_forms 
            (appointment_id, symptoms, medical_history, allergies, current_medications, ai_summary, missing_fields, follow_up_draft)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                app_id,
                symptoms,
                history,
                allergies,
                meds,
                analysis["summary"],
                json.dumps(analysis["missing_fields"]),
                analysis["follow_up_draft"]
            )
        )

        # 4. Follow-up Details
        # Set status to 'Sent' if the appointment is Completed/Confirmed and there are no missing fields
        sent_status = "Draft"
        if not analysis["missing_fields"] and status in ["Confirmed", "Completed"]:
            sent_status = "Sent"
        elif status == "Completed" and random.random() < 0.5:
            sent_status = "Sent"

        cursor.execute(
            "INSERT INTO followups (appointment_id, draft_email, sent_status) VALUES (?, ?, ?)",
            (app_id, analysis["follow_up_draft"], sent_status)
        )

    conn.commit()
    conn.close()
    print("Database seeding completed.")

    # Create data/ folder if it doesn't exist
    os.makedirs("data", exist_ok=True)

    # Export to CSVs
    export_to_csv("patients", "data/patients.csv")
    export_to_csv("appointments", "data/appointments.csv")
    export_to_csv("intake_forms", "data/intake_forms.csv")
    export_to_csv("followups", "data/followups.csv")

def export_to_csv(table_name, csv_path):
    conn = sqlite3.connect("clinic.db")
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM {table_name}")
    
    rows = cursor.fetchall()
    column_names = [description[0] for description in cursor.description]
    
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(column_names)
        writer.writerows(rows)
        
    conn.close()
    print(f"Exported table '{table_name}' to {csv_path}")

if __name__ == "__main__":
    generate_records()
