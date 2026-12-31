import unittest
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from backend import routines_v8 as v8
from backend.domain import DomainError


class ConnectedRoutines(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2027,1,4,11,tzinfo=timezone.utc)
        self.w={'version':1,'profile':{'id':'profile','name':'Ari'},'state':{'name':'Ari'},'reminder_receipts':{}}
    def call(self,path,p=None,method=None,native=False):
        return v8.dispatch(self.w,{'path':path,'method':method or ('GET' if p is None else 'POST'),'body':p or {},'native':native},self.now)
    @property
    def s(self):return self.w['state']['experience_v8']
    def routine(self,**kw):
        p={'name':'Gym','activity':'gym','mode':'pledged','timezone':'UTC','slots':[{'day':d,'start':'12:00','end':'13:00'} for d in range(7)]}
        self.call('/v8/routines',{**p,**kw});return self.s['routines'][-1]
    def group(self,rs,**kw):
        self.call('/v8/agreements',{'routine_ids':[r['id'] for r in rs],'recipient_name':'Friend','recipient_phone':'+919876543210','allowed_misses':2,'amount_rupees':500,**kw})
        return self.s['agreements'][-1]
    def accept(self,g):
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
        code=g['challenges'][-1]['code']
        return self.call('/device/recipient-reply',{'phone':g['recipient_phone'],'text':'GFIT JOIN '+code},native=True)
    def current(self,r):return next(x for x in self.s['sessions'] if x['routine_id']==r['id'])
    def advance(self,days=0,hours=0,minutes=0):
        self.now+=timedelta(days=days,hours=hours,minutes=minutes);self.call('/v8/state')
    def test_mixed_personal_does_not_complete_gym(self):
        gym=self.routine();walk=self.routine(name='Walk',activity='walk',mode='personal',flexible=True,slots=[])
        self.call('/v8/personal/done',{'routine_id':walk['id'],'idempotency_key':'walk'})
        self.assertEqual(self.current(gym)['state'],'scheduled')
        self.assertEqual(self.current(walk)['completion_source'],'self_reported')

    def test_undo_flexible_log_never_creates_a_missed_session(self):
        walk=self.routine(name='Walk',activity='walk',mode='personal',flexible=True,slots=[])
        self.call('/v8/personal/done',{'routine_id':walk['id'],'idempotency_key':'walk-one'})
        x=self.current(walk)
        self.call('/v8/sessions/action',{'session_id':x['id'],'action':'undo'})
        self.advance(days=1)
        self.assertEqual(x['state'],'cancelled')
        self.assertFalse(self.s['ledger'])
        self.call('/v8/personal/done',{'routine_id':walk['id'],'idempotency_key':'walk-two'})
        self.assertEqual(sum(v['state']=='completed' for v in self.s['sessions']),1)
    def test_quick_done_idempotency(self):
        r=self.routine(mode='personal',flexible=True,slots=[])
        p={'routine_id':r['id'],'idempotency_key':'one'}
        self.call('/v8/personal/done',p);self.call('/v8/personal/done',p)
        self.assertEqual(len(self.s['sessions']),1)
        self.call('/v8/sessions/action',{'session_id':self.current(r)['id'],'action':'undo'})
        self.assertNotEqual(self.current(r)['state'],'completed')
    def test_pledged_cannot_use_quick_done(self):
        r=self.routine()
        with self.assertRaises(DomainError):self.call('/v8/personal/done',{'routine_id':r['id'],'idempotency_key':'one'})
    def test_flexible_cannot_be_pledged(self):
        with self.assertRaises(DomainError):self.routine(flexible=True,slots=[])
    def test_photo_permission_gate(self):
        self.routine()
        with self.assertRaises(DomainError):self.call('/device/photo-assessment',{})
    def test_native_fresh_photo_sequence(self):
        r=self.routine();x=self.current(r);self.advance(hours=1)
        p={'window_id':x['id'],'activity':'gym','status':'context_match','phase':'end','receipt_id':'e'}
        with self.assertRaises(DomainError):self.call('/device/photo-assessment',p,native=True)
        self.call('/device/photo-assessment',{**p,'phase':'start','receipt_id':'s'},native=True)
        self.call('/device/photo-assessment',p,native=True)
        self.assertEqual(x['completion_source'],'photo_context')
        self.assertEqual(set(x['evidence']['end']),{'status','receipt_id','assessed_at'})
    def test_uncertainty_never_becomes_financial_miss(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);x=self.current(r);self.advance(hours=1)
        self.call('/device/photo-assessment',{'window_id':x['id'],'activity':'gym','status':'uncertain','phase':'start','receipt_id':'s'},native=True)
        self.advance(days=2)
        self.assertEqual(x['state'],'unverified')
        self.assertFalse(any(l['session_id']==x['id'] for l in self.s['ledger']))
    def test_early_skip_not_charged_or_sent_before_cutoff(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);x=self.current(r)
        self.call('/v8/sessions/action',{'session_id':x['id'],'action':'skip'})
        self.assertEqual(self.s['ledger'],[])
        self.assertFalse(any(m['kind']=='miss' for m in self.s['outbox']))
        self.advance(hours=4,minutes=1)
        self.assertEqual(len(self.s['ledger']),1)
        self.assertEqual(self.call('/device/pledge-alerts',native=True)['alerts'],[])
        self.advance(minutes=5)
        self.assertTrue(any(m['kind']=='miss' for m in self.call('/device/pledge-alerts',native=True)['alerts']))
    def test_per_additional_miss(self):
        r=self.routine();g=self.group([r]);self.accept(g)
        self.advance(days=3,hours=5)
        self.assertEqual(g['miss_count'],4)
        self.assertEqual(g['period_total'],1000)
        self.assertEqual(len(self.s['ledger']),2)
    def test_cancel_hold_stays_cancelled(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);self.advance(hours=5)
        m=next(m for m in self.s['outbox'] if m['kind']=='miss')
        self.call('/v8/messages/cancel',{'message_id':m['id']});self.advance(minutes=10)
        self.assertEqual(m['status'],'cancelled')
        self.assertFalse(any(a['id']==m['id'] for a in self.call('/device/pledge-alerts',native=True)['alerts']))
        self.assertEqual(len([a for a in self.s['outbox'] if a['kind']=='miss']),1)
    def test_rest_cancels_related_pending_amount(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);x=self.current(r);self.advance(hours=5)
        self.call('/v8/rest',{'session_ids':[x['id']]})
        self.assertEqual(x['state'],'rest');self.assertEqual(g['period_total'],0)
        self.assertEqual(next(m for m in self.s['outbox'] if m['kind']=='miss')['status'],'cancelled_by_correction')
    def test_shared_and_separate_groups(self):
        for mode,count in [('shared',1),('separate',2)]:
            with self.subTest(mode=mode):
                self.setUp();a=self.routine();b=self.routine(name='Run',activity='run',slots=[{'day':d,'start':'14:00','end':'15:00'} for d in range(7)])
                self.group([a,b],allowance_mode=mode)
                self.assertEqual(len(self.s['agreements']),count)
                for g in self.s['agreements']:self.accept(g)
                self.advance(hours=7)
                self.assertEqual(sum(g['miss_count'] for g in self.s['agreements']),2)
                self.assertEqual(sum(g['period_total'] for g in self.s['agreements']),0)
    def test_invite_contains_all_accepted_terms(self):
        r=self.routine(verification='friend');g=self.group([r],positive_summary=True,notification_mode='digest');self.accept(g)
        message=next(m['message'] for m in self.s['outbox'] if m['kind']=='invite')
        for term in ['Gym','500','2','weekly','120','moves','friend','rest','digest','summaries on','STOP']:
            self.assertIn(term.lower(),message.lower())
    def test_join_sender_and_expiry(self):
        r=self.routine();g=self.group([r]);self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'});code=g['challenges'][-1]['code']
        self.assertFalse(self.call('/device/recipient-reply',{'phone':'+919999999999','text':'GFIT JOIN '+code},native=True)['ok'])
        self.advance(days=4)
        self.assertFalse(self.call('/device/recipient-reply',{'phone':g['recipient_phone'],'text':'GFIT JOIN '+code},native=True)['ok'])
    def test_stop_cancels_pending_alerts(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);self.advance(hours=5)
        self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT STOP '+g['id'][:6]},native=True)
        self.assertEqual(g['recipient_status'],'opted_out')
        self.assertEqual(self.call('/device/pledge-alerts',native=True)['alerts'],[])
    def test_friend_attestation_distinct_from_photo(self):
        r=self.routine(verification='friend');g=self.group([r]);self.accept(g);x=self.current(r);self.advance(hours=1)
        self.call('/v8/sessions/action',{'session_id':x['id'],'action':'attestation'})
        code=g['challenges'][-1]['code']
        self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT DONE '+code},native=True)
        self.assertEqual(x['completion_source'],'friend_confirmed')
    def test_closure_requires_actual_friend_reply(self):
        r=self.routine();g=self.group([r]);self.accept(g)
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'close'})
        self.assertEqual(g['status'],'closure_pending')
        self.call('/device/recipient-reply',{'phone':g['recipient_phone'],'text':'GFIT CLOSE '+g['challenges'][-1]['code']},native=True)
        self.assertEqual(g['status'],'closed')
    def test_single_move_preserves_original_period_and_id(self):
        r=self.routine();g=self.group([r]);self.accept(g);x=self.current(r);identifier=x['id'];original=x['original_opens_at']
        self.call('/v8/schedule',{'routine_id':r['id'],'session_id':identifier,'scope':'single','opens_at':'2027-01-05T10:00','closes_at':'2027-01-05T11:00','preview':False})
        moved=v8.find(self.s['sessions'],identifier)
        self.assertEqual(moved['original_opens_at'],original);self.assertEqual(moved['reschedule_count'],1)
    def test_weekly_edit_preview_is_non_mutating(self):
        r=self.routine();before=deepcopy(self.s['sessions'])
        p={'routine_id':r['id'],'scope':'weekly','effective_date':'2027-01-11','slots':[{'day':0,'start':'16:00','end':'17:00'}],'preview':True}
        result=self.call('/v8/schedule',p)
        self.assertEqual(before,self.s['sessions']);self.assertTrue(result['preview']['removed'])
        self.call('/v8/schedule',{**p,'preview':False})
        self.assertTrue(any(x['opens_at'].startswith('2027-01-11T16:00') for x in self.s['sessions']))
    def test_overlapping_routines_rejected(self):
        self.routine()
        with self.assertRaises(DomainError):self.routine(name='Overlap')
    def test_restore_at_welcome_preserves_descriptive_history(self):
        r=self.routine(mode='personal',flexible=True,slots=[]);self.call('/v8/personal/done',{'routine_id':r['id'],'idempotency_key':'a'})
        backup=self.call('/v8/export');self.w={'version':1,'profile':None,'state':None}
        self.call('/v8/import',{'backup':backup})
        self.assertIsNotNone(self.w['profile']);self.assertEqual(self.s['sessions'][0]['completion_source'],'imported')
        self.assertEqual(self.s['outbox'],[])
    def test_coach_rest_proposal_needs_confirmation(self):
        r=self.routine();x=self.current(r)
        self.call('/v8/coach',{'session_id':x['id'],'text':'I feel unwell'})
        self.assertNotEqual(x['state'],'rest')
        self.call('/v8/coach/confirm',{'proposal_id':self.s['conversation']['proposal']['id']})
        self.assertEqual(x['state'],'rest')
    def test_parse_draft_never_saves(self):
        result=self.call('/v8/parse-plan',{'text':'Gym Monday Wednesday Friday 5 to 6 in the evening. Walk whenever I can.'})
        self.assertEqual(len(result['drafts']),2);self.assertEqual(self.s['routines'],[])
        self.assertEqual(result['drafts'][0]['slots'][0]['start'],'17:00')
        self.assertTrue(result['drafts'][1]['flexible'])

    def test_spoken_week_asks_meridiem_and_preserves_flexible_target(self):
        description = 'Gym Monday, Wednesday and Friday at half past five. I also walk three times a week.'
        result = self.call('/v8/parse-plan', {'text':description, 'timezone':'Asia/Kolkata'})
        gym, walk = result['drafts']
        self.assertEqual(result['source_text'], description)
        self.assertEqual(gym['days'], [0,2,4])
        self.assertEqual(gym['time_options'], [{'start':'05:30','end':None}, {'start':'17:30','end':None}])
        self.assertEqual(gym['slots'], [])
        self.assertCountEqual(gym['missing_fields'], ['meridiem','end'])
        self.assertEqual(walk['weekly_target'], 3)
        self.assertTrue(walk['flexible'])
        self.assertEqual(walk['timezone'], 'Asia/Kolkata')
        self.assertEqual(self.s['routines'], [])

    def test_weekday_range_and_unambiguous_duration_are_preserved(self):
        result = self.call('/v8/parse-plan', {'text':'Yoga Tuesday to Friday at quarter to noon for 45 minutes. Run Sunday from 11 a.m. to 1 p.m.'})
        yoga, running = result['drafts']
        self.assertEqual(yoga['name'], 'Yoga')
        self.assertEqual(yoga['slots'], [{'day':d, 'start':'11:45', 'end':'12:30'} for d in [1,2,3,4]])
        self.assertEqual(running['slots'], [{'day':6, 'start':'11:00', 'end':'13:00'}])
        self.assertEqual(running['duration_minutes'], 120)

    def test_week_parser_keeps_unsupported_values_for_manual_review(self):
        result = self.call('/v8/parse-plan', {'text':'Swim after work. Gym Tuesday at 17:30 and Wednesday at 18:00. I don’t run on Sunday.'})
        gym, = result['drafts']
        self.assertEqual(gym['days'], [1,2])
        self.assertEqual(gym['slots'], [])
        self.assertIn('timing', gym['missing_fields'])
        self.assertCountEqual(result['unparsed'], ['Swim after work', 'I don’t run on Sunday'])

    def test_save_week_creates_repeating_slots_and_flexible_goal_once(self):
        request = {'idempotency_key':'first-week', 'routines':[
            {'name':'Gym', 'activity':'gym', 'timezone':'UTC',
             'slots':[{'day':d, 'start':'17:30', 'end':'18:30'} for d in [0,2,4]]},
            {'name':'Walk', 'activity':'walk', 'timezone':'UTC', 'flexible':True, 'weekly_target':3},
        ]}
        saved = self.call('/v8/routines/batch', request)
        repeated = self.call('/v8/routines/batch', request)
        self.assertEqual(saved['saved_routine_ids'], repeated['saved_routine_ids'])
        self.assertNotIn('weekly_plan_receipts', repeated['state'])
        self.assertNotIn('weekly_plan_receipts', self.call('/v8/export')['state'])
        gym, walk = self.s['routines']
        self.assertEqual(walk['weekly_target'], 3)
        dates = [x['opens_at'][:10] for x in self.s['sessions'] if x['routine_id']==gym['id']]
        self.assertEqual(dates[:6], ['2027-01-04','2027-01-06','2027-01-08','2027-01-11','2027-01-13','2027-01-15'])
        self.assertFalse(any(x['routine_id']==walk['id'] for x in self.s['sessions']))
        edited = deepcopy(request)
        edited['routines'][1]['weekly_target'] = 5
        with self.assertRaises(DomainError):
            self.call('/v8/routines/batch', edited)
        self.assertEqual(len(self.s['routines']), 2)

    def test_save_week_rolls_back_all_entries_for_conflicts_or_pledges(self):
        gym = {'name':'Gym', 'activity':'gym', 'timezone':'UTC', 'slots':[{'day':0,'start':'17:30','end':'18:30'}]}
        walk = {'name':'Walk', 'activity':'walk', 'timezone':'UTC', 'slots':[{'day':0,'start':'18:00','end':'19:00'}]}
        for problem in (walk, {**walk, 'mode':'pledged'}):
            with self.assertRaises(DomainError):
                self.call('/v8/routines/batch', {'idempotency_key':'new-week','routines':[gym, problem]})
            self.assertEqual(self.s['routines'], [])
            self.assertEqual(self.s['sessions'], [])
            self.assertEqual(self.s['changes'], [])
            self.assertFalse(self.s.get('weekly_plan_receipts'))

    def test_speech_values(self):
        self.assertEqual(v8.number_words(125000),'one lakh twenty five thousand')
        self.assertEqual(v8.spoken_time(datetime(2027,1,1,17,5)),'five oh five in the evening')

    def test_pending_amendment_keeps_accepted_move_and_response_terms(self):
        r=self.routine();g=self.group([r],max_reschedules=2,response_minutes=120);self.accept(g)
        x=self.current(r)
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'amend','amount_rupees':900,'max_reschedules':0,'response_minutes':15})
        self.assertEqual((g['amount_rupees'],r['max_reschedules'],r['response_minutes']),(500,2,120))
        self.call('/v8/sessions/action',{'session_id':x['id'],'action':'move','opens_at':'2027-01-05T10:00Z','closes_at':'2027-01-05T10:30Z'})
        self.assertEqual(x['duration_minutes'],30)
        self.assertEqual(x['response_deadline'],'2027-01-05T12:30:00+00:00')

    def test_accepted_amendment_applies_only_to_original_future_period(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g)
        self.call('/v8/state');original=self.current(r);old_snapshot=deepcopy(original['group_snapshot'])
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'amend','amount_rupees':900,'response_minutes':15})
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
        pending=g['pending_amendment'];code=pending['challenges'][-1]['code']
        self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT JOIN '+code},native=True)
        self.assertEqual(g['amount_rupees'],500)
        self.advance(days=7)
        self.assertEqual(g['amount_rupees'],900)
        self.assertEqual(original['group_snapshot'],old_snapshot)
        future=next(x for x in self.s['sessions'] if x['opens_at'].startswith('2027-01-11T12:00'))
        self.assertEqual((future['group_snapshot']['version'],future['group_snapshot']['amount_rupees']),(2,900))
        self.assertEqual(future['response_deadline'],'2027-01-11T13:15:00+00:00')

    def test_cancel_amendment_invalidates_join_and_retains_current_terms(self):
        r=self.routine();g=self.group([r]);self.accept(g)
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'amend','amount_rupees':900})
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
        code=g['pending_amendment']['challenges'][-1]['code']
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'cancel_invite'})
        result=self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT JOIN '+code},native=True)
        self.assertFalse(result['ok']);self.assertEqual(g['amount_rupees'],500)
        self.assertNotIn('pending_amendment',g)

    def test_optout_cannot_be_undone_by_unused_join_or_future_amendment(self):
        r=self.routine();g=self.group([r]);self.accept(g)
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'amend','amount_rupees':900})
        self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
        code=g['pending_amendment']['challenges'][-1]['code']
        self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT STOP '+g['id'][:6]},native=True)
        self.assertFalse(self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT JOIN '+code},native=True)['ok'])
        self.advance(days=8);self.assertEqual(g['recipient_status'],'opted_out')

    def test_photo_review_never_accepts_a_next_day_capture(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);x=self.current(r);self.advance(hours=1)
        self.call('/device/photo-assessment',{'window_id':x['id'],'activity':'gym','phase':'start','status':'uncertain','receipt_id':'unclear'},native=True)
        self.advance(hours=20)
        with self.assertRaises(DomainError):self.call('/device/photo-assessment',{'window_id':x['id'],'activity':'gym','phase':'start','status':'context_match','receipt_id':'next-day'},native=True)
        self.assertEqual(x['state'],'unverified');self.assertEqual(g['period_total'],0)

    def test_archive_preserves_current_accepted_period_and_photo_access(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g);x=self.current(r)
        self.call('/v8/routines/archive',{'routine_id':r['id']})
        self.assertEqual(x['state'],'scheduled')
        future=next(x for x in self.s['sessions'] if x['original_opens_at'].startswith('2027-01-11'))
        self.assertEqual(future['state'],'cancelled')
        self.advance(hours=1)
        for phase in ('start','end'):self.call('/device/photo-assessment',{'window_id':x['id'],'activity':'gym','phase':phase,'status':'context_match','receipt_id':phase},native=True)
        self.assertEqual(x['state'],'completed')

    def test_current_accepted_period_repeating_edit_is_rejected(self):
        r=self.routine();g=self.group([r]);self.accept(g);self.call('/v8/state');before=deepcopy(self.s['sessions'])
        with self.assertRaises(DomainError):self.call('/v8/schedule',{'routine_id':r['id'],'scope':'weekly','effective_date':'2027-01-05','slots':[{'day':0,'start':'18:00','end':'19:00'}],'preview':False})
        self.assertEqual(self.s['sessions'],before)

    def test_sms_segmentation_counts_unicode_and_gsm_extensions(self):
        self.assertEqual(v8.sms_parts('A'*160),1)
        self.assertEqual(v8.sms_parts('^'*81),2)
        self.assertEqual(v8.sms_parts('क'*71),2)
        self.assertEqual(v8.sms_parts('😀'*36),2)
        r=self.routine();g=self.group([r]);self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
        m=self.s['outbox'][-1]
        self.assertEqual(m['sms_parts'],v8.sms_parts(m['message']))
        self.call('/device/sms-capability',{k:True for k in ('enabled','permission_granted','sim_available','allowance_confirmed')},native=True)
        self.assertFalse(self.call('/device/pledge-alerts/authorize',{'id':m['id']},native=True)['allowed'])
        self.advance(minutes=5)
        response=self.call('/device/pledge-alerts/authorize',{'id':m['id']},native=True)
        self.assertTrue(response['allowed']);self.assertEqual(response['max_parts'],m['sms_parts'])
        self.assertFalse(self.call('/device/pledge-alerts/authorize',{'id':m['id']},native=True)['allowed'])

    def test_native_transport_routes_cannot_be_called_from_web(self):
        for path,method,p in [('/device/recipient-reply','POST',{'sender':'+919876543210','body':'GFIT STOP ABCDEF'}),('/device/pledge-alerts','GET',None),('/device/sms-capability','POST',{'enabled':True}),('/device/settlement','POST',{})]:
            with self.subTest(path=path),self.assertRaises(DomainError):self.call(path,p,method=method)

    def test_restore_retains_whitelisted_ui_preferences_with_fresh_consent(self):
        self.call('/v8/settings',{'voice_id':'en-in-local','large_text':True,'usage_consent':True,'sms_capability':{'enabled':True}})
        backup=self.call('/v8/export');self.w={'profile':None,'state':None}
        self.call('/v8/import',{'backup':backup})
        self.assertEqual(self.s['preferences']['voice_id'],'en-in-local');self.assertTrue(self.s['preferences']['large_text'])
        self.assertFalse(self.s['preferences']['usage_consent']);self.assertEqual(self.s['sms_capability'],{})
        self.assertNotIn('sms_capability',self.s['preferences'])

    def test_resume_rest_reopens_only_future_protected_sessions(self):
        r=self.routine(mode='personal');x=self.current(r)
        self.call('/v8/rest',{'sessions':2});self.assertEqual(x['state'],'rest')
        self.call('/v8/rest',{'action':'resume'});self.assertEqual(x['state'],'scheduled')

    def test_settlement_requires_accepted_terms_and_never_marks_bank_verified(self):
        r=self.routine();g=self.group([r],allowed_misses=0,upi_id='friend@bank');self.accept(g);self.advance(hours=5)
        result=self.call('/device/settlement',{'agreement_id':g['id'],'amount_rupees':1,'upi_id':'other@bank'},native=True)
        self.assertEqual(result['amount_rupees'],500);self.assertEqual(result['upi_id'],'friend@bank');self.assertFalse(result['bank_verified'])

    def test_metadata_edit_from_ui_preserves_slot_and_session_ids(self):
        r=self.routine(mode='personal');slot_ids=[x['id'] for x in r['slots']];session_ids=[x['id'] for x in self.s['sessions']]
        self.call('/v8/routines',{'id':r['id'],'goal':'Feel stronger','slots':[{k:v for k,v in slot.items() if k!='id'} for slot in r['slots']]})
        self.assertEqual([x['id'] for x in r['slots']],slot_ids);self.assertEqual([x['id'] for x in self.s['sessions']],session_ids)

    def test_photo_ban_method_change_needs_prospective_fresh_acceptance(self):
        r=self.routine();g=self.group([r]);self.accept(g);self.call('/v8/state');current=self.current(r)
        self.call('/v8/routines',{'id':r['id'],'verification':'friend'})
        self.assertEqual(current['verification'],'photo')
        future=next(x for x in self.s['sessions'] if x['original_opens_at'].startswith('2027-01-11'))
        self.assertEqual(future['verification'],'friend');self.assertIsNone(future['group_snapshot'])
        self.advance(days=7,hours=1)
        with self.assertRaises(DomainError):self.call('/v8/sessions/action',{'session_id':future['id'],'action':'attestation'})

    def test_long_rest_extends_to_newly_generated_sessions_and_resumes_one_routine(self):
        gym=self.routine(mode='personal');walk=self.routine(name='Walk',activity='walk',mode='personal',slots=[{'day':d,'start':'14:00','end':'15:00'} for d in range(7)])
        self.call('/v8/rest',{'routine_ids':[gym['id']],'until_date':'2027-03-01'})
        self.call('/v8/rest',{'routine_ids':[walk['id']],'sessions':2})
        self.call('/v8/rest',{'action':'resume','routine_ids':[walk['id']]})
        self.assertEqual(self.current(walk)['state'],'scheduled');self.assertEqual(self.current(gym)['state'],'rest')
        self.advance(days=36)
        future=[x for x in self.s['sessions'] if x['routine_id']==gym['id'] and x['opens_at'].startswith('2027-02-10')]
        self.assertTrue(future);self.assertEqual(future[0]['state'],'rest')

    def test_long_offline_gap_does_not_drop_planned_sessions_after_horizon(self):
        r=self.routine();g=self.group([r],allowed_misses=0);self.accept(g)
        self.advance(days=50,hours=5)
        xs=[x for x in self.s['sessions'] if x['routine_id']==r['id'] and x['state']=='missed']
        self.assertEqual(len(xs),51)
        self.assertEqual(len(self.s['ledger']),51)

    def test_invite_cannot_accept_changed_schedule_or_cancelled_message(self):
        for cancel in (False,True):
            with self.subTest(cancel=cancel):
                self.setUp();r=self.routine();g=self.group([r])
                self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'})
                code=g['challenges'][-1]['code'];m=self.s['outbox'][-1]
                if cancel:self.call('/v8/messages/cancel',{'message_id':m['id']})
                else:self.call('/v8/schedule',{'routine_id':r['id'],'scope':'weekly','effective_date':'2027-01-11','slots':[{'day':0,'start':'17:00','end':'18:00'}],'preview':False})
                self.assertFalse(self.call('/device/recipient-reply',{'sender':g['recipient_phone'],'body':'GFIT JOIN '+code},native=True)['ok'])
                self.assertEqual(g['recipient_status'],'pending')

    def test_reminders_respect_configured_daytime_quiet_hours_in_routine_timezone(self):
        r=self.routine(mode='personal',timezone='Asia/Kolkata',slots=[{'day':0,'start':'17:00','end':'18:30'}]);x=self.current(r)
        self.call('/v8/settings',{'quiet_start':'15:00','quiet_end':'18:00'})
        schedule=self.call('/device/schedule',native=True)['reminders']
        reminder=next(item for item in schedule if item['session_id']==x['id'])
        self.assertEqual(v8.stamp(reminder['scheduled_at']),datetime(2027,1,4,12,30,tzinfo=timezone.utc))
        self.advance(minutes=45)
        self.assertFalse(any(item['session_id']==x['id'] for item in self.call('/device/reminders',native=True)['reminders']))
        self.advance(minutes=45)
        self.assertTrue(any(item['session_id']==x['id'] for item in self.call('/device/reminders',native=True)['reminders']))

    def test_overnight_quiet_schedule_defers_only_within_session_cutoff(self):
        self.now=datetime(2027,1,4,0,tzinfo=timezone.utc)
        morning=self.routine(mode='personal',slots=[{'day':0,'start':'04:00','end':'09:00'}]);night=self.routine(name='Evening',mode='personal',slots=[{'day':0,'start':'22:00','end':'23:00'}])
        self.call('/v8/settings',{'quiet_start':'21:00','quiet_end':'08:00'})
        items=self.call('/device/schedule',native=True)['reminders']
        first=self.current(morning);late=self.current(night)
        self.assertEqual(v8.stamp(next(item for item in items if item['session_id']==first['id'])['scheduled_at']).hour,8)
        self.assertFalse(any(item['session_id']==late['id'] for item in items))
        self.advance(hours=4)
        self.assertEqual(self.call('/device/reminders',native=True)['reminders'],[])
        self.advance(hours=4)
        self.assertTrue(any(item['session_id']==first['id'] for item in self.call('/device/reminders',native=True)['reminders']))

    def test_equal_quiet_endpoints_leave_reminders_available(self):
        r=self.routine(mode='personal');self.call('/v8/settings',{'quiet_start':'12:00','quiet_end':'12:00'});self.advance(hours=1)
        self.assertTrue(any(item['session_id']==self.current(r)['id'] for item in self.call('/device/reminders',native=True)['reminders']))

    def test_late_delivery_failure_updates_sent_but_unknown_does_not(self):
        r=self.routine();g=self.group([r]);self.call('/v8/agreements/action',{'agreement_id':g['id'],'action':'invite'});m=self.s['outbox'][-1]
        self.call('/device/sms-capability',{k:True for k in ('enabled','permission_granted','sim_available','allowance_confirmed')},native=True)
        self.advance(minutes=5);self.assertTrue(self.call('/device/pledge-alerts/authorize',{'id':m['id']},native=True)['allowed'])
        for status,expected in [('sent','sent'),('unknown','sent'),('failed','failed'),('delivered','delivered'),('failed','delivered'),('unknown','delivered')]:
            self.call('/device/pledge-alerts/receipt',{'id':m['id'],'status':status},native=True)
            self.assertEqual(m['status'],expected)
        self.assertFalse(self.call('/device/pledge-alerts/authorize',{'id':m['id']},native=True)['allowed'])

    def test_coach_next_session_uses_time_order_after_single_move(self):
        r=self.routine(mode='personal');x=self.current(r)
        self.call('/v8/sessions/action',{'session_id':x['id'],'action':'move','opens_at':'2027-01-06T10:00Z','closes_at':'2027-01-06T11:00Z'})
        # Deliberately retain an unsorted store, as native/restore callers may do.
        self.s['sessions'].remove(x);self.s['sessions'].insert(0,x)
        v8.coach(self.s,{'text':'When is my next session?','routine_id':r['id']},self.now)
        self.assertIn('Tuesday',self.s['conversation']['messages'][-1]['text'])


if __name__=='__main__':unittest.main()

