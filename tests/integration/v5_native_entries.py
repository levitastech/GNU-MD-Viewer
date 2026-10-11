"""Drive genuine secondary processes; no IPC path authorization from JavaScript."""
import os
from pathlib import Path
import subprocess
import sys
import time

logs = Path(sys.argv[1])
binary = Path(sys.argv[2])
log = logs / 'webview.log'

def wait(stage):
    end = time.monotonic() + 70
    while time.monotonic() < end:
        if log.exists() and f'l09-report-v5-stage-{stage}' in log.read_text(errors='replace'):
            return
        if log.exists() and 'completed-fail' in log.read_text(errors='replace'):
            raise RuntimeError(log.read_text(errors='replace'))
        time.sleep(.05)
    raise TimeoutError(stage)

def open_paths(*paths):
    result = subprocess.run([str(binary), '--', *paths], cwd=logs, env=os.environ, capture_output=True, timeout=12)
    assert result.returncode == 0, result.stderr

wait('warm-ready')
if os.environ.get('GNU_MDV_TEST_NATIVE_DROP') == '1':
    subprocess.run(['/usr/bin/python3', str(Path(__file__).with_name('v5_native_drop.py')), str(logs), str(logs / 'à chaud.mkd'), str(logs / 'Unicode espace é.md')], check=True, timeout=15)
else:
    open_paths('à chaud.mkd')
wait('warm-observed')
open_paths('invalide.md')
wait('error-observed')
open_paths('Unicode espace é.md')
wait('reload-ready')
document = logs / 'Unicode espace é.md'
original = document.read_bytes()
replacement = logs / 'replacement.tmp'
replacement.write_bytes(original.replace('# Entrée Unicode é'.encode(), '# Rechargement combiné'.encode(), 1))
replacement.replace(document)
wait('reload-observed')
replacement.write_bytes(original)
replacement.replace(document)
wait('cycles-observed')
