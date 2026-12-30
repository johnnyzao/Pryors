"""Names whose package now comes from the stereo bank. Their old mono bank stays only as the approved centre."""
import json
from pathlib import Path

BANK = json.loads((Path(__file__).resolve().parents[1] / 'Assets/Shared/Audio/Stereo/bank.json').read_text(encoding='utf-8'))
MOVED = {e['package'].rsplit('/', 1)[1] for e in BANK.values() if e['package'] == e['like']}
