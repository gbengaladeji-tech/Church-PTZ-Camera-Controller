import unittest
from identify import identify
R=b'comok 1,38024-2556,NX4024T032_011R,99,61488,1234567800000000,4194304'+b'\xff'*3
class TestID(unittest.TestCase):
    def test_touch(self):self.assertEqual(identify(R),'NX4024T032_011R')
    def test_plain(self):self.assertEqual(identify(R.replace(b'1,38024-2556',b'0,101').replace(b'R,',b'N,')),'NX4024T032_011N')
    def test_inconclusive(self):
        for x in (R[:-1],R+R,b' '+R,R.replace(b'R,',b','),R.replace(b'R,',b'N,'),R.replace(b'4024',b'4827'),R.replace(b'1,38024',b'0,38024'),b'',b'x'*193):
            with self.subTest(case=x[:22]),self.assertRaises(ValueError):identify(x)
if __name__=='__main__':unittest.main()
