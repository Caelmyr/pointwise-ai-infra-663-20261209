import unittest
from fractions import Fraction
from pulse.measured_signal import Measurement,Window,SignalError,segments,crossings,statistics,cumulative,energy_moments,threshold_time,energy_profile


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.m=Measurement.decode([0,4],[2,2],['16/3']);self.w=Window(0,1)
        self.samples=(-2,2)

    def test_segment_and_running_fields(self):
        line=segments(self.m,self.samples,self.w)[0]
        self.assertEqual(line['slope'],'1')
        self.assertEqual(line['area'],'0')
        self.assertEqual(line['energy'],'16/3')
        self.assertTrue(line['energy_matches'])
        self.assertEqual(cumulative(self.m,self.samples,self.w),[{'tick':4,'area':'0','energy':'16/3'}])

    def test_crossings_and_plateau_endpoints(self):
        self.assertEqual(crossings(self.m,self.samples,self.w),{'roots':['2'],'zero_spans':[]})
        g=Measurement.decode([0,1,2,4,9],[0,0,0,2,0],[0,0,'8/3','20/3'])
        result=crossings(g,(0,0,0,2,0),g.full)
        self.assertEqual(result['roots'],['0','1','2','9'])
        self.assertEqual(result['zero_spans'],[[0,2]])

    def test_statistics_and_power_moments(self):
        stats=statistics(self.m,self.samples,self.w)
        self.assertEqual(stats['min'],-2)
        self.assertEqual(stats['max'],2)
        self.assertEqual(stats['variance'],'4/3')
        self.assertEqual(stats['absolute_area'],'4')
        power=energy_moments(self.m,self.samples,self.w)
        self.assertEqual(power['time_center'],'2')
        self.assertEqual(power['time_variance'],'12/5')

    def test_threshold_and_profile_exact_rational(self):
        result=threshold_time(self.m,self.samples,self.w,'1/2')
        self.assertEqual(result['above'],'3/2')
        self.assertEqual(result['below'],'5/2')
        self.assertEqual(result['exactly'],'0')
        profile=energy_profile(self.m,self.samples,1,3)
        self.assertEqual(profile['segments'][0]['samples'],['-1','1'])
        self.assertEqual(profile['total_energy'],'2/3')
        with self.assertRaises(SignalError):energy_profile(self.m,self.samples,-1,1)

    def test_zero_trace_no_invented_centroid(self):
        # TRAP-43: energy weighting at zero has no meaningful time centroid.
        m=Measurement.decode([1,5,9],[0,0,0],[0,0])
        stats=energy_moments(m,(0,0,0),m.full)
        self.assertEqual(stats['energy'],'0')
        self.assertIsNone(stats['time_center'])
        self.assertIsNone(stats['time_variance'])
        self.assertEqual(threshold_time(m,(0,0,0),m.full,0)['exactly'],'8')
