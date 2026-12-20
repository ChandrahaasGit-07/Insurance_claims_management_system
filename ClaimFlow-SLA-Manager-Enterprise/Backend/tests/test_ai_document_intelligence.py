from app.ai.document_intelligence import classify_document, extract_fields, validate_claim


def test_hospital_bill_classification_uses_local_ai():
    result = classify_document(
        """
        APOLLOCARE MULTISPECIALITY HOSPITAL
        FINAL HOSPITAL MEDICAL BILL
        Bill Number ACMH/2026/0930/01742
        Patient Name Priya Sharma
        Admission Date 26-Sep-2026
        Discharge Date 30-Sep-2026
        Net Bill Amount 118,860.00
        Insurance Claim Amount 88,860.00
        """
    )
    assert result["document_type"] == "HOSPITAL_BILL"
    assert result["method"] == "TF-IDF similarity + keyword scoring"
    assert 50.0 <= result["confidence"] <= 97.0


def test_data_extraction_uses_local_patterns():
    result = extract_fields(
        """
        APOLLOCARE MULTISPECIALITY HOSPITAL
        FINAL HOSPITAL MEDICAL BILL
        Bill Number ACMH/2026/0930/01742
        Patient Name: Priya Sharma
        Admission Date: 26-Sep-2026
        Discharge Date: 30-Sep-2026
        Treatment Date: 27-Sep-2026
        Net Bill Amount: ₹118,860.00
        Insurance Claim Amount: ₹88,860.00
        Diagnosis: Acute calculous cholecystitis
        Treatment Type: Laparoscopic cholecystectomy
        Treating Doctor: Dr. Rohan Mehta
        """
    )
    assert result["patient_name"] == "Priya Sharma"
    assert result["hospital_name"] == "APOLLOCARE MULTISPECIALITY HOSPITAL"
    assert result["admission_date"] == "2026-09-26"
    assert result["discharge_date"] == "2026-09-30"
    assert result["treatment_date"] == "2026-09-27"
    assert result["bill_number"] == "ACMH/2026/0930/01742"
    assert result["bill_amount"] == 118860.0
    assert result["insurance_claim_amount"] == 88860.0
    assert result["treatment_procedure"] == "Laparoscopic cholecystectomy"


def test_claim_document_match():
    result = validate_claim(
        {
            "hospital_name": "APOLLOCARE MULTISPECIALTY HOSPITAL",
            "treatment_date": "2026-09-27",
            "insurance_claim_amount": 88860,
        },
        {
            "hospital_name": "APOLLOCARE MULTISPECIALTY HOSPITAL",
            "treatment_date": "2026-09-27",
            "claim_amount": 88860,
        },
    )
    assert result["status"] == "MATCH"
    assert result["human_review_required"] is False


def test_claim_document_amount_mismatch():
    result = validate_claim(
        {
            "hospital_name": "APOLLOCARE MULTISPECIALITY HOSPITAL",
            "treatment_date": "2026-09-27",
            "insurance_claim_amount": 88860,
        },
        {
            "hospital_name": "APOLLOCARE MULTISPECIALITY HOSPITAL",
            "treatment_date": "2026-09-27",
            "claim_amount": 100000,
        },
    )
    assert result["status"] == "MISMATCH"
    assert result["human_review_required"] is True
