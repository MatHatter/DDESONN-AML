import unittest

from python.synthetic import events


class TestEvents(unittest.TestCase):
    def test_seed(self):
        self.assertEqual(list(events()), list(events(42)))
        self.assertNotEqual(list(events()), list(events(43)))

    def test_contract(self):
        rows = list(events())
        self.assertEqual([row[0] for row in rows], list(range(100)))
        for _, amount, flag, label in rows:
            self.assertGreater(amount, 0)
            self.assertIn(flag, (0, 1))
            self.assertIn(label, (0, 1))
        for partition in (rows[:80], rows[80:]):
            self.assertEqual({row[-1] for row in partition}, {0, 1})
