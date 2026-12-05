"""Small privacy lifecycle helpers shared by the local worker and API."""
import json
import os
import time
from datetime import datetime, timezone

from .domain import event


def voice_retention_days():
    try:
        days = int(os.environ.get("GRITFIT_VOICE_RETENTION_DAYS", "30"))
    except (TypeError, ValueError):
        return 30
    return min(365, max(1, days))


def configured_admin_user_ids():
    return {
        item.strip()
        for item in os.environ.get("GRITFIT_ADMIN_USER_IDS", "").split(",")
        if item.strip()
    }


def is_admin(user_id):
    # Emails are not verified by local signup. Only an operator-selected existing
    # immutable account ID can grant operational access.
    return bool(user_id) and user_id in configured_admin_user_ids()


def cleanup_voice_data(store, now=None):
    """Expire original voice samples/profiles and revoke effects tied to them."""
    from .integrations import forget_call_recordings

    now_epoch = time.time() if now is None else now.timestamp()
    cutoff = now_epoch - voice_retention_days() * 86400
    removed = 0
    with store.connect() as db:
        rows = db.execute("SELECT v.user_id,u.state FROM voice_samples v JOIN users u ON u.id=v.user_id "
                          "WHERE v.created_at<=? AND u.demo=0", (cutoff,)).fetchall()
        for row in rows:
            user_id = row["user_id"]
            state = json.loads(row["state"])
            db.execute("DELETE FROM voice_samples WHERE user_id=?", (user_id,))
            db.execute("DELETE FROM voice_profiles WHERE user_id=?", (user_id,))
            db.execute("DELETE FROM call_media WHERE user_id=?", (user_id,))
            db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? AND kind='call' "
                       "AND status IN ('pending','waiting_config')", (user_id,))
            db.execute("UPDATE jobs SET status='cancelled',lease_until=NULL,updated_at=? "
                       "WHERE user_id=? AND kind='call_retry' AND status IN ('pending','leased')", (now_epoch, user_id))
            forget_call_recordings(db, user_id, now_epoch)
            state["voice_available"] = False
            state["call_recording_consent"] = False
            if state.get("commitment"):
                state["commitment"]["voice_consent"] = False
            event(state, "voice.retention_expired", "Stored voice data expired under the configured retention period.",
                  datetime.fromtimestamp(now_epoch, timezone.utc))
            store.save(db, user_id, state)
            # `store.save` may discover old eligible effects, so enforce revocation after persistence too.
            db.execute("UPDATE outbox SET status='blocked' WHERE user_id=? AND kind IN ('call','recording_transcribe') "
                       "AND status IN ('pending','waiting_config')", (user_id,))
            db.execute("UPDATE jobs SET status='cancelled',lease_until=NULL,updated_at=? "
                       "WHERE user_id=? AND kind='call_retry' AND status IN ('pending','leased')", (now_epoch, user_id))
            removed += 1
    return removed
