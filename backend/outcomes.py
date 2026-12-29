"""Explicit operator corrections to virtual stakes, without inventing evidence."""
from .domain import DomainError, decision, event, get_window, iso, message


def _snapshot(window):
    return {key: window.get(key) for key in (
        "state", "recovery_state", "stake", "stake_status", "verified_at",
        "verification", "recovered")}


def apply_review_outcome(state, window_id, outcome, now):
    """Apply a reviewed virtual waiver in memory and return its audit facts.

    Authorization and the reviewer's note belong to the authenticated admin
    route. This function cannot verify a workout or move real money.
    """
    if outcome not in {"note_only", "waive_virtual_stake"}:
        raise DomainError("Choose a review note or an explicit virtual-stake waiver.")
    window = get_window(state, {"window_id": window_id})
    before = _snapshot(window)
    result = {"outcome": outcome, "window_id": window_id, "before": before,
              "after": dict(before), "virtual_points_waived": 0,
              "physical_activity_verified": False}
    if outcome == "note_only":
        return result
    if (window.get("state") not in {"scheduled", "open", "missed"}
            or window.get("stake_status") not in {"AUTHORIZED", "CAPTURED"}
            or window.get("verified_at")
            or window.get("review_correction")):
        raise DomainError("Only an unsettled or forfeited virtual stake can be waived. Completed or already released sessions cannot be changed.")
    points = window.get("stake")
    if type(points) is not int or not 0 <= points <= 1000:
        raise DomainError("This session has no valid agreed virtual stake to waive.")
    window.update(state="cancelled", recovery_state="WaivedByReview", stake_status="CANCELLED")
    after = _snapshot(window)
    correction = {"outcome": outcome, "reviewed_at": iso(now),
                  "before": before, "after": after, "virtual_points_waived": points,
                  "physical_activity_verified": False}
    window["review_correction"] = correction
    entry = event(state, "stake.waived_by_review",
                  f"Review waived {points} virtual points. This does not verify exercise or move real money.", now)
    entry.update(window_id=window_id, correction=correction)
    decision(state, "dispute.resolved", "An authorized reviewer explicitly waived this session's virtual stake; activity evidence was unchanged.",
             "waive_virtual_stake", now)
    state["agent_runs"][-1].update(window_id=window_id, correction=correction)
    message(state, f"Your session review waived {points} virtual points. The session is closed; its exercise evidence has not changed.",
            now, window_id=window_id)
    result.update(after=after, virtual_points_waived=points)
    return result
