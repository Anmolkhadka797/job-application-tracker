from datetime import date

STATUSES = ("wishlist", "applied", "phone_screen", "interview", "offer", "rejected", "withdrawn")
RESPONDED = ("phone_screen", "interview", "offer", "rejected")


def validate(payload, partial=False):
    """Return (clean_data, errors). With partial=True, missing fields are allowed."""
    errors = {}
    clean = {}

    if not isinstance(payload, dict):
        return {}, {"body": "JSON object required"}

    for field in ("company", "role"):
        if field in payload:
            value = payload[field]
            if not isinstance(value, str) or not value.strip():
                errors[field] = "must be a non-empty string"
            elif len(value.strip()) > 120:
                errors[field] = "must be 120 characters or fewer"
            else:
                clean[field] = value.strip()
        elif not partial:
            errors[field] = "is required"

    if "status" in payload:
        if payload["status"] not in STATUSES:
            errors["status"] = "must be one of: " + ", ".join(STATUSES)
        else:
            clean["status"] = payload["status"]

    if "applied_date" in payload:
        try:
            date.fromisoformat(str(payload["applied_date"]))
            clean["applied_date"] = str(payload["applied_date"])
        except ValueError:
            errors["applied_date"] = "must be an ISO date like 2026-12-18"

    for field in ("url", "notes"):
        if field in payload:
            value = payload[field]
            if value is not None and not isinstance(value, str):
                errors[field] = "must be a string"
            else:
                clean[field] = value

    return clean, errors
