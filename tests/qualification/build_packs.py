#!/usr/bin/env python3
"""Build portable G3 and L24 recipe archives from the identified prepackages."""

import argparse
import json
from pathlib import Path
import shutil
import tarfile
import tempfile

from pack_common import sha256


SOURCE = Path(__file__).resolve().parent
PROJECT = SOURCE.parents[1]
DEB = 'GNU-MD-Viewer-0.3.0-amd64.deb'
APP = 'GNU-MD-Viewer-0.3.0-amd64.AppImage'
DEB_SHA = '77ca6a8c5d45483fccae8b0a2687e16d0b4824ecde06a6386cde214244607eea'
APP_SHA = '597f14eeb430b79db13c498dbc6ad3608cc69418511c56ecf8260bf803da7f06'

ORCA_FIXTURE = '''# Recette Orca

Été, École et ECOLE. Ce document est réservé à la recette.

[Lien de départ](#section-de-recette)

[Autre destination](#section-de-recette)

## Section de recette

| Élément | Valeur |
| --- | --- |
| Texte | Été |

- [ ] Tâche en attente
- [x] Tâche terminée

~~~text
code lisible
~~~

$$
x^2
$$

~~~mermaid
flowchart LR
 A[Début] --> B[Fin]
~~~
'''


def create_pack(directory, output, name):
    paths = (path for path in directory.rglob('*') if path.is_file())
    manifest = {
        'schema': 1, 'pack': name,
        'application': {'version': '0.3.0', 'architecture': 'x86_64',
                        'source_base': '1c8b37e98e5a2f8dc60fcaa08f57d0fc708669d5',
                        'application_diff_sha256': 'a582a9ce3e4f27436013493f437a0bb24086a405a39962fb95bd3faf5c16e8d3',
                        'deb_binary_sha256': 'e40a8f9280bc586bb9a263edfdc418f786d9b1a501963d3b723f05860c4349fe',
                        'appimage_binary_sha256': 'dd41c49c704e599093eb3e24247d8e552b3c69441d50ec5098c13affd5db7907'},
        'files': {str(path.relative_to(directory)): sha256(path) for path in sorted(paths)},
    }
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    archive = output / f'{name}.tar.gz'
    with tarfile.open(archive, 'x:gz', compresslevel=3) as bundle:
        bundle.add(directory, arcname=directory.name)
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deb', type=Path, required=True)
    parser.add_argument('--appimage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if sha256(args.deb) != DEB_SHA or sha256(args.appimage) != APP_SHA:
        parser.error('les empreintes des paquets ne correspondent pas à la recette')
    args.output.mkdir(parents=True, exist_ok=False)
    archives = []
    with tempfile.TemporaryDirectory(prefix='gnu-mdv-packs-') as directory:
        for lot in ('G3-Ubuntu', 'L24-Ryzen'):
            name = f'GNU-MD-Viewer-{lot}'
            stage = Path(directory) / name
            stage.mkdir()
            shutil.copy2(args.appimage, stage / APP)
            (stage / APP).chmod(0o755)
            shutil.copyfile(SOURCE / 'pack_common.py', stage / 'pack_common.py')
            shutil.copyfile(PROJECT / 'LICENSE', stage / 'LICENSE')
            shutil.copyfile(PROJECT / 'THIRD_PARTY_NOTICES.md', stage / 'THIRD_PARTY_NOTICES.md')
            header = '#!/usr/bin/env bash\nset -euo pipefail\nbase=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)\n'
            if lot == 'G3-Ubuntu':
                shutil.copyfile(args.deb, stage / DEB)
                shutil.copyfile(SOURCE / 'g3_runner.py', stage / 'recette.py')
                fixtures = stage / 'documents'
                fixtures.mkdir()
                (fixtures / 'Orca é.md').write_text(ORCA_FIXTURE, encoding='utf-8')
                (fixtures / 'Deuxième document.mkd').write_text('# Deuxième document\n\nOuverture native.\n', encoding='utf-8')
                shutil.copyfile(SOURCE / 'G3-LIRE.md', stage / 'LISEZ-MOI.md')
                runner = 'exec python3 -B "$base/recette.py" "$@"\n'
            else:
                shutil.copyfile(SOURCE / 'l24_runner.py', stage / 'recette.py')
                for filename in ('generate_corpus.py', 'measure_linux_opening.py'):
                    shutil.copyfile(PROJECT / 'benchmarks' / filename, stage / filename)
                shutil.copyfile(SOURCE / 'L24-LIRE.md', stage / 'LISEZ-MOI.md')
                runner = ('export GSETTINGS_BACKEND=memory GDK_BACKEND=x11 ATSPI_DBUS_IMPLEMENTATION=dbus-daemon\n'
                          'exec dbus-run-session -- python3 -B "$base/recette.py" "$@"\n')
            launch = stage / 'lancer.sh'
            launch.write_text(header + runner, encoding='utf-8')
            launch.chmod(0o755)
            archives.append(create_pack(stage, args.output, name))
    (args.output / 'SHA256SUMS').write_text(''.join(f'{sha256(path)}  {path.name}\n' for path in archives), encoding='utf-8')
    for archive in archives:
        print(archive)


if __name__ == '__main__':
    main()
