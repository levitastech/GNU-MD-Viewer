#!/usr/bin/env python3
"""Measure Linux opening latency to the first accessible heading and resting PSS."""

import argparse
from collections import deque
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import tempfile
import time

import gi

gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, GLib


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def child_nodes(node):
    for index in range(node.get_child_count()):
        child = node.get_child_at_index(index)
        if child is not None:
            yield child


def document_has_heading(pid, filename, title):
    desktop = Atspi.get_desktop(0)
    try:
        app = next((node for node in child_nodes(desktop) if node.get_process_id() == pid), None)
        if app is None:
            return False
        # Skip the toolbar and TOC by requiring a heading inside the requested article.
        pending = deque([(iter((app,)), False)])
        while pending:
            siblings, inside_document = pending[-1]
            node = next(siblings, None)
            if node is None:
                pending.pop()
                continue
            role = node.get_role()
            if not inside_document and role == Atspi.Role.LANDMARK and node.get_name() == 'Table des matières':
                continue
            if role == Atspi.Role.ARTICLE and node.get_name() != filename:
                continue
            if inside_document and role == Atspi.Role.HEADING and node.get_name() == title:
                return True
            is_document = role == Atspi.Role.ARTICLE and node.get_name() == filename
            pending.append((child_nodes(node), inside_document or is_document))
    except GLib.Error:
        # The previous accessible tree can disappear while a document is replaced.
        return False
    return False


def time_open(process, document, title, started, timeout):
    while time.monotonic() - started < timeout:
        if process.poll() is not None:
            raise RuntimeError(f'viewer exited with status {process.returncode}')
        if document_has_heading(process.pid, document.name, title):
            return round((time.monotonic() - started) * 1000, 3)
        time.sleep(.01)
    raise RuntimeError('accessibility heading not observed before timeout')


def resting_pss(pid):
    """Read a snapshot of the living process tree; values use /proc KiB."""
    children = {}
    start_times = {}
    for stat in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields = stat.read_text().rpartition(') ')[2].split()
            process_id = int(stat.parent.name)
            start_times[process_id] = fields[19]
            children.setdefault(int(fields[1]), []).append(process_id)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue

    pending = [pid]
    processes = []
    while pending:
        current = pending.pop()
        pending.extend(children.get(current, []))
        try:
            content = Path(f'/proc/{current}/smaps_rollup').read_text()
            value = next(int(line.split()[1]) for line in content.splitlines() if line.startswith('Pss:'))
            start_time = Path(f'/proc/{current}/stat').read_text().rpartition(') ')[2].split()[19]
            if start_time != start_times.get(current):
                value = None
        except (OSError, StopIteration):
            value = None
        processes.append({'pid': current, 'start_time_ticks': start_times.get(current), 'pss_kib': value})

    values = [entry['pss_kib'] for entry in processes]
    return {
        'processes': processes,
        'total_kib': sum(values) if all(value is not None for value in values) else None,
    }


def launch(binary, document, env, log):
    return subprocess.Popen(
        [binary, '--', document], env=env, stdout=log, stderr=subprocess.STDOUT,
        start_new_session=True,
    )


def stop(process):
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)


