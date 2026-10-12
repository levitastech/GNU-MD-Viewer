"""Own Xephyr desktop, native splitter drag, screenshots and restart checks.
Run after VITE_LAYOUT_HARNESS=1 build --debug --no-bundle --features l09-harness.
Uses disposable preferences and fixtures; never drives the host desktop.
"""
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time

project = Path(__file__).resolve().parents[2]
logs = Path(tempfile.mkdtemp(prefix='gnu-mdv-layout.'))
print(logs, flush=True)
fixture = project / 'tests/fixtures/layout/document.md'
source_hash = hashlib.sha256(fixture.read_bytes()).hexdigest()
number = next(n for n in range(84, 100) if not Path(f'/tmp/.X11-unix/X{n}').exists())
server_log = (logs / 'xephyr.log').open('wb')
server = subprocess.Popen(['Xephyr', f':{number}', '-screen', '1280x960', '-ac', '-noreset', '-extension', 'MIT-SHM'], stdout=server_log, stderr=subprocess.STDOUT, start_new_session=True)
try:
    for _ in range(100):
        if Path(f'/tmp/.X11-unix/X{number}').exists(): break
        assert server.poll() is None
        time.sleep(.1)
    environment = {**os.environ, 'DISPLAY': f':{number}', 'GSETTINGS_BACKEND': 'memory', 'XDG_CONFIG_HOME': str(logs / 'config'), 'GNU_MDV_L09_HARNESS_DOCUMENT': str(fixture)}
    environment['GNU_MDV_LAYOUT_INNER'] = '1'
    environment['GNU_MDV_LAYOUT_LOGS'] = str(logs)
    environment['GNU_MDV_LAYOUT_DISPLAY'] = str(number)
    subprocess.run(['dbus-run-session', '--', '/usr/bin/python3', str(Path(__file__).with_name('layout_native_driver.py'))], env=environment, check=True, timeout=100)
    assert hashlib.sha256(fixture.read_bytes()).hexdigest() == source_hash
    print('Fixture unchanged; native recipe passed:', logs, flush=True)
finally:
    if server.poll() is None:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)
    server_log.close()
