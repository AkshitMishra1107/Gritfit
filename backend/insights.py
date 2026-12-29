"""Deterministic descriptive statistics from this account's saved records."""
from datetime import datetime
from statistics import median


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value)
        return parsed if parsed.tzinfo is not None else None
    except ValueError:
        return None


def _points(window):
    value = window.get("stake")
    return value if type(value) is int and 0 <= value <= 1000 else 0


def _rate(numerator, denominator):
    return round(100 * numerator / denominator, 1) if denominator else None


def summarize(state):
    """Summarize recorded outcomes; never interpret a review as exercise.

    Eligible due sessions are saved completed or missed sessions. Upcoming,
    currently open and cancelled sessions are excluded from that denominator.
    Recovery opportunities include completed recoveries and still-missed
    sessions, so the snapshot can improve when a person returns later.
    """
    windows = [item for item in state.get("windows", []) if isinstance(item, dict)]
    completed = [w for w in windows if w.get("state") == "completed" and w.get("verified_at")]
    missed = [w for w in windows if w.get("state") == "missed"]
    recovered = []
    recovery_delays = []
    for window in completed:
        closed, verified = _time(window.get("closes_at")), _time(window.get("verified_at"))
        if window.get("recovered") is True and closed and verified and verified > closed:
            recovered.append(window)
            recovery_delays.append((verified - closed).total_seconds() / 60)
    offered = [item for item in state.get("interventions", []) if isinstance(item, dict)]
    eligible = len(completed) + len(missed)
    opportunities = len(recovered) + len(missed)
    waived = [w for w in windows if w.get("recovery_state") == "WaivedByReview"]
    return {
        "total_sessions": len(windows),
        "completed_sessions": len(completed),
        "scheduled_sessions": sum(w.get("state") == "scheduled" for w in windows),
        "open_sessions": sum(w.get("state") == "open" for w in windows),
        "missed_sessions": len(missed),
        "cancelled_sessions": sum(w.get("state") == "cancelled" for w in windows),
        "eligible_due_sessions": eligible,
        "recovered_sessions": len(recovered),
        "recovery_opportunities": opportunities,
        "completion_rate": _rate(len(completed), eligible),
        "recovery_rate": _rate(len(recovered), opportunities),
        "median_recovery_minutes": round(median(recovery_delays), 1) if recovery_delays else None,
        "voice_offered": len(offered),
        "voice_listened": sum(bool(item.get("played_at")) for item in offered),
        "waived_sessions": len(waived),
        "virtual_points_held": sum(_points(w) for w in windows if w.get("stake_status") == "AUTHORIZED"),
        "virtual_points_released": sum(_points(w) for w in completed if w.get("stake_status") == "CANCELLED"),
        "virtual_points_forfeited": sum(_points(w) for w in windows if w.get("stake_status") == "CAPTURED"),
        "virtual_points_waived": sum(_points(w) for w in waived),
        "evidence_note": "Describes saved app records, including low-assurance timers and un-attested device reports. Voice listening is a playback acknowledgement. These are not independently proven workouts or pilot outcomes.",
    }
