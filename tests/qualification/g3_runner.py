#!/usr/bin/env python3
"""Guide the human Ubuntu G3/L25 recipe and export explicit scenario results."""

import argparse
from pathlib import Path
import os
import platform
import shutil
import subprocess
import tempfile

from pack_common import ROOT, command, environment, save_report, sha256, utc_now, verify_pack


DEB = 'GNU-MD-Viewer-0.3.0-amd64.deb'
APP = 'GNU-MD-Viewer-0.3.0-amd64.AppImage'
SYSTEM_BINARY = Path('/usr/bin/gnu-mdv')


SCENARIOS = (
    ('deb_open', 'Avec le DEB installé, ouvrez « Orca é.md » au double-clic via GNU-MD Viewer. Vérifiez le titre « Recette Orca » et les accents.'),
    ('deb_drop', 'Glissez « Deuxième document.mkd » depuis le gestionnaire de fichiers dans la fenêtre. Le titre « Deuxième document » remplace le premier.'),
    ('orca_tab', 'Rouvrez « Orca é.md ». Activez Orca et le mode navigation. Placez le focus au début du document, puis avancez avec Tab jusqu’à « Lien de départ ». Orca annonce ce lien.'),
    ('orca_k', 'Depuis « Lien de départ », pressez K. Vérifiez à l’oreille l’annonce « Autre destination » et son rôle de lien.'),
    ('orca_h', 'Depuis « Autre destination », pressez H. Vérifiez à l’oreille l’annonce « Section de recette » et son niveau de titre.'),
    ('keyboard_search', 'Pressez Ctrl+F, saisissez « ecole ». Le compteur trouve une occurrence sans accent. Pressez Échap puis Ctrl+T deux fois. Le champ se ferme et le sommaire se masque puis revient.'),
    ('render_readonly', 'Sur « Orca é.md », vérifiez la table et les tâches non modifiables, le diagramme Début → Fin et la formule x². Le bloc de code reste lisible.'),
    ('deb_purge', 'Facultatif si vous voulez conserver le DEB. Fermez le viewer et exécutez « sudo apt purge gnu-md-viewer » dans un autre terminal. Vérifiez que gnu-mdv a disparu et que les documents sont toujours présents.'),
    ('appimage_fuse', 'Fermez le viewer DEB. Lancez l’AppImage du pack avec « Orca é.md » en suivant le mode FUSE affiché. Vérifiez le titre et le diagramme.'),
    ('appimage_extract', 'Fermez la fenêtre, puis lancez le mode extraction affiché. Coupez temporairement le réseau si vous souhaitez attester du hors ligne et rétablissez-le après l’essai. Vérifiez que le document s’affiche.'),
    ('appimage_offline', 'Si vous avez effectivement coupé le réseau durant le mode extraction, confirmez que le document, le diagramme et la formule s’affichent. Sinon utilisez n.'),
    ('appimage_remove', 'Fermez le viewer, déplacez la copie AppImage du dossier d’essai vers un autre dossier ou la corbeille, puis vérifiez que les documents restent présents. Le pack original reste disponible.'),
)


def status():
    while True:
        answer = input('Réponse [o = réussi, e = échec, n = non effectué] : ').strip().lower()
        if answer in ('o', 'e', 'n'):
            return {'o': 'reussi', 'e': 'echec', 'n': 'non_effectue'}[answer]


def installed_hash():
    return sha256(SYSTEM_BINARY) if SYSTEM_BINARY.is_file() else None


def run(args):
    report = {'pack': 'G3-L25', 'debut_utc': utc_now(), 'controles': []}
    try:
        report['environnement'] = environment()
        report['manifest'] = verify_pack()
        expected = report['manifest']['application']['deb_binary_sha256']
        report['deb_installe_avant'] = installed_hash()
        exact_deb = report['deb_installe_avant'] == expected
        report['deb_exact_avant'] = exact_deb
        if args.verifier:
            report['mode'] = 'verification_integrite'
            return 0
        if platform.machine() != 'x86_64':
            raise ValueError('Les paquets fournis sont construits pour Linux x86_64.')
        if subprocess.run(['pgrep', '-u', str(os.getuid()), '-x', 'gnu-mdv'],
                          stdout=subprocess.DEVNULL, check=False).returncode == 0:
            raise ValueError('Fermez toutes les fenêtres de GNU-MD Viewer puis relancez le pack.')
        case_dir = Path(tempfile.mkdtemp(prefix='gnu-mdv-g3-'))
        fixtures = case_dir / 'documents'
        shutil.copytree(ROOT / 'documents', fixtures)
        app = case_dir / APP
        shutil.copy2(ROOT / APP, app)
        app.chmod(0o755)
        source_hashes = {file.name: sha256(file) for file in fixtures.iterdir()}
        print(f'\nDocuments de recette : {fixtures}')
        if not exact_deb:
            print(f'DEB exact absent. Pour les essais DEB, quittez puis installez :\n'
                  f'  sudo apt install "{ROOT / DEB}"\n'
                  'Vous pouvez aussi poursuivre et obtenir un rapport AppImage seul.')
        print(f'\nLancement FUSE :\n  "{app}" -- "{fixtures / "Orca é.md"}"')
        print(f'Lancement extraction :\n  "{app}" --appimage-extract-and-run -- "{fixtures / "Orca é.md"}"')
        for code, instruction in SCENARIOS:
            if (code.startswith('deb_') or code.startswith('orca_') or code in
                    ('keyboard_search', 'render_readonly')) and not exact_deb:
                report['controles'].append({'id': code, 'etat': 'non_effectue', 'motif': 'DEB exact absent'})
                continue
            print(f'\n{instruction}', flush=True)
            result = {'id': code, 'etat': status()}
            if result['etat'] != 'reussi':
                result['observation'] = input('Observation courte (Entrée pour continuer) : ').strip()[:500]
            report['controles'].append(result)
        report['fixtures_sha256'] = source_hashes
        report['fixtures_intactes'] = all(
            (fixtures / name).is_file() and sha256(fixtures / name) == digest for name, digest in source_hashes.items()
        )
        report['deb_installe_apres'] = installed_hash()
        return 0
    except (KeyboardInterrupt, EOFError):
        report['interrompu'] = True
        return 1
    except (OSError, ValueError) as error:
        report['erreur'] = str(error)
        print(error)
        return 2
    finally:
        done = {item['id'] for item in report['controles']}
        report['controles'].extend({'id': code, 'etat': 'non_effectue'} for code, _ in SCENARIOS if code not in done)
        report['fin_utc'] = utc_now()
        lines = ['Recette G3 / L25 — résultats déclarés par l’opérateur.']
        lines += [f"{item['id']} — {item['etat']}" for item in report['controles']]
        if 'erreur' in report:
            lines.append(report['erreur'])
        save_report('rapport-G3', report, lines)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verifier', action='store_true', help='vérifie le contenu du pack sans lancer la recette')
    raise SystemExit(run(parser.parse_args()))
