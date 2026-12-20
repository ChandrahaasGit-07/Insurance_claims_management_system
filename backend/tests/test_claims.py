def test_create_and_list_draft(client, headers, draft_payload):
    created = client.post("/api/v1/claims", headers=headers, json=draft_payload)
    assert created.status_code == 201, created.text
    claim_id = created.json()["claim_id"]
    assert created.json()["status"] == "DRAFT"

    listed = client.get("/api/v1/claims", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["claim_id"] == claim_id


def test_future_date_is_blocked(client, headers, draft_payload):
    draft_payload["treatment_date"] = "2099-01-01"
    response = client.post("/api/v1/claims", headers=headers, json=draft_payload)
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "FUTURE_TREATMENT_DATE"
