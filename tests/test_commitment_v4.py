import json
import unittest
from datetime import datetime, timedelta, timezone

from backend.offline_api import handle


class PhotoCommitment(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2027,1,4,11,tzinfo=timezone.utc);self.workspace={}
        self.call('/auth/local',{'name':'Aarav'})
        self.call('/commitment',{'activity':'gym','goal':'Show up for strength','reason':'I want more energy in my everyday life.','days':list(range(7)),'time':'12:00','end_time':'13:00','timezone':'UTC','allowed_misses':1,'usage_consent':True,'pledge':{'enabled':True,'amount_rupees':500,'period':'weekly','recipient_name':'Friend','recipient_phone':'+911111111111'}})
        self.window=self.workspace['state']['windows'][0]

    def call(self,path,body=None,*,method=None,native=False,now=None):
        result=json.loads(handle(json.dumps(self.workspace),json.dumps({'path':path,'method':method or ('POST' if body is not None else 'GET'),'body':body or {},'native':native}),(now or self.now).isoformat()))
        if result.get('persist'):self.workspace=result['workspace']
        return result

    def assess(self,phase,status='context_match',receipt=None,now=None,native=True):
        return self.call('/device/photo-assessment',{'window_id':self.window['id'],'activity':'gym','phase':phase,'status':status,'receipt_id':receipt or phase+'-1','assessment':{'photo_base64':'NEVER RETAIN THIS'}},native=native,now=now or self.now+timedelta(hours=1))

    def saved(self):return next(w for w in self.workspace['state']['windows'] if w['id']==self.window['id'])

    def test_photo_flow_has_no_minimum_timer_or_legacy_bypass(self):
        self.assertEqual(self.assess('start')['status'],200)
        self.assertEqual(self.call('/actions',{'action':'finish','window_id':self.window['id']},now=self.now+timedelta(hours=1))['status'],400)
        self.assertEqual(self.assess('end',now=self.now+timedelta(hours=1,seconds=3))['status'],200)
        self.assertEqual(self.saved()['state'],'completed')
        self.assertNotIn('NEVER RETAIN',json.dumps(self.workspace))
        self.assertIn('not proof of exertion',self.saved()['verification'])

    def test_web_cannot_claim_native_evidence(self):
        self.assertEqual(self.assess('start',native=False)['status'],403)
        self.assertIsNone(self.saved()['evidence']['start'])

    def test_end_requires_start_and_receipts_cannot_replay(self):
        self.assertEqual(self.assess('end')['status'],400)
        self.assertEqual(self.assess('start')['status'],200)
        self.assertEqual(self.assess('start')['status'],400)

    def test_uncertain_is_not_completed_or_a_penalty(self):
        self.assertEqual(self.assess('start','uncertain')['status'],200)
        self.call('/state',now=self.now+timedelta(hours=5))
        self.assertNotEqual(self.saved()['state'],'missed')
        self.assertIsNone(self.saved()['verified_at'])
        self.assertEqual(self.workspace['state']['pledge_alerts'],[])

    def test_abandoned_start_does_not_freeze_session_indefinitely(self):
        self.assess('start');self.call('/state',now=self.now+timedelta(hours=5))
        self.assertEqual(self.saved()['state'],'missed')

    def test_rest_cancels_pending_alerts_and_never_catches_up(self):
        state=self.workspace['state']
        state['pledge_alerts']=[{'id':'example','status':'queued'}]
        r=self.call('/rest',{'sessions':3,'window_id':self.window['id']},now=self.now+timedelta(hours=2))
        self.assertEqual(r['status'],200,r)
        self.assertEqual(self.saved()['state'],'rest')
        self.assertEqual(self.workspace['state']['pledge_alerts'][0]['status'],'cancelled_by_rest')
        self.call('/rest/resume',{});self.call('/state',now=self.now+timedelta(days=5))
        self.assertEqual(self.saved()['state'],'rest')

    def test_repeated_skip_counts_once_and_reschedule_preserves_identity(self):
        new_time=(self.now+timedelta(hours=3)).isoformat()
        self.assertEqual(self.call('/session/outcome',{'window_id':self.window['id'],'outcome':'later_today','opens_at':new_time})['status'],200)
        self.assertEqual(self.saved()['id'],self.window['id'])
        self.assertEqual(self.saved()['reschedule_count'],1)
        self.assertEqual(self.call('/session/outcome',{'window_id':self.window['id'],'outcome':'reschedule','opens_at':(self.now+timedelta(days=1)).isoformat()})['status'],400)

    def test_weekly_pledge_event_is_deduplicated_and_never_fakes_recipient_consent(self):
        for win in self.workspace['state']['windows'][:2]:win['state']='missed'
        for _ in range(3):self.call('/state',now=self.now+timedelta(days=2))
        alerts=self.workspace['state']['pledge_alerts']
        self.assertEqual(len(alerts),1)
        self.assertEqual(alerts[0]['status'],'needs_setup')
        self.assertFalse(self.workspace['state']['commitment']['pledge']['verified_recipient'])
        self.assertNotIn('reason',alerts[0]['message'])

    def test_closure_cannot_be_self_approved_even_from_native_without_a_channel(self):
        self.assertEqual(self.call('/closure/request',{})['status'],400)
        self.assertEqual(self.call('/closure/confirm',{'approved':True})['status'],400)
        self.assertEqual(self.call('/device/closure-confirm',{'approved':True},native=True)['status'],400)

    def enable_sms(self):
        return self.call('/device/sms-capability',{'enabled':True,'permission_granted':True,'sim_available':True,'allowance_confirmed':True},native=True)

    def accept_friend(self):
        self.enable_sms();self.call('/pledge/invite',{})
        code=self.workspace['state']['invite_challenge']['code']
        return self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT JOIN '+code},native=True)

    def test_sms_needs_permission_sim_allowance_and_real_native_recipient_reply(self):
        self.call('/pledge/invite',{})
        code=self.workspace['state']['invite_challenge']['code']
        self.assertEqual(self.call('/device/pledge-alerts',native=True)['body']['alerts'],[])
        self.assertEqual(self.call('/device/sms-capability',{'enabled':True})['status'],403)
        self.enable_sms()
        self.assertTrue(self.call('/device/recipient-reply',{'phone':'+912222222222','text':'GFIT JOIN '+code},native=True)['body']['ignored'])
        self.assertFalse(self.workspace['state']['commitment']['pledge']['verified_recipient'])
        self.assertEqual(self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT JOIN '+code})['status'],403)
        self.assertEqual(self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT JOIN '+code},native=True)['body']['kind'],'invite')
        self.assertTrue(self.workspace['state']['commitment']['pledge']['verified_recipient'])
        self.assertTrue(self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT JOIN '+code},native=True)['body']['ignored'])

    def test_prepared_invitation_is_reserved_once_and_has_no_unicode_or_health_data(self):
        self.enable_sms();self.call('/pledge/invite',{})
        first=self.call('/device/pledge-alerts',native=True)['body']['alerts']
        self.assertEqual(len(first),1)
        prepared=first[0];self.assertTrue(prepared['message'].isascii());self.assertLessEqual(len(prepared['message']),160)
        self.assertEqual(self.call('/device/pledge-alerts',native=True)['body']['alerts'],[])
        self.assertTrue(self.call('/device/pledge-alerts/authorize',{'id':prepared['id']},native=True)['body']['allowed'])
        self.call('/device/pledge-alerts/receipt',{'id':prepared['id'],'status':'delivered'},native=True)
        self.call('/device/pledge-alerts/receipt',{'id':prepared['id'],'status':'failed'},native=True)
        self.assertEqual(self.workspace['state']['sms_outbox'][0]['status'],'delivered')

    def test_expired_reply_and_unrelated_sms_are_not_persisted(self):
        self.enable_sms();self.call('/pledge/invite',{})
        code=self.workspace['state']['invite_challenge']['code']
        r=self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT JOIN '+code},native=True,now=self.now+timedelta(days=4))
        self.assertTrue(r['body']['ignored'])
        self.call('/device/recipient-reply',{'phone':'+911111111111','text':'My private bank secret'},native=True)
        self.assertNotIn('bank secret',json.dumps(self.workspace))

    def test_rest_rechecked_after_sms_reservation(self):
        self.accept_friend()
        for win in self.workspace['state']['windows'][:2]:win['state']='missed'
        at=self.now+timedelta(days=2)
        self.call('/state',now=at)
        queued=self.call('/device/pledge-alerts',native=True,now=at)['body']['alerts']
        alert=next(a for a in queued if a['kind']=='pledge')
        affected=self.workspace['state']['windows'][1]['id']
        self.call('/rest',{'sessions':3,'window_id':affected},now=at)
        self.assertFalse(self.call('/device/pledge-alerts/authorize',{'id':alert['id']},native=True,now=at)['body']['allowed'])

    def test_only_friend_reply_can_mutually_close_goal(self):
        self.accept_friend()
        self.assertEqual(self.call('/closure/request',{})['status'],200)
        self.assertEqual(self.workspace['state']['closure']['status'],'awaiting_friend')
        code=self.workspace['state']['closure_challenge']['code']
        self.assertTrue(self.call('/device/recipient-reply',{'phone':'+912222222222','text':'GFIT CLOSE '+code},native=True)['body']['ignored'])
        self.assertEqual(self.call('/device/recipient-reply',{'phone':'+911111111111','text':'GFIT CLOSE '+code},native=True)['body']['kind'],'closure')
        self.assertEqual(self.workspace['state']['closure']['status'],'confirmed_closed')
        self.assertEqual(self.workspace['state']['commitment']['status'],'closed')

    def test_voice_action_requires_explicit_confirmation(self):
        result=self.call('/messages',{'text':'I am feeling low and need rest'})
        self.assertEqual(result['status'],200)
        self.assertNotIn('rest',self.workspace['state'])
        proposed=self.workspace['state']['coach']['proposal']
        self.assertEqual(self.call('/coach/confirm',{'proposal_id':'other'})['status'],400)
        self.assertEqual(self.call('/coach/confirm',{'proposal_id':proposed['id']})['status'],200)
        self.assertTrue(self.workspace['state']['rest']['active'])

    def test_backup_roundtrip_strips_untrusted_media_and_recipient_privileges(self):
        self.assess('start');self.assess('end',now=self.now+timedelta(hours=1,seconds=1))
        backup=self.call('/export')['body'];backup['state']['commitment']['pledge']['verified_recipient']=True
        backup['state']['photos']=['untrusted-image'];backup['state']['windows'][0]['image']='untrusted-image'
        self.assertEqual(self.call('/import',{'backup':backup})['status'],200)
        self.assertNotIn('untrusted-image',json.dumps(self.workspace))
        self.assertFalse(self.workspace['state']['commitment']['pledge']['verified_recipient'])
        self.assertEqual(self.saved()['state'],'completed')

    def test_bad_backup_preserves_workspace(self):
        original=json.dumps(self.workspace)
        self.assertEqual(self.call('/import',{'backup':{'format':'gritfit-local-v4','version':4}})['status'],400)
        self.assertEqual(json.dumps(self.workspace),original)

    def test_uncertain_capture_has_bounded_retry_without_expiry_penalty(self):
        self.assess('start','uncertain')
        late=self.now+timedelta(hours=7)
        self.assertEqual(self.assess('start',receipt='new-start',now=late)['status'],200)
        self.assertEqual(self.assess('end',receipt='new-end',now=late+timedelta(seconds=1))['status'],200)
        self.assertEqual(self.saved()['state'],'completed')

    def test_expired_uncertain_capture_stays_unverified(self):
        self.assess('start','uncertain')
        after=self.now+timedelta(hours=26)
        self.assertEqual(self.assess('start',receipt='too-late',now=after)['status'],400)
        self.assertNotIn(self.saved()['state'],{'missed','allowed_skip','completed'})
        self.assertEqual(self.saved()['evidence_status'],'unverified')

    def test_rest_cannot_rewrite_completed_or_stale_records(self):
        self.assess('start');self.assess('end',now=self.now+timedelta(hours=1,seconds=2))
        self.assertEqual(self.call('/rest',{'sessions':3,'window_id':self.window['id']})['status'],400)
        self.assertEqual(self.saved()['state'],'completed')

    def test_pause_does_not_create_retrospective_misses(self):
        self.call('/actions',{'action':'pause'})
        self.call('/state',now=self.now+timedelta(days=3))
        old=[w for w in self.workspace['state']['windows'] if w['opens_at']<=(self.now+timedelta(days=2)).isoformat()]
        self.assertTrue(all(w['state']=='rest' for w in old))
        self.call('/actions',{'action':'resume'},now=self.now+timedelta(days=3))
        self.assertTrue(all(w['state']=='rest' for w in old))
        self.assertEqual(self.workspace['state']['pledge_alerts'],[])

    def test_reschedule_rejects_an_already_occupied_day(self):
        target=(self.now+timedelta(days=1,hours=5)).isoformat()
        self.assertEqual(self.call('/session/outcome',{'window_id':self.window['id'],'outcome':'reschedule','opens_at':target})['status'],400)

    def test_unpledged_goal_can_close_but_cannot_reactivate(self):
        self.workspace['state']['commitment']['pledge']['enabled']=False
        self.assertEqual(self.call('/closure/request',{})['status'],200)
        self.assertEqual(self.workspace['state']['closure']['status'],'closed')
        self.assertEqual(self.call('/actions',{'action':'resume'})['status'],400)

    def test_sparse_weekly_rest_protects_three_sessions_then_expires(self):
        self.call('/actions',{'action':'cancel'})
        self.call('/commitment',{'activity':'walk','goal':'Walk each Monday','reason':'I want energy for everyday life.','days':[0],'time':'12:00','end_time':'13:00','timezone':'UTC'})
        self.assertEqual(self.call('/rest',{'sessions':3})['status'],200)
        protected=[w for w in self.workspace['state']['windows'] if w['state']=='rest']
        self.assertEqual(len(protected),3)
        end=datetime.fromisoformat(self.workspace['state']['rest']['until'])
        self.call('/state',now=end+timedelta(seconds=1))
        self.assertFalse(self.workspace['state']['rest']['active'])
        self.assertTrue(all(w['state']=='rest' for w in protected))

    def test_web_state_and_export_do_not_leak_native_sms_challenges_or_capability(self):
        self.enable_sms();self.call('/pledge/invite',{})
        secret=self.workspace['state']['invite_challenge']['code']
        public=self.call('/state')['body']['state'];exported=self.call('/export')['body']['state']
        for projection in (public,exported):
            for key in ('invite_challenge','closure_challenge','sms_outbox','sms_capability','photo_receipts'):self.assertNotIn(key,projection)
            self.assertNotIn(secret,json.dumps(projection))
        self.assertIn('invite_challenge',self.workspace['state'])

    def test_proactive_coach_reminder_after_two_actual_misses_is_daily_deduplicated(self):
        at=self.now+timedelta(days=2)
        self.call('/state',now=at)
        self.call('/settings',{'voice_gender':'male','voice_style':'energetic'},now=at)
        result=self.call('/device/reminders',native=True,now=at)['body']['reminders']
        coach=next(i for i in result if i['id'].startswith('coach:'))
        self.assertEqual(coach['voice_gender'],'male');self.assertEqual(coach['voice_style'],'energetic')
        self.assertLessEqual(len(coach['id']),160)
        self.call('/device/reminders/ack',{'id':coach['id']},native=True,now=at)
        self.assertFalse(any(i['id'].startswith('coach:') for i in self.call('/device/reminders',native=True,now=at+timedelta(hours=1))['body']['reminders']))
        self.assertEqual(self.call('/device/reminders/ack',{'id':'invented'},native=True,now=at)['status'],400)

    def test_single_miss_allows_chat_but_not_a_proactive_voice_reminder(self):
        at=self.now+timedelta(hours=5)
        self.call('/state',now=at)
        self.assertTrue(self.workspace['state']['coach']['available'])
        self.assertFalse(self.workspace['state']['coach']['proactive_due'])
        self.assertFalse(any(i['id'].startswith('coach:') for i in self.call('/device/reminders',native=True,now=at)['body']['reminders']))

