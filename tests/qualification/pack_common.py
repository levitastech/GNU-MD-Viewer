"""Portable report utilities shared by the G3 and L24 packs."""

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import platform
import subprocess
import zipfile


ROOT = Path(__file__).resolve().parent


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def command(*args, accepted=(0,)):
    try:
        reply = subprocess.run(args, text=True, errors='replace', capture_output=True, timeout=5)
        return reply.stdout.strip() if reply.returncode in accepted else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def environment():
    cpu = next((line.split(':', 1)[1].strip()
                for line in Path('/proc/cpuinfo').read_text().splitlines()
                if line.startswith('model name')), None)
    memory = Path('/proc/meminfo').read_text().splitlines()[0].split()[1]
    return {
        'os': platform.freedesktop_os_release().get('PRETTY_NAME'),
        'kernel': platform.release(),
        'architecture': platform.machine(),
        'cpu': cpu,
        'memory_kib': int(memory),
        'desktop': os.environ.get('XDG_CURRENT_DESKTOP'),
        'session': os.environ.get('XDG_SESSION_TYPE'),
        'virtualization': command('systemd-detect-virt', accepted=(0, 1)),
        'webkitgtk': command('dpkg-query', '-W', '-f=${Version}', 'libwebkit2gtk-4.1-0'),
        'orca': command('orca', '--version'),
    }


def verify_pack():
    manifest = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest['files'].items():
        path = ROOT / name
        if not path.is_file() or sha256(path) != expected:
            raise ValueError(f'Empreinte incorrecte ou fichier manquant ({name}).')
    return manifest


def save_report(prefix, report, lines):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    path = Path.cwd() / f'{prefix}-{stamp}.zip'
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('rapport.json', json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        archive.writestr('resume.txt', '\n'.join(lines) + '\n')
    print(f'\nRapport à transmettre : {path}', flush=True)
    return path
