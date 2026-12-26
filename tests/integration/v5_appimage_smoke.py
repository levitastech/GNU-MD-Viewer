"""Normal AppImage CLI + independent relative opens, observed through AT-SPI.
Run under an isolated D-Bus session, without a frontend/Rust harness.
Requires FUSE; tracing the mount is deliberately excluded.
"""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import gi

gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, GLib

binary = Path(sys.argv[1]).resolve()
logs = Path(tempfile.mkdtemp(prefix='gnu-mdv-appimage-native.'))
first = logs / 'premier'
second = logs / 'second'
first.mkdir()
second.mkdir()
(first / 'espace é.md').write_text('# AppImage froid é\n\nLecture hors ligne.\n', encoding='utf-8')
(second / 'espace é.mkd').write_text('# AppImage chaud é\n\nNouvelle intention.\n', encoding='utf-8')
env = dict(os.environ, XDG_CONFIG_HOME=str(logs / 'config'))
checks = {}
assert os.environ.get('GSETTINGS_BACKEND') == 'memory', 'Use GSETTINGS_BACKEND=memory with the isolated D-Bus session'
# Enable AT-SPI on this test bus only; the memory backend prevents host settings
# changes through the accessibility launcher's GSettings proxy.
subprocess.run(['gdbus', 'call', '--session', '--dest', 'org.a11y.Bus',
    '--object-path', '/org/a11y/bus', '--method', 'org.freedesktop.DBus.Properties.Set',
    'org.a11y.Status', 'IsEnabled', '<true>'], check=True, capture_output=True, timeout=10)
for flag in ['--help', '--version']:
    result = subprocess.run([str(binary), '--appimage-extract-and-run', flag], cwd=first, env=env, capture_output=True, timeout=15)
    checks[flag] = result.returncode == 0
    (logs / (flag[2:] + '.log')).write_bytes(result.stdout + result.stderr)
    assert checks[flag], result.stderr.decode(errors='replace')

def contains_heading(expected):
    context = GLib.MainContext.default()
    while context.pending():
        context.iteration(False)
    desktop = Atspi.get_desktop(0)
    if desktop is None:
        return False
    pending = []
    names = []
    for i in range(desktop.get_child_count()):
        app = desktop.get_child_at_index(i)
        names.append(app.get_name() if app else None)
        if app and 'gnu-md' in (app.get_name() or '').lower():
            pending.append(app)
    (logs / 'accessible-apps.json').write_text(json.dumps(names))
    visited = 0
    tree = []
    while pending and visited < 1000:
        node = pending.pop()
        visited += 1
        try:
            tree.append([node.get_role_name(), node.get_name()])
            if node.get_role_name() == 'heading' and node.get_name() == expected:
                return True
            for i in range(node.get_child_count()):
                child = node.get_child_at_index(i)
                if child:
                    pending.append(child)
        except Exception:
            pass  # Defunct nodes during a document transition are retried.
    (logs / 'accessible-tree.json').write_text(json.dumps(tree, ensure_ascii=False))
    return False

output = (logs / 'application.log').open('wb')
process = subprocess.Popen(['timeout', '45s', str(binary), '--', 'espace é.md'],
    cwd=first, env=env, stdout=output, stderr=subprocess.STDOUT, start_new_session=True)

def wait_heading(expected, running):
    end = time.monotonic() + 18
    while time.monotonic() < end:
        assert running.poll() is None, f'AppImage terminée avant le rendu : {logs}'
        if contains_heading(expected):
            return
        time.sleep(.1)
    raise TimeoutError(expected)

second_process = None
try:
    wait_heading('AppImage froid é', process)
    checks['relative_cold_heading'] = True
    with (logs / 'second.log').open('wb') as second_output:
        second_process = subprocess.Popen(['timeout', '45s', str(binary), '--', 'espace é.mkd'],
            cwd=second, env=env, stdout=second_output, stderr=subprocess.STDOUT, start_new_session=True)
        wait_heading('AppImage chaud é', second_process)
        assert process.poll() is None and contains_heading('AppImage froid é')
        checks['both_relative_headings'] = True
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
        wait_heading('AppImage chaud é', second_process)
        checks['remaining_window_after_other_exit'] = True
finally:
    for active in (process, second_process):
        if active is not None and active.poll() is None:
            os.killpg(active.pid, signal.SIGTERM)
            active.wait(timeout=10)
    output.close()
# FUSE mounting under strace is denied on the test VM. Trace extraction with
# an absolute document path separately; do not infer networking from AT-SPI.
with (logs / 'extracted.log').open('wb') as output:
    extracted = subprocess.run(['strace', '-f', '-e', 'trace=connect', '-o', str(logs / 'network.log'),
        'timeout', '10s', str(binary), '--appimage-extract-and-run', '--', str(first / 'espace é.md')],
        cwd=second, env=env, stdout=output, stderr=subprocess.STDOUT, timeout=20)
assert extracted.returncode == 124, (logs / 'extracted.log').read_text(errors='replace')
assert 'AF_INET' not in (logs / 'network.log').read_text(errors='replace'), 'Connexion IP observée'
assert 'ERROR **' not in (logs / 'extracted.log').read_text(errors='replace')
checks['extraction_absolute_startup_no_ip'] = True
print(json.dumps({'logs': str(logs), 'checks': checks, 'mode': 'normal AppImage FUSE/AT-SPI; extraction help/version and absolute startup under network tracing'}, ensure_ascii=False, indent=2))
