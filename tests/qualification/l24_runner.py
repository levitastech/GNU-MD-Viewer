#!/usr/bin/env python3
"""Run repeatable native opening, reload and memory measurements."""

import argparse
from collections import deque
from pathlib import Path
from threading import Event, Thread
import hashlib
import json
import os
import signal
import subprocess
import tempfile
import time

from pack_common import ROOT, command, environment, save_report, sha256, utc_now, verify_pack


APP = 'GNU-MD-Viewer-0.3.0-amd64.AppImage'
CASES = ('prose-100000', 'gfm-1000000', 'prose-5000000', 'code-100000', 'prose-1000000')
LABELS = ('MÉTRIQUE ALPHA', 'métrique bêta')
TAIL = 'Fin de rendu contrôlée'


def inputs(work, case):
    from generate_corpus import PATTERNS, sized

    kind, count = case.split('-')
    paths = []
    for side, label in zip(('A', 'B'), LABELS, strict=True):
        prefix = f'# {label}\n\n'.encode()
        suffix = f'\n\n## {TAIL}\n'.encode()
        body, _ = sized(PATTERNS[kind], int(count) - len(prefix) - len(suffix))
        path = work / f'{case}-{side}.md'
        path.write_bytes(prefix + body + suffix)
        paths.append(path)
    return paths


def app_nodes(Atspi, GLib, pid, deadline=float('inf')):
    from measure_linux_opening import child_nodes

    desktop = Atspi.get_desktop(0)
    try:
        window = next((app for app in child_nodes(desktop) if app.get_process_id() == pid), None)
        if window is not None:
            nodes = deque([window])
            for _ in range(160):
                if not nodes or time.monotonic() >= deadline:
                    break
                node = nodes.popleft()
                role = node.get_role()
                if role == Atspi.Role.LANDMARK and node.get_name() == 'Table des matières':
                    continue
                yield node
                if role not in (Atspi.Role.ARTICLE, Atspi.Role.LIST):
                    for child in child_nodes(node):
                        if len(nodes) >= 160 or time.monotonic() >= deadline:
                            break
                        nodes.append(child)
    except GLib.Error:
        return


def headings(Atspi, GLib, pid, filename, label, deadline):
    def find_heading(root, name, reverse=False):
        def children(node):
            count = node.get_child_count()
            steps = range(count - 1, max(-1, count - 13), -1) if reverse else range(min(count, 12))
            for index in steps:
                if time.monotonic() >= deadline:
                    break
                child = node.get_child_at_index(index)
                if child is not None:
                    yield child

        pending = [iter((root,))]
        for _ in range(160):
            if not pending or time.monotonic() >= deadline:
                break
            node = next(pending[-1], None)
            if node is None:
                pending.pop()
            elif node.get_role() == Atspi.Role.HEADING and node.get_name() == name:
                return node
            else:
                pending.append(children(node))
        return None

    try:
        for node in app_nodes(Atspi, GLib, pid, deadline):
            if node.get_role() == Atspi.Role.ARTICLE and node.get_name() == filename:
                start = find_heading(node, label)
                if start is not None and find_heading(node, TAIL, reverse=True) is not None:
                    return start
    except GLib.Error:
        return None
    return None


def read_pixels(Atspi, Gdk, heading):
    screen = Gdk.get_default_root_window()
    rect = heading.get_component_iface().get_extents(Atspi.CoordType.SCREEN)
    width, height = min(rect.width, 210), min(rect.height, 48)
    if min(rect.x, rect.y) < 0 or min(width, height) <= 0:
        return None
    if rect.x + width > screen.get_width() or rect.y + height > screen.get_height():
        return None
    image = Gdk.pixbuf_get_from_window(screen, rect.x, rect.y, width, height)
    if image is None:
        return None
    pixels = image.get_pixels()
    channels = image.get_n_channels()
    stride = image.get_rowstride()
    rows = [pixels[y * stride:y * stride + image.get_width() * channels] for y in range(image.get_height())]
    first = rows[0][:channels]
    if not any(row != first * image.get_width() for row in rows):
        return None
    return hashlib.sha256(b''.join(rows)).hexdigest()


