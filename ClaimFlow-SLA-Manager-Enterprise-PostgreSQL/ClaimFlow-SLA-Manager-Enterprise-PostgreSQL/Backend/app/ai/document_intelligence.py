"""Lightweight ClaimFlow document intelligence.

OCR is intentionally excluded from this MVP.

Pipeline:
PDF -> local text extraction -> lightweight NLP classification ->
label/regex data extraction -> claim/document + cross-document validation.

No pretrained or downloaded AI models are required. Classification uses a
small TF-IDF similarity model fitted locally from in-code document profiles.
"""
from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

import fitz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

MAX_PDF_PAGES = 50
MAX_TEXT_CHARS = 60_000

# These are small local text profiles, not pretrained weights. The vectorizer
# is fitted when the application imports this module and uses only these
# representative phrases for similarity scoring.
CLASSIFICATION_PROFILES: dict[str, str] = {
    "HOSPITAL_BILL": (
        "hospital bill final hospital medical bill bill number invoice number "
        "net bill amount gross bill amount total bill amount bill amount final "
        "insurance claim amount room charges doctor charges pharmacy charges "
        "patient name admission date discharge date treatment date"
    ),
    "DISCHARGE_SUMMARY": (
        "discharge summary discharge diagnosis discharge instructions date of "
        "discharge patient diagnosis treatment condition follow up hospital discharge"
    ),
    "MEDICAL_REPORT": (
        "medical report clinical findings investigations diagnosis treatment "
        "medical examination laboratory results impression findings patient hospital report"
    ),
    "PRESCRIPTION": (
        "prescription medicines medicine dosage frequency duration tablet capsule "
        "prescribed prescriber doctor instructions medication pharmacy"
    ),
    "PAYMENT_RECEIPT": (
        "payment receipt receipt number payment received transaction id amount "
        "received payment date payment mode authorization receipt"
    ),
    "OTHER": "other document miscellaneous document supporting document",
}

CLASSIFICATION_TERMS: dict[str, tuple[tuple[str, float], ...]] = {
    "HOSPITAL_BILL": (
        ("final hospital medical bill", 4.0),
        ("hospital bill", 3.0),
        ("insurance claim amount", 3.0),
        ("net bill amount", 2.5),
        ("gross bill amount", 2.0),
        ("bill number", 1.8),
        ("room charges", 1.4),
        ("pharmacy charges", 1.4),
    ),
    "DISCHARGE_SUMMARY": (
        ("discharge summary", 4.0),
        ("discharge diagnosis", 3.0),
        ("discharge instructions", 2.5),
        ("date of discharge", 2.0),
        ("follow up", 1.4),
    ),
    "MEDICAL_REPORT": (
        ("medical report", 4.0),
        ("clinical findings", 3.0),
        ("investigations", 2.2),
        ("laboratory results", 2.0),
        ("impression", 1.5),
    ),
    "PRESCRIPTION": (
        ("prescription", 4.0),
        ("medicines", 2.8),
        ("dosage", 2.3),
        ("frequency", 2.0),
        ("prescriber", 1.8),
        ("duration", 1.2),
    ),
    "PAYMENT_RECEIPT": (
        ("payment receipt", 4.0),
        ("receipt number", 3.0),
        ("payment received", 2.8),
        ("transaction id", 2.5),
        ("payment mode", 1.8),
        ("amount received", 1.6),
    ),
}

_DOCUMENT_PROFILE_KEYS = list(CLASSIFICATION_PROFILES.keys())
_CLASSIFICATION_VECTORIZER = TfidfVectorizer(
    lowercase=True,
    ngram_range=(1, 2),
    token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b",
)
_CLASSIFICATION_MATRIX = _CLASSIFICATION_VECTORIZER.fit_transform(
    CLASSIFICATION_PROFILES[key] for key in _DOCUMENT_PROFILE_KEYS
)

