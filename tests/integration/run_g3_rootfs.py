"""Run the installed native recipe in a prepared disposable Ubuntu rootfs.

Usage: python3 tests/integration/run_g3_rootfs.py /tmp/gnu-mdv-g3.XXXX
Requires rootfs/, home/, runtime/, evidence/ and an installed DEB plus test
packages (see docs/G3_REPORT.md). Shares host kernel; this is not a booted VM.
"""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

base = Path(sys.argv[1]).resolve()
assert base.is_dir() and str(base).startswith('/tmp/gnu-mdv-g3.')
for name in ['rootfs', 'home', 'runtime', 'evidence']:
    assert (base / name).is_dir(), name
number = next(n for n in range(84, 100) if not Path('/tmp/.X11-unix/X' + str(n)).exists())
log = (base / 'evidence/xephyr.log').open('wb')
server = subprocess.Popen(['Xephyr', ':' + str(number), '-screen', '1280x900', '-ac', '-noreset', '-extension', 'MIT-SHM'],
                          stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
try:
    socket = Path('/tmp/.X11-unix/X' + str(number))
    for _ in range(100):
        assert server.poll() is None, 'Xephyr failed'
        if socket.exists():
            break
        time.sleep(.1)
    assert socket.exists()
    args = ['bwrap', '--unshare-user', '--uid', '1000', '--gid', '1000',
            '--unshare-net', '--unshare-pid', '--unshare-ipc', '--die-with-parent',
            '--ro-bind', str(base / 'rootfs'), '/', '--proc', '/proc', '--dev', '/dev',
            '--tmpfs', '/run', '--dir', '/run/user/1000',
            '--bind', str(base / 'home'), '/home/test',
            '--bind', str(base / 'runtime'), '/tmp', '--dir', '/tmp/.X11-unix',
            '--ro-bind', str(socket), '/tmp/.X11-unix/' + socket.name,
            '--bind', str(base / 'evidence'), '/evidence',
            '--ro-bind', str(Path(__file__).resolve().parent), '/recipe',
            '--ro-bind', str(Path(__file__).resolve().parent.parent / 'fixtures'), '/fixtures',
            '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin',
            '--setenv', 'HOME', '/home/test', '--setenv', 'USER', 'test',
            '--setenv', 'LOGNAME', 'test', '--setenv', 'LANG', 'C.UTF-8',
            '--setenv', 'DISPLAY', ':' + str(number),
            '--setenv', 'XDG_RUNTIME_DIR', '/run/user/1000',
            '--setenv', 'GSETTINGS_BACKEND', 'memory',
            '--setenv', 'GNU_MDV_DISPOSABLE_DESKTOP', '1', '--chdir', '/home/test',
            'dbus-run-session', '--', 'python3', '/recipe/g3_installed_native.py', '/evidence/native', *sys.argv[2:]]
    with (base / 'evidence/native-driver.log').open('wb') as output:
        result = subprocess.run(args, stdout=output, stderr=subprocess.STDOUT)
    print('Recipe exit:', result.returncode, 'Evidence:', base / 'evidence')
    sys.exit(result.returncode)
finally:
    if server.poll() is None:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=10)
    log.close()