def report_open(api, viewer, document, label, expected, started):
    Atspi, GLib, Gdk = api
    semantic = None
    deadline = started + 45
    while time.monotonic() < deadline:
        if viewer.poll() is not None:
            raise RuntimeError(f'Processus viewer terminé ({viewer.returncode}).')
        heading = headings(Atspi, GLib, viewer.pid, document.name, label, deadline)
        if heading is not None:
            semantic = semantic or time.monotonic()
            try:
                pixel_signature = read_pixels(Atspi, Gdk, heading)
            except GLib.Error:
                pixel_signature = None
            if pixel_signature is not None and (expected is None or pixel_signature == expected):
                return {'dom_atspi_ms': round((semantic - started) * 1000, 3),
                        'visible_ms': round((time.monotonic() - started) * 1000, 3),
                        'pixel_signature': pixel_signature}
        time.sleep(.015)
    if semantic is None:
        raise TimeoutError('Les repères AT-SPI de début et de fin sont indisponibles à la limite de 45 s.')
    raise TimeoutError('Repères AT-SPI trouvés, mais la zone de texte visible ne correspond pas à la calibration.')


def observe_memory(viewer, action):
    from measure_linux_opening import resting_pss

    samples = []
    stop = Event()
    start = time.monotonic()

    def collect():
        while not stop.is_set():
            observed = resting_pss(viewer.pid)
            samples.append({'ms': round((time.monotonic() - start) * 1000, 3),
                            'pss_kib': observed['total_kib']})
            stop.wait(.1)

    observer = Thread(target=collect)
    observer.start()
    try:
        return action(), samples
    finally:
        stop.set()
        observer.join()


def empty_document(api, viewer):
    Atspi, GLib, _ = api
    for node in app_nodes(Atspi, GLib, viewer.pid):
        if node.get_role() == Atspi.Role.PUSH_BUTTON and node.get_name() == 'Fermer':
            if not node.get_action_iface().do_action(0):
                raise RuntimeError('Fermeture du document refusée.')
            break
    else:
        raise RuntimeError('Commande Fermer introuvable.')
    for _ in range(100):
        if any(node.get_name() == 'Choisir un document Markdown' for node in app_nodes(Atspi, GLib, viewer.pid)):
            return
        time.sleep(.05)
    raise TimeoutError('Document non fermé.')


def limit_notice(api, viewer):
    Atspi, GLib, _ = api
    for node in app_nodes(Atspi, GLib, viewer.pid):
        try:
            iface = node.get_text_iface()
            if (iface and 'dépasse la limite de 20 Mo' in (Atspi.Text.get_text(iface, 0, -1) or '')):
                return True
        except GLib.Error:
            continue
    return False


def idle_sample(pid, delay):
    from measure_linux_opening import resting_pss

    def tick_counts(tree):
        counts = {}
        for process in tree['processes']:
            current = process['pid']
            try:
                stat = Path(f'/proc/{current}/stat').read_text().rpartition(') ')[2].split()
                if stat[19] == process['start_time_ticks']:
                    counts[(current, stat[19])] = int(stat[11]) + int(stat[12])
            except OSError:
                pass
        return counts

    before = tick_counts(resting_pss(pid))
    start = time.monotonic()
    time.sleep(delay)
    memory = resting_pss(pid)
    after = tick_counts(memory)
    elapsed = time.monotonic() - start
    cpu_ms = None
    if before and before.keys() == after.keys():
        cpu_ms = 1000 * sum(after[key] - before[key] for key in before) / os.sysconf('SC_CLK_TCK')
    return {'pss': memory, 'cpu_ms': cpu_ms, 'window_s': round(elapsed, 3)}


