import unittest
from unittest.mock import patch
import website_manifest as m
from website_library import encode, sha


class Transfer(unittest.TestCase):
    def setUp(self):
        self.data = dict(revision="a"*40, sections={"empty": {}, "models": {
            str(i): dict(id=str(i), en="model"*9) for i in range(250)}})
        self.store = {}
        with patch.object(m, "PART", 512):
            self.index = m.split(self.data, self.store.__setitem__)

    def test_roundtrip(self):
        self.assertGreater(len(self.store), 10)
        self.assertLessEqual(max(map(len, self.store.values())), 512)
        text = encode(self.data)
        self.assertEqual(m.restore(self.index, self.store.__getitem__), dict(payload=text, sha256=sha(text)))

    def test_corrupt_missing(self):
        k = next(iter(self.store))
        self.store[k] = b"x"*len(self.store[k])
        with self.assertRaises(ValueError):
            m.restore(self.index, self.store.__getitem__)
        del self.store[k]
        with self.assertRaises(KeyError):
            m.restore(self.index, self.store.__getitem__)

    def test_duplicate(self):
        self.index["sections"][-1]["parts"] *= 2
        with self.assertRaises(ValueError):
            m.restore(self.index, self.store.__getitem__)

    def test_not_approved_root(self):
        self.index["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            m.restore(self.index, self.store.__getitem__)
