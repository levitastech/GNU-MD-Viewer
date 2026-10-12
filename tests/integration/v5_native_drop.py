"""Real GTK text/uri-list drag through X11/XTest into the Tauri window.

Test-only driver: no WebView DOM event or custom path authorization command.
Requires the native X11 session used by the V5 harness.
"""
import ctypes
import argparse
from pathlib import Path
import re
import subprocess
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GLib, Gtk

parser = argparse.ArgumentParser()
parser.add_argument('--pid', type=int, help='Owned normal application PID, without a harness trace')
parser.add_argument('logs', type=Path)
parser.add_argument('paths', nargs='+', type=Path)
arguments = parser.parse_args()
logs = arguments.logs
paths = [value.resolve() for value in arguments.paths]
if arguments.pid is None:
    network = (logs / 'network.log').read_text(errors='replace')
    pid = re.search(r'^(\d+) connect\(', network, re.M).group(1)
else:
    pid = str(arguments.pid)
windows = subprocess.check_output(['xwininfo', '-root', '-tree'], text=True)
viewer = None
for line in windows.splitlines():
    if '"GNU-MD Viewer"' not in line:
        continue
    xid = re.search(r'0x[0-9a-f]+', line).group(0)
    prop = subprocess.check_output(['xprop', '-id', xid, '_NET_WM_PID'], text=True)
    if prop.strip().endswith('= ' + pid):
        viewer = xid
        break
assert viewer, f'Fenêtre du processus {pid} absente'
geometry = subprocess.check_output(['xwininfo', '-id', viewer], text=True)
def number(label):
    return int(re.search(label + r':\s+(-?\d+)', geometry).group(1))
target_x = number('Absolute upper-left X') + number('Width') // 2
target_y = number('Absolute upper-left Y') + number('Height') // 2

x11 = ctypes.CDLL('libX11.so.6')
x11.XOpenDisplay.restype = ctypes.c_void_p
x11.XFlush.argtypes = [ctypes.c_void_p]
display = x11.XOpenDisplay(None)
assert display
xtest = ctypes.CDLL('libXtst.so.6')
xtest.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_ulong]
xtest.XTestFakeButtonEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]

def motion(x, y):
    xtest.XTestFakeMotionEvent(display, 0, x, y, 0)
    x11.XFlush(display)

def button(pressed):
    xtest.XTestFakeButtonEvent(display, 1, int(pressed), 0)
    x11.XFlush(display)

window = Gtk.Window(title='V5 source de dépôt')
window.set_default_size(220, 110)
window.move(10, 10)
window.set_keep_above(True)
source = Gtk.EventBox()
source.add(Gtk.Label(label='Dépôt natif V5'))
source.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [Gtk.TargetEntry.new('text/uri-list', 0, 0)], Gdk.DragAction.COPY)
requested = False

def supply(_widget, _context, selection, _info, _time):
    global requested
    selection.set_uris([path.as_uri() for path in paths])
    requested = True

source.connect('drag-data-get', supply)
window.add(source)
window.show_all()
step = 0

def drag():
    global step
    if step == 0:
        motion(120, 85)
    elif step == 1:
        button(True)
    elif step <= 24:
        ratio = (step - 1) / 23
        motion(round(120 + (target_x - 120) * ratio), round(85 + (target_y - 85) * ratio))
    elif step == 25:
        button(False)
    elif step == 35:
        window.destroy()
        Gtk.main_quit()
        return False
    step += 1
    return True

GLib.timeout_add(100, drag)
Gtk.main()
assert requested, 'GTK n’a pas transmis text/uri-list au destinataire'
print('Dépôt GTK/X11 réel transmis :', ', '.join(path.name for path in paths))
