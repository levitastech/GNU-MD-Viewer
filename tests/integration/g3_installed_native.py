"""Normal installed DEB, native X11/AT-SPI recipe on a disposable desktop.

Requires an isolated D-Bus session, GSETTINGS_BACKEND=memory, pcmanfm,
xdg-utils, AT-SPI, XTest and a window manager. Never run on a user's desktop:
this recipe changes MIME defaults in its disposable HOME and generates input.
No Tauri diagnostic command, DOM injection or developer tool is used.
`--corpus` adds CommonMark, GFM, search and recents checks from /fixtures.
"""
import ctypes
import hashlib
import json
import os
import re
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import time
import gi

gi.require_version('Atspi', '2.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Atspi, GLib, Gio, Gdk

logs = Path(sys.argv[1]).resolve()
logs.mkdir(parents=True, exist_ok=True)
assert os.environ.get('GNU_MDV_DISPOSABLE_DESKTOP') == '1'
assert os.environ.get('GSETTINGS_BACKEND') == 'memory'
checks = {}
processes = []
streams = []
fixtures = logs / 'documents'
fixtures.mkdir(exist_ok=True)
for ext in ['md', 'markdown', 'mdown', 'mkd']:
    (fixtures / ('espace é.' + ext)).write_text('# Association ' + ext + '\n\nTexte École école ECOLE.\n\n[Section](#section)\n\n## Section\n\n```python\nprint("école")\n```\n', encoding='utf-8')
original = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in fixtures.iterdir()}

def launch(args, name):
    stream = (logs / (name + '.log')).open('wb')
    streams.append(stream)
    process = subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    processes.append(process)
    return process

def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=15).stdout

def tree(app_name='gnu-md'):
    context = GLib.MainContext.default()
    while context.pending():
        context.iteration(False)
    desktop = Atspi.get_desktop(0)
    pending = []
    if desktop:
        for i in range(desktop.get_child_count()):
            app = desktop.get_child_at_index(i)
            if app and app_name in (app.get_name() or '').lower():
                pending.append(app)
    result = []
    while pending and len(result) < 3000:
        node = pending.pop()
        try:
            result.append(node)
            pending.extend(node.get_child_at_index(i) for i in range(node.get_child_count()) if node.get_child_at_index(i))
        except Exception:
            pass
    return result

