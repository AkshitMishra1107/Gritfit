import unittest
from datetime import datetime, timezone
from backend.agent import GuardedTools
from backend.domain import DomainError, seed_demo


class ToolAuthority(unittest.TestCase):
    def setUp(self):
        self.s=seed_demo();self.now=datetime(2026,12,7,12,35,tzinfo=timezone.utc)
        self.tools=GuardedTools(self.s,self.now)

    def test_agent_cannot_release_unverified_stake(self):
        with self.assertRaises(DomainError):
            self.tools.execute('release_stake',{'window_id':self.s['windows'][0]['id']})

    def test_agent_cannot_capture_before_grace(self):
        with self.assertRaises(DomainError):
            self.tools.execute('capture_stake',{'window_id':self.s['windows'][0]['id'],'amount_paise':99999})

    def test_agent_cannot_put_new_words_in_users_voice(self):
        with self.assertRaises(DomainError):
            self.tools.execute('start_voice_call',{'window_id':self.s['windows'][0]['id'],'cloned_text':'Something you never said'})

    def test_read_state_does_not_reveal_contact_details(self):
        self.s['external_phone']='+911111111111'
        self.assertNotIn('external_phone',self.tools.execute('get_state',{}))

    def test_model_message_tool_is_explicitly_in_app_only(self):
        result=self.tools.execute('save_in_app_message',{'text':'A small step is enough.'})
        self.assertEqual(result['status'],'saved_in_app')
        self.assertEqual(result['external_delivery'],'not_requested')
        self.assertFalse(self.s['messages'][-1]['external_eligible'])

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(DomainError):self.tools.execute('transfer_money',{})

    def test_voice_intent_is_rejected_after_pause(self):
        from backend.domain import act
        w=self.s['windows'][0];w.update(state='missed',recovery_state='VoiceIntervention')
        act(self.s,'pause',{},self.now)
        with self.assertRaises(DomainError):
            self.tools.execute('start_voice_call',{'window_id':w['id'],'cloned_text':self.s['commitment']['reason']})


if __name__=='__main__':unittest.main()
