"""Cross-version persistence and transaction checks through the Android wrapper."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import unittest

from backend.offline_api import handle


class OfflineV8Integration(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2027,1,4,11,tzinfo=timezone.utc)
        self.workspace={}

    def call(self,path,payload=None,method=None,native=False):
        request={'path':path,'method':method or ('GET' if payload is None else 'POST'),'body':payload or {},'native':native}
        result=json.loads(handle(json.dumps(self.workspace),json.dumps(request),self.now.isoformat()))
        if result.get('persist'):self.workspace=result['workspace']
        return result

    def ok(self,path,payload=None,**kwargs):
        result=self.call(path,payload,**kwargs)
        self.assertEqual(result['status'],200,result)
        return result['body']

    def personal_history(self):
        self.ok('/auth/local',{'name':'Ari'})
        body=self.ok('/v8/routines',{'name':'Walk','activity':'walk','mode':'personal','flexible':True,'slots':[]})
        rid=body['state']['routines'][0]['id']
        self.ok('/v8/personal/done',{'routine_id':rid,'idempotency_key':'first'})
        return rid

    def test_reset_then_restore_from_welcome_persists_v8_without_old_authority(self):
        self.personal_history()
        self.ok('/v8/settings',{'voice_id':'local-en','large_text':True,'usage_consent':True})
        backup=self.ok('/v8/export')
        completed_id=backup['state']['sessions'][0]['id']
        self.ok('/v8/account',method='DELETE')
        self.assertEqual(self.call('/state')['status'],401)
        self.assertIsNone(self.workspace['profile']);self.assertIsNone(self.workspace['state'])
        body=self.ok('/api/v8/import',{'backup':backup})
        self.assertEqual(body['state']['sessions'][0]['id'],completed_id)
        self.assertEqual(body['state']['sessions'][0]['completion_source'],'imported')
        # Every call serializes and reopens the entire workspace, like process death.
        reopened=self.ok('/api/state')['state']
        self.assertEqual(reopened['schema_version'],8)
        self.assertEqual(len(reopened['sessions']),1)
        self.assertFalse(reopened['preferences']['usage_consent'])
        self.assertTrue(reopened['preferences']['large_text'])
        self.assertEqual(reopened['preferences']['voice_id'],'local-en')
        self.assertEqual(self.ok('/device/pledge-alerts',native=True)['alerts'],[])
        self.assertFalse(self.ok('/device/sms-config',native=True)['enabled'])

    def test_invalid_import_restores_exact_persisted_workspace_after_partial_validation(self):
        self.personal_history();backup=self.ok('/v8/export')
        invalid=deepcopy(backup)
        duplicate=deepcopy(invalid['state']['sessions'][0]);duplicate['id']='second-session';duplicate['verified_at']='invalid-date'
        invalid['state']['sessions'].append(duplicate)
        before=deepcopy(self.workspace)
        result=self.call('/v8/import',{'backup':invalid})
        self.assertEqual(result['status'],400)
        self.assertTrue(result['persist'])
        self.assertEqual(self.workspace,before)
        self.assertEqual(self.ok('/state')['state']['sessions'][0]['completion_source'],'self_reported')

    def test_partial_settings_failure_rolls_back_v8_mutation_and_profile_name(self):
        self.personal_history();before=deepcopy(self.workspace)
        result=self.call('/settings',{'appearance':'dark','large_text':'yes','name':'Different'})
        self.assertEqual(result['status'],400)
        self.assertEqual(self.workspace,before)
        self.assertEqual(self.ok('/state')['user']['name'],'Ari')

    def test_long_protected_rest_survives_restore_and_new_session_generation(self):
        self.ok('/auth/local',{'name':'Ari'})
        body=self.ok('/v8/routines',{'name':'Walk','activity':'walk','mode':'personal','timezone':'UTC','slots':[{'day':d,'start':'12:00','end':'13:00'} for d in range(7)]})
        rid=body['state']['routines'][0]['id']
        until=(self.now+timedelta(days=50)).date().isoformat()
        self.ok('/v8/rest',{'routine_ids':[rid],'until_date':until})
        backup=self.ok('/v8/export')
        self.ok('/v8/import',{'backup':backup})
        restored=self.ok('/v8/state')['state']
        new_id=restored['routines'][0]['id']
        self.assertNotEqual(new_id,rid)
        self.assertEqual(restored['rest']['protections'][0]['routine_ids'],[new_id])
        self.now+=timedelta(days=40)
        state=self.ok('/v8/state')['state']
        later=[s for s in state['sessions'] if s['routine_id']==new_id and datetime.fromisoformat(s['opens_at']).date()==self.now.date()]
        self.assertTrue(later)
        self.assertTrue(all(s['state']=='rest' for s in later))
        self.assertEqual(state['ledger'],[])

    def test_duplicate_backup_ids_fail_atomically(self):
        self.personal_history()
        backup=self.ok('/v8/export')
        invalid=deepcopy(backup)
        invalid['state']['routines'].append(deepcopy(invalid['state']['routines'][0]))
        before=deepcopy(self.workspace)
        self.assertEqual(self.call('/v8/import',{'backup':invalid})['status'],400)
        self.assertEqual(self.workspace,before)
        invalid=deepcopy(backup)
        invalid['state']['agreements']=[{'id':'same'},{'id':'same'}]
        self.assertEqual(self.call('/v8/import',{'backup':invalid})['status'],400)
        self.assertEqual(self.workspace,before)

    def test_v4_migration_keeps_ids_history_and_freezes_legacy_engine_after_activation(self):
        self.ok('/auth/local',{'name':'Ari'})
        body=self.ok('/commitment',{'activity':'gym','goal':'Get stronger','reason':'Have energy for my day','days':list(range(7)),'time':'12:00','end_time':'13:00','timezone':'UTC','allowed_misses':1,'pledge':{'enabled':True,'amount_rupees':500,'period':'weekly','recipient_name':'Friend','recipient_phone':'+919876543210'}})
        routine_id=body['state']['commitment']['id'];session_id=body['state']['windows'][0]['id']
        self.now+=timedelta(hours=1)
        for phase in ('start','end'):
            self.ok('/device/photo-assessment',{'window_id':session_id,'phase':phase,'status':'context_match','activity':'gym','receipt_id':'legacy-'+phase},native=True)
        migrated=self.ok('/v8/state')['state']
        self.assertEqual(migrated['routines'][0]['id'],routine_id)
        session=next(item for item in migrated['sessions'] if item['id']==session_id)
        self.assertEqual(session['state'],'completed');self.assertEqual(session['completion_source'],'imported')
        self.assertTrue(migrated['migration']['imported']);self.assertEqual(migrated['agreements'],[])
        legacy={key:deepcopy(value) for key,value in self.workspace['state'].items() if key!='experience_v8'}
        self.now+=timedelta(days=3)
        self.ok('/state');self.ok('/device/windows',native=True)
        self.assertEqual({key:value for key,value in self.workspace['state'].items() if key!='experience_v8'},legacy)
        self.assertEqual(self.ok('/device/pledge-alerts',native=True)['alerts'],[])
        self.assertEqual(len(self.ok('/state')['state']['routines']),1)

    def test_restore_keeps_long_rest_with_remapped_scope_and_no_unknown_fields(self):
        self.ok('/auth/local',{'name':'Ari'})
        body=self.ok('/v8/routines',{'name':'Gym','activity':'gym','mode':'personal','timezone':'UTC','slots':[{'day':day,'start':'12:00','end':'13:00'} for day in range(7)]})
        old_id=body['state']['routines'][0]['id']
        self.ok('/v8/rest',{'routine_ids':[old_id],'until_date':'2027-03-01'})
        backup=self.ok('/v8/export');backup['state']['rest']['private_untrusted_field']='discard-me'
        backup['state']['rest']['protections'][0]['untrusted']='discard-me'
        restored=self.ok('/v8/import',{'backup':backup})['state']
        new_id=restored['routines'][0]['id']
        self.assertNotEqual(old_id,new_id)
        self.assertEqual(restored['rest']['protections'][0]['routine_ids'],[new_id])
        self.assertNotIn('discard-me',json.dumps(restored['rest']))
        self.now+=timedelta(days=40)
        future=[item for item in self.ok('/state')['state']['sessions'] if item['routine_id']==new_id and item['opens_at'].startswith('2027-02-13')]
        self.assertTrue(future);self.assertEqual(future[0]['state'],'rest')

    def test_restore_rejects_duplicate_routine_and_agreement_ids_and_bad_rest_scope(self):
        rid=self.personal_history();backup=self.ok('/v8/export')
        duplicate=deepcopy(backup);duplicate['state']['routines'].append(deepcopy(duplicate['state']['routines'][0]))
        repeated_agreements=deepcopy(backup);repeated_agreements['state']['agreements']=[{'id':'same-agreement'},{'id':'same-agreement'}]
        invalid_rest=deepcopy(backup);invalid_rest['state']['rest']={'session_ids':[],'routine_ids':[rid],'created_at':self.now.isoformat(),'protections':[{'routine_ids':['unknown'],'until_date':'2027-03-01','created_at':self.now.isoformat()}]}
        for bad in (duplicate,repeated_agreements,invalid_rest):
            with self.subTest(backup=bad):
                before=deepcopy(self.workspace)
                self.assertEqual(self.call('/v8/import',{'backup':bad})['status'],400)
                self.assertEqual(self.workspace,before)


if __name__=='__main__':unittest.main()
