"""Inspect an internal DEB without installing or changing host associations."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

package = Path(sys.argv[1]).resolve()
root = Path(tempfile.mkdtemp(prefix='gnu-mdv-deb.'))
subprocess.run(['dpkg-deb', '-x', str(package), str(root)], check=True)
metadata = subprocess.check_output(['dpkg-deb', '-f', str(package)], text=True)
assert 'Version: 0.3.0' in metadata
assert 'Architecture: amd64' in metadata
assert 'libwebkit2gtk-4.1-0' in metadata
binary = root / 'usr/bin/gnu-mdv'
assert binary.is_file()
desktops = list(root.glob('usr/share/applications/*.desktop'))
assert len(desktops) == 1
subprocess.run(['desktop-file-validate', str(desktops[0])], check=True)
assert 'Exec=gnu-mdv %F' in desktops[0].read_text()
mime = (root / 'usr/share/mime/packages/gnu-mdv-markdown.xml').read_text()
for ext in ('md', 'markdown', 'mdown', 'mkd'):
    assert f'*.{ext}' in mime
assert list(root.rglob('LICENSE'))
assert list(root.rglob('THIRD_PARTY_NOTICES.md'))
print(json.dumps({
    'package': str(package), 'version': '0.3.0', 'mode': 'release, no harness',
    'sha256': hashlib.sha256(package.read_bytes()).hexdigest(),
    'bytes': package.stat().st_size, 'extracted_root': str(root),
    'binary_sha256': hashlib.sha256(binary.read_bytes()).hexdigest(),
    'metadata': metadata,
    'note': 'Extraction and metadata inspection only; not a clean installed OS recipe.'
}, ensure_ascii=False, indent=2))
