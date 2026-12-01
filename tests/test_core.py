import json, os, tempfile, unittest
from unittest import mock

from lethe import core, seal, wiper


class ConfigDisc(unittest.TestCase):
    def test_layout(self):
        img = core.build_iso("LETHE", {"A.TXT": b"hello", "B.BIN": bytes(5000)})
        self.assertEqual(len(img) % 2048, 0)
        self.assertEqual(img[0x8000:0x8006], b"\x01CD001")          # primary volume descriptor
        self.assertEqual(img[0x8800:0x8806], b"\xffCD001")          # terminator
        self.assertEqual(img[0x8028:0x8028 + 32].rstrip(), b"LETHE")
        self.assertIn(b"hello", img)

    def test_image_version_reads_the_volume_label(self):
        for label, want in (("TAILS 7.18 - 20261124", "7.18"), ("TAILS 7.2.1 - 20260101", "7.2.1"),
                            ("LETHE", None), ("TAILS x - 20260101", None)):
            with tempfile.TemporaryFile() as f:
                f.write(core.build_iso(label, {}))
                f.flush()
                self.assertEqual(core.image_version(f.fileno()), want, label)


class Settings(unittest.TestCase):
    def test_only_known_keys_of_the_right_type(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "settings.json")
            with open(path, "w") as f:
                json.dump({"ram_mb": 8192, "cpus": "4; rm -rf /", "vpn": True, "extra": 1, "sentinel": 0,
                           "away_minutes": 30, "hide_unfocused": "no"}, f)
            with mock.patch.object(core, "CONFIG", path):
                cfg = core.settings()
        self.assertEqual(cfg["ram_mb"], 8192)
        self.assertEqual(cfg["cpus"], core.DEFAULTS["cpus"])
        self.assertTrue(cfg["vpn"])
        self.assertNotIn("extra", cfg)
        self.assertIs(cfg["sentinel"], True)                        # 0 is an int, not a bool
        self.assertEqual(cfg["away_minutes"], 30)
        self.assertIs(cfg["hide_unfocused"], True)

    def test_unreadable_file_means_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "settings.json")
            with open(path, "w") as f:
                f.write("[1, 2")
            with mock.patch.object(core, "CONFIG", path):
                self.assertEqual(core.settings(), core.DEFAULTS)


class Wipe(unittest.TestCase):
    def test_overwrites_what_was_written_and_skips_holes(self):
        fd = os.memfd_create("lethe-test")
        try:
            os.ftruncate(fd, 64 << 20)
            os.pwrite(fd, b"secret" * 1000, 0)
            os.pwrite(fd, b"secret" * 1000, 40 << 20)
            wiped = wiper.wipe(fd)
            self.assertGreater(wiped, 0)
            self.assertLess(wiped, 64 << 20)                        # untouched pages were not written
            self.assertEqual(os.pread(fd, 6000, 0), bytes(6000))
            self.assertEqual(os.pread(fd, 6000, 40 << 20), bytes(6000))
        finally:
            os.close(fd)

    def test_scrub_never_follows_a_link(self):
        with tempfile.TemporaryDirectory() as d:
            target = os.path.join(d, "target")
            with open(target, "w") as f:
                f.write("keep me")
            os.symlink(target, os.path.join(d, "link"))
            wiper.scrub(os.path.join(d, "link"))
            self.assertFalse(os.path.lexists(os.path.join(d, "link")))
            with open(target) as f:
                self.assertEqual(f.read(), "keep me")


class SealedCopy(unittest.TestCase):
    def test_copy_cannot_be_changed(self):
        fd = seal.copy(b"config disc", "lethe-test", mode=0o444)
        try:
            self.assertEqual(os.pread(fd, 64, 0), b"config disc")
            with self.assertRaises(OSError):
                os.pwrite(fd, b"X", 0)
            with self.assertRaises(OSError):
                os.ftruncate(fd, 0)
        finally:
            os.close(fd)


class Cancel(unittest.TestCase):
    def test_a_cancel_before_the_vm_exists_stops_the_launch(self):
        session = core.Session(dict(core.DEFAULTS))
        session.destroy("You cancelled the launch")
        with self.assertRaises(core.Cancelled) as raised:
            session._step("sandbox")
        self.assertEqual(str(raised.exception), "You cancelled the launch")

    def test_update_stops_the_download_when_progress_raises(self):
        started = []

        class Download:
            def __init__(self, *_a, **_k):
                self.killed = False
                started.append(self)

            def poll(self):
                return None if not self.killed else -9

            def kill(self):
                self.killed = True

            def wait(self):
                return -9

        def progress(text, _fraction):
            if text.startswith("Downloading"):
                raise core.Cancelled("You cancelled the launch")

        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(core, "DATA", d), \
                mock.patch.object(core, "latest", lambda: ("7.18", "https://download.tails.net/x.iso", "0" * 64, 10)), \
                mock.patch.object(core.subprocess, "Popen", Download):
            with self.assertRaises(core.Cancelled):
                core.update(progress)
        self.assertEqual(len(started), 1)
        self.assertTrue(started[0].killed)                          # curl does not outlive the launch


if __name__ == "__main__":
    unittest.main()
