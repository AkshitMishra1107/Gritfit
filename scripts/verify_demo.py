"""Check a running Gritfit deployment using only an isolated disposable demo."""
import argparse
import time

import httpx


def verify(base_url, wait_seconds=0):
    deadline = time.monotonic() + wait_seconds
    with httpx.Client(base_url=base_url.rstrip('/'), timeout=15, follow_redirects=False) as client:
        while True:
            try:
                health = client.get('/api/health')
                break
            except httpx.ConnectError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.25)
        if health.is_redirect:
            raise RuntimeError('Health request was redirected. Check host login/deployment protection before sharing this URL.')
        health.raise_for_status()
        if 'application/json' not in health.headers.get('content-type', ''):
            raise RuntimeError('Health endpoint returned a page instead of app JSON. Check the host framework and routing settings.')
        assert health.json()['status'] == 'ok', 'App health status is not okay.'
        home = client.get('/')
        home.raise_for_status()
        assert 'Gritfit' in home.text and '/assets/app.js' in home.text, 'Gritfit HTML is missing.'
        for path in ('/assets/app.js', '/assets/style.css', '/assets/privacy.html', '/assets/terms.html'):
            client.get(path).raise_for_status()
        demo = client.post('/api/auth/demo')
        demo.raise_for_status()
        data = demo.json()
        assert data['user']['demo'] is True
        headers = {'X-CSRF-Token': data['csrf']}
        for step in ('miss', 'partial', 'complete', 'recommit', 'recover'):
            response = client.post('/api/lab', json={'step': step}, headers=headers)
            response.raise_for_status()
            data = response.json()
        window = data['state']['windows'][0]
        assert window['state'] == 'completed' and window['stake_status'] == 'CANCELLED'
        assert window['recovered'] is True
        exported = client.get('/api/export')
        exported.raise_for_status()
        assert exported.json()['state']['demo'] is True
        print('PASS: health, HTML/assets, isolated signup, miss/partial/escalation/recommit/recovery, and export.')
        print('No personal account or external provider was used. Demo expires automatically.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base_url', help='Running app URL, for example http://127.0.0.1:8000')
    parser.add_argument('--wait', type=float, default=0, help='Seconds to wait for a local server to start')
    args = parser.parse_args()
    try:
        verify(args.base_url, max(0, min(args.wait, 60)))
    except (httpx.HTTPError, AssertionError, RuntimeError, ValueError) as exc:
        parser.exit(1, 'FAIL: ' + str(exc) + '\n')
