"""Gnani turn lifecycle and local proposal gates; no provider is contacted."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import json
import unittest

from backend.offline_api import handle


class GnaniCoachEngine(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2027,1,4,11,tzinfo=timezone.utc)
        self.workspace={}
        self.ok('/auth/local',{'name':'Ari'})
        body=self.ok('/v8/routines',{'name':'Gym','activity':'gym','mode':'pledged','reason':'Private motivation cactus sunrise','timezone':'UTC','slots':[{'day':day,'start':'12:00','end':'13:00'} for day in range(7)]})
        self.rid=body['state']['routines'][0]['id'];self.sid=body['state']['sessions'][0]['id']

    def call(self,path,payload=None,native=False):
        result=json.loads(handle(json.dumps(self.workspace),json.dumps({'path':path,'method':'GET' if payload is None else 'POST','body':payload or {},'native':native}),self.now.isoformat()))
        if result.get('persist'):self.workspace=result['workspace']
        return result

    def ok(self,path,payload=None,native=False):
        result=self.call(path,payload,native)
        self.assertEqual(result['status'],200,result)
        return result['body']

    @property
    def s(self):return self.workspace['state']['experience_v8']

    @property
    def session(self):return next(item for item in self.s['sessions'] if item['id']==self.sid)

    def begin(self,words='What would help today?',session_id=True):
        return self.ok('/device/coach-begin',{'text':words,**({'session_id':self.sid} if session_id else {})},native=True)

    def complete(self,turn,reply='Here is an option to review.',proposal=None,**extra):
        return self.ok('/device/coach-complete',{'request_id':turn['request_id'],'reply':reply,'proposal':proposal,**extra},native=True)

    def confirm(self,body):return self.ok('/v8/coach/confirm',{'proposal_id':body['state']['conversation']['proposal']['id']})

    def test_native_only_lifecycle_and_invalid_context_ids(self):
        for path,payload in [('/device/coach-begin',{'text':'hello','session_id':self.sid}),('/device/coach-complete',{'request_id':'fake','reply':'hello'}),('/device/coach-cancel',{})]:
            with self.subTest(path=path):self.assertEqual(self.call(path,payload)['status'],403)
        self.assertEqual(self.call('/device/coach-begin',{'text':'hello','session_id':'unknown'},native=True)['status'],400)
        self.assertEqual(self.s['conversation']['messages'],[])

    def test_begin_is_bounded_relevant_and_redacts_private_values_from_history(self):
        self.ok('/v8/agreements',{'routine_ids':[self.rid],'recipient_name':'SecretFriend','recipient_phone':'+919876543210','upi_id':'secretfriend@bank','allowed_misses':2,'amount_rupees':500})
        group=self.s['agreements'][0]
        self.ok('/v8/agreements/action',{'agreement_id':group['id'],'action':'invite'})
        challenge=self.s['agreements'][0]['challenges'][-1]['code']
        self.ok('/device/recipient-reply',{'sender':group['recipient_phone'],'body':'GFIT JOIN '+challenge},native=True)
        self.ok('/v8/coach',{'text':'What is my reason?','session_id':self.sid})
        self.s['conversation']['messages'].append({'id':'private-history','role':'coach','text':'SecretFriend +919876543210 secretfriend@bank '+self.s['outbox'][0]['message'],'created_at':self.now.isoformat()})
        self.s['usage']=[{'application':'private-app','minutes':25}]
        self.session['evidence']['start']={'status':'context_match','photo_base64':'hidden-photo-bytes'}
        turn=self.begin('Could I handle this differently?')
        encoded=json.dumps(turn['messages'])
        for private in ('SecretFriend','919876543210','secretfriend@bank','Private motivation cactus sunrise','hidden-photo-bytes','private-app',challenge):self.assertNotIn(private,encoded)
        self.assertIn('allowed_misses',encoded);self.assertIn('amount_rupees',encoded)
        self.assertIn(self.sid,encoded);self.assertIn(self.rid,encoded)
        self.assertLessEqual(sum(len(item['content']) for item in turn['messages']),6500)
        self.assertLessEqual(len(turn['messages']),10)
        self.assertNotIn('pending_request',turn['state']['conversation'])

    def test_paraphrased_rest_waits_for_confirmation_and_keeps_money_unchanged(self):
        turn=self.begin('My body is asking for a couple of days off. Can we make room?')
        body=self.complete(turn,'We can protect the next two sessions.',{'type':'rest','payload':{'routine_ids':[self.rid],'sessions':2}})
        self.assertEqual(self.session['state'],'scheduled');self.assertEqual(self.s['ledger'],[]);self.assertEqual(self.s['outbox'],[])
        self.assertEqual(body['coach_mode'],'gnani');self.assertEqual(body['state']['conversation']['messages'][-1]['provider'],'gnani')
        self.confirm(body)
        self.assertEqual(self.session['state'],'rest');self.assertEqual(self.s['ledger'],[]);self.assertEqual(self.s['outbox'],[])

    def test_paraphrased_move_preserves_original_time_and_uses_normal_rules(self):
        original=self.session['original_opens_at']
        turn=self.begin('A lab runs late. Tomorrow at ten would fit much better.')
        body=self.complete(turn,proposal={'type':'move','payload':{'session_id':self.sid,'opens_at':'2027-01-05T10:00Z','closes_at':'2027-01-05T11:00Z'}})
        self.assertEqual(self.session['reschedule_count'],0)
        self.confirm(body)
        self.assertEqual(self.session['original_opens_at'],original)
        self.assertEqual(self.session['opens_at'],'2027-01-05T10:00:00+00:00');self.assertEqual(self.session['reschedule_count'],1)

    def test_paraphrased_recurring_change_opens_editor_after_confirmation_only(self):
        before=deepcopy(self.s['routines'][0]['slots'])
        turn=self.begin('Evenings keep clashing with classes; mornings might suit my whole week.')
        body=self.complete(turn,proposal={'type':'schedule_editor','payload':{'routine_id':self.rid}})
        result=self.confirm(body)
        self.assertEqual(result['editor'],{'routine_id':self.rid,'scope':'weekly'})
        self.assertEqual(self.s['routines'][0]['slots'],before)
        self.assertIsNone(self.s['conversation']['proposal'])

    def test_fallback_adds_one_actual_offline_reply_without_duplicate_user(self):
        turn=self.begin('I feel unwell today')
        body=self.complete(turn,reply='Ignored fabricated provider text',fallback=True)
        messages=body['state']['conversation']['messages']
        self.assertEqual([item['role'] for item in messages],['user','coach'])
        self.assertEqual(messages[-1]['provider'],'offline');self.assertIn('rest',messages[-1]['text'])
        self.assertNotIn('fabricated',messages[-1]['text']);self.assertEqual(body['coach_mode'],'offline')
        self.assertEqual(self.session['state'],'scheduled')
        self.assertEqual(body['state']['conversation']['proposal']['type'],'rest')

    def test_offline_fallback_does_not_mistake_will_for_illness(self):
        turn=self.begin('When will my next session be?')
        body=self.complete(turn,fallback=True)
        self.assertIsNone(body['state']['conversation']['proposal'])
        self.assertIn('Monday',body['state']['conversation']['messages'][-1]['text'])

    def test_beginning_new_turn_rejects_previous_completion(self):
        earlier=self.begin('First question');current=self.begin('Another question')
        self.assertEqual(self.call('/device/coach-complete',{'request_id':earlier['request_id'],'reply':'Late reply'},native=True)['status'],400)
        self.complete(current,'Current answer')
        self.assertEqual(sum(item['role']=='coach' for item in self.s['conversation']['messages']),1)

    def test_wrong_cancel_id_does_not_cancel_current_but_correct_id_does(self):
        turn=self.begin()
        self.assertFalse(self.ok('/device/coach-cancel',{'request_id':'older-id'},native=True)['cancelled'])
        self.assertTrue(self.ok('/device/coach-cancel',{'request_id':turn['request_id']},native=True)['cancelled'])
        self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'fallback':True},native=True)['status'],400)
        self.assertEqual([item['role'] for item in self.s['conversation']['messages']],['user'])

    def test_turn_expires_and_changed_plan_rejects_stale_completion(self):
        turn=self.begin();self.now+=timedelta(minutes=6)
        self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Too late'},native=True)['status'],400)
        turn=self.begin();self.ok('/v8/sessions/action',{'session_id':self.sid,'action':'skip'})
        self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Old context'},native=True)['status'],400)

    def test_model_cannot_inject_unsafe_action_or_change_another_session(self):
        turn=self.begin();other=self.s['sessions'][1]['id']
        invalid=[{'type':'payment','payload':{'amount_rupees':500}}, {'type':'complete','payload':{'session_id':self.sid}}, {'type':'rest','payload':{'routine_ids':['unrelated'],'sessions':2}}, {'type':'rest','payload':{'session_ids':[other]}}, {'type':'move','payload':{'session_id':other,'opens_at':'2027-01-05T10:00Z','closes_at':'2027-01-05T11:00Z'}}, {'type':'schedule_editor','payload':{'routine_id':'unrelated'}}, {'type':'rest','payload':{'routine_ids':[self.rid],'amount_rupees':0}}]
        for proposal in invalid:
            with self.subTest(proposal=proposal):
                self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Suggestion','proposal':proposal},native=True)['status'],400)
        self.assertEqual(self.session['state'],'scheduled');self.assertEqual(self.s['ledger'],[])
        self.assertEqual([item['role'] for item in self.s['conversation']['messages']],['user'])

    def test_move_proposal_rejects_invalid_time_overlap_and_limit(self):
        turn=self.begin()
        for start,end in [('not-a-time','2027-01-05T11:00Z'),('2027-01-05T12:00Z','2027-01-05T13:00Z'),('2027-01-13T10:00Z','2027-01-13T11:00Z')]:
            proposal={'type':'move','payload':{'session_id':self.sid,'opens_at':start,'closes_at':end}}
            self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Suggestion','proposal':proposal},native=True)['status'],400)

    def test_confirmation_revalidates_changed_context_and_elapsed_move_time(self):
        turn=self.begin();body=self.complete(turn,proposal={'type':'move','payload':{'session_id':self.sid,'opens_at':'2027-01-04T11:05Z','closes_at':'2027-01-04T11:30Z'}})
        proposal_id=body['state']['conversation']['proposal']['id'];self.now+=timedelta(minutes=6)
        self.assertEqual(self.call('/v8/coach/confirm',{'proposal_id':proposal_id})['status'],400)
        turn=self.begin();body=self.complete(turn,proposal={'type':'rest','payload':{'routine_ids':[self.rid],'sessions':2}})
        proposal_id=body['state']['conversation']['proposal']['id']
        self.ok('/v8/sessions/action',{'session_id':self.sid,'action':'skip'})
        self.assertEqual(self.call('/v8/coach/confirm',{'proposal_id':proposal_id})['status'],400)

    def test_reply_bounds_and_plain_text_are_enforced_before_commit(self):
        turn=self.begin()
        for reply in ('x'*2001,'<script>alert(1)</script>','Invalid\x00control',''):
            with self.subTest(reply=reply[:30]):self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':reply},native=True)['status'],400)
        self.assertEqual([item['role'] for item in self.s['conversation']['messages']],['user'])

    def test_export_and_restore_strip_pending_provider_authority(self):
        turn=self.begin();backup=self.ok('/v8/export')
        self.assertNotIn('pending_request',backup['state']['conversation'])
        backup['state']['conversation']['pending_request']=deepcopy(self.s['conversation']['pending_request'])
        restored=self.ok('/v8/import',{'backup':backup})
        self.assertNotIn('pending_request',restored['state']['conversation'])
        self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Injected continuation'},native=True)['status'],400)

    def test_explicit_offline_question_invalidates_inflight_provider_turn(self):
        turn=self.begin();self.ok('/v8/coach',{'text':'When is my next session?','session_id':self.sid})
        self.assertEqual(self.call('/device/coach-complete',{'request_id':turn['request_id'],'reply':'Late provider'},native=True)['status'],400)

    def test_fallback_does_not_describe_unaccepted_terms_as_financial_rules(self):
        self.ok('/v8/agreements',{'routine_ids':[self.rid],'recipient_name':'Friend','recipient_phone':'+919876543210','allowed_misses':2,'amount_rupees':500})
        turn=self.begin('How does the money agreement work?');body=self.complete(turn,fallback=True)
        self.assertIn('no accepted agreement',body['state']['conversation']['messages'][-1]['text'].lower())

    def test_provider_cannot_complete_photo_session_even_with_assertive_reply(self):
        turn=self.begin('I went to the gym; can you mark it done?')
        body=self.complete(turn,'A fresh photo check is still required.')
        self.assertEqual(self.session['state'],'scheduled');self.assertIsNone(self.session['completion_source'])
        self.assertIsNone(body['state']['conversation']['proposal'])

    def test_private_saved_reason_stays_local_but_current_typed_words_are_consented(self):
        local=self.ok('/v8/coach',{'session_id':self.sid,'text':'Remind me why I chose this plan'})
        self.assertIn('Private motivation cactus sunrise',local['state']['conversation']['messages'][-1]['text'])
        context=self.begin('What can I do next?')
        self.assertNotIn('Private motivation cactus sunrise',json.dumps(context['messages']))
        explicit=self.begin('Private motivation cactus sunrise is what I want to discuss now')
        self.assertIn('Private motivation cactus sunrise',explicit['messages'][-1]['content'])
        self.complete(explicit,fallback=True)
        # Any locally quoted motivation is scrubbed again on the next cloud turn.
        later=self.begin('Please help me plan the next step')
        self.assertNotIn('Private motivation cactus sunrise',json.dumps(later['messages']))

    def test_known_recipient_phone_format_variants_are_redacted(self):
        self.ok('/v8/agreements',{'routine_ids':[self.rid],'recipient_name':'Friend','recipient_phone':'+919876543210','amount_rupees':500})
        context=self.begin('Please avoid sharing +91 98765-43210 or (98765) 43210')
        self.assertNotIn('98765',json.dumps(context['messages']))

    def test_unwell_voice_is_warm_for_cloud_and_offline_despite_energetic_preference(self):
        self.ok('/v8/settings',{'voice_style':'energetic'})
        turn=self.begin('I feel unwell and need room to recover')
        cloud=self.complete(turn,'Take the space you need.',voice_style='energetic',voice_id='untrusted-provider-voice')
        message=cloud['state']['conversation']['messages'][-1]
        self.assertEqual(message['voice_style'],'warm');self.assertNotIn('voice_id',message)
        turn=self.begin('I feel low today');fallback=self.complete(turn,fallback=True)
        self.assertEqual(fallback['state']['conversation']['messages'][-1]['voice_style'],'warm')
        local=self.ok('/v8/coach',{'session_id':self.sid,'text':'When will my next session be?'})
        self.assertEqual(local['state']['conversation']['messages'][-1]['voice_style'],'energetic')

    def test_current_protected_rest_keeps_gentle_voice_for_contextual_followup(self):
        self.ok('/v8/settings',{'voice_style':'energetic'})
        self.ok('/v8/rest',{'session_ids':[self.sid]})
        turn=self.begin('What should I do next?');cloud=self.complete(turn,'We can take this gently.')
        self.assertEqual(cloud['state']['conversation']['messages'][-1]['voice_style'],'warm')

    def test_expired_rest_history_does_not_override_future_session_context(self):
        self.ok('/v8/settings',{'voice_style':'energetic'})
        self.ok('/v8/rest',{'routine_ids':[self.rid],'until_date':'2027-01-04'})
        self.now+=timedelta(days=1)
        self.ok('/v8/state')
        self.sid=next(item['id'] for item in self.s['sessions'] if item['opens_at'].startswith('2027-01-05T12:00'))
        turn=self.begin('When is my next session?')
        self.assertIsNone(self.s['conversation']['pending_request']['context']['protected_rest'])
        reply=self.complete(turn,'Your next session is today at noon.')
        self.assertEqual(reply['state']['conversation']['messages'][-1]['voice_style'],'energetic')


if __name__=='__main__':unittest.main()
