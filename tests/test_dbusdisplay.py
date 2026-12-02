import os, socket, threading, unittest

try:
    from gi.repository import Gio, GLib
    from lethe import dbusdisplay
except ImportError:                        # PyGObject is not installed: the GUI parts cannot be tested here
    dbusdisplay = None

W, H = 64, 32
XRGB = 0x20020888


def open_fds():
    return len(os.listdir("/proc/self/fd"))


@unittest.skipIf(dbusdisplay is None, "needs PyGObject")
class ScanoutMap(unittest.TestCase):
    """QEMU hands over a new memfd with every ScanoutMap: one per new picture of Tails' screen."""

    def setUp(self):
        self.screen = dbusdisplay.Screen(control=None, keyring="")
        ours, qemu = socket.socketpair()
        guid, ready = Gio.dbus_generate_guid(), threading.Event()

        def serve():                       # our side of the listener connection, on its own context as in the app
            ctx = GLib.MainContext()
            ctx.push_thread_default()

            def connected(_source, result):
                conn = self.listener = Gio.DBusConnection.new_finish(result)   # kept, or it closes
                for iface in Gio.DBusNodeInfo.new_for_xml(dbusdisplay.LISTENER_XML).interfaces:
                    conn.register_object("/org/qemu/Display1/Listener", iface, self.screen._method, None, None)
                ready.set()

            flags = Gio.DBusConnectionFlags.AUTHENTICATION_SERVER | Gio.DBusConnectionFlags.AUTHENTICATION_ALLOW_ANONYMOUS
            Gio.DBusConnection.new(dbusdisplay.Screen._stream(ours), guid, flags, None, None, connected)
            self.loop = GLib.MainLoop(ctx)
            self.loop.run()

        threading.Thread(target=serve, daemon=True).start()
        self.qemu = Gio.DBusConnection.new_sync(dbusdisplay.Screen._stream(qemu), None,
                                                Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT, None, None)
        self.assertTrue(ready.wait(5))

    def tearDown(self):
        self.qemu.close_sync(None)
        self.loop.quit()
        if self.screen.buffer is not None:
            self.screen.buffer.close()

    def scanout(self, size=W * 4 * H, height=H):
        fd = os.memfd_create("virtio-gpu res")
        os.ftruncate(fd, size)
        fds = Gio.UnixFDList.new()
        index = fds.append(fd)
        os.close(fd)
        self.qemu.call_with_unix_fd_list_sync(
            None, "/org/qemu/Display1/Listener", "org.qemu.Display1.Listener.Unix.Map", "ScanoutMap",
            GLib.Variant("(huuuuu)", (index, 0, W, height, W * 4, XRGB)), None, Gio.DBusCallFlags.NONE, -1, fds, None)

    def test_each_new_picture_leaves_no_descriptor_open(self):
        self.scanout()
        before = open_fds()
        for _ in range(300):
            self.scanout()
        self.assertIsNone(self.screen.failed)
        self.assertEqual((self.screen.width, self.screen.height), (W, H))
        self.assertLessEqual(open_fds(), before)

    def test_a_refused_picture_leaves_no_descriptor_open(self):
        before = open_fds()
        for _ in range(50):
            self.scanout(size=16)          # smaller than the screen it claims: refused, never mapped
        self.assertIn("larger than its memory", self.screen.failed)
        self.assertIsNone(self.screen.buffer)
        self.assertLessEqual(open_fds(), before)


if __name__ == "__main__":
    unittest.main()
