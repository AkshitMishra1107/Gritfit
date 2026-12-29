"""Loopback-only browser QA for the bundled phone UI and real local rules.

This uses an isolated in-memory test workspace. It cannot access a SIM,
camera, microphone or payments and never reads a person's phone backup.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime, timezone
import argparse
import json
import mimetypes
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.offline_api import handle


class Preview(BaseHTTPRequestHandler):
    workspace = '{}'
    lock = threading.Lock()

    def send(self, value, status=200):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        relative = self.path.split('?',1)[0]
        if relative == '/':
            relative = '/assets/index.html'
        if not relative.startswith('/assets/'):
            self.send_error(404)
            return
        web = ROOT / 'web'
        path = (web / relative[len('/assets/'):]).resolve()
        if not path.is_relative_to(web.resolve()) or not path.is_file():
            self.send_error(404)
            return
        body = path.read_bytes()
        self.send_response(200)
        mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        if path.suffix == '.js':
            mime = 'text/javascript'
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if self.path != '/bridge':
            self.send_error(404)
            return
        size = int(self.headers.get('Content-Length', '0'))
        if not 0 < size < 8_400_000:
            self.send_error(413)
            return
        values = json.loads(self.rfile.read(size))
        identifier, action = values.get('id'), values.get('action')
        try:
            if action in ('api','coach_query'):
                request = ({k:values[k] for k in ('path','method','body') if k in values} if action=='api' else
                           {'path':'/v8/coach','method':'POST','body':{'text':values.get('text'),'session_id':values.get('session_id')}})
                request['native'] = False
                with self.lock:
                    response = json.loads(handle(Preview.workspace,json.dumps(request),datetime.now(timezone.utc).isoformat()))
                    if response.get('persist'):
                        Preview.workspace = json.dumps(response['workspace'])
                result = {'status':response['status'], 'body':response['body']}
                if action=='coach_query' and response['status']==200:
                    result['body']['coach_mode']='offline'
                    result['body']['coach_notice']='This isolated browser preview uses the offline coach. Gnani access is configured privately on the phone.'
            elif action in ('appearance','stop_speaking','speech_stop','speech_cancel','coach_cancel'):
                result = {'ok':True}
            elif action=='gnani_status':
                result={'configured':False,'enabled':False,'live_verified':False,'free_only':True,'readiness':'phone_setup_required'}
            elif action == 'voice_catalog':
                result = {'voices':[], 'speech_available':False, 'tts_ready':False, 'preview':True}
            elif action in ('permissions','status'):
                result = {'preview':True, 'notifications':False, 'camera':False, 'microphone':False}
            elif action in ('camera_assess','speech_start','speak','sms_setup','settle_up','reminder_test','reminder_settings','gnani_settings'):
                raise ValueError('This feature needs the Android phone. The browser preview never uses a camera, microphone, SIM or payment app.')
            else:
                raise ValueError('This phone feature is unavailable in the isolated browser preview.')
            self.send({'id':identifier,'ok':True,'result':result})
        except (ValueError,TypeError,KeyError) as exc:
            self.send({'id':identifier,'ok':False,'error':str(exc)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=18765)
    args = parser.parse_args()
    print('Isolated Gritfit UI QA on http://127.0.0.1:'+str(args.port),flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Preview).serve_forever()
