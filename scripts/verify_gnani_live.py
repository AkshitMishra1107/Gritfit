"""Opt-in live Gnani protocol check. Key arrives on stdin and is never saved."""
import io
import json
from pathlib import Path
import sys
import time
import urllib.request
import urllib.error
import uuid
import wave
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend import routines_v8 as engine

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def main():
    key=sys.stdin.readline().strip()
    if not 8<=len(key)<=2000:raise ValueError('A private API key must arrive through stdin.')
    opener=urllib.request.build_opener(NoRedirect)
    previous=0
    def post(path,body,mime='application/json'):
        nonlocal previous
        time.sleep(max(0,1.15-(time.monotonic()-previous)))
        previous=time.monotonic()
        data=json.dumps(body).encode() if isinstance(body,dict) else body
        request=urllib.request.Request('https://api.vachana.ai'+path,data=data,headers={'X-API-Key-ID':key,'Content-Type':mime},method='POST')
        try:
            with opener.open(request,timeout=40) as response:
                payload=response.read(8_000_001)
                if len(payload)>8_000_000:raise ValueError('Provider response exceeded the test limit.')
                return payload
        except urllib.error.HTTPError as error:
            raise RuntimeError('Gnani HTTP '+str(error.code)+'. No automatic retry or paid fallback.') from None
    now=datetime.now(timezone.utc)
    workspace={'profile':{'id':'live-fixture','name':'Test person'},'state':{'name':'Test person'}}
    def local(path,body=None):
        return engine.dispatch(workspace,{'path':path,'method':'POST' if body is not None else 'GET','body':body or {},'native':True},now)
    local('/v8/routines',{'name':'Evening gym','activity':'gym','mode':'personal','timezone':'UTC','slots':[{'day':d,'start':'17:00','end':'18:00'} for d in range(7)]})
    state=local('/v8/state')['state']
    session=state['sessions'][0]
    begun=local('/device/coach-begin',{'text':'I feel unwell and exhausted. Can we protect my next two sessions while I rest?','session_id':session['id']})
    result=json.loads(post('/v1/chat/completions',{'model':'evon-v3.5','messages':begun['messages'],'max_tokens':384,'reasoning_effort':'none','stream':False,'response_format':{'type':'json_object'}}))
    content=json.loads(result['choices'][0]['message']['content'])
    saved=local('/device/coach-complete',{'request_id':begun['request_id'],'reply':content['reply'],'proposal':content.get('proposal')})
    assert saved['coach_mode']=='gnani'
    assert saved['state']['conversation']['messages'][-1]['voice_style']=='warm'
    reply=content['reply']
    audio=post('/api/v1/tts/inference',{'model':'timbre-v2.5','language':'en-IN','voice':'Shlok','text':reply[:600],'audio_config':{'sample_rate':24000,'container':'wav'}})
    with wave.open(io.BytesIO(audio)) as wav:
        assert wav.getnchannels() in (1,2) and wav.getsampwidth()==2 and wav.getnframes()>0
        seconds=wav.getnframes()/wav.getframerate()
    output=ROOT/'.tools/gnani-live';output.mkdir(parents=True,exist_ok=True)
    (output/'coach-recovery.wav').write_bytes(audio)
    transcript=None
    if seconds<=25:
        boundary='gritfit-'+uuid.uuid4().hex
        parts=[]
        for name,value in [('model','prisma-v3.0'),('language_code','en-IN')]:
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="audio_file"; filename="question.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode()+audio+f'\r\n--{boundary}--\r\n'.encode())
        transcript=json.loads(post('/stt/v3',b''.join(parts),'multipart/form-data; boundary='+boundary)).get('transcript')
        assert isinstance(transcript,str) and len(transcript.strip())>5,'Speech API did not return a usable transcript.'
    report={'llm_http':200,'tts_http':200,'stt_http':200 if transcript else None,'actual_engine_context':True,'reply':reply,'validated_proposal':saved['state']['conversation'].get('proposal'),'speech_seconds':round(seconds,2),'transcript':transcript,'no_sms_sent':True,'key_saved':False}
    (output/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report))

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps({'ok':False,'error':str(error)[:240]}))
        sys.exit(1)
