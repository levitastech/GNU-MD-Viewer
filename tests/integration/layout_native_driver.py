"""Internal driver; run layout_native.py to get an owned disposable desktop."""
import ctypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import gi

gi.require_version('Gdk', '3.0')
from gi.repository import Gdk

assert os.environ.get('GNU_MDV_LAYOUT_INNER') == '1'
logs = Path(os.environ['GNU_MDV_LAYOUT_LOGS'])
assert str(logs).startswith('/tmp/gnu-mdv-layout.')
project = Path(__file__).resolve().parents[2]
x11 = ctypes.CDLL('libX11.so.6')
xtst = ctypes.CDLL('libXtst.so.6')
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
x11.XFlush.argtypes = [ctypes.c_void_p]
x11.XResizeWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_uint, ctypes.c_uint]
xtst.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
xtst.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
display = x11.XOpenDisplay(None)
assert display
wm_log = (logs / 'wm.log').open('wb')
manager = next((name for name in ['openbox', 'xfwm4', 'metacity'] if shutil.which(name)), None)
wm = subprocess.Popen([manager], stdout=wm_log, stderr=subprocess.STDOUT) if manager else None

def wait(predicate, description):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        result = predicate()
        if result: return result
        time.sleep(.05)
    raise TimeoutError(description)

def window(pid):
    text = subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)
    for match in re.finditer(r'(0x[0-9a-f]+).*GNU-MD Viewer', text):
        wid = match.group(1)
        prop = subprocess.run(['xprop', '-id', wid, '_NET_WM_PID'], capture_output=True, text=True).stdout
        if re.search(r'=\s*' + str(pid) + r'\b', prop): return wid
    return None

def geometry(wid):
    text = subprocess.check_output(['xwininfo', '-id', wid], text=True)
    return [int(re.search(label + r':\s*(-?\d+)', text).group(1)) for label in ['Absolute upper-left X', 'Absolute upper-left Y', 'Width', 'Height']]

def screenshot(wid, name):
    x, y, width, height = geometry(wid)
    root = Gdk.get_default_root_window()
    image = Gdk.pixbuf_get_from_window(root, x, y, width, height)
    assert image
    image.savev(str(logs / name), 'png', [], [])

try:
    for restore in [False, True]:
        path = logs / ('restore.log' if restore else 'webview.log')
        with path.open('wb') as stream:
            app = subprocess.Popen([str(project / 'src-tauri/target/debug/gnu-mdv')], stdout=stream, stderr=subprocess.STDOUT)
            try:
                wid = wait(lambda: window(app.pid), 'owned application window')
                if not restore:
                    coords = wait(lambda: re.search(r'ready-drag-x-(\d+)-y-(\d+)', path.read_text(errors='replace')), 'drag ready')
                    screenshot(wid, 'table.png')
                    left, top, _, _ = geometry(wid)
                    x, y = left + int(coords.group(1)), top + int(coords.group(2))
                    xtst.XTestFakeMotionEvent(display, -1, x, y, 0)
                    xtst.XTestFakeButtonEvent(display, 1, 1, 0)
                    x11.XFlush(display)
                    time.sleep(.1)
                    for delta in range(8, 209, 8):
                        xtst.XTestFakeMotionEvent(display, -1, x + delta, y, 0)
                        x11.XFlush(display)
                        time.sleep(.01)
                    xtst.XTestFakeButtonEvent(display, 1, 0, 0)
                    x11.XFlush(display)
                    wait(lambda: 'ready-screenshot' in path.read_text(errors='replace'), 'drag persisted')
                    time.sleep(.3)
                    screenshot(wid, 'diagram.png')
                    x11.XResizeWindow(display, int(wid, 16), 961, 680)
                    x11.XFlush(display)
                    wait(lambda: 'ready-dark' in path.read_text(errors='replace'), 'dark diagram')
                    time.sleep(.3)
                    screenshot(wid, 'sequence-dark.png')
                    x11.XResizeWindow(display, int(wid, 16), 640, 480)
                    x11.XFlush(display)
                    wait(lambda: 'ready-small' in path.read_text(errors='replace'), 'small window and zoom')
                    time.sleep(.2)
                    screenshot(wid, 'small-zoom.png')
                    x11.XResizeWindow(display, int(wid, 16), 960, 680)
                    x11.XFlush(display)
                report = wait(lambda: re.search(r'L09_WEBVIEW_REPORT:l09-report-layout-((?:\w+-(?:ok|fail)_?)+)', path.read_text(errors='replace')), 'final report')
                result = report.group(1)
                assert '-fail' not in result, result
                print(('restore' if restore else 'first'), result, flush=True)
            finally:
                app.terminate()
                try: app.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    app.kill()
                    app.wait()
finally:
    if wm:
        wm.terminate()
        wm.wait(timeout=10)
    wm_log.close()
