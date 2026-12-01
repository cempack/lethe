import subprocess, sys, time, unittest

try:
    from gi.repository import GLib
    from lethe import away
except ImportError:                        # PyGObject is not installed: the GUI parts cannot be tested here
    away = None


@unittest.skipIf(away is None, "needs PyGObject")
class Away(unittest.TestCase):
    def test_a_running_screen_locker_is_noticed(self):
        self.assertIsNone(away.locker_running())
        # A process that calls itself hyprlock, as the real one would show up in /proc.
        fake = subprocess.Popen([sys.executable, "-c", "import ctypes, time; ctypes.CDLL(None).prctl(15, b'hyprlock'); "
                                 "print(flush=True); time.sleep(30)"], stdout=subprocess.PIPE)
        try:
            fake.stdout.readline()
            self.assertEqual(away.locker_running(), "hyprlock")
        finally:
            fake.kill()
            fake.wait()
        time.sleep(0.05)
        self.assertIsNone(away.locker_running())

    def test_locked_hint_counts_as_a_lock(self):
        locks = []
        watch = away.LockWatch.__new__(away.LockWatch)
        watch.on_lock = lambda: locks.append(1)
        changed = lambda props: GLib.Variant("(sa{sv}as)", ("org.freedesktop.login1.Session", props, []))
        watch._changed(None, None, None, None, None, changed({"LockedHint": GLib.Variant("b", False)}))
        watch._changed(None, None, None, None, None, changed({"IdleHint": GLib.Variant("b", True)}))
        self.assertEqual(locks, [])
        watch._changed(None, None, None, None, None, changed({"LockedHint": GLib.Variant("b", True)}))
        self.assertEqual(locks, [1])


if __name__ == "__main__":
    unittest.main()
