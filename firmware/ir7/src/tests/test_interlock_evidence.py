"""Host-only negative-control tests; never part of a hardware qualification."""
import itertools
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'firmware'))
from interlock9 import actual


class ElementEvidence(unittest.TestCase):
    def test_complete_truth_table(self):
        pairs=list(itertools.product((False,True),repeat=2))
        for out,weld in itertools.product(pairs,repeat=2):
            with self.subTest(out=out,weld=weld):
                self.assertEqual(actual(out,weld),(out[0] or weld[0]) and (out[1] or weld[1]))

    def test_incomplete_or_ambiguous_evidence(self):
        complete=(False,False)
        for bad in (None,(),(False,),(False,False,False),[False,False],(0,1),(True,None),'00'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):actual(complete,bad)
                with self.assertRaises(ValueError):actual(bad,complete)

