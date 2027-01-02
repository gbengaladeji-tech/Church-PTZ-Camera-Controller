"""Host-only coverage for the disconnected learning tool."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from commissioning9_1 import Scanner, IDLE, MID, KEYS, word_for, panel_exercise, profile_exercise, exercises, render

class Commissioning(unittest.TestCase):
    def test_all_28_switches(self):
        self.assertEqual(len(KEYS),28)
        for key in KEYS:
            with self.subTest(key=key):
                s=Scanner()
                self.assertEqual(s.snapshot(0,IDLE,MID)['new'],[])
                self.assertEqual(s.snapshot(1,word_for(key),MID)['new'],[])
                self.assertEqual(s.snapshot(12,word_for(key),MID)['new'],[key])
                self.assertEqual(s.snapshot(13,word_for(key),MID)['new'],[])
    def test_three_encoders_two_directions(self):
        for axis,ix in [('FOCUS',0),('IRIS',1),('MENU',2)]:
            for seq,sign in [([0,1,3,2,0],1),([0,2,3,1,0],-1)]:
                s=Scanner()
                for t,phase in enumerate(seq):
                    names=[axis+'_A'] if phase&1 else []
                    if phase&2:names.append(axis+'_B')
                    snap=s.snapshot(t,word_for(*names),MID)
                self.assertEqual(snap['counts'][ix],sign)
                self.assertEqual(snap['fault'],'')
    def test_latched_invalid_scenarios(self):
        data=exercises()
        for title,rows in data['scan'].items():
            if title in ('Camera and preset (preview only)','Menu encoder'):continue
            self.assertEqual(rows[-1]['fault'],rows[-2]['fault'])
            self.assertTrue(rows[-1]['fault'])
            self.assertIsNone(rows[-1]['raw'])
            self.assertIsNone(rows[-1]['percent'])
    def test_profile_validation(self):
        self.assertTrue(profile_exercise('factory')['valid'])
        for kind in ('duplicate','public_ip','bad_baud'):
            self.assertFalse(profile_exercise(kind)['valid'])
    def test_panel_all_three_pages(self):
        for i in range(3):
            for mode in ('good','fragmented'):
                last=panel_exercise(mode,i)['records'][-1]
                self.assertTrue(last['accepted'])
                self.assertEqual(last['confirmed'],i)
    def test_panel_negative_controls(self):
        for mode in ('wrong_page','missing','early','late_after_fault'):
            a=panel_exercise(mode)['records']
            self.assertTrue(a[-1]['fault'])
            self.assertFalse(a[-1]['accepted'])
        a=panel_exercise('late_after_fault')['records']
        self.assertEqual(a[-1]['fault'],a[-2]['fault'])
    def test_preview_and_no_hardware(self):
        data=exercises()
        a=data['scan']['Camera and preset (preview only)'][-1]
        self.assertEqual(a['camera'],'CAM2')
        self.assertEqual(a['preset'],'PRESET3 preview only')
        self.assertTrue(a['percent'][0]>0)
        page=render(data)
        self.assertIn('No hardware',page)
        self.assertNotIn('const D=DATA',page)

