"""Connected phone flows: private reflections, optional evidence, drafts and historical safety."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import unittest

from backend.offline_api import handle


class FeatureCompletion(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 4, 11, tzinfo=timezone.utc)
        self.w = {}
        self.ok('/auth/local', {'name': 'Ari'})

    @property
    def s(self): return self.w['state']['experience_v8']

    def call(self, path, payload=None, method=None, native=False):
        request = {'path': path, 'method': method or ('GET' if payload is None else 'POST'), 'body': payload or {}, 'native': native}
        result = json.loads(handle(json.dumps(self.w), json.dumps(request), self.now.isoformat()))
        if result.get('persist'): self.w = result['workspace']
        return result

    def ok(self, path, payload=None, **kwargs):
        result = self.call(path, payload, **kwargs)
        self.assertEqual(200, result['status'], result)
        return result['body']

    def routine(self, **fields):
        self.ok('/v8/routines', {'name': 'Walk', 'activity': 'walk', 'mode': 'personal', 'timezone': 'UTC',
            'slots': [{'day': day, 'start': '12:00', 'end': '13:00'} for day in range(7)], **fields})
        return self.s['routines'][-1]['id']

    def session(self, rid): return next(x for x in self.s['sessions'] if x['routine_id'] == rid)
    def refresh(self): return self.ok('/v8/state')['state']
    def photo(self, sid, status='context_match', receipt='capture', phase='end'):
        return self.call('/device/photo-assessment', {'window_id': sid, 'activity': 'walk', 'phase': phase,
            'status': status, 'receipt_id': receipt}, native=True)

    def group(self, rid, **fields):
        self.ok('/v8/agreements', {'routine_ids': [rid], 'recipient_name': 'Friend', 'recipient_phone': '+919876543210',
            'allowed_misses': 0, 'amount_rupees': 500, **fields})
        group = self.s['agreements'][-1]
        self.ok('/v8/agreements/action', {'agreement_id': group['id'], 'action': 'invite'})
        group = next(g for g in self.s['agreements'] if g['id'] == group['id'])
        code = (group.get('pending_amendment') or group)['challenges'][-1]['code']
        self.ok('/device/recipient-reply', {'phone': group['recipient_phone'], 'text': 'GFIT JOIN ' + code}, native=True)
        self.refresh()
        return group['id']

    def usage_fixture(self, complete=True):
        rid = self.routine(mode='pledged'); sid = self.session(rid)['id']
        self.now += timedelta(hours=2, minutes=10); self.refresh()
        x = next(x for x in self.s['sessions'] if x['id'] == sid)
        payload = {'window_id': sid, 'starts_at': x['opens_at'], 'ends_at': x['closes_at'],
            'minutes': 27, 'coverage_complete': complete, 'application': 'private-app-must-not-store'}
        return rid, sid, payload

    def test_clock_format_round_trips_without_changing_session_times(self):
        routine_id = self.routine()
        session = self.session(routine_id)
        self.assertEqual('12h', self.s['preferences']['clock_format'])
        self.ok('/v8/settings', {'clock_format': '24h'})
        self.assertEqual(400, self.call('/v8/settings', {'clock_format': 'invalid'})['status'])
        self.assertEqual('24h', self.refresh()['preferences']['clock_format'])
        self.assertEqual(session['opens_at'], self.session(routine_id)['opens_at'])
        self.ok('/v8/import', {'backup': self.ok('/v8/export')})
        self.assertEqual('24h', self.s['preferences']['clock_format'])

    def test_celebrations_are_independent_of_reduced_motion_after_restore(self):
        self.assertTrue(self.refresh()['preferences']['celebrations_enabled'])
        self.ok('/v8/settings', {'celebrations_enabled': False})
        self.assertEqual(400, self.call('/v8/settings', {'celebrations_enabled': 'false'})['status'])
        self.ok('/v8/import', {'backup': self.ok('/v8/export')})
        self.assertFalse(self.s['preferences']['celebrations_enabled'])
        self.assertFalse(self.s['preferences']['reduced_motion'])

    def test_repeated_backup_restore_preserves_pledge_history_without_reactivating_it(self):
        rid = self.routine(mode='pledged')
        agreement_id = self.group(rid)
        self.now += timedelta(days=1)
        self.refresh()
        entry = self.s['ledger'][0]
        self.assertEqual(500, entry['amount_rupees'])

        for _ in range(2):
            self.ok('/v8/import', {'backup': self.ok('/v8/export')})
            agreements = self.s['migration']['agreement_history']
            ledger = self.s['migration']['ledger_history']
            self.assertEqual([agreement_id], [item['id'] for item in agreements])
            self.assertEqual('imported_history', agreements[0]['status'])
            self.assertEqual('pending', agreements[0]['recipient_status'])
            self.assertEqual([entry['id']], [item['id'] for item in ledger])
            self.assertEqual(500, ledger[0]['amount_rupees'])
            self.assertEqual([], self.s['agreements'])
            self.assertEqual([], self.s['ledger'])
            self.assertEqual([], self.s['outbox'])

    def test_usage_is_consent_exact_window_complete_local_metadata_only(self):
        _, sid, payload = self.usage_fixture()
        self.assertEqual(400, self.call('/device/usage', payload, native=True)['status'])
        self.ok('/v8/settings', {'usage_consent': True})
        self.assertEqual(400, self.call('/device/usage', {**payload, 'starts_at': '2027-01-04T12:01:00+00:00'}, native=True)['status'])
        self.ok('/device/usage', payload, native=True); self.ok('/device/usage', payload, native=True)
        self.assertEqual(1, len(self.s['usage']))
        self.assertNotIn('private-app', json.dumps(self.s['usage']))
        body = self.ok('/v8/coach', {'session_id': sid, 'text': 'I was busy at work'})
        message = body['state']['conversation']['messages'][-1]
        self.assertEqual('available', message['private_insight']['state'])
        self.assertEqual(27, message['private_insight']['minutes'])
        self.assertNotIn('27', message['text']); self.assertTrue(message['private_speech'])
        turn = self.ok('/device/coach-begin', {'session_id': sid, 'text': 'I was busy; what can help?'}, native=True)
        cloud = json.dumps(turn['messages'])
        for private in ('private_insight', 'private-app', 'recorded selected-app', '"minutes": 27'): self.assertNotIn(private, cloud)
        reply = self.ok('/device/coach-complete', {'request_id': turn['request_id'], 'reply': 'A smaller next step may help.'}, native=True)
        self.assertEqual(27, reply['state']['conversation']['messages'][-1]['private_insight']['minutes'])
        self.assertEqual([], self.s['ledger']); self.assertEqual([], self.s['outbox'])

    def test_incomplete_or_moved_usage_never_becomes_an_accusation_or_fact(self):
        _, sid, payload = self.usage_fixture(False)
        self.ok('/v8/settings', {'usage_consent': True}); self.ok('/device/usage', payload, native=True)
        message = self.ok('/v8/coach', {'session_id': sid, 'text': 'I was busy'})['state']['conversation']['messages'][-1]
        self.assertEqual('incomplete', message['private_insight']['state']); self.assertNotIn('minutes', message['private_insight'])
        self.ok('/v8/sessions/action', {'session_id': sid, 'action': 'move', 'opens_at': '2027-01-05T15:00:00Z', 'closes_at': '2027-01-05T16:00:00Z'})
        message = self.ok('/v8/coach', {'session_id': sid, 'text': 'I was busy'})['state']['conversation']['messages'][-1]
        self.assertEqual('unavailable', message['private_insight']['state'])

    def test_rest_unwell_and_revocation_suppress_usage_cards_and_retention_is_bounded(self):
        rid, sid, payload = self.usage_fixture()
        self.ok('/v8/settings', {'usage_consent': True}); self.ok('/device/usage', payload, native=True)
        for words in ('I was busy but unwell', 'I am busy and exhausted'):
            message = self.ok('/v8/coach', {'session_id': sid, 'text': words})['state']['conversation']['messages'][-1]
            self.assertNotIn('private_insight', message)
        self.ok('/v8/rest', {'routine_ids': [rid], 'session_ids': [sid]})
        message = self.ok('/v8/coach', {'session_id': sid, 'text': 'I was busy'})['state']['conversation']['messages'][-1]
        self.assertNotIn('private_insight', message)
        self.ok('/v8/settings', {'usage_consent': False}); self.assertEqual([], self.s['usage'])
        self.ok('/v8/settings', {'usage_consent': True})
        self.s['usage'] = [{**payload, 'session_id': sid, 'created_at': self.now.isoformat()} for _ in range(700)]
        self.refresh(); self.assertEqual(500, len(self.s['usage']))
        self.now += timedelta(days=8); self.refresh(); self.assertEqual([], self.s['usage'])

    def test_optional_flexible_photo_is_one_fresh_native_check_without_timer_or_money(self):
        rid = self.routine(flexible=True, slots=[])
        first = self.ok('/v8/photo-session', {'routine_id': rid})['photo_session_id']
        self.assertEqual(first, self.ok('/v8/photo-session', {'routine_id': rid})['photo_session_id'])
        payload = {'window_id': first, 'activity': 'walk', 'phase': 'end', 'status': 'context_match', 'receipt_id': 'fresh'}
        self.assertEqual(403, self.call('/device/photo-assessment', payload)['status'])
        self.ok('/device/photo-assessment', payload, native=True)
        x = next(x for x in self.s['sessions'] if x['id'] == first)
        self.assertEqual('completed', x['state']); self.assertEqual('personal_photo_context', x['completion_source'])
        self.assertEqual(1, len(self.s['sessions'])); self.assertEqual([], self.s['ledger'])
        self.assertEqual(400, self.photo(first, receipt='another')['status'])

    def test_cancelled_or_uncertain_optional_photo_never_creates_flexible_miss(self):
        rid = self.routine(flexible=True, slots=[])
        sid = self.ok('/v8/photo-session', {'routine_id': rid})['photo_session_id']
        self.assertEqual(200, self.photo(sid, status='uncertain')['status'])
        self.now += timedelta(minutes=16); self.refresh()
        self.assertEqual('cancelled', self.session(rid)['state']); self.assertEqual([], self.s['ledger'])
        self.assertEqual(400, self.photo(sid, receipt='late')['status'])
        self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'quick'})
        self.assertEqual(1, sum(x['state'] == 'completed' for x in self.s['sessions']))

    def test_completed_quick_done_survives_optional_photo_failure_and_note_edit(self):
        rid = self.routine(flexible=True, slots=[])
        self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'done', 'note': 'Original note'})
        original = deepcopy(self.session(rid)); sid = original['id']
        self.now += timedelta(minutes=2)
        self.ok('/v8/photo-session', {'routine_id': rid, 'session_id': sid})
        self.assertEqual(200, self.photo(sid, status='uncertain')['status'])
        self.ok('/v8/sessions/note', {'session_id': sid, 'note': 'Updated note'})
        x = self.session(rid)
        for key in ('state', 'verified_at', 'completion_source'): self.assertEqual(original[key], x[key])
        self.assertEqual('Updated note', x['note']); self.assertEqual('uncertain', x['optional_photo']['status'])
        self.ok('/v8/personal/done', {'routine_id': rid, 'session_id': sid, 'idempotency_key': 'second'})
        self.assertEqual(original['verified_at'], self.session(rid)['verified_at'])

    def test_photo_cannot_target_pledge_future_or_older_day_and_note_cannot_edit_pledge(self):
        rid = self.routine(mode='pledged'); sid = self.session(rid)['id']
        self.assertEqual(400, self.call('/v8/photo-session', {'routine_id': rid, 'session_id': sid})['status'])
        self.assertEqual(400, self.call('/v8/sessions/note', {'session_id': sid, 'note': 'No bypass'})['status'])
        rid = self.routine(name='Home', activity='home', slots=[{'day': 1, 'start': '15:00', 'end': '16:00'}])
        self.assertEqual(400, self.call('/v8/photo-session', {'routine_id': rid, 'session_id': self.session(rid)['id']})['status'])
        rid = self.routine(name='Flexible', flexible=True, slots=[])
        self.ok('/v8/personal/done', {'routine_id': rid, 'date': '2027-01-03', 'idempotency_key': 'older'})
        self.assertEqual(400, self.call('/v8/photo-session', {'routine_id': rid, 'session_id': self.session(rid)['id']})['status'])

    def test_restore_preserves_movement_note_slot_source_and_evidence_summary_without_proof(self):
        rid = self.routine(); sid = self.session(rid)['id']
        self.ok('/v8/sessions/action', {'session_id': sid, 'action': 'move', 'opens_at': '2027-01-05T15:00:00Z', 'closes_at': '2027-01-05T16:00:00Z'})
        self.now = datetime(2027, 1, 5, 15, tzinfo=timezone.utc)
        self.ok('/v8/personal/done', {'routine_id': rid, 'session_id': sid, 'idempotency_key': 'done', 'note': 'A private note'})
        before = deepcopy(next(x for x in self.s['sessions'] if x['id'] == sid))
        backup = self.ok('/v8/export'); self.ok('/v8/import', {'backup': backup})
        restored = next(x for x in self.s['sessions'] if x['id'] == sid)
        for key in ('history', 'reschedule_count', 'slot_id', 'note', 'original_opens_at', 'verified_at'): self.assertEqual(before[key], restored[key])
        self.assertEqual('imported', restored['completion_source']); self.assertEqual('self_reported', restored['original_completion_source'])
        self.assertEqual({'start': None, 'end': None}, restored['evidence']); self.assertFalse(self.s['photo_receipts'])

    def test_restore_in_progress_photo_requires_fresh_start_and_drops_pending_flexible_attempt(self):
        rid = self.routine(mode='pledged'); sid = self.session(rid)['id']
        self.now += timedelta(hours=1); self.refresh()
        self.assertEqual(200, self.photo(sid, phase='start')['status'])
        flexible = self.routine(name='Flexible', flexible=True, slots=[])
        fid = self.ok('/v8/photo-session', {'routine_id': flexible})['photo_session_id']
        backup = self.ok('/v8/export'); self.ok('/v8/import', {'backup': backup})
        x = next(x for x in self.s['sessions'] if x['id'] == sid)
        self.assertEqual('unverified', x['state']); self.assertTrue(x['needs_fresh_start'])
        self.assertEqual('context_match', x['imported_evidence_summary']['start']['status'])
        self.assertEqual(400, self.photo(sid, receipt='new-end')['status'])
        self.assertEqual('cancelled', next(x for x in self.s['sessions'] if x['id'] == fid)['state'])
        self.assertEqual(200, self.photo(sid, phase='start', receipt='new-start')['status'])
        self.assertEqual(200, self.photo(sid, receipt='new-end')['status'])

    def test_invalid_restored_move_count_and_nested_proof_reject_or_strip_atomically(self):
        rid = self.routine(flexible=True, slots=[]); self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'done'})
        backup = self.ok('/v8/export'); bad = deepcopy(backup); bad['state']['sessions'][0]['reschedule_count'] = -1
        before = deepcopy(self.w)
        self.assertEqual(400, self.call('/v8/import', {'backup': bad})['status']); self.assertEqual(before, self.w)
        backup['state']['sessions'][0]['evidence']['start'] = {'status': 'context_match', 'receipt_id': 'old-proof', 'photo_base64': 'never-retain'}
        self.ok('/v8/import', {'backup': backup}); encoded = json.dumps(self.s)
        self.assertNotIn('old-proof', encoded); self.assertNotIn('never-retain', encoded)

    def test_export_recursively_removes_reply_authority_and_redacts_codes_in_text(self):
        rid = self.routine(mode='pledged'); self.group(rid)
        g = self.s['agreements'][0]
        g['previous_versions'] = [{'challenges': [{'code': 'HIDDEN1'}], 'nested': {'challenge': {'code': 'HIDDEN2'}, 'sms_body': 'Reply GFIT JOIN HIDDEN2'}}]
        g['pending_amendment'] = {'challenges': [{'code': 'HIDDEN3'}], 'memo': 'Reply HIDDEN1 or HIDDEN3'}
        exported = self.ok('/v8/export'); encoded = json.dumps(exported)
        for private in ('HIDDEN1', 'HIDDEN2', 'HIDDEN3', '"challenges"', '"challenge"'): self.assertNotIn(private, encoded)
        self.assertIn('private reply code omitted', encoded)

    def test_drafts_roundtrip_partial_structured_fields_but_never_authority_or_export(self):
        rid = self.routine(flexible=True, slots=[])
        fields = {'name': 'Unsaved draft', 'slots': [{'day': '1', 'start': '', 'end': '17:00'}], 'weekly_target': '3'}
        self.ok('/v8/drafts', {'key': 'routine:' + rid, 'fields': fields})
        result = self.ok('/v8/drafts')['drafts']['routine:' + rid]
        self.assertEqual(fields, result['fields'])
        self.assertNotIn('drafts', self.refresh()); self.assertNotIn('Unsaved draft', json.dumps(self.ok('/v8/export')))
        for forbidden in ('api_key', 'consent', 'recipient_status', 'challenges', 'payment'):
            self.assertEqual(400, self.call('/v8/drafts', {'key': 'routine', 'fields': {forbidden: 'not allowed'}})['status'])
        self.ok('/v8/drafts', {'key': 'schedule:r:s', 'fields': {'slots': []}})
        self.ok('/v8/drafts', {'key': 'routine:' + rid}, method='DELETE')
        self.assertNotIn('routine:' + rid, self.ok('/v8/drafts')['drafts'])

    def test_draft_size_count_and_retention_are_bounded(self):
        for index in range(12): self.ok('/v8/drafts', {'key': 'routine:' + str(index), 'fields': {'name': 'Draft'}})
        self.assertEqual(400, self.call('/v8/drafts', {'key': 'routine:overflow', 'fields': {}})['status'])
        self.assertEqual(400, self.call('/v8/drafts', {'key': 'routine:0', 'fields': {'reason': 'a' * 2001}})['status'])
        self.assertEqual(400, self.call('/v8/drafts', {'key': 'routine:0', 'fields': {'slots': [{'code': 'bad'}]}})['status'])
        self.now += timedelta(days=8); self.assertEqual({}, self.ok('/v8/drafts')['drafts'])

    def test_personal_target_progress_and_note_are_optional_and_never_pledge_rules(self):
        rid = self.routine(flexible=True, slots=[], weekly_target=3)
        self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'first'})
        review = self.ok('/v8/review')['weekly_review']['routines'][0]
        self.assertEqual((3, 1, 2), (review['target'], review['completed'], review['remaining']))
        self.assertEqual(400, self.call('/v8/routines', {'name': 'Invalid', 'mode': 'pledged', 'weekly_target': 3, 'slots': []})['status'])
        self.assertEqual([], self.s['ledger'])

    def test_rest_preview_is_dated_scoped_and_nonmutating_then_apply_matches(self):
        rid = self.routine(); before = deepcopy(self.s)
        preview = self.ok('/v8/rest/preview', {'routine_ids': [rid], 'sessions': 2})['preview']
        self.assertEqual(2, len(preview['sessions'])); self.assertTrue(all(x['timezone'] == 'UTC' for x in preview['sessions']))
        self.assertEqual(before, self.s)
        self.ok('/v8/rest', {'routine_ids': [rid], 'sessions': 2})
        self.assertEqual({x['id'] for x in preview['sessions']}, {x['id'] for x in self.s['sessions'] if x['state'] == 'rest'})

    def test_next_session_rest_keeps_previous_miss_and_pledge_amount(self):
        routine_id = self.routine(mode='pledged')
        agreement_id = self.group(routine_id)
        missed_id = self.session(routine_id)['id']
        self.now += timedelta(days=1)
        self.refresh()

        request = {'routine_ids': [routine_id], 'sessions': 1}
        preview = self.ok('/v8/rest/preview', request)['preview']['sessions']
        self.assertEqual(1, len(preview))
        self.assertNotEqual(missed_id, preview[0]['id'])
        self.ok('/v8/rest', request)
        states = {item['id']: item['state'] for item in self.s['sessions']}
        self.assertEqual('missed', states[missed_id])
        self.assertEqual('rest', states[preview[0]['id']])
        self.assertEqual(500, next(g for g in self.s['agreements'] if g['id'] == agreement_id)['period_total'])

    def test_timezone_travel_preview_preserves_original_identity_and_absolute_or_local_choice(self):
        rid = self.routine(); original = deepcopy(self.session(rid)); before = deepcopy(self.s)
        payload = {'routine_id': rid, 'scope': 'future', 'effective_date': '2027-01-05', 'timezone': 'Asia/Kolkata', 'timezone_policy': 'keep_absolute', 'preview': True}
        preview = self.ok('/v8/schedule', payload)['preview']; self.assertEqual([], preview['moved']); self.assertEqual(before, self.s)
        self.ok('/v8/schedule', {**payload, 'preview': False})
        self.assertEqual(original['opens_at'], next(x for x in self.s['sessions'] if x['id'] == original['id'])['opens_at'])
        self.assertEqual('UTC', self.s['routines'][0]['schedule_timezone'])
        # Fresh routine in a separate workspace for keep-local comparison.
        self.setUp(); rid = self.routine(); sid = next(x for x in self.s['sessions'] if x['opens_at'].startswith('2027-01-05'))['id']
        original = deepcopy(next(x for x in self.s['sessions'] if x['id'] == sid))
        self.ok('/v8/schedule', {**payload, 'routine_id': rid, 'timezone_policy': 'keep_local', 'preview': False})
        changed = next(x for x in self.s['sessions'] if x['id'] == sid)
        self.assertEqual('2027-01-05T06:30:00+00:00', changed['opens_at'])
        self.assertEqual(original['original_opens_at'], changed['original_opens_at']); self.assertEqual(original['slot_id'], changed['slot_id'])

    def test_reminder_offset_follow_up_ids_acknowledgement_and_quiet_hours(self):
        rid = self.routine(reminder_offset_minutes=30, reminder_follow_up=True); sid = self.session(rid)['id']
        schedule = self.ok('/device/schedule', native=True)['reminders']; current = [x for x in schedule if x['session_id'] == sid]
        self.assertEqual({'start', 'follow_up'}, {x['phase'] for x in current})
        self.assertEqual('2027-01-04T11:30:00+00:00', next(x for x in current if x['phase'] == 'start')['scheduled_at'])
        self.now += timedelta(minutes=30)
        due = self.ok('/device/reminders', native=True)['reminders']; first = next(x for x in due if x['session_id'] == sid)
        self.ok('/device/reminders/ack', {'id': first['id']}, native=True)
        self.now += timedelta(minutes=30); self.refresh()
        self.assertFalse(any(x['id'] == first['id'] for x in self.ok('/device/schedule', native=True)['reminders']))
        self.now += timedelta(hours=1)
        due = [x for x in self.ok('/device/reminders', native=True)['reminders'] if x['session_id'] == sid]
        self.assertEqual(['follow_up'], [x['phase'] for x in due])
        self.ok('/v8/rest', {'session_ids': [sid]})
        self.assertFalse(any(x['session_id'] == sid for x in self.ok('/device/schedule', native=True)['reminders']))
        self.assertEqual(400, self.call('/v8/routines', {'id': rid, 'reminder_offset_minutes': 5})['status'])

    def test_two_miss_review_and_completed_rest_return_are_private_optional_prompts(self):
        rid = self.routine(); self.now += timedelta(days=2, hours=5); self.refresh()
        review = self.ok('/v8/review')['weekly_review']['routines'][0]
        self.assertTrue(review['review_prompt'])
        self.ok('/v8/rest', {'routine_ids': [rid], 'sessions': 1})
        self.now += timedelta(days=2); self.refresh()
        self.assertTrue(self.ok('/v8/review')['weekly_review']['routines'][0]['return_due'])
        self.ok('/v8/rest', {'action': 'resume'})
        self.assertFalse(self.ok('/v8/review')['weekly_review']['routines'][0]['return_due'])

    def test_new_auto_digest_terms_are_invited_and_accepted_then_queue_one_settled_previous_week(self):
        rid = self.routine(mode='pledged'); gid = self.group(rid, notification_mode='digest', auto_digest=True, digest_day=0, digest_time='18:00')
        invite = self.s['outbox'][0]['message']; self.assertIn('Automatic summary after each completed period', invite)
        self.assertTrue(self.s['agreements'][0].get('auto_digest_activated_at'))
        due = self.ok('/device/pledge-alerts', native=True)['next_due_at']; self.assertEqual('2027-01-11T18:00:00+00:00', due)
        self.now = datetime(2027, 1, 11, 17, tzinfo=timezone.utc); self.refresh()
        self.assertFalse(any(m.get('automatic') for m in self.s['outbox']))
        self.now += timedelta(hours=1); self.refresh(); self.refresh()
        messages = [m for m in self.s['outbox'] if m.get('automatic')]
        self.assertEqual(1, len(messages)); self.assertEqual('2027-01-04', messages[0]['digest_period'])
        self.assertEqual('held', messages[0]['status']); self.assertEqual(gid, messages[0]['agreement_id'])
        self.assertNotIn('unwell', messages[0]['message'].lower()); self.assertNotIn('usage', messages[0]['message'].lower())

    def test_existing_manual_digest_is_not_silently_automated_and_no_retrospective_flood(self):
        rid = self.routine(mode='pledged'); self.group(rid, notification_mode='digest')
        self.now += timedelta(days=40); self.refresh()
        self.assertFalse(any(m.get('automatic') for m in self.s['outbox']))
        self.setUp(); rid = self.routine(mode='pledged'); self.group(rid, notification_mode='digest', auto_digest=True)
        self.now += timedelta(days=40); self.refresh()
        self.assertEqual(1, len([m for m in self.s['outbox'] if m.get('automatic')]))

    def test_auto_digest_waits_for_uncertainty_review_and_rest_never_adds_amount(self):
        rid = self.routine(mode='pledged'); self.group(rid, notification_mode='digest', auto_digest=True, positive_summary=True)
        self.now = datetime(2027, 1, 10, 12, tzinfo=timezone.utc); self.refresh()
        sid = next(x for x in self.s['sessions'] if x['opens_at'].startswith('2027-01-10'))['id']
        self.assertEqual(200, self.photo(sid, phase='start', status='uncertain')['status'])
        self.s['sessions'][next(i for i, x in enumerate(self.s['sessions']) if x['id'] == sid)]['review_until'] = '2027-01-12T12:00:00+00:00'
        self.now = datetime(2027, 1, 11, 18, tzinfo=timezone.utc); self.refresh()
        self.assertFalse(any(m.get('automatic') for m in self.s['outbox']))
        self.assertEqual('2027-01-18T18:00:00+00:00', self.ok('/device/pledge-alerts', native=True)['next_due_at'])

    def test_monthly_digest_and_optout_obey_settlement_and_fresh_acceptance(self):
        rid = self.routine(mode='pledged'); self.group(rid, period='monthly', notification_mode='digest', auto_digest=True)
        self.now = datetime(2027, 2, 1, 18, tzinfo=timezone.utc); self.refresh()
        messages = [m for m in self.s['outbox'] if m.get('automatic')]
        self.assertEqual(1, len(messages)); self.assertEqual('2027-01-01', messages[0]['digest_period'])
        g = self.s['agreements'][0]
        self.ok('/device/recipient-reply', {'phone': g['recipient_phone'], 'text': 'GFIT STOP ' + g['id'][:6]}, native=True)
        self.now += timedelta(days=40); self.refresh()
        self.assertEqual(1, len([m for m in self.s['outbox'] if m.get('automatic')]))
        self.assertEqual([], self.ok('/device/pledge-alerts', native=True)['alerts'])

    def test_usage_reflection_cannot_create_or_increase_an_existing_financial_consequence(self):
        rid = self.routine(mode='pledged'); self.group(rid)
        sid = self.session(rid)['id']
        self.now += timedelta(hours=5); self.refresh()
        x = next(x for x in self.s['sessions'] if x['id'] == sid)
        before = deepcopy(self.s['ledger'])
        self.assertEqual(500, sum(row['amount_rupees'] for row in before if row['status'] == 'recorded'))
        self.ok('/v8/settings', {'usage_consent': True})
        self.ok('/device/usage', {'window_id': sid, 'starts_at': x['opens_at'], 'ends_at': x['closes_at'], 'minutes': 27, 'coverage_complete': True}, native=True)
        self.ok('/v8/coach', {'session_id': sid, 'text': 'I was busy at work'})
        self.assertEqual(before, self.s['ledger'])
        self.assertNotIn('27', ' '.join(message['message'] for message in self.s['outbox'] if message['kind'] == 'miss'))
        self.assertTrue(all('private_insight' not in message for message in self.s['outbox']))

    def test_web_payload_cannot_activate_automatic_digest_without_native_friend_acceptance(self):
        rid = self.routine(mode='pledged')
        self.ok('/v8/agreements', {'routine_ids': [rid], 'recipient_name': 'Friend', 'recipient_phone': '+919876543210',
            'notification_mode': 'digest', 'auto_digest': True, 'recipient_status': 'accepted',
            'auto_digest_activated_at': '2020-01-01T00:00:00Z', 'auto_digest_start_period': '2020-01-01'})
        self.assertEqual('pending', self.s['agreements'][0]['recipient_status'])
        self.assertNotIn('auto_digest_activated_at', self.s['agreements'][0])
        self.now += timedelta(days=40); self.refresh()
        self.assertFalse(any(message.get('automatic') for message in self.s['outbox']))

    def test_restore_optional_photo_attempt_does_not_override_protected_rest(self):
        rid = self.routine(flexible=True, slots=[])
        sid = self.ok('/v8/photo-session', {'routine_id': rid})['photo_session_id']
        self.ok('/v8/rest', {'session_ids': [sid]})
        backup = self.ok('/v8/export'); self.ok('/v8/import', {'backup': backup})
        self.assertEqual('rest', next(x for x in self.s['sessions'] if x['id'] == sid)['state'])
        self.assertEqual([], self.s['ledger'])

    def test_hardest_slot_needs_two_actual_observations_and_uses_current_timezone(self):
        self.now = datetime(2027, 1, 4, 0, tzinfo=timezone.utc)
        rid = self.routine(timezone='Asia/Kolkata', slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}])
        self.now += timedelta(days=2); self.refresh()
        first = self.ok('/v8/review')['weekly_review']['routines'][0]
        self.assertIsNone(first['hardest_slot']); self.assertIn('Insufficient', first['slot_review_notice'])
        self.now += timedelta(days=7); self.refresh()
        before = deepcopy((self.s['routines'], self.s['sessions'], self.s['ledger'], self.s['outbox']))
        review = self.ok('/v8/review')['weekly_review']['routines'][0]
        hard = review['hardest_slot']
        self.assertEqual((0, '12:00', '13:00', 'Asia/Kolkata'), (hard['day'], hard['start'], hard['end'], hard['timezone']))
        self.assertEqual((2, 2, 2), (hard['sample'], hard['misses'], hard['planned']))
        self.assertEqual(self.s['routines'][0]['slots'][0]['id'], hard['slot_id'])
        self.assertTrue(hard['requires_confirmation']); self.assertIn('cannot explain why', hard['rationale'])
        self.assertEqual(before, (self.s['routines'], self.s['sessions'], self.s['ledger'], self.s['outbox']))

    def test_hardest_slot_excludes_rest_uncertainty_imported_and_flexible_logs(self):
        rid = self.routine(slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}])
        self.now += timedelta(days=16); self.refresh()
        rows = [x for x in self.s['sessions'] if x['routine_id'] == rid and x['state'] == 'missed']
        rows[0]['state'] = 'rest'; rows[1]['state'] = 'unverified'; rows[2]['imported_evidence_summary'] = {}
        self.assertIsNone(self.ok('/v8/review')['weekly_review']['routines'][0]['hardest_slot'])
        flex = self.routine(name='Flexible', flexible=True, slots=[])
        self.ok('/v8/personal/done', {'routine_id': flex, 'idempotency_key': 'personal'})
        self.assertIsNone(self.ok('/v8/review')['weekly_review']['routines'][1]['hardest_slot'])

    def test_hardest_slot_is_deterministic_and_separate_by_routine_and_mode(self):
        personal = self.routine(slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}, {'day': 1, 'start': '12:00', 'end': '13:00'}])
        pledged = self.routine(name='Run pledge', mode='pledged', slots=[{'day': 2, 'start': '14:00', 'end': '15:00'}])
        self.now += timedelta(days=17); self.refresh()
        review = self.ok('/v8/review')['weekly_review']['routines']
        by_id = {row['routine_id']: row for row in review}
        self.assertEqual(0, by_id[personal]['hardest_slot']['day'])
        self.assertEqual(2, by_id[pledged]['hardest_slot']['day'])
        self.assertEqual(3, by_id[personal]['hardest_slot']['sample'])
        self.assertEqual(3, by_id[pledged]['hardest_slot']['sample'])
        self.assertIn('What made these sessions difficult?', by_id[personal]['review_prompt'])
        self.assertNotIn('revis', by_id[personal]['review_prompt'].lower())

    def test_schedule_preview_classifies_retained_retimed_sessions_as_moved(self):
        rid = self.routine(slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}])
        before = deepcopy(self.s)
        old_slot = self.s['routines'][0]['slots'][0]
        payload = {'routine_id': rid, 'scope': 'weekly', 'effective_date': '2027-01-11',
            'slots': [{**old_slot, 'start': '14:00', 'end': '15:00'}], 'preview': True}
        preview = self.ok('/v8/schedule', payload)['preview']
        self.assertTrue(preview['moved']); self.assertEqual([], preview['removed']); self.assertEqual([], preview['added'])
        self.assertTrue(all(x['from'] != x['to'] for x in preview['moved']))
        self.assertEqual(before, self.s)
        changed_ids = {x['id'] for x in preview['moved']}
        self.ok('/v8/schedule', {**payload, 'preview': False})
        self.assertTrue(all(x['state'] != 'cancelled' for x in self.s['sessions'] if x['id'] in changed_ids))
        removed = self.ok('/v8/schedule', {'routine_id': rid, 'scope': 'weekly', 'effective_date': '2027-01-11',
            'slots': [{'day': 1, 'start': '14:00', 'end': '15:00'}], 'preview': True})['preview']
        self.assertTrue(removed['removed']); self.assertTrue(removed['added']); self.assertEqual([], removed['moved'])

    def test_single_move_preserves_private_reason_without_cloud_sms_or_financial_changes(self):
        rid = self.routine(mode='pledged'); self.group(rid)
        sid = self.session(rid)['id']; reason = 'Private recovery detail sunflower'
        before = deepcopy((self.s['sessions'], self.s['ledger'], self.s['outbox']))
        payload = {'routine_id': rid, 'session_id': sid, 'scope': 'single', 'opens_at': '2027-01-05T15:00:00Z',
                   'closes_at': '2027-01-05T16:00:00Z', 'reason': reason, 'preview': True}
        self.ok('/v8/schedule', payload)
        self.assertEqual(before, (self.s['sessions'], self.s['ledger'], self.s['outbox']))
        self.ok('/v8/schedule', {**payload, 'preview': False})
        x = next(x for x in self.s['sessions'] if x['id'] == sid)
        self.assertEqual(reason, x['reason']); self.assertEqual(reason, x['history'][-1]['reason'])
        self.assertEqual(before[1:], (self.s['ledger'], self.s['outbox']))
        turn = self.ok('/device/coach-begin', {'text': 'Help with ' + reason, 'session_id': sid}, native=True)
        self.assertNotIn(reason, json.dumps(turn['messages']))
        self.assertNotIn(reason, json.dumps(self.s['outbox']))
        bad = self.call('/v8/schedule', {**payload, 'reason': 'a' * 301, 'preview': False})
        self.assertEqual(400, bad['status'])

    def test_unsent_coach_draft_is_bounded_local_only_and_never_sent_or_exported(self):
        rid = self.routine(flexible=True, slots=[])
        fields = {'text': 'An interrupted private question', 'session_id': None}
        self.ok('/v8/drafts', {'key': 'coach', 'fields': fields})
        self.assertEqual(fields, self.ok('/v8/drafts')['drafts']['coach']['fields'])
        self.assertEqual([], self.s['conversation']['messages'])
        self.assertNotIn(fields['text'], json.dumps(self.ok('/v8/export')))
        for bad in ({'text': 'a' * 1001}, {'text': 'hello', 'api_key': 'forbidden'}, {'session_id': '../invalid'}):
            self.assertEqual(400, self.call('/v8/drafts', {'key': 'coach', 'fields': bad})['status'])
        self.ok('/v8/drafts', {'key': 'schedule:' + rid, 'fields': {'reason': 'Private draft reason'}})
        self.now += timedelta(days=8)
        self.assertEqual({}, self.ok('/v8/drafts')['drafts'])
        self.assertEqual([], self.s['conversation']['messages'])

    def test_deliberate_flexible_extra_logs_count_separate_sessions_with_replay_protection(self):
        rid = self.routine(flexible=True, slots=[], weekly_target=3)
        self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'first'})
        self.ok('/v8/personal/done', {'routine_id': rid, 'idempotency_key': 'accidental-repeat'})
        self.assertEqual(1, len(self.s['sessions']))
        extra = {'routine_id': rid, 'idempotency_key': 'deliberate-extra', 'new_log': True}
        self.assertEqual(400, self.call('/v8/personal/done', extra)['status'])
        self.ok('/v8/personal/done', {**extra, 'confirmed_additional': True})
        self.ok('/v8/personal/done', {**extra, 'confirmed_additional': True})
        self.assertEqual(2, sum(x['state'] == 'completed' for x in self.s['sessions']))
        self.ok('/v8/personal/done', {**extra, 'idempotency_key': 'another-intent', 'confirmed_additional': True})
        review = self.ok('/v8/review')['weekly_review']['routines'][0]
        self.assertEqual((3, 0), (review['completed'], review['remaining']))
        self.assertEqual([], self.s['ledger'])
        self.assertEqual(400, self.call('/v8/personal/done', {**extra, 'idempotency_key': 'a' * 81, 'confirmed_additional': True})['status'])

    def test_pending_log_and_comeback_retry_intents_stay_encrypted_workspace_drafts_only(self):
        rid = self.routine(flexible=True, slots=[])
        for key, fields in [('personal_log', {'routine_id': rid, 'date': '2027-01-04', 'idempotency_key': 'private-extra-id'}),
                            ('comeback', {'session_id': 'original-session', 'idempotency_key': 'private-recovery-id'})]:
            self.ok('/v8/drafts', {'key': key, 'fields': fields})
            self.assertEqual(fields, self.ok('/v8/drafts')['drafts'][key]['fields'])
            self.assertNotIn(fields['idempotency_key'], json.dumps(self.ok('/v8/export')))
            self.assertEqual(400, self.call('/v8/drafts', {'key': key, 'fields': {**fields, 'verified': True}})['status'])
        self.assertEqual([], self.s['sessions'])

    def test_fresh_native_photo_comeback_keeps_original_miss_and_amount(self):
        rid = self.routine(mode='pledged', slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}]); self.group(rid)
        original_id = self.session(rid)['id']
        self.now += timedelta(days=1, hours=5); self.refresh()
        original = deepcopy(next(x for x in self.s['sessions'] if x['id'] == original_id)); ledger = deepcopy(self.s['ledger'])
        self.assertEqual('missed', original['state'])
        self.assertEqual(400, self.call('/v8/comeback', {'session_id': original_id, 'idempotency_key': 'recovery', 'verified': True})['status'])
        result = self.ok('/v8/comeback', {'session_id': original_id, 'idempotency_key': 'recovery'})
        sid = result['comeback_session_id']; child = next(x for x in self.s['sessions'] if x['id'] == sid)
        self.assertTrue(child['financial_exempt']); self.assertEqual(original_id, child['comeback_of'])
        self.assertEqual('photo', child['verification'])
        self.assertEqual(400, self.photo(sid, receipt='no-start')['status'])
        self.assertEqual(200, self.photo(sid, phase='start', receipt='recovery-start')['status'])
        self.assertEqual(200, self.photo(sid, receipt='recovery-end')['status'])
        child = next(x for x in self.s['sessions'] if x['id'] == sid)
        self.assertEqual('2027-01-05', child['verified_at'][:10]); self.assertEqual('photo_context', child['completion_source'])
        self.assertEqual(original, next(x for x in self.s['sessions'] if x['id'] == original_id))
        self.assertEqual(ledger, self.s['ledger'])
        self.assertEqual(sid, self.ok('/v8/comeback', {'session_id': original_id, 'idempotency_key': 'recovery'})['comeback_session_id'])
        self.assertEqual(sid, self.ok('/v8/comeback', {'session_id': original_id, 'idempotency_key': 'fresh-click'})['comeback_session_id'])
        review = self.ok('/v8/review')['weekly_review']['routines'][0]
        self.assertEqual((0, 1), (review['completed'], review['comebacks']))

    def test_comeback_expiry_retry_never_adds_miss_and_requires_a_new_start(self):
        rid = self.routine(mode='pledged', slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}]); self.group(rid)
        original = self.session(rid)['id']; self.now += timedelta(days=1, hours=5); self.refresh()
        ledger = deepcopy(self.s['ledger'])
        sid = self.ok('/v8/comeback', {'session_id': original, 'idempotency_key': 'first-recovery'})['comeback_session_id']
        self.assertEqual(200, self.photo(sid, phase='start', receipt='old-recovery-start')['status'])
        self.now += timedelta(hours=4); self.refresh()
        self.assertEqual('unverified', next(x for x in self.s['sessions'] if x['id'] == sid)['state'])
        self.assertEqual(ledger, self.s['ledger'])
        old_deadline = next(x for x in self.s['sessions'] if x['id'] == sid)['response_deadline']
        self.ok('/v8/comeback', {'session_id': original, 'idempotency_key': 'first-recovery'})
        self.assertEqual(old_deadline, next(x for x in self.s['sessions'] if x['id'] == sid)['response_deadline'])
        self.ok('/v8/comeback', {'session_id': original, 'idempotency_key': 'retry-deliberately'})
        self.assertEqual(400, self.photo(sid, receipt='end-with-old-start')['status'])
        self.assertEqual(400, self.photo(sid, phase='start', receipt='old-recovery-start')['status'])
        self.assertEqual(200, self.photo(sid, phase='start', receipt='new-recovery-start')['status'])
        self.assertEqual(200, self.photo(sid, receipt='new-recovery-end')['status'])
        self.assertEqual(ledger, self.s['ledger'])

    def test_friend_comeback_uses_original_accepted_method_and_cannot_be_photo_or_web_verified(self):
        rid = self.routine(mode='pledged', verification='friend', slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}]); self.group(rid)
        original = self.session(rid)['id']; self.now += timedelta(days=1, hours=5); self.refresh()
        ledger = deepcopy(self.s['ledger'])
        sid = self.ok('/v8/comeback', {'session_id': original, 'idempotency_key': 'friend-recovery'})['comeback_session_id']
        self.assertEqual(400, self.photo(sid, phase='start')['status'])
        self.ok('/v8/sessions/action', {'session_id': sid, 'action': 'attestation'})
        group = self.s['agreements'][0]; code = group['challenges'][-1]['code']
        self.ok('/device/recipient-reply', {'phone': group['recipient_phone'], 'text': 'GFIT DONE ' + code}, native=True)
        self.assertEqual('friend_confirmed', next(x for x in self.s['sessions'] if x['id'] == sid)['completion_source'])
        self.assertEqual('missed', next(x for x in self.s['sessions'] if x['id'] == original)['state'])
        self.assertEqual(ledger, self.s['ledger'])

    def test_checkin_ten_minute_buffer_latest_only_and_ack_does_not_change_financial_state(self):
        rid = self.routine(mode='pledged', slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}, {'day': 0, 'start': '13:00', 'end': '14:00'}]); self.group(rid)
        self.now += timedelta(hours=2, minutes=9); self.refresh()
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.now += timedelta(minutes=1)
        early = self.ok('/v8/coach/check-in')['checkin']; self.assertTrue(early['fullscreen'])
        self.assertNotIn('missed', early['greeting'].lower())
        self.now += timedelta(hours=1)
        current = self.ok('/v8/coach/check-in')['checkin']
        self.assertNotEqual(early['session_id'], current['session_id'])
        before = deepcopy((self.s['sessions'], self.s['ledger'], self.s['outbox']))
        self.ok('/v8/coach/check-in/ack', {**{key: current[key] for key in ('checkin_id', 'session_id')}, 'status': 'shown'})
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.ok('/v8/coach/check-in/ack', {**{key: current[key] for key in ('checkin_id', 'session_id')}, 'status': 'dismissed'})
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.assertEqual(before, (self.s['sessions'], self.s['ledger'], self.s['outbox']))
        self.assertNotIn('coach_checkins', self.ok('/v8/export')['state'])

    def test_checkin_quiet_mute_optout_photo_uncertainty_and_stale_ack_guards(self):
        rid = self.routine(slots=[{'day': 0, 'start': '12:00', 'end': '13:00'}])
        sid = self.session(rid)['id']; self.now += timedelta(hours=2, minutes=10); self.refresh()
        self.ok('/v8/settings', {'quiet_start': '13:00', 'quiet_end': '15:00'})
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.ok('/v8/settings', {'quiet_start': '21:00', 'quiet_end': '08:00', 'mute_coach': True})
        current = self.ok('/v8/coach/check-in')['checkin']; self.assertFalse(current['spoken_allowed'])
        self.assertEqual(400, self.call('/v8/coach/check-in/ack', {'checkin_id': 'forged', 'session_id': sid, 'status': 'shown'})['status'])
        self.ok('/v8/settings', {'coach_checkins_enabled': False})
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.ok('/v8/settings', {'coach_checkins_enabled': True})
        self.ok('/v8/photo-session', {'routine_id': rid, 'session_id': sid})
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])
        self.assertEqual(200, self.photo(sid, status='uncertain')['status'])
        self.assertIsNone(self.ok('/v8/coach/check-in')['checkin'])


if __name__ == '__main__': unittest.main()
