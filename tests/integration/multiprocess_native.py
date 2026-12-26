"""Exercise independent windows, tabs and settings on isolated X11 with AT-SPI."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

import gi

gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, GLib

assert os.environ.get('GNU_MDV_DISPOSABLE_DESKTOP') == '1'
assert os.environ.get('GSETTINGS_BACKEND') == 'memory'
binary = Path(sys.argv[1]).resolve()
logs = Path(tempfile.mkdtemp(prefix='gnu-mdv-multiprocess.'))
print(f'Preuves : {logs}', flush=True)
env = dict(os.environ, HOME=str(logs), XDG_CONFIG_HOME=str(logs / 'config'),
           XDG_DATA_HOME=str(logs / 'data'), XDG_CACHE_HOME=str(logs / 'cache'),
           LC_ALL='C.UTF-8')
profile = logs / 'config/com.levitastech.gnu-mdv/preferences.json'
checks = []
processes = []
windows = set()


def run(*args):
    return subprocess.check_output(args, text=True, timeout=10).strip()


def wait(description, condition):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if result := condition():
                checks.append(description)
                return result
        except (GLib.Error, subprocess.CalledProcessError):
            pass
        time.sleep(.1)
    try:
        (logs / 'accessible-tree.json').write_text(json.dumps(
            [(pid, node.get_role_name(), node.get_name()) for pid, node in nodes()],
            ensure_ascii=False, indent=2,
        ))
    except GLib.Error:
        pass
    raise TimeoutError(description)


def reader_window(pid):
    xid = run('xdotool', 'search', '--all', '--onlyvisible', '--pid', str(pid),
              '--name', '^GNU-MD Viewer$').splitlines()[0]
    windows.add(xid)
    return xid


def nodes(pid=None):
    context = GLib.MainContext.default()
    while context.pending():
        context.iteration(False)
    desktop = Atspi.get_desktop(0)
    for index in range(desktop.get_child_count()):
        app = desktop.get_child_at_index(index)
        if not app or 'gnu-md' not in (app.get_name() or '').lower():
            continue
        app_pid = app.get_process_id()
        if pid is not None and pid != app_pid:
            continue
        pending = [app]
        while pending:
            node = pending.pop()
            yield app_pid, node
            pending.extend(child for i in range(node.get_child_count())
                           if (child := node.get_child_at_index(i)))


def named(name, role=None, pid=None):
    return next((owner for owner, node in nodes(pid)
                 if (role is None or node.get_role_name() == role) and node.get_name() == name), None)


def start(filename, index):
    with (logs / f'reader-{index}.log').open('wb') as output:
        process = subprocess.Popen([str(binary), '--', filename], cwd=logs,
                                   env=env, stdout=output, stderr=subprocess.STDOUT)
    processes.append(process)
    return process


def size(xid):
    geometry = run('xwininfo', '-id', xid)
    return tuple(int(re.search(rf'^{axis}:\s+(\d+)', geometry, re.M).group(1))
                 for axis in ('  Width', '  Height'))


def key(xid, shortcut):
    run('xdotool', 'windowactivate', '--sync', xid, 'key', shortcut)


def article_width(pid, label):
    article = next(node for _, node in nodes(pid)
                   if node.get_role_name() == 'article' and node.get_name() == label)
    return article.get_component_iface().get_extents(Atspi.CoordType.SCREEN).width


def maximized(xid):
    return '_NET_WM_STATE_MAXIMIZED_VERT' in run('xprop', '-id', xid, '_NET_WM_STATE')


def click_node(pid, name, role, count=1):
    roles = (role,) if isinstance(role, str) else role
    node = wait(f'Sélecteur natif : {name}', lambda: next(
        (node for _, node in nodes(pid) if node.get_name() == name
         and node.get_role_name() in roles
         and node.get_state_set().contains(Atspi.StateType.SHOWING)), None))
    rect = node.get_component_iface().get_extents(Atspi.CoordType.SCREEN)
    run('xdotool', 'mousemove', str(rect.x + rect.width // 2), str(rect.y + rect.height // 2),
        'click', '--repeat', str(count), '1')


def activate_control(pid, name):
    node = wait(f'Commande accessible : {name}', lambda: next(
        (node for _, node in nodes(pid) if node.get_name() == name
         and node.get_state_set().contains(Atspi.StateType.SHOWING)
         and node.get_action_iface() is not None
         and node.get_action_iface().get_n_actions() > 0), None))
    assert node.get_action_iface().do_action(0), name


def pick_file(pid, filename):
    click_node(pid, 'Home', 'label')
    click_node(pid, filename, 'table cell')
    wait(f'Fichier sélectionné : {filename}', lambda: any(
        node.get_name() == filename
        and node.get_state_set().contains(Atspi.StateType.SELECTED)
        for _, node in nodes(pid)))
    activate_control(pid, 'Open')


def heading_y(pid, name):
    heading = next((node for _, node in nodes(pid)
                    if node.get_role_name() == 'heading' and node.get_name() == name), None)
    return heading.get_component_iface().get_extents(Atspi.CoordType.SCREEN).y if heading else None


run('gdbus', 'call', '--session', '--dest', 'org.a11y.Bus',
    '--object-path', '/org/a11y/bus', '--method', 'org.freedesktop.DBus.Properties.Set',
    'org.a11y.Status', 'IsEnabled', '<true>')

documents = {
    'un é.md': '# Document un\n\n## Section témoin\n\n' + 'Ligne de lecture.\n\n' * 60 + '## Fin du document\n',
    'deux.md': '# Document deux\n\n## Section témoin\n',
    'trois.md': '# Document trois\n\n## Section témoin\n',
}
for filename, text in documents.items():
    (logs / filename).write_text(text, encoding='utf-8')
(logs / 'invalide.md').write_bytes(b'\xff')

try:
    first = start('un é.md', 1)
    wait('Premier document en chemin relatif Unicode', lambda: named('Document un', 'heading', first.pid))
    first_xid = reader_window(first.pid)
    assert size(first_xid) == (1350, 950), size(first_xid)
    checks.append('Taille initiale 1350 × 950')
    run('xdotool', 'windowsize', '--sync', first_xid, '1130', '780')
    assert size(first_xid) == (1130, 780)

    second = start('deux.md', 2)
    wait('Deux documents visibles dans deux PID', lambda:
         named('Document deux', 'heading', second.pid) and named('Document un', 'heading', first.pid))
    reader_window(second.pid)

    expanded_width = article_width(first.pid, 'un é.md')
    key(first_xid, 'ctrl+t')
    wait('Sommaire masqué et retiré de l’arbre accessible', lambda:
         named('Afficher le sommaire', pid=first.pid)
         and not named('Table des matières', 'landmark', first.pid)
         and not any(node.get_name() == 'Section témoin' and node.get_role_name() != 'heading'
                     for _, node in nodes(first.pid)))
    wait('Colonne libérée pour le document', lambda: article_width(first.pid, 'un é.md') > expanded_width)
    assert named('Masquer le sommaire', pid=second.pid)

    key(first_xid, 'ctrl+n')
    wait('Dialogue natif pour la nouvelle fenêtre', lambda:
         named('Ouvrir dans une nouvelle fenêtre', 'file chooser', first.pid))
    pick_file(first.pid, 'trois.md')
    third_pid = wait('Troisième document ouvert depuis le dialogue', lambda: named('Document trois', 'heading'))
    assert third_pid not in (first.pid, second.pid)
    reader_window(third_pid)

    run('wmctrl', '-ir', hex(int(first_xid)), '-b', 'add,maximized_vert,maximized_horz')
    wait('Fenêtre maximisée avant la fermeture', lambda: maximized(first_xid))
    key(first_xid, 'alt+F4')
    assert first.wait(timeout=10) == 0
    windows.discard(first_xid)
    assert named('Document deux', 'heading', second.pid)
    assert named('Document trois', 'heading', third_pid)
    saved = json.loads(profile.read_text())
    assert saved['windowSize'] == {'width': 1130, 'height': 780, 'maximized': True}, saved['windowSize']
    assert {Path(path).name for path in saved['recents']} == documents.keys()
    assert saved['reading']['tocVisible'] is False
    checks.append('Fermeture indépendante et profil partagé intact')

    restored = start('un é.md', 4)
    wait('Sommaire toujours replié au redémarrage', lambda:
         named('Document un', 'heading', restored.pid) and named('Afficher le sommaire', pid=restored.pid))
    restored_xid = reader_window(restored.pid)
    wait('Fenêtre rouverte maximisée', lambda: maximized(restored_xid))
    run('wmctrl', '-ir', hex(int(restored_xid)), '-b', 'remove,maximized_vert,maximized_horz')
    wait('Taille normale restaurée à 1130 × 780', lambda: size(restored_xid) == (1130, 780))
    key(restored_xid, 'ctrl+t')
    wait('Sommaire déplié au clavier', lambda: named('Table des matières', 'landmark', restored.pid))
    activate_control(restored.pid, 'Masquer le sommaire')
    wait('Repli depuis la commande du volet', lambda: named('Afficher le sommaire', pid=restored.pid))

    activate_control(restored.pid, 'Paramètres')
    wait('Dialogue des paramètres ouvert', lambda: named('Paramètres', 'dialog', restored.pid))
    activate_control(restored.pid, 'Onglets dans cette fenêtre')
    wait('Mode onglets enregistré depuis les paramètres', lambda:
         json.loads(profile.read_text())['reading'].get('documentLayout') == 'tabs')
    key(restored_xid, 'Escape')
    wait('Onglet du document courant affiché', lambda: named('un é.md', 'page tab', restored.pid))

    key(restored_xid, 'ctrl+f')
    wait('Champ de recherche du premier onglet ouvert', lambda: named('Recherche dans le document', pid=restored.pid))
    run('xdotool', 'type', 'Section')
    wait('Résultat surligné dans le premier onglet', lambda: named('1 / 1', pid=restored.pid))
    activate_control(restored.pid, 'Afficher le sommaire')
    activate_control(restored.pid, 'Fin du document')
    y_before = wait('Lecture déplacée vers le dernier titre', lambda:
                    y if (y := heading_y(restored.pid, 'Fin du document')) is not None and 0 < y < 1200 else None)
    activate_control(restored.pid, 'Nouvel onglet…')
    wait('Dialogue natif pour le nouvel onglet', lambda:
         named('Ouvrir un document Markdown', 'file chooser', restored.pid))
    pick_file(restored.pid, 'deux.md')
    wait('Deux onglets et un seul document affiché dans le même PID', lambda:
         named('Document deux', 'heading', restored.pid)
         and not named('Document un', 'heading', restored.pid)
         and named('un é.md', 'page tab', restored.pid)
         and named('deux.md', 'page tab', restored.pid))
    assert not named('Recherche dans le document', pid=restored.pid)
    key(restored_xid, 'Left')
    wait('Retour au premier onglet avec sa recherche', lambda:
         named('Document un', 'heading', restored.pid) and named('1 / 1', pid=restored.pid))
    wait('Position de lecture conservée dans le premier onglet', lambda:
         (y := heading_y(restored.pid, 'Fin du document')) is not None and abs(y - y_before) < 12)
    key(restored_xid, 'Right')
    wait('Navigation clavier vers le second document', lambda: named('Document deux', 'heading', restored.pid))
    activate_control(restored.pid, 'Nouvel onglet…')
    wait('Dialogue natif pour une entrée invalide', lambda:
         named('Ouvrir un document Markdown', 'file chooser', restored.pid))
    pick_file(restored.pid, 'invalide.md')
    wait('Échec d’ouverture et onglets existants conservés', lambda:
         named('Fermer le message', pid=restored.pid)
         and any(node.get_role_name() in ('alert', 'notification') for _, node in nodes(restored.pid))
         and named('un é.md', 'page tab', restored.pid)
         and named('Document deux', 'heading', restored.pid))
    activate_control(restored.pid, 'Fermer le message')
    key(restored_xid, 'ctrl+w')
    wait('Fermeture du second onglet et retour au premier', lambda:
         named('Document un', 'heading', restored.pid) and not named('deux.md', 'page tab', restored.pid))

    key(restored_xid, 'alt+F4')
    assert restored.wait(timeout=10) == 0
    windows.discard(restored_xid)
    restarted = start('un é.md', 5)
    wait('Mode onglets conservé après redémarrage', lambda:
         named('un é.md', 'page tab', restarted.pid) and named('Document un', 'heading', restarted.pid))
    reader_window(restarted.pid)
    assert all((logs / name).read_text() == text for name, text in documents.items())
    checks.append('Documents sources inchangés')
finally:
    for xid in windows:
        subprocess.run(['xdotool', 'windowactivate', '--sync', xid, 'key', 'alt+F4'],
                       capture_output=True, timeout=5)
    for process in processes:
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=10)
    (logs / 'checks.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
    print(json.dumps(checks, ensure_ascii=False, indent=2))