def measure(report, work, args):
    import gi
    from measure_linux_opening import launch, resting_pss, stop, summarize

    gi.require_version('Gdk', '3.0')
    gi.require_version('Atspi', '2.0')
    from gi.repository import Atspi, Gdk, GLib

    if os.environ.get('XDG_SESSION_TYPE') == 'wayland' or Gdk.get_default_root_window() is None:
        raise ValueError('Ouvrez une session Linux X11 native (Ubuntu sur Xorg).')
    api = (Atspi, GLib, Gdk)
    subprocess.run(['gdbus', 'call', '--session', '--dest', 'org.a11y.Bus', '--object-path',
                    '/org/a11y/bus', '--method', 'org.freedesktop.DBus.Properties.Set',
                    'org.a11y.Status', 'IsEnabled', '<true>'], check=True, capture_output=True, timeout=10)
    Atspi.set_timeout(1000, 1000)
    binary = ROOT / APP
    quick = args.rapide
    repetitions = 1 if quick else 20
    cases = args.cas or (CASES[:1] if quick else CASES)
    active_pid = work / 'viewer.pid'
    heartbeat = work / 'heartbeat'

    def checkpoint():
        heartbeat_tmp = work / 'heartbeat.tmp'
        heartbeat_tmp.write_text(str(time.monotonic()), encoding='ascii')
        heartbeat_tmp.replace(heartbeat)
        partial = work / 'partial.tmp'
        partial.write_text(json.dumps(report), encoding='utf-8')
        partial.replace(work / 'partial.json')

    def open_viewer(document, env, log):
        checkpoint()
        process = launch(binary, document, env, log)
        stat = Path(f'/proc/{process.pid}/stat').read_text().rpartition(') ')[2].split()
        active_pid.write_text(f'{process.pid} {stat[19]}', encoding='ascii')
        return process

    def close_viewer(process):
        stop(process)
        active_pid.unlink(missing_ok=True)

    def profile(name):
        return dict(os.environ, XDG_CONFIG_HOME=str(work / name / 'config'),
                    XDG_DATA_HOME=str(work / name / 'data'), XDG_CACHE_HOME=str(work / name / 'cache'))

    def forward(document, env):
        subprocess.run([binary, '--', document], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)

    with (work / 'viewer.log').open('wb') as log:
        for case in cases:
            docs = inputs(work, case)
            result = {'fixtures': {doc.name: sha256(doc) for doc in docs},
                      'cold': [], 'warm': [], 'calibration': []}
            report['series'][case] = result
            checkpoint()
            print(f'\n{case} — calibration, froid, chaud', flush=True)
            try:
                env = profile(case + '-warm')
                started = time.monotonic()
                viewer = open_viewer(docs[0], env, log)
                try:
                    result['calibration'].append(report_open(api, viewer, docs[0], LABELS[0], None, started))
                    checkpoint()
                    started = time.monotonic()
                    forward(docs[1], env)
                    result['calibration'].append(report_open(api, viewer, docs[1], LABELS[1], None, started))
                    checkpoint()
                    signatures = [row['pixel_signature'] for row in result['calibration']]
                    if signatures[0] == signatures[1]:
                        raise RuntimeError('Les deux repères visuels ne se distinguent pas.')

                    def wait_open(document, side, begin):
                        return report_open(api, viewer, document, LABELS[side], signatures[side], begin)

                    for index in range(repetitions):
                        side = index % 2

                        def warm():
                            begin = time.monotonic()
                            forward(docs[side], env)
                            return wait_open(docs[side], side, begin)

                        observed, memory = observe_memory(viewer, warm)
                        result['warm'].append({**observed, 'pss': memory})
                        checkpoint()

                    if case in ('prose-100000', 'prose-5000000'):
                        result['repos'] = idle_sample(viewer.pid, 1 if quick else 5)
                    if case == 'prose-100000':
                        stability = {'pss_initial': resting_pss(viewer.pid), 'cycles': [], 'rechargements': []}
                        report['stabilite'] = stability
                        for index in range(2 if quick else 50):
                            side = index % 2
                            empty_document(api, viewer)
                            begin = time.monotonic()
                            forward(docs[side], env)
                            observed = wait_open(docs[side], side, begin)
                            time.sleep(.2 if quick else 5)
                            stability['cycles'].append({**observed, 'pss_repos': resting_pss(viewer.pid)})
                            checkpoint()

                        active = docs[side]
                        copies = [doc.read_bytes() for doc in docs]
                        for _ in range(2 if quick else 20):
                            side ^= 1
                            replacement = active.with_suffix('.tmp')
                            replacement.write_bytes(copies[side])
                            begin = time.monotonic()
                            replacement.replace(active)
                            stability['rechargements'].append(wait_open(active, side, begin))
                            checkpoint()
                        for doc, content in zip(docs, copies, strict=True):
                            doc.write_bytes(content)
                        if not quick:
                            oversized = work / 'hors-limite.md'
                            oversized.write_bytes(b'x' * 20_000_001)
                            forward(oversized, env)
                            deadline = time.monotonic() + 5
                            while time.monotonic() < deadline:
                                if limit_notice(api, viewer):
                                    break
                                time.sleep(.05)
                            else:
                                raise RuntimeError('Message de limite 20 Mo introuvable.')
                            stability['document_limite'] = {'octets': 20_000_001, 'refuse': True}
                finally:
                    close_viewer(viewer)

                for index in range(repetitions):
                    started = time.monotonic()
                    viewer = open_viewer(docs[0], profile(f'{case}-cold-{index}'), log)
                    try:
                        observed, memory = observe_memory(viewer, lambda: wait_open(docs[0], 0, started))
                        result['cold'].append({**observed, 'pss': memory})
                        checkpoint()
                    finally:
                        close_viewer(viewer)
            except (RuntimeError, OSError, subprocess.SubprocessError) as error:
                result['erreur'] = str(error)
                print(f'Écart {case} — {error}', flush=True)
            for mode in ('cold', 'warm'):
                rows = [{'elapsed_ms': item['visible_ms']} for item in result[mode]]
                result[mode + '_resume'] = summarize(rows)
            result['fixtures_intactes'] = all(sha256(doc) == result['fixtures'][doc.name] for doc in docs)


