"""Prepare a disposable Ubuntu userspace; never installs on the host.

Requires host tar, bubblewrap, libtalloc.so.2, Python and about 1.2 GB free.
Network is used only for preparation. Ownership is simulated by PRoot during
package configuration, so this does not qualify a privileged/booted OS install.
Usage: python3 tests/integration/prepare_g3_rootfs.py path/to/package.deb
"""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

base = Path(tempfile.mkdtemp(prefix='gnu-mdv-g3.'))
print(base, flush=True)
for name in ['rootfs', 'packages', 'evidence', 'home', 'runtime']:
    (base / name).mkdir()
root = base / 'rootfs'
for name in ['recipe', 'fixtures', 'evidence', 'home/test']:
    (root / name).mkdir(parents=True)
archive = base / 'ubuntu-base-24.04.5-base-amd64.tar.gz'
url = 'https://cdimage.ubuntu.com/ubuntu-base/releases/24.04/release/'
# Published SHA256SUMS, checked on 2026-10-11. Fixed input, not a moving rootfs.
expected = 'e77b6f10c2590cef872b33ee9f635a0e3fd1f57fb074c0e52b5c7f56147a0c86'
with urllib.request.urlopen(url + archive.name, timeout=60) as response, archive.open('wb') as output:
    shutil.copyfileobj(response, output)
assert hashlib.sha256(archive.read_bytes()).hexdigest() == expected
subprocess.run(['tar', '--no-same-owner', '-xzf', str(archive), '-C', str(root)], check=True)
resolver = root / 'etc/resolv.conf'
if resolver.is_symlink():
    resolver.unlink()
resolver.write_bytes(Path('/etc/resolv.conf').read_bytes())
policy = root / 'usr/sbin/policy-rc.d'
policy.write_text('#!/bin/sh\nexit 101\n')
policy.chmod(0o755)
(root / 'etc/apt/apt.conf.d/99g3-userns').write_text('APT::Sandbox::User "root";\nAcquire::Languages "none";\n')
shutil.copyfile(Path(sys.argv[1]).resolve(), root / 'tmp/gnu-mdv.deb')
bootstrap = ['bwrap', '--unshare-user', '--uid', '0', '--gid', '0', '--bind', str(root), '/',
             '--proc', '/proc', '--dev', '/dev', '--setenv', 'PATH', '/usr/sbin:/usr/bin:/sbin:/bin', '--setenv', 'DEBIAN_FRONTEND', 'noninteractive', '--chdir', '/tmp']
with (base / 'evidence/bootstrap.log').open('wb') as output:
    subprocess.run(bootstrap + ['sh', '-ec', 'apt-get update\napt-get download proot libtalloc2 fakeroot libfakeroot\nfor f in proot_*.deb libtalloc2_*.deb fakeroot_*.deb libfakeroot_*.deb; do dpkg-deb -x "$f" /; done'],
                   stdout=output, stderr=subprocess.STDOUT, check=True)
# Run PRoot outside the single-ID namespace: otherwise chown returns EINVAL,
# which this PRoot version does not simulate. No privileged host operation.
proot = [str(root / 'usr/bin/proot'), '-0', '-r', str(root), '-b', '/proc', '-b', '/dev', '-w', '/tmp',
         '/usr/bin/env', 'DEBIAN_FRONTEND=noninteractive', 'PATH=/usr/sbin:/usr/bin:/sbin:/bin']
def guest(args, filename, check=True):
    with (base / 'evidence' / filename).open('wb') as output:
        return subprocess.run(proot + args, stdout=output, stderr=subprocess.STDOUT, check=check)
missing = guest(['dpkg', '-i', '/tmp/gnu-mdv.deb'], 'deb-missing-runtime.log', check=False)
assert missing.returncode != 0, 'Expected missing WebView on base userspace'
guest(['apt-get', '-y', '--no-install-recommends', '-f', 'install'], 'runtime-install.log', check=False)
with (base / 'evidence/runtime-configure.log').open('wb') as output:
    subprocess.run(bootstrap + ['/usr/bin/fakeroot-sysv', 'dpkg', '--configure', '-a'], stdout=output, stderr=subprocess.STDOUT, check=True)
guest(['apt-get', '-y', '--no-install-recommends', 'install', 'dbus-x11', 'xdg-utils', 'desktop-file-utils',
       'libglib2.0-bin', 'python3-gi', 'gir1.2-atspi-2.0', 'gir1.2-gtk-3.0', 'at-spi2-core', 'fonts-dejavu-core', 'pcmanfm',
       'orca', 'speech-dispatcher-espeak-ng', 'libfuse2t64', 'openbox', 'x11-utils', 'x11-xserver-utils', 'x11-xkb-utils', 'strace'],
      'test-tools-install.log', check=False)
with (base / 'evidence/test-tools-configure.log').open('wb') as output:
    subprocess.run(bootstrap + ['/usr/bin/fakeroot-sysv', 'dpkg', '--configure', '-a'], stdout=output, stderr=subprocess.STDOUT, check=True)
guest(['dpkg', '--audit'], 'dpkg-audit.log')
assert not (base / 'evidence/dpkg-audit.log').read_text().strip()
with (root / 'etc/passwd').open('a') as output:
    output.write('test:x:1000:1000:G3 disposable user:/home/test:/bin/sh\n')
with (root / 'etc/group').open('a') as output:
    output.write('test:x:1000:\n')
print('Prepared:', base, flush=True)
