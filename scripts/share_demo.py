"""Share an isolated Gritfit instance through a temporary, card-free tunnel."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

import httpx

ROOT = Path(__file__).resolve().parents[1]
RELEASE_URL = 'https://api.github.com/repos/cloudflare/cloudflared/releases/latest'
PUBLIC_URL = re.compile(r'https://[a-z0-9-]+\.trycloudflare\.com\b')
PRIVATE_PREFIXES = ('GNANI_', 'PINELABS_', 'WHATSAPP_', 'TWILIO_', 'ANTHROPIC_', 'OLLAMA_',
                    'TUNNEL_', 'CLOUDFLARE_', 'CF_')


def isolated_environment(directory):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(PRIVATE_PREFIXES) and not key.startswith('GRITFIT_')}
    env.update(GRITFIT_DB=str(Path(directory) / 'demo.sqlite'), GRITFIT_ENABLE_EXTERNAL='false',
               PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    return env


def verify_download(content, digest):
    if not isinstance(digest, str) or not re.fullmatch(r'sha256:[a-fA-F0-9]{64}', digest):
        raise RuntimeError('The official release has no supported SHA-256 digest. Install cloudflared from Cloudflare first.')
    if hashlib.sha256(content).hexdigest() != digest.split(':', 1)[1].lower():
        raise RuntimeError('Cloudflared download checksum did not match the official release. Nothing was run.')


def cloudflared_binary(directory):
    installed = shutil.which('cloudflared')
    if installed:
        return installed
    if platform.system() != 'Windows':
        raise RuntimeError('Install cloudflared using the Cloudflare downloads guide, then run this command again.')
    if platform.machine().lower() not in {'amd64', 'x86_64'}:
        raise RuntimeError('Automatic cloudflared download supports Windows x64. Install the matching official binary first.')
    request = urllib.request.Request(RELEASE_URL, headers={'User-Agent': 'Gritfit-demo'})
    with urllib.request.urlopen(request, timeout=30) as response:
        release = json.load(response)
    asset = next((item for item in release.get('assets', [])
                  if item.get('name') == 'cloudflared-windows-amd64.exe'), None)
    if not asset:
        raise RuntimeError('The official Cloudflare Windows download was not found.')
    url = asset.get('browser_download_url', '')
    if not url.startswith('https://github.com/cloudflare/cloudflared/releases/download/'):
        raise RuntimeError('Unexpected Cloudflare release download address.')
    print('Downloading the official Cloudflare tunnel helper into temporary storage...', flush=True)
    with urllib.request.urlopen(url, timeout=60) as response:
        content = response.read(150_000_001)
    if len(content) > 150_000_000:
        raise RuntimeError('The tunnel helper exceeded the download size limit.')
    verify_download(content, asset.get('digest'))
    binary = Path(directory) / asset['name']
    binary.write_bytes(content)
    return str(binary)


def stop_process(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)


def share(duration=0):
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    server = tunnel = None
    with tempfile.TemporaryDirectory(prefix='gritfit-share-') as temporary:
        binary = cloudflared_binary(temporary)
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        local = f'http://127.0.0.1:{port}'
        app_log = Path(temporary) / 'app.log'
        tunnel_log = Path(temporary) / 'tunnel.log'
        try:
            with app_log.open('w', encoding='utf-8') as app_output, tunnel_log.open('w', encoding='utf-8') as tunnel_output:
                server = subprocess.Popen(
                    [sys.executable, '-m', 'uvicorn', 'backend.app:app', '--host', '127.0.0.1', '--port', str(port)],
                    cwd=ROOT, env=isolated_environment(temporary), stdout=app_output,
                    stderr=subprocess.STDOUT, creationflags=flags)
                deadline = time.monotonic() + 30
                with httpx.Client(timeout=2, trust_env=False) as client:
                    while True:
                        if server.poll() is not None:
                            raise RuntimeError('The isolated app did not start. ' + app_log.read_text(errors='replace')[-1500:])
                        try:
                            if client.get(local + '/api/health').json().get('status') == 'ok':
                                break
                        except (httpx.HTTPError, ValueError):
                            pass
                        if time.monotonic() >= deadline:
                            raise RuntimeError('The isolated local app did not become ready in time.')
                        time.sleep(0.25)
                # Disable config discovery so a personal Cloudflare account is not used.
                empty_config = Path(temporary) / 'cloudflared.yml'
                empty_config.write_text('{}\n')
                tunnel = subprocess.Popen(
                    [binary, 'tunnel', '--config', str(empty_config), '--url', local,
                     '--no-autoupdate', '--protocol', 'http2'],
                    cwd=temporary, env=isolated_environment(temporary), stdout=tunnel_output,
                    stderr=subprocess.STDOUT, creationflags=flags)
                deadline = time.monotonic() + 60
                while True:
                    match = PUBLIC_URL.search(tunnel_log.read_text(errors='replace'))
                    if match:
                        public_url = match.group(0)
                        break
                    if tunnel.poll() is not None or time.monotonic() >= deadline:
                        raise RuntimeError('The temporary tunnel did not start. ' + tunnel_log.read_text(errors='replace')[-1500:])
                    time.sleep(0.5)
                print('LIVE_DEMO_URL=' + public_url, flush=True)
                print('Open the link and choose Explore the live demo. No card, account or API key is needed.', flush=True)
                print('This temporary link uses a separate database. Keep this command running; Ctrl+C stops sharing.', flush=True)
                deadline = time.monotonic() + duration if duration > 0 else None
                while deadline is None or time.monotonic() < deadline:
                    if server.poll() is not None or tunnel.poll() is not None:
                        raise RuntimeError('The demo or tunnel stopped. Run the sharing command again for a new link.')
                    time.sleep(0.5)
        finally:
            stop_process(tunnel)
            stop_process(server)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--duration', type=int, default=0, help='Stop automatically after this many seconds; 0 waits for Ctrl+C')
    args = parser.parse_args()
    try:
        share(max(0, args.duration))
    except KeyboardInterrupt:
        print('\nStopped sharing and removed temporary app data.')
    except (RuntimeError, OSError, httpx.HTTPError) as exc:
        parser.exit(1, 'Sharing failed: ' + str(exc) + '\n')
