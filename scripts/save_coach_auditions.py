"""Save generated review recordings through a nonterminal stdin pipe."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
helper = Path('C:/Users/akshi/.codex/plugins/cache/openai-curated-remote/audiogen/1.0.21/skills/generate-audio/scripts/save_track.py')
originals = ROOT / '.tools/coach-audio-source'
audio = ROOT / 'docs/planning/assets/coach-audition/audio'
originals.mkdir(parents=True, exist_ok=True)
audio.mkdir(parents=True, exist_ok=True)
receipt_file = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '.tools/sound-receipts.json'
for take in json.loads(receipt_file.read_text()):
    for link in take['links']:
        result = subprocess.run([sys.executable, '-I', str(helper)], cwd=originals,
                                input=json.dumps(link)+'\n', encoding='utf-8',
                                capture_output=True)
        if result.returncode:
            raise SystemExit('Unable to save recording. Keep the original job for recovery.')
        saved = Path(result.stdout.strip())
        suffix = saved.suffix
        canonical = originals / (take['id'] + suffix)
        shutil.copyfile(saved, canonical)
        if suffix == '.wav':
            shutil.copyfile(canonical, audio / canonical.name)
    print('Saved', take['id'])
