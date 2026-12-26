"""Drive native GTK drops into the same reader before its reload checks."""
from pathlib import Path
import subprocess
import sys
import time

logs = Path(sys.argv[1])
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

def drop_paths(*paths):
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name('v5_native_drop.py')),
         str(logs), *(str(logs / path) for path in paths)],
        check=True, timeout=15,
    )

wait('warm-ready')
drop_paths('à chaud.mkd', 'Unicode espace é.md')
wait('warm-observed')
drop_paths('invalide.md')
wait('error-observed')
drop_paths('Unicode espace é.md')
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
