import unittest
import numpy as np
from optikern.side_classes import Silhouette, build_side_groups, representative_pairs


def glyph(a):
    return Silhouette(a, 0, a.shape[1])


class SideClassesTest(unittest.TestCase):
    def setUp(self):
        self.a = np.zeros((30, 40), bool)
        self.a[5:25, 4:36] = True

    def test_interior_changes_and_names_do_not_split(self):
        b = self.a.copy(); b[10:20, 17:23] = False
        p = build_side_groups({'regular': {'A': glyph(self.a), 'unencoded.alt': glyph(b)}})
        self.assertEqual(p['summary']['representative_pairs'], 1)
        self.assertEqual(list(representative_pairs(p)), [('A', 'A')])

    def test_independent_sides_and_unique_punctuation(self):
        b = self.a.copy(); b[:, 30:] = False
        dot = np.zeros_like(b); dot[23:25, 18:20] = True
        p = build_side_groups({'regular': {'base': glyph(self.a), 'variant': glyph(b), 'period': glyph(dot)}})
        self.assertEqual(len(p['left']), 2)
        self.assertEqual(len(p['right']), 3)

    def test_accent_and_descender_preserved(self):
        for row in (1, 28):
            b = self.a.copy(); b[row, 10] = True
            p = build_side_groups({'r': {'a': glyph(self.a), 'accent': glyph(b)}})
            self.assertEqual(len(p['left']), 2)

    def test_all_locations_and_complete_link(self):
        items = {str(i): Silhouette(self.a, i, 40) for i in range(3)}
        p = build_side_groups({'r': items}, tolerance=1)
        self.assertEqual(sorted(map(len, p['left'].values())), [1, 2])
        p = build_side_groups({'r': {'a': glyph(self.a), 'b': glyph(self.a)},
                               'b': {'a': glyph(self.a), 'b': Silhouette(self.a, 2, 40)}})
        self.assertEqual(len(p['left']), 2)

    def test_registration_missing_and_empty(self):
        with self.assertRaises(ValueError):
            build_side_groups({'r': {'a': glyph(self.a)}, 'b': {}})
        with self.assertRaises(ValueError):
            build_side_groups({'r': {'a': glyph(np.zeros_like(self.a))}})

if __name__ == '__main__': unittest.main()