DATE_PATTERN = re.compile(
    r"(?:"
    r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"
    r"|\d{1,2}[-\s]+[A-Za-z]{3,9}[-\s]+\d{4}"
    r"|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}"
    r")"
)
AMOUNT_PATTERN = re.compile(
    r"(?:₹|INR\s*|Rs\.?\s*)?\s*([\d,]+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)

FIELD_FALLBACK_LABELS = {
    "patient_name": ("patient name", "patient"),
    "hospital_name": ("hospital name", "hospital"),
    "admission_date": ("admission date", "date of admission"),
    "discharge_date": ("discharge date", "date of discharge"),
    "treatment_date": ("treatment date", "date of treatment", "procedure date"),
    "bill_number": (
        "bill number",
        "bill no",
        "invoice number",
        "invoice no",
        "document reference",
    ),
    "diagnosis": ("diagnosis", "final diagnosis", "discharge diagnosis"),
    "treatment_procedure": (
        "treatment procedure",
        "treatment type",
        "procedure performed",
        "procedure name",
        "procedure",
        "treatment",
    ),
    "treating_doctor": ("treating doctor", "doctor", "consultant", "physician"),
}

AMOUNT_LABELS = {
    "bill_amount": (
        "net bill amount",
        "bill amount (final)",
        "final bill amount",
        "grand bill amount",
        "total bill amount",
        "total amount",
        "interim total",
        "supplementary total",
    ),
    "insurance_claim_amount": (
        "insurance claim amount",
        "claim amount",
        "insurance amount",
    ),
}


def normalize_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _clean_value(value: str) -> str:
    return normalize_spaces(value.strip(" \t\r\n:,-#;•·"))


def _clean_label(line: str) -> str:
    return _clean_value(line).casefold().replace("_", " ")


def normalize_date(value: str | None) -> str | None:
    if not value:
        return None
    value = normalize_spaces(value.strip(" ,"))
    for fmt in (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d/%m/%y",
        "%d-%m-%y",
        "%d-%b-%Y",
        "%d-%B-%Y",
        "%m/%d/%Y",
        "%Y-%m-%d",
        "%d %B %Y",
        "%d %b %Y",
        "%B %d %Y",
        "%b %d %Y",
    ):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return value


def parse_amount(value: str | None) -> float | None:
    if not value:
        return None
    match = AMOUNT_PATTERN.search(value)
    if not match:
        return None
    try:
        return float(Decimal(match.group(1).replace(",", "")))
    except InvalidOperation:
        return None


def extract_pdf_text(file_path: str | Path) -> tuple[str, int]:
    with fitz.open(str(file_path)) as pdf:
        page_count = len(pdf)
        if pdf.needs_pass:
            raise ValueError("Password-protected PDFs are not supported.")
        if page_count > MAX_PDF_PAGES:
            raise ValueError(f"PDF exceeds the {MAX_PDF_PAGES}-page limit.")
        text = "\n".join(page.get_text("text") for page in pdf)

    text = text[:MAX_TEXT_CHARS]
    if not text.strip():
        raise ValueError(
            "No selectable text found in the PDF. OCR is intentionally not included in this implementation."
        )
    return text, page_count


def _keyword_score(text: str, terms: tuple[tuple[str, float], ...]) -> float:
    low = text.casefold().replace("_", " ")
    score = 0.0
    for term, weight in terms:
        if term.casefold() in low:
            score += weight
    return score


def classify_document(text: str) -> dict[str, Any]:
    """Classify using local TF-IDF similarity plus a small keyword-evidence boost."""
    sample = normalize_spaces(text[:20_000])
    query_vector = _CLASSIFICATION_VECTORIZER.transform([sample])
    similarities = cosine_similarity(query_vector, _CLASSIFICATION_MATRIX)[0]

    best_index = int(similarities.argmax())
    best_label = _DOCUMENT_PROFILE_KEYS[best_index]
    best_similarity = float(similarities[best_index])
    second_best = sorted((float(value) for value in similarities), reverse=True)[1] if len(similarities) > 1 else 0.0

    keyword_scores = {
        label: _keyword_score(sample, terms)
        for label, terms in CLASSIFICATION_TERMS.items()
    }
    keyword_winner = max(keyword_scores, key=keyword_scores.get) if keyword_scores else "OTHER"
    keyword_value = keyword_scores.get(keyword_winner, 0.0)

    # Strong explicit document markers can override a weaker similarity result.
    if keyword_winner != "OTHER" and keyword_value >= 4.0:
        best_label = keyword_winner
        best_similarity = max(best_similarity, float(similarities[_DOCUMENT_PROFILE_KEYS.index(best_label)]))

    # Confidence is deliberately described as heuristic, not a calibrated probability.
    separation = max(0.0, best_similarity - second_best)
    evidence_boost = min(12.0, keyword_value * 1.6)
    confidence = 50.0 + (best_similarity * 45.0) + (separation * 30.0) + evidence_boost
    confidence = round(min(97.0, max(50.0, confidence)), 1)

    return {
        "document_type": best_label,
        "confidence": confidence,
        "method": "TF-IDF similarity + keyword scoring",
        "details": {
            "similarity": round(best_similarity, 3),
            "keyword_evidence": round(keyword_value, 1),
            "confidence_note": "Heuristic confidence based on local text similarity and document markers; not a calibrated probability.",
        },
    }


def _find_labeled_value(text: str, labels: tuple[str, ...]) -> str | None:
    """Find label/value pairs on the same line or on the next non-empty line."""
    lines = [normalize_spaces(x) for x in text.splitlines() if normalize_spaces(x)]
    wanted = {_clean_label(label) for label in labels}

    for idx, line in enumerate(lines):
        low = _clean_label(line)
        for label in wanted:
            # Exact label on its own line -> next line is the value.
            if low == label and idx + 1 < len(lines):
                next_value = _clean_value(lines[idx + 1])
                if next_value and _clean_label(next_value) not in wanted:
                    return next_value

            # Same-line forms: Label: value / Label - value / Label # value
            match = re.match(rf"^{re.escape(label)}\s*(?::|-|#)\s*(.+)$", low, re.IGNORECASE)
            if match:
                return _clean_value(line[match.start(1):match.end(1)]) or None

            # Support a value immediately after the label with tabular spacing.
            pattern = rf"^{re.escape(label)}\s+(.+)$"
            match = re.match(pattern, low, re.IGNORECASE)
            if match and label not in {"patient", "hospital", "doctor", "procedure", "treatment"}:
                return _clean_value(line[match.start(1):match.end(1)]) or None

    return None


def _extract_date_fallback(text: str, labels: tuple[str, ...]) -> str | None:
    value = _find_labeled_value(text, labels)
    if not value:
        return None
    match = DATE_PATTERN.search(value)
    return normalize_date(match.group(0) if match else value)


def _find_amount(text: str, labels: tuple[str, ...]) -> float | None:
    lines = [normalize_spaces(x) for x in text.splitlines() if normalize_spaces(x)]
    wanted = {_clean_label(label) for label in labels}

    for idx, line in enumerate(lines):
        low = _clean_label(line)
        for label in wanted:
            if low == label and idx + 1 < len(lines):
                amount = parse_amount(lines[idx + 1])
                if amount is not None:
                    return amount

            match = re.match(rf"^{re.escape(label)}\s*(?::|-)?\s*(.+)$", low, re.IGNORECASE)
            if match:
                amount = parse_amount(match.group(1))
                if amount is not None:
                    return amount

    return None


def _find_hospital_from_header(text: str) -> str | None:
    lines = [normalize_spaces(x) for x in text.splitlines() if normalize_spaces(x)]
    for line in lines[:8]:
        if re.search(r"\b(hospital|clinic|medical centre|medical center)\b", line, re.I) and not re.search(
            r"\b(bill|report|summary|prescription|receipt)\b", line, re.I
        ):
            return line
    return None


def extract_fields(text: str) -> dict[str, Any]:
    """Extract common claim fields using local NLP-style label detection and regex."""
    patient = _find_labeled_value(text, FIELD_FALLBACK_LABELS["patient_name"])
    hospital = _find_labeled_value(text, FIELD_FALLBACK_LABELS["hospital_name"]) or _find_hospital_from_header(text)

    admission = _extract_date_fallback(text, FIELD_FALLBACK_LABELS["admission_date"])
    discharge = _extract_date_fallback(text, FIELD_FALLBACK_LABELS["discharge_date"])
    treatment = _extract_date_fallback(text, FIELD_FALLBACK_LABELS["treatment_date"])

    bill_number = _find_labeled_value(text, FIELD_FALLBACK_LABELS["bill_number"])
    bill_amount = _find_amount(text, AMOUNT_LABELS["bill_amount"])
    insurance_claim_amount = _find_amount(text, AMOUNT_LABELS["insurance_claim_amount"])

    diagnosis = _find_labeled_value(text, FIELD_FALLBACK_LABELS["diagnosis"])
    procedure = _find_labeled_value(text, FIELD_FALLBACK_LABELS["treatment_procedure"])
    doctor = _find_labeled_value(text, FIELD_FALLBACK_LABELS["treating_doctor"])

    extracted = {
        "patient_name": patient,
        "hospital_name": hospital,
        "admission_date": admission,
        "discharge_date": discharge,
        "treatment_date": treatment,
        "bill_number": bill_number,
        "bill_amount": bill_amount,
        "insurance_claim_amount": insurance_claim_amount,
        "diagnosis": diagnosis,
        "treatment_procedure": procedure,
        "treating_doctor": doctor,
    }
    return extracted


def _norm_text(value: Any) -> str:
    value = str(value or "").casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return normalize_spaces(value)


def _text_match(left: Any, right: Any) -> bool:
    a = _norm_text(left)
    b = _norm_text(right)
    if not a or not b:
        return False
    if a == b:
        return True
    # Allow tiny naming/formatting variations such as specialty/speciality.
    return SequenceMatcher(None, a.replace(" ", ""), b.replace(" ", "")).ratio() >= 0.93


def _norm_amount(value: Any) -> Decimal | None:
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        return None


def validate_claim(extracted: dict[str, Any], claim: dict[str, Any]) -> dict[str, Any]:
    """Compare extracted document values with the claim values when available."""
    checks: list[dict[str, Any]] = []

    claim_hospital = claim.get("hospital_name")
    doc_hospital = extracted.get("hospital_name")
    if claim_hospital and doc_hospital:
        checks.append({
            "field": "hospital_name",
            "label": "Hospital name",
            "status": "MATCH" if _text_match(claim_hospital, doc_hospital) else "MISMATCH",
            "claim_value": claim_hospital,
            "document_value": doc_hospital,
        })
    else:
        checks.append({
            "field": "hospital_name",
            "label": "Hospital name",
            "status": "NOT_CHECKED",
            "claim_value": claim_hospital,
            "document_value": doc_hospital,
        })

    claim_date = claim.get("treatment_date")
    doc_date = extracted.get("treatment_date")
    if claim_date and doc_date:
        checks.append({
            "field": "treatment_date",
            "label": "Treatment date",
            "status": "MATCH" if normalize_date(str(claim_date)) == normalize_date(str(doc_date)) else "MISMATCH",
            "claim_value": str(claim_date),
            "document_value": doc_date,
        })
    else:
        checks.append({
            "field": "treatment_date",
            "label": "Treatment date",
            "status": "NOT_CHECKED",
            "claim_value": str(claim_date) if claim_date is not None else claim_date,
            "document_value": doc_date,
        })

    claim_amount = _norm_amount(claim.get("claim_amount", claim.get("claimed_amount")))
    doc_claim_amount = _norm_amount(extracted.get("insurance_claim_amount"))
    doc_bill_amount = _norm_amount(extracted.get("bill_amount"))
    comparison_amount = doc_claim_amount if doc_claim_amount is not None else doc_bill_amount
    comparison_label = "insurance_claim_amount" if doc_claim_amount is not None else "bill_amount"

    if claim_amount is not None and comparison_amount is not None:
        match = claim_amount == comparison_amount
        item: dict[str, Any] = {
            "field": "claim_amount",
            "label": "Claim amount",
            "status": "MATCH" if match else "MISMATCH",
            "claim_value": float(claim_amount),
            "document_value": float(comparison_amount),
            "source_field": comparison_label,
        }
        if not match:
            item["difference"] = float(abs(claim_amount - comparison_amount))
        checks.append(item)
    else:
        checks.append({
            "field": "claim_amount",
            "label": "Claim amount",
            "status": "NOT_CHECKED",
            "claim_value": float(claim_amount) if claim_amount is not None else claim.get("claim_amount", claim.get("claimed_amount")),
            "document_value": float(comparison_amount) if comparison_amount is not None else None,
            "source_field": comparison_label,
        })

    # Optional claimant name check when a claim record contains one.
    claim_patient = claim.get("patient_name")
    doc_patient = extracted.get("patient_name")
    if claim_patient and doc_patient:
        checks.append({
            "field": "patient_name",
            "label": "Patient name",
            "status": "MATCH" if _text_match(claim_patient, doc_patient) else "MISMATCH",
            "claim_value": claim_patient,
            "document_value": doc_patient,
        })

    mismatches = [check for check in checks if check["status"] == "MISMATCH"]
    status = "MISMATCH" if mismatches else (
        "NEEDS_REVIEW" if any(check["status"] == "NOT_CHECKED" for check in checks) else "MATCH"
    )
    return {
        "status": status,
        "checks": checks,
        "human_review_required": status != "MATCH",
    }


def _required_fields_for_type(document_type: str) -> tuple[str, ...]:
    return {
        "HOSPITAL_BILL": ("patient_name", "hospital_name", "bill_number", "bill_amount"),
        "DISCHARGE_SUMMARY": ("patient_name", "hospital_name", "discharge_date"),
        "MEDICAL_REPORT": ("patient_name", "hospital_name", "diagnosis"),
        "PRESCRIPTION": ("patient_name", "treating_doctor", "treatment_procedure"),
        "PAYMENT_RECEIPT": ("patient_name", "hospital_name"),
    }.get(document_type, ("patient_name",))


def _completeness_check(document_type: str, extracted: dict[str, Any]) -> dict[str, Any]:
    required = _required_fields_for_type(document_type)
    missing = [field for field in required if not extracted.get(field)]
    return {
        "status": "MATCH" if not missing else "MISMATCH",
        "required_fields": list(required),
        "missing_fields": missing,
    }


def analyze_claim_documents(
    claim: dict[str, Any],
    documents: list[dict[str, Any]],
    base_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Analyze all claim documents and return officer-facing review signals."""
    analyzed_documents: list[dict[str, Any]] = []
    all_findings: list[str] = []
    field_values: dict[str, list[str]] = {
        "patient_name": [],
        "hospital_name": [],
        "diagnosis": [],
        "treatment_procedure": [],
    }

    for document in documents:
        path = Path(document.get("file_path", ""))
        if base_dir and not path.is_absolute():
            path = Path(base_dir) / path

        item: dict[str, Any] = {
            "document_id": document.get("document_id"),
            "filename": document.get("original_file_name") or document.get("file_name") or document.get("document_type"),
            "declared_type": document.get("document_type"),
        }

        try:
            text, page_count = extract_pdf_text(path)
            classification = classify_document(text)
            extracted = extract_fields(text)
            detected = str(classification.get("document_type") or "OTHER").upper()
            declared = str(document.get("document_type") or "").upper()
            completeness = _completeness_check(detected, extracted)

            item.update({
                "page_count": page_count,
                "classification": classification,
                "extraction_method": "local NLP label detection + regex patterns",
                "extraction_model": None,
                "extracted_data": extracted,
                "document_completeness": completeness,
            })

            if declared and detected and declared != detected and detected != "OTHER":
                finding = (
                    f"Document type mismatch: {item['filename']} is declared as {declared} "
                    f"but the local classifier detected {detected}."
                )
                item["type_check"] = "MISMATCH"
                all_findings.append(finding)
            else:
                item["type_check"] = "MATCH"

            if completeness["status"] == "MISMATCH":
                missing_labels = ", ".join(field.replace("_", " ") for field in completeness["missing_fields"])
                all_findings.append(f"{item['filename']}: missing expected extracted field(s): {missing_labels}.")

            for key in field_values:
                value = extracted.get(key)
                if value:
                    field_values[key].append(str(value))

        except (OSError, ValueError) as exc:
            item["error"] = str(exc)
            all_findings.append(f"{item['filename']}: {exc}")

        analyzed_documents.append(item)

    # Compare common fields across multiple submitted documents.
    consistency: list[dict[str, Any]] = []
    for field, values in field_values.items():
        if not values:
            continue
        normalized = {_norm_text(value) for value in values if _norm_text(value)}
        if len(normalized) == 1:
            consistency.append({"field": field, "status": "MATCH", "values": values})
        else:
            consistency.append({"field": field, "status": "MISMATCH", "values": values})
            all_findings.append(f"Cross-document inconsistency detected for {field.replace('_', ' ')}.")

    validation = None
    primary_doc = next(
        (
            document
            for document in analyzed_documents
            if document.get("classification", {}).get("document_type") == "HOSPITAL_BILL"
            and document.get("extracted_data")
            and (
                document.get("extracted_data", {}).get("insurance_claim_amount") is not None
                or document.get("extracted_data", {}).get("bill_amount") is not None
            )
        ),
        None,
    )
    primary_extracted = (
        primary_doc.get("extracted_data")
        if primary_doc
        else next((document.get("extracted_data") for document in analyzed_documents if document.get("extracted_data")), {})
    )

    if primary_extracted:
        validation = validate_claim(
            primary_extracted,
            {
                "patient_name": claim.get("patient_name"),
                "hospital_name": claim.get("hospital_name"),
                "treatment_date": claim.get("treatment_date"),
                "claim_amount": claim.get("claimed_amount", claim.get("claim_amount")),
            },
        )
        for check in validation["checks"]:
            if check["status"] == "MISMATCH":
                all_findings.append(f"Claim/document mismatch: {check['label']}.")

    mismatch_count = sum(
        1 for check in (validation or {}).get("checks", []) if check.get("status") == "MISMATCH"
    )
    cross_doc_mismatch_count = sum(1 for check in consistency if check.get("status") == "MISMATCH")
    incomplete_count = sum(
        1
        for document in analyzed_documents
        if document.get("document_completeness", {}).get("status") == "MISMATCH"
    )
    issue_count = mismatch_count + cross_doc_mismatch_count + incomplete_count

    if issue_count:
        summary = (
            f"AI analyzed {len(analyzed_documents)} document(s) for claim "
            f"{claim.get('claim_id') or 'N/A'} and found {issue_count} review signal(s)."
        )
    else:
        summary = (
            f"AI analyzed {len(analyzed_documents)} document(s) for claim "
            f"{claim.get('claim_id') or 'N/A'} with no current document consistency issues flagged."
        )

    return {
        "claim_id": claim.get("claim_id"),
        "ai_summary": summary,
        "analysis_method": {
            "classification": "TF-IDF similarity + keyword scoring",
            "extraction": "Local NLP label detection + regex patterns",
            "validation": "Deterministic claim/document checks + cross-document consistency",
            "ocr": "not included in this implementation",
            "pretrained_models": False,
            "external_model_downloads": False,
        },
        "documents": analyzed_documents,
        "cross_document_consistency": consistency,
        "claim_validation": validation,
        "findings": list(dict.fromkeys(all_findings)),
        "model_warnings": [],
        "human_review_required": bool(all_findings) or bool(validation and validation.get("human_review_required")),
    }
