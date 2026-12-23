import io,csv,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import stop_review as s
class Stop(unittest.TestCase):
    def setUp(self):
        # Synthetic units, never field limits.
        self.l=dict(deadline_ms=10,inhibit_ms=5,max_gap_ms=1.5,pre_ms=3,observe_ms=5,time_error_ms=.1)
        for a in s.axes:self.l.update({a+'_max':1,a+'_error':.01})
        self.r=[[i,int(i>=5),int(i>=6),int(i>=7),int(i<9),int(i<5),1,min(i,9)*.1,0,0] for i in range(19)]
    def check(self):
        f=io.StringIO();w=csv.writer(f);w.writerow(s.fields);w.writerows(self.r);f.seek(0)
        return s.review(f,self.l)
    def test_bounds(self):
        a=self.check();self.assertEqual(a['stop_upper_ms'],5.2);self.assertEqual(a['inhibit_upper_ms'],3.2)
        self.assertAlmostEqual(a['travel_upper']['pan'],.52)
    def test_injections(self):
        for i,k,x in [(0,1,1),(3,6,0),(6,1,0),(8,5,1),(10,4,1),(11,2,0),(8,6,0),(10,7,0),(9,0,'nan'),(8,9,'inf'),(8,4,'?'),(12,7,1),(7,7,1.6),(4,0,3)]:
            with self.subTest(i=i,k=k,x=x):
                self.setUp();self.r[i][k]=x
                with self.assertRaises(ValueError):self.check()
    def test_truncation(self):
        self.r=self.r[:14]
        with self.assertRaises(ValueError):self.check()
    def test_pre_stop_bounce(self):
        self.r[5][4]=0
        with self.assertRaises(ValueError):self.check()
    def test_channel_b_missing(self):
        for r in self.r:r[3]=0
        with self.assertRaises(ValueError):self.check()
    def test_limits(self):
        for k in self.l:
            self.setUp();self.l[k]=0
            with self.assertRaises(ValueError):self.check()
