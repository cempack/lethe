import unittest

from lethe.keys import Translator, keystrokes, typed

SHIFT_L = 50          # host keycodes: any distinct numbers do
KEY = 30


def typed_by(events):
    """The text a US keyboard produces from (qcode, down) events, or None for a Unicode entry."""
    from lethe.keys import US
    by_key = {(q, s): c for c, (q, s) in US.items()}
    shift, out = set(), []
    for q, down in events:
        if q in ("shift", "shift_r"):
            (shift.add if down else shift.discard)(q)
        elif q in ("ctrl", "ctrl_r"):
            return None
        elif down:
            out.append(by_key[(q, bool(shift))])
    return "".join(out)


class Layouts(unittest.TestCase):
    def test_plain_letter(self):
        t = Translator()
        self.assertEqual(t.press(KEY, "a", "a"), [("a", True)])
        self.assertEqual(t.release(KEY, "a"), [("a", False)])

    def test_azerty_digit_drops_shift_for_the_key(self):
        # AZERTY types "1" with Shift held; a US keyboard types it without.
        t = Translator()
        t.press(SHIFT_L, "Shift_L", "")
        self.assertEqual(t.press(KEY, "1", "1"), [("shift", False), ("1", True)])
        self.assertEqual(t.release(KEY, "1"), [("1", False), ("shift", True)])

    def test_character_without_a_us_key_uses_unicode_entry(self):
        events = Translator().press(KEY, "eacute", "é")
        self.assertEqual(events[:3], [("ctrl", True), ("shift", True), ("u", True)])
        self.assertIn(("e", True), events)      # e9
        self.assertIn(("9", True), events)
        self.assertEqual(events[-2:], [("spc", True), ("spc", False)])

    def test_release_all(self):
        t = Translator()
        t.press(SHIFT_L, "Shift_L", "")
        t.press(KEY, "A", "A")
        released = t.release_all()
        self.assertIn(("a", False), released)
        self.assertIn(("shift", False), released)
        self.assertEqual(t.held, {})


class DeadKeys(unittest.TestCase):
    def test_accent_and_letter_compose(self):
        t = Translator()
        self.assertEqual(t.press(1, "dead_circumflex", ""), [])
        events = t.press(KEY, "e", "e")
        self.assertIsNone(typed_by(events))     # ê: typed through Unicode entry
        self.assertIn(("e", True), events)      # ea
        self.assertIn(("a", True), events)

    def test_accent_and_space_is_the_accent(self):
        t = Translator()
        t.press(1, "dead_circumflex", "")
        self.assertEqual(typed_by(t.press(KEY, "space", " ")), "^")
        t.press(1, "dead_tilde", "")
        self.assertEqual(typed_by(t.press(KEY, "space", " ")), "~")
        t.press(1, "dead_grave", "")
        self.assertEqual(typed_by(t.press(KEY, "space", " ")), "`")

    def test_accent_twice_is_the_accent(self):
        t = Translator()
        t.press(1, "dead_tilde", "")
        self.assertEqual(typed_by(t.press(1, "dead_tilde", "")), "~")
        self.assertIsNone(t.dead)

    def test_accent_that_does_not_combine_types_both(self):
        t = Translator()
        t.press(1, "dead_circumflex", "")
        self.assertEqual(typed_by(t.press(KEY, "x", "x")), "^x")
        self.assertEqual(t.release(KEY, "x"), [("x", False)])

    def test_shift_between_accent_and_letter_keeps_the_accent(self):
        t = Translator()
        t.press(1, "dead_circumflex", "")
        t.press(SHIFT_L, "Shift_L", "")
        self.assertIsNotNone(t.dead)
        t.press(KEY, "E", "E")                  # Ê
        self.assertIsNone(t.dead)

    def test_escape_drops_the_accent(self):
        t = Translator()
        t.press(1, "dead_circumflex", "")
        t.press(9, "Escape", "")
        self.assertEqual(typed_by(t.press(KEY, "x", "x")), "x")

    def test_space_after_accent_is_not_typed_again(self):
        t = Translator()
        t.press(1, "dead_circumflex", "")
        t.press(KEY, "space", " ")
        self.assertEqual(t.release(KEY, "space"), [])


class Typing(unittest.TestCase):
    def test_typed(self):
        self.assertEqual(typed_by(typed("Hi there!")), "Hi there!")

    def test_keystrokes_mixes_keys_and_unicode(self):
        out = keystrokes("a€\n")
        self.assertEqual(out[0], [("a", True), ("a", False)])
        self.assertEqual(out[1], ("unicode", "20ac"))
        self.assertEqual(out[2], [("ret", True), ("ret", False)])


if __name__ == "__main__":
    unittest.main()
