import os
import json
import urllib.request
import urllib.error

def analyze_intake_local(symptoms, history, allergies, medications):
    """
    Fallback parser using rules to extract summaries, missing fields, and email drafts.
    """
    missing = []
    
    # 1. Evaluate Symptoms
    symptoms = (symptoms or "").strip()
    if not symptoms:
        missing.append("Main symptoms or reason for visit are completely missing.")
        symptom_summary = "No symptoms provided."
    else:
        # Check for duration details (e.g. 3 days, since yesterday, for a week)
        duration_keywords = ["day", "week", "month", "hour", "year", "since", "ago", "yesterday", "onset", "started"]
        has_duration = any(kw in symptoms.lower() for kw in duration_keywords)
        if not has_duration:
            missing.append("Onset or duration of symptoms is not specified (e.g., how many days/weeks it has been occurring).")
        
        # Check for severity details (e.g. severe, mild, pain scale, sharp, dull)
        severity_keywords = ["severe", "mild", "moderate", "sharp", "dull", "throbbing", "pain scale", "intense", "bad"]
        has_severity = any(kw in symptoms.lower() for kw in severity_keywords)
        if not has_severity:
            missing.append("Severity or specific description of the pain/discomfort is missing (e.g. sharp, mild, constant).")
            
        symptom_summary = symptoms

    # 2. Evaluate Allergies
    allergies = (allergies or "").strip()
    allergies_lower = allergies.lower()
    no_allergy_terms = ["no", "none", "n/a", "nil", "no known allergies", "no allergies", "neg", "negative"]
    
    if not allergies or any(term == allergies_lower for term in no_allergy_terms):
        allergy_summary = "No known allergies."
    else:
        # If they specified an allergy, check if they described the reaction
        reaction_keywords = ["rash", "hives", "breathing", "swelling", "anaphylaxis", "itching", "sneeze", "vomit", "nausea"]
        has_reaction = any(kw in allergies_lower for kw in reaction_keywords)
        if not has_reaction:
            missing.append(f"Specific reaction details for allergy '{allergies}' are not described (e.g., rash, swelling).")
        allergy_summary = f"Allergic to: {allergies}."

    # 3. Evaluate Medications
    medications = (medications or "").strip()
    meds_lower = medications.lower()
    no_meds_terms = ["no", "none", "n/a", "nil", "no medications", "no meds", "nothing"]
    
    if not medications or any(term == meds_lower for term in no_meds_terms):
        med_summary = "Not currently taking any medications."
    else:
        # Check if dosage or frequency is mentioned (e.g. mg, mcg, pill, daily, times)
        dosage_keywords = ["mg", "g", "tablet", "pill", "daily", "once", "twice", "times", "morning", "night", "pm", "am", "capsule", "ml"]
        has_dosage = any(kw in meds_lower for kw in dosage_keywords)
        if not has_dosage:
            missing.append(f"Dosage or frequency for medication '{medications}' is not specified (e.g., 50mg daily).")
        med_summary = f"Current medications: {medications}."

    # 4. Evaluate Medical History
    history = (history or "").strip()
    history_lower = history.lower()
    no_history_terms = ["no", "none", "n/a", "nil", "healthy", "no history"]
    
    if not history or any(term == history_lower for term in no_history_terms):
        history_summary = "No significant past medical history reported."
    else:
        history_summary = history

    # Build final summary paragraph
    summary_parts = [
        f"Patient reports symptoms: {symptom_summary}.",
        f"Past Medical History: {history_summary}.",
        allergy_summary,
        med_summary
    ]
    summary = " ".join(summary_parts)

    # Draft Email
    if missing:
        missing_bullet_points = "\n".join([f"- Please provide details on: {item}" for item in missing])
        email_draft = f"""Subject: Pre-Visit Information Needed for Your Appointment

Dear Patient,

Thank you for booking an appointment with us.

To help your doctor prepare for your visit, could you please provide the following additional details:

{missing_bullet_points}

You can reply directly to this email or call our front desk to update your intake record.

Best regards,
Clinic Intake Team"""
    else:
        email_draft = """Subject: Appointment Intake Completed

Dear Patient,

Thank you for booking an appointment with us. We have received your medical intake form, and all details look complete.

No further actions are required. Please arrive 15 minutes prior to your slot.

Best regards,
Clinic Intake Team"""

    return {
        "summary": summary,
        "missing_fields": missing,
        "follow_up_draft": email_draft
    }

def analyze_intake(symptoms, history, allergies, medications):
    """
    Analyzes patient intake details. Uses Gemini API (REST) if GEMINI_API_KEY is configured,
    otherwise falls back to rule-based analysis.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return analyze_intake_local(symptoms, history, allergies, medications)

    # Clean strings
    symptoms = symptoms or "None"
    history = history or "None"
    allergies = allergies or "None"
    medications = medications or "None"

    # Define system instructions and user prompt
    prompt = f"""
    You are an AI Intake Summarization Assistant for a medical clinic.
    Your job is to summarize patient intake information for clinic staff and flag missing details.
    
    GUARDRAIL: You MUST NOT diagnose the patient or suggest any treatment. Keep your focus entirely administrative and operational.
    
    Input patient details:
    - Symptoms / Reason for Visit: {symptoms}
    - Past Medical History: {history}
    - Allergies: {allergies}
    - Current Medications: {medications}
    
    Analyze the input and return a JSON object with EXACTLY the following structure:
    {{
        "summary": "A concise paragraph summarizing the reported symptoms, medical history, allergies, and current medications.",
        "missing_fields": [
            "A list of items that are missing or require clarification. For example: 'Specific reaction details for allergy (e.g. rash, hives)', 'Dosage and frequency of medication', 'Onset or duration of symptoms'. If no information is missing, return an empty list."
        ],
        "follow_up_draft": "A polite, professional email draft to the patient requesting the items in the 'missing_fields' list, or a confirmation email if nothing is missing."
    }}
    
    Ensure your response is valid JSON only. Do not wrap in markdown ```json or include any text outside the JSON.
    """

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    body = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2
        }
    }

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            res_data = response.read().decode("utf-8")
            res_json = json.loads(res_data)
            
            # Extract content text
            text_response = res_json['candidates'][0]['content']['parts'][0]['text']
            # Clean up the output string to ensure it's loaded as JSON
            cleaned_text = text_response.strip()
            if cleaned_text.startswith("```json"):
                cleaned_text = cleaned_text[7:]
            if cleaned_text.endswith("```"):
                cleaned_text = cleaned_text[:-3]
            cleaned_text = cleaned_text.strip()
            
            return json.loads(cleaned_text)
            
    except Exception as e:
        print(f"Gemini API request failed or timed out: {e}. Falling back to local rules engine.")
        return analyze_intake_local(symptoms, history, allergies, medications)
