import sys, os, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from datetime import date
from resources.lib.core.prayer_engine import calculate
class EngineTests(unittest.TestCase):
    def test_riyadh_returns_six_times(self):
        r=calculate(date(2026,11,22),24.7136,46.6753,3,'UmmAlQura')
        self.assertEqual(set(r),{'fajr','sunrise','dhuhr','asr','maghrib','isha'})
        self.assertTrue(all(v is None or len(v)==5 for v in r.values()))
        self.assertLess(r['fajr'],r['sunrise']); self.assertLess(r['sunrise'],r['dhuhr'])
        self.assertLess(r['dhuhr'],r['asr']); self.assertLess(r['asr'],r['maghrib'])
    def test_adjustment(self):
        a=calculate(date(2026,11,22),24.7136,46.6753,3)
        b=calculate(date(2026,11,22),24.7136,46.6753,3,adjustments={'fajr':5})
        self.assertNotEqual(a['fajr'],b['fajr'])
    def test_invalid_location(self):
        with self.assertRaises(ValueError): calculate(date.today(),100,0,3)
if __name__=='__main__': unittest.main()
