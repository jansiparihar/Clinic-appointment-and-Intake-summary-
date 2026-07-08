import unittest
import os
import sqlite3
import json
import app
import ai
import database

class ClinicSystemTestCase(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Set up a test database
        cls.test_db_path = "test_clinic.db"
        if os.path.exists(cls.test_db_path):
            os.remove(cls.test_db_path)
            
        # Override app's database connection to use test db
        def get_test_db_connection():
            conn = sqlite3.connect(cls.test_db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
            
        app.get_db_connection = get_test_db_connection
        
        # Override database module's db creation for test setup
        cls.original_connect = sqlite3.connect
        def test_connect(*args, **kwargs):
            return cls.original_connect(cls.test_db_path)
        sqlite3.connect = test_connect
        
        database.create_database()

    @classmethod
    def tearDownClass(cls):
        # Restore connection
        sqlite3.connect = cls.original_connect
        # Remove test database file
        if os.path.exists(cls.test_db_path):
            os.remove(cls.test_db_path)

    def setUp(self):
        self.app_client = app.app.test_client()
        self.app_client.testing = True

        # Clear test database tables before each test
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM followups")
        cursor.execute("DELETE FROM intake_forms")
        cursor.execute("DELETE FROM appointments")
        cursor.execute("DELETE FROM patients")
        conn.commit()
        conn.close()

    def test_database_tables_exist(self):
        """Verify that the required tables were created in the database schema."""
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        self.assertIn("patients", tables)
        self.assertIn("appointments", tables)
        self.assertIn("intake_forms", tables)
        self.assertIn("followups", tables)

    def test_ai_fallback_extraction(self):
        """Test the rule-based local parser in ai.py generates correct summaries, warnings, and emails."""
        # Scenario: Missing allergy reaction, missing medication details, missing duration
        res = ai.analyze_intake_local(
            symptoms="throbbing head pain",
            history="asthma",
            allergies="nuts",
            medications="aspirin"
        )
        
        self.assertIn("Patient reports symptoms: throbbing head pain", res["summary"])
        self.assertIn("Allergic to: nuts.", res["summary"])
        
        # Verify missing fields are correctly flagged
        self.assertTrue(any("duration" in f.lower() or "onset" in f.lower() for f in res["missing_fields"]))
        self.assertTrue(any("reaction" in f.lower() for f in res["missing_fields"]))
        self.assertTrue(any("dosage" in f.lower() or "frequency" in f.lower() for f in res["missing_fields"]))
        
        # Verify email template draft contains the warnings
        self.assertIn("Pre-Visit Information Needed", res["follow_up_draft"])
        self.assertIn("Dear Patient", res["follow_up_draft"])

    def test_routes_status_codes(self):
        """Test standard pages respond with 200 OK status codes."""
        # 1. Home Page
        res = self.app_client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Clinic Appointment & Intake System", res.data)
        
        # 2. Appointment Booking Form
        res = self.app_client.get("/appointment")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Schedule Appointment", res.data)

        # 3. Staff Dashboard
        res = self.app_client.get("/dashboard")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Appointments Review", res.data)

    def test_appointment_booking_and_retrieval_flow(self):
        """Test booking an appointment, checking db entries, and loading API details."""
        # 1. Post details to /success
        form_data = {
            "name": "Alice Green",
            "age": "28",
            "gender": "Female",
            "phone": "+91-99999-11111",
            "date": "2026-07-15",
            "doctor": "Dr. Patel - Dermatologist",
            "symptoms": "Red skin irritation on arms for 3 days",
            "history": "None",
            "allergies": "None",
            "medications": "None"
        }
        
        res = self.app_client.post("/success", data=form_data)
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Appointment Confirmed!", res.data)
        self.assertIn(b"Alice Green", res.data)

        # 2. Verify database insertion
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        
        # Patients
        cursor.execute("SELECT * FROM patients WHERE phone = ?", ("+91-99999-11111",))
        patient = cursor.fetchone()
        self.assertIsNotNone(patient)
        self.assertEqual(patient[1], "Alice Green")
        
        # Appointments
        cursor.execute("SELECT * FROM appointments WHERE patient_id = ?", (patient[0],))
        appointment = cursor.fetchone()
        self.assertIsNotNone(appointment)
        self.assertEqual(appointment[3], "Dr. Patel - Dermatologist")
        self.assertEqual(appointment[4], "Pending Review")
        
        app_id = appointment[0]

        # Intake Forms
        cursor.execute("SELECT * FROM intake_forms WHERE appointment_id = ?", (app_id,))
        intake = cursor.fetchone()
        self.assertIsNotNone(intake)
        self.assertEqual(intake[2], "Red skin irritation on arms for 3 days")
        
        conn.close()

        # 3. Test details API
        api_res = self.app_client.get(f"/api/appointment/{app_id}")
        self.assertEqual(api_res.status_code, 200)
        
        data = json.loads(api_res.data.decode("utf-8"))
        self.assertEqual(data["patient_name"], "Alice Green")
        self.assertEqual(data["status"], "Pending Review")
        self.assertEqual(data["sent_status"], "Draft")

        # 4. Test status update API
        status_res = self.app_client.post(
            f"/api/appointment/{app_id}/status",
            data=json.dumps({"status": "Confirmed"}),
            content_type="application/json"
        )
        self.assertEqual(status_res.status_code, 200)
        
        # Verify db status updated
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM appointments WHERE id = ?", (app_id,))
        self.assertEqual(cursor.fetchone()[0], "Confirmed")
        conn.close()

        # 5. Test send follow-up API
        followup_res = self.app_client.post(f"/api/followup/{app_id}/send")
        self.assertEqual(followup_res.status_code, 200)
        
        # Verify db follow-up sent status
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT sent_status FROM followups WHERE appointment_id = ?", (app_id,))
        self.assertEqual(cursor.fetchone()[0], "Sent")
        conn.close()

if __name__ == "__main__":
    unittest.main()
