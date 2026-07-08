# pyrefly: ignore [missing-import
from flask import Flask, render_template, request, jsonify
import sqlite3
import json
import ai

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect("clinic.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/appointment")
def appointment():
    return render_template("appointment.html")

@app.route("/success", methods=["POST"])
def success():
    # 1. Retrieve personal and booking details
    name = request.form.get("name", "").strip()
    age_str = request.form.get("age", "0").strip()
    age = int(age_str) if age_str.isdigit() else 0
    gender = request.form.get("gender", "Other").strip()
    phone = request.form.get("phone", "").strip()
    date = request.form.get("date", "").strip()
    time_slot = request.form.get("time", "").strip()
    doctor = request.form.get("doctor", "").strip()
    appointment_datetime = f"{date} {time_slot}" if time_slot else date

    # 2. Retrieve medical intake details
    symptoms = request.form.get("symptoms", "").strip()
    history = request.form.get("history", "").strip() or "None"
    allergies = request.form.get("allergies", "").strip() or "None"
    medications = request.form.get("medications", "").strip() or "None"

    # 3. Analyze intake details using AI module
    analysis = ai.analyze_intake(symptoms, history, allergies, medications)
    ai_summary = analysis["summary"]
    missing_fields = analysis["missing_fields"]
    follow_up_draft = analysis["follow_up_draft"]

    # 4. Save details to database
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Check if patient exists by phone number
        cursor.execute("SELECT id FROM patients WHERE phone = ?", (phone,))
        patient_row = cursor.fetchone()

        if patient_row:
            patient_id = patient_row["id"]
            # Update info in case details changed
            cursor.execute(
                "UPDATE patients SET name = ?, age = ?, gender = ? WHERE id = ?",
                (name, age, gender, patient_id)
            )
        else:
            cursor.execute(
                "INSERT INTO patients (name, age, gender, phone) VALUES (?, ?, ?, ?)",
                (name, age, gender, phone)
            )
            patient_id = cursor.lastrowid

        # Insert appointment
        cursor.execute(
            "INSERT INTO appointments (patient_id, appointment_date, doctor, status) VALUES (?, ?, ?, ?)",
            (patient_id, appointment_datetime, doctor, "Pending Review")
        )
        appointment_id = cursor.lastrowid

        # Insert intake form details
        cursor.execute(
            """
            INSERT INTO intake_forms 
            (appointment_id, symptoms, medical_history, allergies, current_medications, ai_summary, missing_fields, follow_up_draft)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                appointment_id,
                symptoms,
                history,
                allergies,
                medications,
                ai_summary,
                json.dumps(missing_fields),
                follow_up_draft
            )
        )

        # Insert follow-up email draft
        cursor.execute(
            "INSERT INTO followups (appointment_id, draft_email, sent_status) VALUES (?, ?, ?)",
            (appointment_id, follow_up_draft, "Draft")
        )

        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Database insertion failed: {e}")
        return "An error occurred while saving your appointment. Please try again.", 500
    finally:
        conn.close()

    # Format time_slot for display (e.g. "15:30" -> "3:30 PM")
    display_time = time_slot
    try:
        from datetime import datetime
        dt = datetime.strptime(time_slot, "%H:%M")
        display_time = dt.strftime("%I:%M %p").lstrip('0')
    except Exception:
        pass

    return render_template(
        "success.html",
        name=name,
        age=age,
        gender=gender,
        phone=phone,
        date=date,
        time_slot=display_time,
        doctor=doctor,
        symptoms=symptoms,
        history=history,
        allergies=allergies,
        medications=medications,
        ai_summary=ai_summary,
        missing_fields=missing_fields
    )

@app.route("/dashboard")
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Query all appointments with patient and intake details
    cursor.execute("""
        SELECT 
            a.id as appointment_id,
            a.appointment_date,
            a.doctor,
            a.status,
            p.name as patient_name,
            p.phone as patient_phone,
            i.symptoms,
            i.ai_summary,
            i.missing_fields
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        LEFT JOIN intake_forms i ON a.id = i.appointment_id
        ORDER BY a.appointment_date DESC
    """)
    appointments_rows = cursor.fetchall()
    
    # Process rows for template (convert missing_fields JSON string to list)
    appointments = []
    total_count = 0
    pending_count = 0
    high_priority_count = 0
    completed_count = 0

    for row in appointments_rows:
        missing_list = []
        try:
            missing_list = json.loads(row["missing_fields"]) if row["missing_fields"] else []
        except Exception:
            pass

        app_data = {
            "id": row["appointment_id"],
            "date": row["appointment_date"],
            "doctor": row["doctor"],
            "status": row["status"],
            "patient_name": row["patient_name"],
            "patient_phone": row["patient_phone"],
            "symptoms": row["symptoms"],
            "ai_summary": row["ai_summary"],
            "missing_fields": missing_list,
            "has_missing": len(missing_list) > 0
        }
        appointments.append(app_data)
        
        # Calculate statistics
        total_count += 1
        if row["status"] == "Pending Review":
            pending_count += 1
        if row["status"] == "Completed":
            completed_count += 1
        if len(missing_list) > 0:
            high_priority_count += 1

    stats = {
        "total": total_count,
        "pending": pending_count,
        "high_priority": high_priority_count,
        "completed": completed_count
    }

    conn.close()
    return render_template("dashboard.html", appointments=appointments, stats=stats)

# AJAX API to fetch full details of a specific appointment
@app.route("/api/appointment/<int:app_id>")
def api_appointment_details(app_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            a.id as appointment_id,
            a.appointment_date,
            a.doctor,
            a.status,
            p.name as patient_name,
            p.age as patient_age,
            p.gender as patient_gender,
            p.phone as patient_phone,
            i.symptoms,
            i.medical_history,
            i.allergies,
            i.current_medications,
            i.ai_summary,
            i.missing_fields,
            f.draft_email,
            f.sent_status
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        LEFT JOIN intake_forms i ON a.id = i.appointment_id
        LEFT JOIN followups f ON a.id = f.appointment_id
        WHERE a.id = ?
    """, (app_id,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return jsonify({"error": "Appointment not found"}), 404
        
    missing_list = []
    try:
        missing_list = json.loads(row["missing_fields"]) if row["missing_fields"] else []
    except Exception:
        pass
        
    details = {
        "id": row["appointment_id"],
        "date": row["appointment_date"],
        "doctor": row["doctor"],
        "status": row["status"],
        "patient_name": row["patient_name"],
        "patient_age": row["patient_age"],
        "patient_gender": row["patient_gender"],
        "patient_phone": row["patient_phone"],
        "symptoms": row["symptoms"],
        "medical_history": row["medical_history"],
        "allergies": row["allergies"],
        "current_medications": row["current_medications"],
        "ai_summary": row["ai_summary"],
        "missing_fields": missing_list,
        "draft_email": row["draft_email"],
        "sent_status": row["sent_status"]
    }
    
    return jsonify(details)

# AJAX API to update appointment status
@app.route("/api/appointment/<int:app_id>/status", methods=["POST"])
def api_update_status(app_id):
    data = request.get_json()
    new_status = data.get("status")
    
    if not new_status:
        return jsonify({"error": "Status is required"}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE appointments SET status = ? WHERE id = ?", (new_status, app_id))
        conn.commit()
        success_flag = cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        success_flag = False
        print(f"Failed to update appointment status: {e}")
    finally:
        conn.close()
        
    if success_flag:
        return jsonify({"success": True})
    else:
        return jsonify({"error": "Failed to update status"}), 500

# AJAX API to mark follow-up email as sent
@app.route("/api/followup/<int:app_id>/send", methods=["POST"])
def api_send_followup(app_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("UPDATE followups SET sent_status = 'Sent' WHERE appointment_id = ?", (app_id,))
        conn.commit()
        success_flag = cursor.rowcount > 0
    except Exception as e:
        conn.rollback()
        success_flag = False
        print(f"Failed to send follow-up: {e}")
    finally:
        conn.close()
        
    if success_flag:
        return jsonify({"success": True})
    else:
        return jsonify({"error": "Failed to send follow-up"}), 500

# API: Get 30-minute slot availability for a doctor on a given date
@app.route("/api/slots")
def api_slots():
    from datetime import datetime
    doctor = request.args.get("doctor", "").strip()
    date_str = request.args.get("date", "").strip()

    if not doctor or not date_str:
        return jsonify({"error": "doctor and date parameters are required"}), 400

    # Validate date
    try:
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400

    # Clinic is closed on weekends
    if date_obj.weekday() >= 5:  # 5=Saturday, 6=Sunday
        return jsonify({"slots": [], "clinic_closed": True,
                        "reason": "Clinic is closed on weekends (Sat & Sun)."})

    # Generate all 30-minute slots: 10:00 to 16:30 inclusive (14 slots)
    all_slots = []
    h, m = 10, 0
    while (h, m) < (17, 0):
        all_slots.append(f"{h:02d}:{m:02d}")
        m += 30
        if m >= 60:
            m -= 60
            h += 1

    # Fetch bookings for this doctor + date (exclude Cancelled)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.appointment_date, a.status, p.name AS patient_name
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        WHERE a.doctor = ? AND a.appointment_date LIKE ?
          AND a.status != 'Cancelled'
    """, (doctor, f"{date_str}%"))
    bookings = cursor.fetchall()
    conn.close()

    # Build a map of { "HH:MM": booking_info }
    booked_map = {}
    for row in bookings:
        appt_dt = row["appointment_date"]
        if " " in appt_dt:
            time_part = appt_dt.split(" ")[1][:5]  # extract HH:MM
        else:
            time_part = None  # date-only legacy record — no specific slot

        if time_part and time_part in all_slots:
            booked_map[time_part] = {
                "appointment_id": row["id"],
                "patient_name": row["patient_name"],
                "appt_status": row["status"]
            }

    # Build final slot list
    result = []
    for slot in all_slots:
        if slot in booked_map:
            info = booked_map[slot]
            result.append({
                "time": slot,
                "status": "booked",
                "patient": info["patient_name"],
                "appointment_id": info["appointment_id"],
                "appt_status": info["appt_status"]
            })
        else:
            result.append({"time": slot, "status": "free"})

    return jsonify({"slots": result, "clinic_closed": False})


if __name__ == "__main__":
    app.run(debug=True, port=8000)