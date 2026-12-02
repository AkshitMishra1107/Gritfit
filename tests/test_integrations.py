import hashlib
import hmac
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.domain import act, seed_demo
from backend.integrations import ExternalRuntime, queue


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
        with patch.dict(os.environ,{'GRITFIT_ENABLE_EXTERNAL':'true'}),patch('backend.integrations.PineLabs',ForbiddenProvider):
            ExternalRuntime(self.app.state.store).process_one()
        with self.app.state.store.connect() as db:
            self.assertEqual(db.execute("SELECT status FROM outbox WHERE id='hold-test'").fetchone()[0],'blocked')


if __name__=='__main__':unittest.main()
