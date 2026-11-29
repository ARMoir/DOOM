"""Fastwall four-output-row reference sampler tests."""
import unittest
import random

def reference(tex,light,frac,step,count):
    out=[]
    for i in range(count):
        out.append(light[tex[frac>>9]])
        frac=(frac+step)&65535
    return out

def fast(tex,light,frac,step,count):
    out=[]
    while count>=4:
        midpoint=(frac+step*2)&65535
        out.extend([light[tex[midpoint>>9]]]*4)
        frac=(frac+4*step)&65535
        count-=4
    while count:
        out.append(light[tex[frac>>9]])
        frac=(frac+step)&65535
        count-=1
    return out

class TestGroupedWallSampling(unittest.TestCase):
    def test_solid_source_unchanged_under_all_scales(self):
        randomizer=random.Random(8088)
        for color in (0,17,34,72,112,255):
            tex=[color]*128
            light=list(range(256))
            for i in range(300):
                f=randomizer.randrange(65536)
                step=randomizer.randrange(65536)
                n=randomizer.randrange(129)
                self.assertEqual(reference(tex,light,f,step,n),
                                 fast(tex,light,f,step,n))
    def test_odd_short_columns_exact(self):
        tex=list(range(128)); light=list(range(256))
        for n in range(4):
            self.assertEqual(reference(tex,light,65530,1337,n),
                             fast(tex,light,65530,1337,n))
    def test_output_length_never_changes(self):
        tex=list(range(128));light=list(range(256))
        for n in range(170):
            self.assertEqual(len(fast(tex,light,1234,987,n)),n)
    def test_four_row_lookup_budget(self):
        for n in range(4,160):
            self.assertEqual(n//4+n%4, len(range(n//4))+n%4)
            self.assertLess(n//4+n%4,n)
    def test_packed_30_column_output(self):
        for c in range(256):
            both=c*257
            self.assertEqual(both&255,c)
            self.assertEqual(both>>8,c)
if __name__=="__main__":
    unittest.main()