def summarize(rows):
    values = sorted(row['elapsed_ms'] for row in rows if 'elapsed_ms' in row)
    if not values:
        return {'completed': 0, 'errors': len(rows)}
    return {
        'completed': len(values),
        'errors': len(rows) - len(values),
        'p50_ms': values[math.ceil(len(values) * .50) - 1],
        'p95_ms': values[math.ceil(len(values) * .95) - 1],
        'max_ms': values[-1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', required=True, type=Path, help='normal release gnu-mdv executable')
    parser.add_argument('--document', required=True, type=Path)
    parser.add_argument('--heading', required=True)
    parser.add_argument('--output', required=True, type=Path, help='new evidence directory')
    parser.add_argument('--repetitions', type=int, default=20)
    parser.add_argument('--timeout', type=float, default=30)
    args = parser.parse_args()
    if args.repetitions < 1 or args.timeout <= 0:
        parser.error('repetitions and timeout must be positive')
    if not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or os.environ.get('GSETTINGS_BACKEND') != 'memory':
        parser.error('use a dedicated dbus-run-session and GSETTINGS_BACKEND=memory')

    binary = args.binary.resolve(strict=True)
    original = args.document.resolve(strict=True)
    args.output.mkdir()
    version = subprocess.check_output([binary, '--version'], text=True, timeout=10).strip()
    subprocess.run([
        'gdbus', 'call', '--session', '--dest', 'org.a11y.Bus',
        '--object-path', '/org/a11y/bus', '--method', 'org.freedesktop.DBus.Properties.Set',
        'org.a11y.Status', 'IsEnabled', '<true>',
    ], check=True, capture_output=True, timeout=10)
    Atspi.set_timeout(1000, 1000)

    def profile(base, name):
        home = base / name
        return dict(os.environ, XDG_CONFIG_HOME=str(home / 'config'),
                    XDG_DATA_HOME=str(home / 'data'), XDG_CACHE_HOME=str(home / 'cache'))

    results = {
        'metric': 'opening or forwarding attempt to first matching AT-SPI heading',
        'version': version,
        'binary_sha256': sha256(binary),
        'input_file': original.name,
        'input_bytes': original.stat().st_size,
        'input_sha256': sha256(original),
        'kernel': platform.release(),
        'machine': platform.machine(),
        'os': platform.freedesktop_os_release().get('PRETTY_NAME'),
        'cold': [],
        'warm': [],
    }
    with tempfile.TemporaryDirectory(prefix='gnu-mdv-bench-') as directory, (
        args.output / 'viewer.log'
    ).open('wb') as log:
        base = Path(directory)
        documents = [base / name for name in (original.name, f'alternate-{original.name}')]
        for document in documents:
            shutil.copyfile(original, document)

        for index in range(args.repetitions):
            env = profile(base, f'cold-{index}')
            started = time.monotonic()
            process = launch(binary, documents[0], env, log)
            try:
                elapsed = time_open(process, documents[0], args.heading, started, args.timeout)
                results['cold'].append({'elapsed_ms': elapsed})
                if index == 0:
                    time.sleep(5)
                    results['cold_resting_pss'] = resting_pss(process.pid)
            except RuntimeError as error:
                results['cold'].append({'error': str(error)})
            finally:
                stop(process)

        env = profile(base, 'warm')
        started = time.monotonic()
        process = launch(binary, documents[1], env, log)
        try:
            time_open(process, documents[1], args.heading, started, args.timeout)
            for index in range(args.repetitions):
                document = documents[index % 2]
                started = time.monotonic()
                try:
                    subprocess.run([binary, '--', document], env=env, check=True,
                                   stdout=log, stderr=subprocess.STDOUT, timeout=args.timeout)
                    elapsed = time_open(process, document, args.heading, started, args.timeout)
                    results['warm'].append({'elapsed_ms': elapsed})
                except (RuntimeError, subprocess.SubprocessError) as error:
                    results['warm'].append({'error': str(error)})
                    # A failed open can leave the next filename already active.
                    break
            time.sleep(5)
            results['warm_resting_pss'] = resting_pss(process.pid)
        except RuntimeError as error:
            results['warm'].append({'error': f'initial document: {error}'})
        finally:
            stop(process)

        results['fixtures_unchanged'] = all(sha256(path) == results['input_sha256'] for path in documents)

    for mode in ('cold', 'warm'):
        results[f'{mode}_summary'] = summarize(results[mode])
    (args.output / 'result.json').write_text(json.dumps(results, indent=2) + '\n')
    print(json.dumps({mode: results[f'{mode}_summary'] for mode in ('cold', 'warm')}, indent=2))
    return int(not results['fixtures_unchanged'] or any(
        results[f'{mode}_summary']['completed'] != args.repetitions for mode in ('cold', 'warm')
    ))


if __name__ == '__main__':
    raise SystemExit(main())
