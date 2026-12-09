import unittest
from fractions import Fraction
from pulse.measured_signal import Measurement,SignalError,Window,AreaReport,area,energy,clipped,point,coefficient_rows,reading,exact,reports


class TestComputedIntegrals(unittest.TestCase):
    def test_irregular_width_exact_areas(self):
        ticks=(0,2,5,7,9);v=(0,3,-2,1,0);w=Window(0,4)
        self.assertEqual(area(ticks,v,w),Fraction(9,2))
        self.assertEqual(energy(ticks,v,w),Fraction(47,3))
        self.assertEqual(area(ticks,tuple(-x for x in v),w),Fraction(-9,2))
        self.assertEqual(energy(ticks,tuple(-x for x in v),w),energy(ticks,v,w))

    def test_clipped_around_zcross_exact(self):
        result=clipped((0,4),(-2,2),1,3)
        self.assertEqual(result['area'],'0')
        self.assertEqual(result['energy'],'2/3')
        self.assertEqual(result['absolute_area'],'1')
        self.assertEqual(result['mean'],'0')
        self.assertEqual(point((0,4),(-2,2),'3/2')['value'],'-1/2')

    def test_large_time_origin_does_not_round(self):
        # TRAP-09: input ticks are separated by 1 beyond the binary64 precision threshold.
        t=2**53+17;ticks=(t,t+1,t+5);values=(0,10**18,0)
        self.assertEqual(area(ticks,values,Window(0,2)),Fraction(5*10**18,2))
        self.assertEqual(energy(ticks,values,Window(0,2)),Fraction(5*10**36,3))
        self.assertEqual(point(ticks,values,str(Fraction(2*t+1,2)))['value'],str(5*10**17))
        self.assertEqual(coefficient_rows(ticks,[Window(0,2)]),((1,5,4),))

    def test_report_limit_and_exact_width(self):
        self.assertEqual(exact('-9/12'),Fraction(-3,4))
        for value in ('01','1/0','2.7',True,1.5,'9e4'):
            with self.subTest(value=value),self.assertRaises(SignalError):exact(value)
        self.assertEqual(len(reports([[0,1,0]]*64,2)),64)
        with self.assertRaises(SignalError):reports([[0,1,0]],2,64)
        self.assertEqual(AreaReport.decode([0,2,'3/2'],3).wire(),[0,2,'3/2'])

    def test_bad_segment_metadata(self):
        cases=[([0,0],[0,0],[0]),([0,1],[0],[0]),([0,1],[0,0],[-1]),([False,1],[0,0],[0]),([0,1],[0,10**18+1],[0])]
        for ticks,values,e in cases:
            with self.subTest(ticks=ticks),self.assertRaises(SignalError):Measurement.decode(ticks,values,e)

    def test_window_read_returns_observed_knots(self):
        s=Measurement.decode([0,2,3],[2,4,0],[str(Fraction(56,3)),str(Fraction(16,3))]);w=Window.decode(0,1,3)
        observed=reading(s,(-2,-4,0),w)
        self.assertEqual(observed['ticks'],(0,2))
        self.assertEqual(observed['samples'],(-2,-4))
        self.assertEqual(observed['area'],'-6')
        self.assertEqual(observed['energy'],'56/3')
