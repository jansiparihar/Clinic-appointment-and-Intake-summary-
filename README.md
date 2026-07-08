# Clinic Appointment & Intake Summary System

An automated, premium clinic administration system designed to simplify scheduling and medical intake processing. The system uses AI (with a built-in local fallback engine) to parse patient symptoms, past history, allergies, and current medications to build a structured administrative summary, detect missing intake details, and generate patient follow-up email drafts.

---

## 1. Problem Statement & Real-World Impact
Clinics face substantial administrative overhead during patient check-ins. Front-desk staff must gather medical details, while doctors spend initial consultation minutes extracting details like symptom onset, allergies, or current drug dosages. This process is time-consuming and prone to missing critical information.

**This solution solves this workflow problem by:**
1. Allowing patients to book slots online and fill out a comprehensive medical intake form from home.
2. Generating a structured, administrative summary of the intake data for clinic staff and doctors.
3. Automatically flagging missing information (e.g. incomplete medication dosages, unclear allergy triggers, missing timeline of symptoms).
4. Generating automated follow-up communication drafts to request missing data.
5. Imposing a strict safety guardrail: **The system does not diagnose or suggest treatments**, preserving the doctor's diagnostic authority.

---

## 2. Recommended Tools & Technologies
- **Backend Framework:** Flask (Python 3)
- **Database Engine:** SQLite (Relational, with Foreign Key enforcement)
- **AI Integration:** Google Gemini API (REST interface) with a local rule-based NLP fallback engine
- **Styling & UI:** Vanilla CSS (Glassmorphism design system, responsive grid layouts, and stepper animations)
- **Unit Testing:** Python `unittest` framework

---

## 3. Project Workflow & Architecture

### System Flow
```mermaid
flowchart TD
    A[Patient enters details & intake] --> B[Flask Web Server]
    B --> C[AI Module / Fallback]
    C --> D[Database: clinic.db]
    D --> E[Clinic Staff Dashboard]
    E --> F[Follow-up Mail / Review Completed]
```

### Database Schema
- **`patients`:** Stores unique patient data indexed by phone number (ID, Name, Age, Gender, Phone).
- **`appointments`:** Tracks schedules linked to patients (ID, Patient ID, Date, Doctor, Status).
- **`intake_forms`:** Stores symptoms, history, allergies, medications, AI summaries, and flagged missing details.
- **`followups`:** Logs draft follow-up communications and dispatch status.

---

## 4. AI & Innovation Component
The system employs an AI Intake Analyzer inside [`ai.py`](file:///Users/jansiparihar/clinic_appointment_system/ai.py).
- **Gemini API Model:** Uses `gemini-2.5-flash` to parse inputs into a structured JSON string.
- **Local Fallback Engine:** If no `GEMINI_API_KEY` is present, a python rule-based NLP script evaluates inputs, detects missing details (e.g., searches for duration terms like "days" or "weeks", reaction details in allergies, or dosage metrics in current medications), and designs corresponding email templates.
- **Strict Clinical Guardrails:** System instructions explicitly restrict the AI from suggesting treatments or assigning diagnoses.

---

## 5. How to Run the Project

### Prerequisites
- Python 3.8+ installed.

### Setup and Running
1. **Navigate to the directory:**
   ```bash
   cd /Users/jansiparihar/clinic_appointment_system
   ```

2. **Activate the virtual environment:**
   ```bash
   source venv/bin/activate
   ```

3. **Install dependencies:** (Make sure requirements are updated)
   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize & Seed the Database:**
   Prepopulate the SQLite database with 40+ realistic records and export CSV datasets:
   ```bash
   python generate_starter_data.py
   ```
   *(This will create `data/patients.csv`, `data/appointments.csv`, `data/intake_forms.csv`, and `data/followups.csv`)*.

5. **Set the Gemini API Key (Optional):**
   ```bash
   export GEMINI_API_KEY="your_api_key_here"
   ```
   *(If not set, the app will run with the intelligent local NLP fallback engine).*

6. **Launch the Flask server:**
   ```bash
   python app.py
   ```

7. **Access the application:**
   - Home Page: Open `http://127.0.0.1:5000/`
   - Patient Booking: Navigate to `http://127.0.0.1:5000/appointment`
   - Staff Dashboard: Navigate to `http://127.0.0.1:5000/dashboard`

---

## 6. How to Run Tests
Execute the unit and integration test suite:
```bash
python test_app.py
```
*(Tests cover schema creation, route returns, API status endpoints, and fallback logic evaluations).*

---

## 7. Results & Insights
- Seeding generates **40 unique patient appointments** matching general clinical scenarios.
- The UI leverages a light slate-blue clinical aesthetic, utilizing responsive columns, glass cards, and status markers.
- Evaluated NLP parses symptoms and medications accurately, highlighting lack of dosage/frequency details instantly on form confirmations and detail view screens.

---

## 8. Limitations & Future Improvements
### Current Limitations
- Communication drafts are mock dispatches and do not integrate an SMTP server.
- SQLite is ideal for development but not suitable for multi-threaded distributed operations.
- Direct PDF report generation is not yet supported.

### Future Enhancements
- Integrate Twilio/SendGrid to automate email and SMS reminders.
- Support PDF generation of intake summaries.
- Implement User Authentication/Role Management for Doctors and Desk Staff.

---

## 9. Team Members
Jansi Parihar(344)
Chandrika(429)
Ankit Ola(431)
Vinayak(410)
Sarth Jain(434)
