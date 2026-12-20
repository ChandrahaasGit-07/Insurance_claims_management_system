REQUIRED = [
    ("HOSPITAL_BILL", "bill.pdf"),
    ("DISCHARGE_SUMMARY", "discharge.pdf"),
    ("MEDICAL_REPORT", "report.pdf"),
]


def create_draft(client, headers, payload):
    response = client.post("/api/v1/claims", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()["claim_id"]


def test_upload_validate_and_submit(client, headers, draft_payload):
    claim_id = create_draft(client, headers, draft_payload)
    for document_type, filename in REQUIRED:
        response = client.post(
            f"/api/v1/claims/{claim_id}/documents",
            headers=headers,
            data={"document_type": document_type},
            files={"file": (filename, b"%PDF-1.4 demo", "application/pdf")},
        )
        assert response.status_code == 201, response.text

    validation = client.post(f"/api/v1/claims/{claim_id}/validate", headers=headers)
    assert validation.status_code == 200
    assert validation.json()["ready_for_submission"] is True

    submitted = client.post(f"/api/v1/claims/{claim_id}/submit", headers=headers)
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["status"] == "SUBMITTED"
    assert submitted.json()["assigned_officer_id"] == "USR-OFFICER-001"


def test_submit_without_documents_is_blocked(client, headers, draft_payload):
    claim_id = create_draft(client, headers, draft_payload)
    response = client.post(f"/api/v1/claims/{claim_id}/submit", headers=headers)
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "CLAIM_VALIDATION_FAILED"
