import hashlib
import hmac
import base64
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.domain import act, seed_demo
from backend.integrations import ExternalRuntime, queue


@patch.dict(os.environ, {"GRITFIT_FREE_ONLY": "false"})
class ExternalConnections(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.app=create_app(Path(self.tmp.name)/'db.sqlite');self.client=TestClient(self.app)

    def tearDown(self):
        self.client.close();self.tmp.cleanup()

    def test_webhook_verification_handshake(self):
        with patch.dict(os.environ,{'WHATSAPP_VERIFY_TOKEN':'test-verify'}):
            r=self.client.get('/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=test-verify&hub.challenge=12345')
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.text,'12345')

    def test_signed_webhook_is_deduplicated(self):
        payload={'entry':[{'changes':[{'value':{'messages':[{'id':'wamid.test1','from':'911111111111','type':'text','text':{'body':'done'}}]}}]}]}
        raw=json.dumps(payload).encode()
        sig='sha256='+hmac.new(b'test-secret',raw,hashlib.sha256).hexdigest()
        with patch.dict(os.environ,{'WHATSAPP_APP_SECRET':'test-secret'}):
            r=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':sig})
            second=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':sig})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(second.status_code,200)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM webhook_receipts').fetchone()[0],1)

    def test_signed_whatsapp_workout_claim_is_unverified_and_idempotent(self):
        state=seed_demo();state['demo']=False;state['external_opt_in']=True
        state['external_phone']='+911111111111';state['external_consented_at']=state['clock']
        user_id='whatsapp-claim-test'
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, 0, 0)',(user_id,json.dumps(state)))
        payload={'entry':[{'changes':[{'value':{'messages':[{'id':'wamid.claimed','from':'911111111111',
                 'type':'text','text':{'body':'I completed my workout'}}]}}]}]}
        raw=json.dumps(payload,separators=(',',':')).encode()
        signature='sha256='+hmac.new(b'test-secret',raw,hashlib.sha256).hexdigest()
        with patch.dict(os.environ,{'WHATSAPP_APP_SECRET':'test-secret'}):
            first=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':signature})
            second=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':signature})
        self.assertEqual(first.status_code,200,first.text);self.assertEqual(second.status_code,200)
        with self.app.state.store.connect() as db:
            saved=json.loads(db.execute('SELECT state FROM users WHERE id=?',(user_id,)).fetchone()['state'])
        claims=[item for item in saved['events'] if item['type']=='checkin.claimed']
        self.assertEqual(len(claims),1)
        window=next(w for w in saved['windows'] if w['id']==state['windows'][0]['id'])
        self.assertEqual(window['stake_status'],'AUTHORIZED');self.assertIsNone(window['verified_at'])

    def test_signed_pinelabs_webhook_reconciles_canonical_order(self):
        state=seed_demo();state['demo']=False
        user_id='pinelabs-webhook-test';window=state['windows'][0]
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, 0, 0)',(user_id,json.dumps(state)))
            db.execute('INSERT INTO external_stakes VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (window['id'],user_id,'GF-webhook-order','order-webhook',500,'CREATED',None))
        payload={'event_type':'ORDER_AUTHORIZED','data':{'order_id':'order-webhook',
                 'merchant_order_reference':'GF-webhook-order','status':'AUTHORIZED'}}
        raw=json.dumps(payload,separators=(',',':')).encode()
        secret=base64.b64encode(b'pine-test-secret').decode()
        webhook_id='pine-webhook-1';timestamp=str(int(datetime.now(timezone.utc).timestamp()))
        signed=webhook_id.encode()+b'.'+timestamp.encode()+b'.'+raw
        signature='v1,'+base64.b64encode(hmac.new(base64.b64decode(secret),signed,hashlib.sha256).digest()).decode()
        with patch.dict(os.environ,{'PINELABS_WEBHOOK_SECRET':secret}), \
                patch('backend.integrations.PineLabs.get',return_value={'order_id':'order-webhook','status':'AUTHORIZED'}):
            response=self.client.post('/webhooks/pinelabs',content=raw,headers={
                'webhook-id':webhook_id,'webhook-timestamp':timestamp,'webhook-signature':signature})
        self.assertEqual(response.status_code,200,response.text)
        with self.app.state.store.connect() as db:
            status=db.execute('SELECT status FROM external_stakes WHERE window_id=?',(window['id'],)).fetchone()[0]
            saved=json.loads(db.execute('SELECT state FROM users WHERE id=?',(user_id,)).fetchone()['state'])
        self.assertEqual(status,'AUTHORIZED')
        self.assertTrue(any(item['type']=='payment.authorized' for item in saved['events']))
        saved_window=next(w for w in saved['windows'] if w['id']==window['id'])
        self.assertEqual(saved_window['stake_status'],'AUTHORIZED')
        self.assertIsNone(saved_window['verified_at'])

    def test_unsigned_webhook_never_reaches_records(self):
        with patch.dict(os.environ,{'WHATSAPP_APP_SECRET':'test-secret'}):
            r=self.client.post('/webhooks/whatsapp',content=b'{}')
        self.assertEqual(r.status_code,401)

    def test_local_demo_never_queues_external_effects(self):
        r=self.client.post('/api/auth/demo').json();headers={'X-CSRF-Token':r['csrf']}
        for step in ['miss','complete']:
            self.client.post('/api/lab',json={'step':step},headers=headers)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM outbox').fetchone()[0],0)

    def test_only_explicitly_eligible_recovery_messages_are_sent_to_whatsapp(self):
        now=datetime.now(timezone.utc)
        consented=(now-timedelta(minutes=5)).isoformat()
        state=seed_demo()
        state.update(demo=False,external_opt_in=True,external_phone='+911111111111',external_consented_at=consented)
        state['commitment']['created_at']=(now-timedelta(days=1)).isoformat()
        state['windows']=state['windows'][:1]
        state['windows'][0].update(state='missed',recovery_state='SoftNudge',
                                   opens_at=(now-timedelta(hours=1)).isoformat(),
                                   closes_at=(now-timedelta(minutes=40)).isoformat(),
                                   grace_deadline=(now+timedelta(hours=23)).isoformat())
        state['messages']=[
            {'id':'welcome','direction':'outbound','created_at':consented},
            {'id':'recovery','direction':'outbound','created_at':consented,'external_eligible':True,
             'window_id':state['windows'][0]['id']},
        ]
        with patch.dict(os.environ,{"GRITFIT_FREE_ONLY": "false", 'GRITFIT_ENABLE_EXTERNAL':'true'}),self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, 0, 0)',('delivery-test',json.dumps(state)))
            from backend.integrations import enqueue
            enqueue(db,'delivery-test',state)
            jobs=db.execute("SELECT id,payload FROM outbox WHERE kind='whatsapp' ORDER BY id").fetchall()
        self.assertEqual(len(jobs),1)
        self.assertEqual(jobs[0]['id'],'wa:recovery')

    def test_signed_whatsapp_delivery_receipt_records_one_outbound_attempt(self):
        now=datetime.now(timezone.utc)
        state=seed_demo();state['demo']=False;state['external_opt_in']=True
        state['external_consented_at']=(now-timedelta(minutes=2)).isoformat()
        window=state['windows'][0];window['state']='missed';window['recovery_state']='SoftNudge'
        window.update(opens_at=(now-timedelta(hours=1)).isoformat(), closes_at=(now-timedelta(minutes=40)).isoformat(), grace_deadline=(now+timedelta(hours=23)).isoformat())
        state['messages']=[{'id':'recovery','direction':'outbound','external_eligible':True,
                            'window_id':window['id'],'created_at':now.isoformat()}]
        user_id='whatsapp-delivery-test';message_id='wamid.test-delivered'
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, ?, 0)',(user_id,json.dumps(state),0))
            db.execute('INSERT INTO outbox VALUES (?, ?, ?, ?, ?, ?, ?)',
                       ('wa:recovery',user_id,'whatsapp',json.dumps({'message_id':'recovery'}),'done',json.dumps({'sid':message_id,'status':'accepted'}),0))
        payload={'entry':[{'changes':[{'value':{'statuses':[{'id':message_id,'status':'delivered','timestamp':str(int(now.timestamp()))}]}}]}]}
        raw=json.dumps(payload).encode();signature='sha256='+hmac.new(b'test-secret',raw,hashlib.sha256).hexdigest()
        with patch.dict(os.environ,{'WHATSAPP_APP_SECRET':'test-secret'}):
            first=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':signature})
            second=self.client.post('/webhooks/whatsapp',content=raw,headers={'X-Hub-Signature-256':signature})
        self.assertEqual(first.status_code,200,first.text);self.assertEqual(second.status_code,200)
        with self.app.state.store.connect() as db:
            saved=json.loads(db.execute('SELECT state FROM users WHERE id=?',(user_id,)).fetchone()['state'])
        attempts=next(w for w in saved['windows'] if w['id']==window['id'])['attempts']
        self.assertEqual(len(attempts),1)
        self.assertEqual(attempts[0]['channel'],'whatsapp')

    def test_whatsapp_provider_acceptance_without_delivery_is_not_an_attempt(self):
        state=seed_demo();state['demo']=False;state['external_opt_in']=True;state['external_phone']='+911111111111';state['external_consented_at']=state['clock']
        window=state['windows'][0];window['state']='missed';window['recovery_state']='SoftNudge'
        state['messages']=[{'id':'recovery','direction':'outbound','external_eligible':True,
                            'window_id':window['id'],'created_at':state['clock']}]
        class AcceptedOnly:
            def send_template(self,*args,**kwargs):return {'sid':'wamid.not-delivered','status':'accepted'}
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, ?, 0)',('accepted-test',json.dumps(state),0))
            queue(db,'accepted-test','wa:recovery','whatsapp',{'message_id':'recovery'})
        with patch.dict(os.environ,{"GRITFIT_FREE_ONLY": "false", 'GRITFIT_ENABLE_EXTERNAL':'true','GRITFIT_TEST_PHONE':'+911111111111'}),patch('backend.integrations.WhatsApp',AcceptedOnly):
            ExternalRuntime(self.app.state.store).process_one()
        with self.app.state.store.connect() as db:
            saved=json.loads(db.execute('SELECT state FROM users WHERE id=?',('accepted-test',)).fetchone()['state'])
        self.assertEqual(saved['windows'][0]['attempts'],[])

    def test_signed_twilio_completion_records_an_outbound_attempt_once(self):
        now=datetime.now(timezone.utc)
        state=seed_demo();state['demo']=False;state['external_opt_in']=True;state['external_consented_at']=state['clock']
        window=state['windows'][0];window['state']='missed';window['recovery_state']='SoftNudge'
        window.update(opens_at=(now-timedelta(hours=1)).isoformat(), closes_at=(now-timedelta(minutes=40)).isoformat(), grace_deadline=(now+timedelta(hours=23)).isoformat())
        user_id='twilio-delivery-test';job_id='call-job';sid='CA' + '1' * 32
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, ?, 0)',(user_id,json.dumps(state),0))
            db.execute('INSERT INTO outbox VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (job_id,user_id,'call',json.dumps({'window_id':window['id']}),'done',json.dumps({'sid':sid,'status':'queued'}),0))
        form={'CallSid':sid,'CallStatus':'completed'}
        url='http://testserver/webhooks/twilio?job_id='+job_id
        signed=url+''.join(key+form[key] for key in sorted(form))
        signature=__import__('base64').b64encode(hmac.new(b'test-auth',signed.encode(),hashlib.sha1).digest()).decode()
        with patch.dict(os.environ,{'GRITFIT_PUBLIC_URL':'http://testserver','TWILIO_AUTH_TOKEN':'test-auth'}):
            first=self.client.post('/webhooks/twilio?job_id='+job_id,data=form,headers={'X-Twilio-Signature':signature})
            second=self.client.post('/webhooks/twilio?job_id='+job_id,data=form,headers={'X-Twilio-Signature':signature})
        self.assertEqual(first.status_code,200,first.text);self.assertEqual(second.status_code,200)
        with self.app.state.store.connect() as db:
            saved=json.loads(db.execute('SELECT state FROM users WHERE id=?',(user_id,)).fetchone()['state'])
        attempts=next(w for w in saved['windows'] if w['id']==window['id'])['attempts']
        self.assertEqual(len(attempts),1)
        self.assertEqual(attempts[0]['channel'],'call')

    def test_signed_recording_callback_is_correlated_and_deduplicated(self):
        now = datetime.now(timezone.utc)
        state = seed_demo()
        state.update(demo=False, external_opt_in=True, external_phone='+911111111111',
                     external_consented_at=now.isoformat(), call_recording_consent=True)
        state['commitment']['voice_consent'] = True
        window = state['windows'][0]
        window.update(state='missed', recovery_state='VoiceIntervention', stake_status='AUTHORIZED',
                      grace_deadline=(now + timedelta(hours=24)).isoformat())
        user_id = 'recording-route-user'
        job_id = 'call-recording-route'
        call_sid = 'CA' + 'a' * 32
        recording_sid = 'RE' + 'b' * 32
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, 0, 0)', (user_id, json.dumps(state)))
            db.execute('INSERT INTO outbox VALUES (?, ?, ?, ?, ?, ?, ?)',
                       (job_id, user_id, 'call', json.dumps({'window_id': window['id']}), 'done',
                        json.dumps({'sid': call_sid, 'status': 'queued'}), now.timestamp()))
        form = {'CallSid': call_sid, 'RecordingSid': recording_sid, 'RecordingStatus': 'completed',
                'RecordingDuration': '12', 'RecordingUrl': 'https://attacker.invalid/recording.wav'}
        from urllib.parse import urlencode
        raw = urlencode(form).encode()
        public_url = 'https://gritfit.example/webhooks/twilio/recording?job_id=' + job_id
        signed = public_url + ''.join(key + value for key in sorted(form) for value in [form[key]])
        signature = base64.b64encode(hmac.new(b'twilio-secret', signed.encode(), hashlib.sha1).digest()).decode()
        with patch.dict(os.environ, {'GRITFIT_PUBLIC_URL':'https://gritfit.example', 'TWILIO_AUTH_TOKEN':'twilio-secret'}):
            first = self.client.post('/webhooks/twilio/recording?job_id=' + job_id, content=raw,
                                     headers={'X-Twilio-Signature':signature, 'Content-Type':'application/x-www-form-urlencoded'})
            second = self.client.post('/webhooks/twilio/recording?job_id=' + job_id, content=raw,
                                      headers={'X-Twilio-Signature':signature, 'Content-Type':'application/x-www-form-urlencoded'})
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(second.status_code, 200, second.text)
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM call_recordings WHERE recording_sid=?', (recording_sid,)).fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT count(*) FROM outbox WHERE kind='recording_transcribe'").fetchone()[0], 1)

    def test_queued_hold_is_blocked_if_commitment_paused(self):
        state=seed_demo();state.update(external_consented_at=state['clock'],demo=False,clock=None,external_opt_in=True,external_phone='+911111111111')
        act(state,'pause',{},__import__('datetime').datetime.now(__import__('datetime').timezone.utc))
        user_id='test-user';window_id=state['windows'][0]['id']
        with self.app.state.store.connect() as db:
            db.execute('INSERT INTO users VALUES (?, NULL, NULL, ?, 0, 0)',(user_id,json.dumps(state)))
            db.execute("INSERT INTO external_stakes VALUES (?, ?, ?, NULL, 100, 'CREATED', NULL)",(window_id,user_id,'test-ref'))
            queue(db,user_id,'hold-test','hold',{'window_id':window_id})
        class ForbiddenProvider:
            def checkout(self,*args,**kwargs):raise AssertionError('A paused plan must never create a provider hold')
        with patch.dict(os.environ,{"GRITFIT_FREE_ONLY": "false", 'GRITFIT_ENABLE_EXTERNAL':'true'}),patch('backend.integrations.PineLabs',ForbiddenProvider):
            ExternalRuntime(self.app.state.store).process_one()
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='hold-test'").fetchone()[0],'blocked')


if __name__=='__main__':unittest.main()
