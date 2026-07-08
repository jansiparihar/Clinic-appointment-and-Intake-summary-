# Project Report: Clinic Appointment and Intake Summary System

**Track:** Software Development & AI (SDAI)  
**Domain:** Healthcare Administration & Workflow Optimization  
**Author:** Individual Project Submission  

---

## 1. Executive Summary
The **Clinic Appointment and Intake Summary System** is an end-to-end web application that optimizes patient scheduling and clinical intake processing. By allowing patients to schedule slots and submit medical details online, the application automatically builds administrative summaries, highlights missing clinical data points, and designs patient follow-up communication templates.

This report documents the workflow design, database schemas, AI summarization models, test execution outcomes, and safety guardrails deployed in this system.

---

## 2. Problem Description & User Persona 

### The Challenge
Clinic administrators and doctors spend a significant portion of their consultation and check-in time extracting primary details (e.g. chronic medications, drug dosages, allergy reactions, and symptom duration). If this information is incomplete or recorded inaccurately, it delays triage and can compromise care delivery.

### System Users
1. **Patients:** Individuals who schedule appointments and complete intake forms from their home devices.
2. **Clinic Desk Staff:** Administrators who review schedules, verify intake summaries, request missing details, and update booking states.
3. **Doctors / Clinicians:** Healthcare providers who access summarized intake templates to prepare for consultations before the patient enters the examination room.

---

## 3. System Architecture & Workflows
The pipeline is designed to decouple user views, data models, and the parsing engine:

```mermaid
flowchart LR
    A[Patient View] -->|Form Input| B[Flask Server]
    B -->|Check / Save| C[(SQLite DB)]
    B -->|Parse Content| D[AI Module]
    D -->|REST request| E[Gemini API]
    D -->|Local Fallback| F[Regex & Keyword Rule Engine]
    E & F -->|JSON details| B
    B -->|Populate Stats & Details| G[Staff Dashboard]
```

### Flow Sequence
1. **Intake Capture:** The patient inputs booking slots and answers intake questions (Symptoms, History, Allergies, Medications) via a 3-step form wizard.
2. **Synchronous Analysis:** The backend invokes the AI module. The analyzer contacts Gemini's REST API using JSON payloads. If the API is offline or the environment lacks keys, the python rule-based NLP analyzer is triggered.
3. **Data Storage:** Normalized details (Patients, Appointments, Intake Forms, Follow-ups) are committed inside `clinic.db`.
4. **Staff Review:** Front-desk staff search, filter, and load appointments on the Staff Dashboard using AJAX. They can update status states, copy pre-filled follow-up drafts, or dispatch reminders.

---

## 4. Database Schema
The database uses a normalized SQLite configuration to prevent redundancy and maintain data integrity:

| Table | Columns | Purpose |
| :--- | :--- | :--- |
| **`patients`** | `id` (PK), `name`, `age`, `gender`, `phone` (Unique) | Stores persistent patient demographics. |
| **`appointments`** | `id` (PK), `patient_id` (FK), `appointment_date`, `doctor`, `status` | Registers booking slots and administrative status. |
| **`intake_forms`** | `id` (PK), `appointment_id` (FK, Unique), `symptoms`, `medical_history`, `allergies`, `current_medications`, `ai_summary`, `missing_fields`, `follow_up_draft` | Stores the raw intake text and the generated AI parsing outputs. |
| **`followups`** | `id` (PK), `appointment_id` (FK, Unique), `draft_email`, `sent_status` | Manages follow-up communications. |

---

## 5. AI Module & Fallback Design
The analyzer in `ai.py` utilizes a strict system instruction prompt to query `gemini-2.5-flash`:

```json
{
    "summary": "A concise paragraph summarizing symptoms, history, allergies, and current medications.",
    "missing_fields": [
        "A list of items that are missing or require clarification (e.g. onset/duration of symptoms, specific allergy reactions, dosage/frequencies)."
    ],
    "follow_up_draft": "A polite, professional email draft requesting missing details."
}
```

### Local NLP Fallback Rules
To make the application fully functional offline or without API keys, a local rules parser was written in Python:
- **Duration Check:** Scans symptoms for keywords like `days`, `weeks`, `since`, `onset`, `yesterday`. If none exist, flags: *"Onset or duration of symptoms is not specified (e.g., how many days/weeks it has been occurring)."*
- **Allergy Check:** If an allergy is declared but lacks reaction keywords (`rash`, `swelling`, `breathing`), flags: *"Specific reaction details for allergy are not described (e.g., rash, swelling)."*
- **Medication Check:** If medications are listed without weight or frequency symbols (`mg`, `tablet`, `daily`, `once`), flags: *"Dosage or frequency for medication is not specified (e.g., 50mg daily)."*

---

## 6. Verification Results
The test suite in `test_app.py` validated the entire pipeline. The results are summarized below:

- **Total Tests Run:** 4
- **Failure Count:** 0
- **Execution Duration:** 0.079 seconds
- **Pass Rate:** 100%

### Test Scenarios
1. **Schema Check:** Verified that all four relational tables (`patients`, `appointments`, `intake_forms`, `followups`) exist in the database with correct primary and foreign key constraints.
2. **AI Fallback Test:** Inserted incomplete intake data and verified that the local parser generated warnings for missing duration, allergy reaction, and drug dosages.
3. **Route Coverage:** Checked that the main routes (`/`, `/appointment`, and `/dashboard`) respond with HTTP 200 codes.
4. **E2E Transaction Flow:** Simulated booking a patient, inserting it into the database, loading the detail API, updating the status state, and marking follow-up dispatches.

---

## 7. Responsible AI Guardrails & Limitations

### Safety Guardrails
Healthcare systems must maintain strict boundaries. In this application, safety is enforced in two ways:
1. **AI Instruction Guardrails:** The system prompt instructs the model: *"You MUST NOT diagnose the patient or suggest any treatment. Keep your focus entirely administrative and operational."*
2. **UI Visual Warnings:** Persistent banners are displayed on patient success pages and the clinician dashboard stating: *"Automated summaries are purely administrative. Under no circumstances should they be interpreted as clinical diagnoses or treatment recipes."*

### Limitations
- The system generates email templates but does not contain an active SMTP server to mail them automatically.
- Database records are stored in local SQLite format, requiring migration to a server-side engine (such as PostgreSQL) for scaled multi-clinician workspaces.