def names(app_name='gnu-md'):
    result = []
    for node in tree(app_name):
        try:
            result.append([node.get_role_name(), node.get_name()])
        except Exception:
            pass
    (logs / (app_name + '-tree.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result

def rendered_text():
    parts = []
    for node in tree():
        try:
            interface = node.get_text_iface()
            if interface:
                parts.append(Atspi.Text.get_text(interface, 0, -1) or '')
        except GLib.Error:
            pass
    value = '\n'.join(parts)
    (logs / 'rendered-text.txt').write_text(value, encoding='utf-8')
    return value

def wait(predicate, label, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            checks[label] = True
            return
        time.sleep(.15)
    names('pcmanfm')
    raise AssertionError(label + ': ' + json.dumps(names(), ensure_ascii=False))

def heading(text):
    return ['heading', text] in names()

x11 = ctypes.CDLL('libX11.so.6')
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
x11.XStringToKeysym.restype = ctypes.c_ulong
x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
x11.XKeysymToKeycode.restype = ctypes.c_uint
xtest = ctypes.CDLL('libXtst.so.6')
xtest.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
xtest.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
xtest.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
display = x11.XOpenDisplay(None)
assert display

def key(name, modifiers=()):
    codes = [x11.XKeysymToKeycode(display, x11.XStringToKeysym(value.encode())) for value in [*modifiers, name]]
    assert all(codes), name
    for code in codes:
        xtest.XTestFakeKeyEvent(display, code, 1, 0)
    for code in reversed(codes):
        xtest.XTestFakeKeyEvent(display, code, 0, 0)
    x11.XFlush(display)
    time.sleep(.12)

def click(node, double=False):
    bounds = node.get_component_iface().get_extents(Atspi.CoordType.SCREEN)
    assert bounds.width > 0 and bounds.height > 0
    xtest.XTestFakeMotionEvent(display, 0, bounds.x + bounds.width // 2, bounds.y + bounds.height // 2, 0)
    for _ in range(2 if double else 1):
        for state in [1, 0]:
            xtest.XTestFakeButtonEvent(display, 1, state, 0)
            x11.XFlush(display)
            time.sleep(.055)
    time.sleep(.2)

def resize_viewer(pid, width, height):
    windows = run(['xwininfo', '-root', '-tree'])
    for line in windows.splitlines():
        if '"GNU-MD Viewer"' not in line:
            continue
        xid = re.search(r'0x[0-9a-f]+', line).group(0)
        if not run(['xprop', '-id', xid, '_NET_WM_PID']).strip().endswith('= ' + str(pid)):
            continue
        x11.XResizeWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_uint, ctypes.c_uint]
        x11.XResizeWindow(display, int(xid, 16), width, height)
        x11.XFlush(display)
        time.sleep(.3)
        geometry = run(['xwininfo', '-id', xid])
        assert re.search(r'Width:\s+' + str(width) + r'\b', geometry)
        assert re.search(r'Height:\s+' + str(height) + r'\b', geometry)
        return
    raise AssertionError('Owned viewer window not found')

def named(text, app='gnu-md'):
    for node in tree(app):
        try:
            if node.get_name() == text:
                return node
        except Exception:
            pass
    return None

def double_click_file(ext):
    # Reopening the fixture directory raises the file manager; locate the actual
    # accessible icon, then generate two native mouse clicks, not an AT-SPI action.
    run(['pcmanfm', str(fixtures)])
    label = 'espace é.' + ext
    detailed = named('Detailed List View', 'pcmanfm')
    assert detailed and detailed.get_action_iface().do_action(0)
    time.sleep(.3)
    names('pcmanfm')
    screen = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(screen, 0, 0, screen.get_width(), screen.get_height()).savev(str(logs / 'file-manager.png'), 'png', [], [])
    wait(lambda: named(label, 'pcmanfm') is not None, 'file_icon_' + ext)
    click(named(label, 'pcmanfm'), double=True)

try:
    for prop in ['IsEnabled', 'ScreenReaderEnabled']:
        run(['gdbus', 'call', '--session', '--dest', 'org.a11y.Bus', '--object-path', '/org/a11y/bus',
             '--method', 'org.freedesktop.DBus.Properties.Set', 'org.a11y.Status', prop, '<true>'])
    launch(['openbox'], 'window-manager')
    time.sleep(1)
    desktop = '/usr/share/applications/GNU-MD Viewer.desktop'
    assert Path('/usr/bin/gnu-mdv').is_file()
    assert '0.3.0' in run(['/usr/bin/gnu-mdv', '--version'])
    assert 'gnu-mdv' in run(['/usr/bin/gnu-mdv', '--help'])
    checks['installed_help_version'] = True
    # The file name comes from the installed package, not from a fabricated entry.
    desktop = next(Path('/usr/share/applications').glob('*md*viewer*.desktop'), Path(desktop))
    assert desktop.is_file(), desktop
    for ext in ['md', 'markdown', 'mdown', 'mkd']:
        info = Gio.File.new_for_path(str(fixtures / ('espace é.' + ext))).query_info('standard::content-type', Gio.FileQueryInfoFlags.NONE, None)
        mime = info.get_content_type()
        assert mime == 'text/markdown', (ext, mime)
        assert mime, ext
        run(['xdg-mime', 'default', desktop.name, mime])
        default = run(['xdg-mime', 'query', 'default', mime]).strip()
        assert default == desktop.name, default
        checks['mime_' + ext] = {'type': mime, 'desktop': default}
    launch(['pcmanfm', str(fixtures)], 'file-manager')
    time.sleep(2)
    for ext in ([] if '--keyboard-only' in sys.argv else ['md', 'markdown', 'mdown', 'mkd']):
        double_click_file(ext)
        wait(lambda: heading('Association ' + ext), 'double_click_cold_' + ext)
        other = 'mkd' if ext != 'mkd' else 'md'
        double_click_file(other)
        wait(lambda: heading('Association ' + other), 'double_click_hot_' + ext)
        # Close the real window before the next cold invocation.
        key('F4', ['Alt_L'])
        wait(lambda: not tree(), 'cold_reset_' + ext)
    viewer = launch(['/usr/bin/gnu-mdv', '--', str(fixtures / 'espace é.md')], 'keyboard')
    wait(lambda: heading('Association md'), 'keyboard_document')
    key('f', ['Control_L'])
    wait(lambda: named('Recherche dans le document') is not None, 'ctrl_f')
    typing = []
    for char in 'ecole':
        key(char)
        entry = next(node for node in tree() if node.get_role_name() == 'entry')
        typing.append({'key': char, 'query': Atspi.Text.get_text(entry, 0, -1), 'focused': entry.get_state_set().contains(Atspi.StateType.FOCUSED)})
        (logs / 'typing.json').write_text(json.dumps(typing, ensure_ascii=False, indent=2))
    wait(lambda: any('1 / 1' in name or '1 sur 1' in name for _, name in names()), 'search_accent_sensitive')
    key('Escape')
    wait(lambda: named('Recherche dans le document') is None, 'escape_search')
    key('0', ['Control_L'])
    for _ in range(10):
        key('equal', ['Control_L'])
    settings = named('Paramètres')
    def zoom_text():
        if settings is not None:
            assert settings.get_action_iface().do_action(0)
            wait(lambda: named('Fermer les paramètres') is not None, 'settings_zoom_visible')
        value = next(node.get_name() for node in tree() if node.get_name().startswith('Réinitialiser le zoom à 100 %'))
        if settings is not None:
            key('Escape')
        (logs / 'zoom-text.txt').write_text(str(value))
        return value
    wait(lambda: 'zoom actuel : 200 %' in zoom_text(), 'zoom_200')
    resize_viewer(viewer.pid, 640, 480)
    screen = Gdk.get_default_root_window()
    Gdk.pixbuf_get_from_window(screen, 0, 0, screen.get_width(), screen.get_height()).savev(str(logs / 'zoom-200-small-window.png'), 'png', [], [])
    checks['window_640x480_zoom_200'] = True
    key('0', ['Control_L'])
    wait(lambda: 'zoom actuel : 100 %' in zoom_text(), 'zoom_reset')
    resize_viewer(viewer.pid, 960, 680)
    if '--reader' in sys.argv:
        reader_log = logs / 'orca-debug.log'
        launch(['orca', '--debug-file', str(reader_log), '--enable', 'speech', '--disable', 'braille'], 'orca-process')
        time.sleep(3)
        article = next(node for node in tree() if node.get_role_name() == 'article')
        assert article.get_component_iface().grab_focus()
        key('Home', ['Control_L'])
        time.sleep(.5)
        offset = reader_log.stat().st_size
        key('h')
        wait(lambda: any('SPEECH OUTPUT:' in line and 'heading' in line.lower() for line in reader_log.read_text(errors='replace')[offset:].splitlines()), 'orca_heading')
        offset = reader_log.stat().st_size
        key('k')
        wait(lambda: any('SPEECH OUTPUT:' in line and 'link' in line.lower() for line in reader_log.read_text(errors='replace')[offset:].splitlines()), 'orca_link')
    if '--extended' in sys.argv:
        drop = fixtures / 'dépôt.mkd'
        drop.write_text('# Dépôt installé\n', encoding='utf-8')
        original[str(drop)] = hashlib.sha256(drop.read_bytes()).hexdigest()
        run(['python3', '/recipe/v5_native_drop.py', '--pid', str(viewer.pid), str(logs), str(drop), str(fixtures / 'espace é.md')])
        wait(lambda: heading('Dépôt installé'), 'installed_native_multiple_drop')
        wait(lambda: '1 fichier(s) supplémentaire(s) ignoré(s).' in rendered_text(), 'installed_multiple_drop_notice')
        watch = fixtures / 'reload.mkd'
        watch.write_text('# Avant sauvegarde\n', encoding='utf-8')
        run(['/usr/bin/gnu-mdv', '--', str(watch)])
        wait(lambda: heading('Avant sauvegarde'), 'installed_watch_start')
        replacement = fixtures / 'replacement.tmp'
        replacement.write_text('# Après sauvegarde atomique\n', encoding='utf-8')
        replacement.replace(watch)
        wait(lambda: heading('Après sauvegarde atomique'), 'installed_atomic_save')
        original[str(watch)] = hashlib.sha256(watch.read_bytes()).hexdigest()
        invalid = fixtures / 'invalid.md'
        invalid.write_bytes(b'\xff')
        run(['/usr/bin/gnu-mdv', '--', str(invalid)])
        wait(lambda: heading('Après sauvegarde atomique') and 'UTF-8' in rendered_text(), 'installed_invalid_utf8_preserves_document')
        original[str(invalid)] = hashlib.sha256(invalid.read_bytes()).hexdigest()
        corpus = logs / 'corpus'
        shutil.copytree('/fixtures', corpus, dirs_exist_ok=True)
        run(['/usr/bin/gnu-mdv', '--', str(corpus / 'v5/document.md')])
        wait(lambda: heading('Entrée Unicode é'), 'installed_enriched_corpus')
        wait(lambda: 'Début' in rendered_text() and 'Fin' in rendered_text(), 'installed_mermaid_labels')
        wait(lambda: any(role == 'math' for role, _ in names()), 'installed_math')
        wait(lambda: 'Diagramme Mermaid invalide ou non autorisé.' in rendered_text(), 'installed_diagram_fallback')
        names()
        rendered_text()
        screen = Gdk.get_default_root_window()
        Gdk.pixbuf_get_from_window(screen, 0, 0, screen.get_width(), screen.get_height()).savev(str(logs / 'enriched.png'), 'png', [], [])
    if '--corpus' in sys.argv:
        gi.require_version('Gtk', '3.0')
        from gi.repository import Gtk

        def open_fixture(filename, title):
            source = Path('/fixtures') / filename
            path = fixtures / filename
            shutil.copyfile(source, path)
            original[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
            run(['/usr/bin/gnu-mdv', '--', str(path)])
            wait(lambda: heading(title), f'corpus_open_{path.stem}')

        def contains_rendered(*parts):
            text = rendered_text()
            return all(part in text for part in parts)

        open_fixture('commonmark.md', 'Lecture simple')
        wait(lambda: heading('Liste') and ['link', 'ancre'] in names(), 'commonmark_headings_anchor')
        wait(lambda: any(role == 'list' for role, _ in names()), 'commonmark_lists')
        wait(lambda: contains_rendered('code <brut>', '<script>jamais exécuté</script>', 'code indenté'), 'commonmark_literal_code')
        fragment = 'code indenté'
        for node in tree():
            interface = node.get_text_iface()
            if not interface:
                continue
            text = Atspi.Text.get_text(interface, 0, -1) or ''
            if text.strip() == fragment:
                offset = text.index(fragment)
                assert Atspi.Text.add_selection(interface, offset, offset + len(fragment))
                break
        else:
            raise AssertionError('The indented code is missing from the accessibility tree')
        key('c', ['Control_L'])
        clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        wait(lambda: clipboard.wait_for_text() == fragment, 'commonmark_native_copy')

        open_fixture('gfm-extensions.md', 'Extensions ciblées')
        wait(lambda: any(role == 'table' for role, _ in names()), 'gfm_table')
        wait(lambda: ['link', 'https://example.invalid/document'] in names(), 'gfm_autolink')
        wait(lambda: 'Une note formatée.' in rendered_text(), 'gfm_footnote')
        wait(lambda: contains_rendered('Information locale.', 'Conseil.', 'Point important.', 'Attention.', 'Prudence.'), 'gfm_alerts')
        wait(lambda: named('Tâche non terminée') is not None, 'gfm_unchecked_status')
        click(named('Tâche non terminée'))
        wait(lambda: ['image', 'Tâche non terminée'] in names() and
             ['image', 'Tâche terminée'] in names(), 'gfm_readonly_tasks')

        open_fixture('metadata.md', 'Document UTF-8')
        wait(lambda: contains_rendered('Frontmatter visible', 'العربية', '日本語', '👋'), 'utf8_visible_frontmatter')

        open_fixture('headings-search.md', 'Été à Alger')
        wait(lambda: sum(role == 'heading' and title == 'Même titre' for role, title in names()) == 2, 'duplicate_headings')
        key('t', ['Control_L'])
        wait(lambda: named('Afficher le sommaire') is not None or named('Sommaire +') is not None, 'toc_hide_keyboard')
        key('t', ['Control_L'])
        wait(lambda: named('Masquer le sommaire') is not None or named('Sommaire −') is not None, 'toc_show_keyboard')
        target = next(node for node in tree() if node.get_role_name() == 'push button' and node.get_name() == 'Niveau six')
        assert target.get_component_iface().grab_focus()
        key('Return')
        wait(lambda: any(node.get_role_name() == 'heading' and node.get_name() == 'Niveau six' and
                         node.get_state_set().contains(Atspi.StateType.FOCUSED) for node in tree()), 'toc_keyboard_focus_heading')
        key('F1')
        wait(lambda: named('Fermer l’aide') is not None, 'shortcut_help')
        click(named('Fermer l’aide'))

        def search(keys, count):
            key('f', ['Control_L'])
            wait(lambda: named('Recherche dans le document') is not None, 'corpus_search_open')
            for name, modifiers in keys:
                key(name, modifiers)
            wait(lambda: any(count in name for _, name in names()), 'corpus_search_count_' + count.replace(' / ', '_'))
            key('Escape')

        search([('period', ()), ('8', ['Shift_L'])], '1 / 1')
        key('w', ['Control_L'])
        wait(lambda: named('Choisir un document Markdown') is not None, 'corpus_close_document')
        click(named('Documents récents'))
        wait(lambda: named('headings-search.md') is not None, 'recent_contains_closed_document')
        click(named('headings-search.md'))
        wait(lambda: heading('Été à Alger'), 'recent_reopens_document')
        wait(lambda: named('Retirer commonmark.md des récents') is not None, 'recent_contains_earlier_document')
        click(named('Retirer commonmark.md des récents'))
        wait(lambda: named('Retirer commonmark.md des récents') is None, 'recent_remove_one')
        clear_history = named('Effacer l’historique')
        assert clear_history.get_component_iface().grab_focus()
        wait(lambda: clear_history.get_state_set().contains(Atspi.StateType.FOCUSED), 'recent_clear_button_focus')
        key('Return')
        wait(lambda: named('Documents récents') is None, 'recent_clear_all')
    checks['document_hashes_unchanged'] = all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == digest for p, digest in original.items())
    assert checks['document_hashes_unchanged']
finally:
    (logs / 'result.json').write_text(json.dumps({'checks': checks}, ensure_ascii=False, indent=2))
    for process in reversed(processes):
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
    for stream in streams:
        stream.close()
print(json.dumps(checks, ensure_ascii=False, indent=2))
