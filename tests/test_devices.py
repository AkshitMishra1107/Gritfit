import json
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.domain import dt


class DeviceIngestion(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=create_app(Path(self.tmp.name)/"test.db")
        self.client=TestClient(self.app)
        r=self.client.post('/api/auth/register',json={"name":"Test","email":"a@example.com","password":"password123"}).json()
        self.csrf={"X-CSRF-Token":r['csrf']}
        self.client.post('/api/commitment',headers=self.csrf,json={"goal":"Move every day","reason":"I want to have more energy.","days":list(range(7)),"time":"12:00","timezone":"UTC","duration_minutes":20,"stake":100,"voice_consent":True,"usage_consent":True})

    def tearDown(self):
        self.client.close();self.tmp.cleanup()

    def pair(self):
        r=self.client.post('/api/devices/pair',headers=self.csrf,json={"name":"Test Android"})
        self.assertEqual(r.status_code,200,r.text)
        self.token=r.json()['token'];self.device_id=r.json()['id']
        return {"Authorization":"Bearer "+self.token}

    def test_pairing_token_is_stored_hashed_and_never_listed(self):
        self.pair()
        self.assertNotIn(self.token,self.client.get('/api/devices').text)
        with self.app.state.store.connect() as db:
            raw=db.execute('SELECT token_hash FROM devices').fetchone()[0]
            self.assertNotEqual(raw,self.token)

    def test_revoked_device_cannot_read_windows(self):
        headers=self.pair()
        self.assertEqual(self.client.get('/api/device/windows',headers=headers).status_code,200)
        self.assertEqual(self.client.delete('/api/devices/'+self.device_id,headers=self.csrf).status_code,200)
        self.assertEqual(self.client.get('/api/device/windows',headers=headers).status_code,401)

    def test_unknown_token_is_rejected(self):
        self.assertEqual(self.client.get('/api/device/windows',headers={"Authorization":"Bearer invalid"}).status_code,401)

    def test_device_cannot_report_someone_elses_window(self):
        headers=self.pair()
        r=self.client.post('/api/device/sync',headers=headers,json={"event_id":"event1","type":"usage","window_id":"foreign","minutes":10,"starts_at":"2026-01-01T00:00:00Z","ends_at":"2026-01-01T00:20:00Z"})
        self.assertEqual(r.status_code,400)

    def test_future_workout_cannot_release_points(self):
        headers=self.pair();w=self.client.get('/api/device/windows',headers=headers).json()['windows'][0]
        start=dt(w['opens_at'])+timedelta(days=4)
        r=self.client.post('/api/device/sync',headers=headers,json={"event_id":"event1","type":"workout","window_id":w['id'],"starts_at":start.isoformat(),"ends_at":(start+timedelta(minutes=30)).isoformat(),"record_id":"record1","manual":False})
        self.assertEqual(r.status_code,400)


if __name__=='__main__':unittest.main()
