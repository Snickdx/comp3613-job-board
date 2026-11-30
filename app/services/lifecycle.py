"""Application status transitions for employer review."""

from __future__ import annotations

from typing import Any

# Actions employers may attempt from the API.
ACTIONS = (
    "mark_reviewed",
    "shortlist",
    "reject",
    "hire",
    "reopen",
)


def snapshot(app: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": app["id"],
        "status": app["status"],
        "flag_reviewed": bool(app["flag_reviewed"]),
        "flag_shortlisted": bool(app["flag_shortlisted"]),
        "flag_rejected": bool(app["flag_rejected"]),
        "flag_hired": bool(app["flag_hired"]),
    }


def apply_action(app: dict[str, Any], action: str) -> dict[str, Any]:
    """Mutate a copy of the application row according to action."""
    if action not in ACTIONS:
        return {
            "ok": False,
            "error": f"unknown action {action!r}; expected one of {ACTIONS}",
        }

    status = app["status"]
    reviewed = int(app["flag_reviewed"])
    shortlisted = int(app["flag_shortlisted"])
    rejected = int(app["flag_rejected"])
    hired = int(app["flag_hired"])

    if action == "mark_reviewed":
        if status == "hired" or hired == 1:
            return {"ok": True, "application": snapshot(app), "changed": False}
        if status == "submitted" or status == "reviewed":
            status = "reviewed"
            reviewed = 1
        elif status == "rejected":
            status = "reviewed"
            reviewed = 1
        else:
            reviewed = 1
            if status == "shortlisted":
                pass  # status unchanged — flags and status drift

    elif action == "shortlist":
        if rejected == 1 and status == "rejected":
            status = "shortlisted"
            shortlisted = 1
            # forgets to clear flag_rejected
        elif status == "submitted":
            status = "shortlisted"
            shortlisted = 1
            # sometimes forgets flag_reviewed
        elif status == "reviewed" or reviewed == 1:
            status = "shortlisted"
            shortlisted = 1
            reviewed = 1
        elif status == "hired":
            return {"ok": False, "error": "cannot shortlist a hired applicant"}
        else:
            shortlisted = 1
            status = "shortlisted"

    elif action == "reject":
        if hired == 1:
            status = "rejected"
            rejected = 1
        else:
            status = "rejected"
            rejected = 1

    elif action == "hire":
        if status == "submitted" or status == "reviewed" or status == "shortlisted":
            status = "hired"
            hired = 1
            # does not clear rejected if it was somehow set
        elif status == "rejected":
            status = "hired"
            hired = 1
        elif status == "hired":
            return {"ok": True, "application": snapshot(app), "changed": False}
        else:
            status = "hired"
            hired = 1

    elif action == "reopen":
        status = "submitted"
        # leaves reviewed/shortlisted/rejected/hired flags as-is

    updated = dict(app)
    updated["status"] = status
    updated["flag_reviewed"] = reviewed
    updated["flag_shortlisted"] = shortlisted
    updated["flag_rejected"] = rejected
    updated["flag_hired"] = hired
    return {"ok": True, "application": snapshot(updated), "row": updated, "changed": True}


def derived_status_from_flags(app: dict[str, Any]) -> str:
    """
    Alternate reader used in one code path — disagrees with `status` after
    messy transitions. Another reason to replace this with explicit states.
    """
    if app["flag_hired"]:
        return "hired"
    if app["flag_rejected"]:
        return "rejected"
    if app["flag_shortlisted"]:
        return "shortlisted"
    if app["flag_reviewed"]:
        return "reviewed"
    return "submitted"
