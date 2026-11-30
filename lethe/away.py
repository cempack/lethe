"""Away: the session is destroyed as soon as you step away from the computer.

Whoever sits down at an unlocked computer sees what is on its screen. So a session does not
outlive your absence: it ends when this computer locks its screen, and after a while without
anyone using it. There is nothing to unlock and nothing to guess afterwards.

A locked screen is recognised three ways, because desktops say it differently:
  1. logind's Lock signal for this desktop session (`loginctl lock-session`, which most lock
     shortcuts and idle daemons send, hypridle and xss-lock included);
  2. logind's LockedHint turning on (GNOME and KDE set it while their lock screen is up);
  3. a screen locker program running (hyprlock, swaylock... started directly, with no logind).
"""
import os

from gi.repository import Gio, GLib

# Programs that only run while the screen is locked. (Daemons that run all the time and lock on
# their own, like xscreensaver, are not here: their mere presence says nothing.)
LOCKERS = {"hyprlock", "swaylock", "gtklock", "waylock", "i3lock", "i3lock-color", "slock", "xsecurelock",
           "physlock", "vlock", "betterlockscreen", "swaylock-effect", "kscreenlocker_g", "kscreenlocker_greet"}
LOGIND = "org.freedesktop.login1"


def locker_running():
    """The name of a screen locker that is running now, or None."""
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open(f"/proc/{pid}/comm") as f:
                    name = f.read().strip()
            except OSError:
                continue
            if name in LOCKERS:
                return name
    return None


def _call(bus, path, iface, method, args, reply):
    return bus.call_sync(LOGIND, path, iface, method, args, GLib.VariantType(reply),
                         Gio.DBusCallFlags.NONE, 2000, None).unpack()


def session_path(bus):
    """logind's object for the desktop session Lethe is shown in. Lethe runs in a scope of its own
    (see core.enter_noswap_scope), outside that session, so it is asked for by user, not by process."""
    try:
        user = _call(bus, "/org/freedesktop/login1", f"{LOGIND}.Manager", "GetUser",
                     GLib.Variant("(u)", (os.getuid(),)), "(o)")[0]
        _id, path = _call(bus, user, "org.freedesktop.DBus.Properties", "Get",
                          GLib.Variant("(ss)", (f"{LOGIND}.User", "Display")), "(v)")[0]
        if path and path != "/":
            return path
    except GLib.Error:
        pass
    sid = os.environ.get("XDG_SESSION_ID")
    if sid:
        try:
            return _call(bus, "/org/freedesktop/login1", f"{LOGIND}.Manager", "GetSession",
                         GLib.Variant("(s)", (sid,)), "(o)")[0]
        except GLib.Error:
            pass
    return None


class LockWatch:
    """Calls `on_lock()`, on the GTK thread, whenever the desktop session locks its screen (points
    1 and 2 above; point 3 is locker_running, which the window checks once a second)."""

    def __init__(self, on_lock):
        self.on_lock, self.bus, self.subs, self.path = on_lock, None, [], None
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
            self.path = session_path(self.bus)
        except GLib.Error:
            return
        if not self.path:
            return
        self.subs = [
            self.bus.signal_subscribe(LOGIND, f"{LOGIND}.Session", "Lock", self.path, None,
                                      Gio.DBusSignalFlags.NONE, lambda *_: self.on_lock()),
            self.bus.signal_subscribe(LOGIND, "org.freedesktop.DBus.Properties", "PropertiesChanged", self.path,
                                      None, Gio.DBusSignalFlags.NONE, self._changed)]

    @property
    def active(self):
        return bool(self.subs)

    def _changed(self, _bus, _sender, _path, _iface, _signal, params):
        iface, changed, _gone = params.unpack()
        if iface == f"{LOGIND}.Session" and changed.get("LockedHint"):
            self.on_lock()

    def close(self):
        for sub in self.subs:
            self.bus.signal_unsubscribe(sub)
        self.subs = []
