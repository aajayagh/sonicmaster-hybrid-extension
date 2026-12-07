import unittest
import numpy as np
from core import technical,compare,alignment

class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.sr=44100
        t=np.arange(self.sr*4)/self.sr
        self.y=np.repeat((.15*np.sin(2*np.pi*440*t))[:,None],2,axis=1).astype('float32')
    def test_gap_timestamp(self):
        y=self.y.copy();y[44100:48510]=0
        _,events,_=technical(y)
        self.assertTrue(any(e['kind']=='gap_candidate' and abs(e['start']-1)<.02 for e in events))
    def test_clip_timestamp(self):
        y=self.y.copy();y[88200:88300,0]=1
        _,events,_=technical(y)
        self.assertTrue(any(e['kind']=='clip_plateau' and abs(e['start']-2)<.001 for e in events))
    def test_identity_and_gain(self):
        result,_=compare(self.y,self.y*.2,self.y)
        self.assertLess(result['spectral_mean_db']['sonicmaster'],1e-5)
        self.assertLess(result['spectral_mean_db']['input'],.01)
    def test_essentia_timestamp(self):
        y=self.y.copy();y[88200,0]=.95
        _,events,_=technical(y,with_essentia=True)
        self.assertTrue(any(e['kind']=='essentia_click' and abs(e['start']-2)<.03 for e in events),str(events))

if __name__=='__main__': unittest.main()