def supervise(report, work, args):
    """Isolate each class so an unresponsive accessibility bus cannot stop the rest."""
    cases = args.cas or (CASES[:1] if args.rapide else CASES)
    status = 0
    for case in cases:
        workdir = work / case
        workdir.mkdir()
        heartbeat = workdir / 'heartbeat'
        heartbeat.write_text(str(time.monotonic()), encoding='ascii')
        child = os.fork()
        if child == 0:
            os.setsid()
            args.cas = [case]
            report['series'] = {}
            try:
                measure(report, workdir, args)
            except (ImportError, OSError, ValueError, subprocess.SubprocessError) as error:
                report['erreur'] = str(error)
            (workdir / 'complete.json').write_text(json.dumps(report), encoding='utf-8')
            os._exit(0)

        reaped = False
        try:
            while True:
                reaped = bool(os.waitpid(child, os.WNOHANG)[0])
                if reaped:
                    break
                if time.monotonic() - float(heartbeat.read_text()) > 70:
                    print(f'Délai de surveillance atteint pour {case}.', flush=True)
                    break
                time.sleep(.25)
        finally:
            if not reaped:
                try:
                    os.kill(child, signal.SIGKILL)
                    os.waitpid(child, 0)
                except (ProcessLookupError, ChildProcessError):
                    pass
            active = workdir / 'viewer.pid'
            if active.is_file():
                try:
                    pid_text, birth = active.read_text().split()
                    pid = int(pid_text)
                    if Path(f'/proc/{pid}/stat').read_text().rpartition(') ')[2].split()[19] == birth:
                        os.killpg(pid, signal.SIGKILL)
                except (OSError, ValueError, IndexError):
                    pass

        complete = workdir / 'complete.json'
        partial = workdir / 'partial.json'
        payload = complete if complete.is_file() else partial
        data = json.loads(payload.read_text()) if payload.is_file() else {}
        result = data.get('series', {}).get(case, {'cold': [], 'warm': []})
        if not complete.is_file() or 'erreur' in data:
            result['erreur'] = data.get('erreur', 'Mesure interrompue par la surveillance (70 s sans résultat).')
        report['series'][case] = result
        if 'stabilite' in data:
            report['stabilite'] = data['stabilite']
        if 'erreur' in result:
            status = 1
    return status


def run(args):
    report = {'pack': 'L24', 'debut_utc': utc_now(), 'series': {}, 'mode': 'rapide' if args.rapide else 'complet'}
    try:
        report['environnement'] = environment()
        report['manifest'] = verify_pack()
        report['environnement'].update({
            'gpu_et_pilote': command('sh', '-c', "lspci -nnk | grep -A3 -Ei 'VGA|3D controller|Display controller'"),
            'mesa_rendu': command('glxinfo', '-B'),
            'disques': command('lsblk', '-do', 'MODEL,TRAN,ROTA,SIZE'),
            'charge_initiale': list(os.getloadavg()),
        })
        if args.verifier:
            report['mode'] = 'verification_integrite'
            return 0
        with tempfile.TemporaryDirectory(prefix='gnu-mdv-l24-') as directory:
            return supervise(report, Path(directory), args)
    except (ImportError, OSError, ValueError, subprocess.SubprocessError) as error:
        report['erreur'] = str(error)
        print(error)
        return 2
    except KeyboardInterrupt:
        report['interrompu'] = True
        return 1
    finally:
        report['fin_utc'] = utc_now()
        lines = ['Mesures L24 — DOM observé et repère visible, PSS de l’arbre du viewer.']
        for case, row in report['series'].items():
            lines.append(f"{case} — froid {len(row['cold'])}, chaud {len(row['warm'])}")
            if 'erreur' in row:
                lines.append('  Écart : ' + row['erreur'])
        if 'erreur' in report:
            lines.append(report['erreur'])
        save_report('rapport-L24', report, lines)


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapide', action='store_true', help='une répétition par mode et deux cycles, en contrôle du pack')
    parser.add_argument('--cas', action='append', choices=CASES, help='classe à mesurer, option répétable')
    parser.add_argument('--verifier', action='store_true', help='vérifie le contenu du pack sans lancer le viewer')
    raise SystemExit(run(parser.parse_args()))
