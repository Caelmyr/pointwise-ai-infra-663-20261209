from fractions import Fraction
import unittest
from pulse.measured_signal import Measurement,Window,SignalError,reports,area,energy
from pulse.signal_session import Session
from pulse.signal_session.readbacks import diagnostics,history


def make(ticks,values):
    power=[str(Fraction((b-a)*(x*x+x*y+y*y),3)) for a,b,x,y in zip(ticks,ticks[1:],values,values[1:])]
    return Measurement.decode(ticks,list(map(abs,values)),power)


class TestNumericalBoundaries(unittest.TestCase):
    def test_max_amplitude_and_tick_value(self):
        end=10**18;m=make([0,end-2,end-1,end],[end,end,-end,-end])
        target=area(m.ticks,(end,end,-end,-end),m.full)
        self.assertEqual(target,end*(end-3))
        state=Session(m,reports([[0,3,str(target)]],4))
        self.assertEqual(state.current.samples,(end,end,-end,-end))
        self.assertEqual(energy(m.ticks,state.current.samples,m.full),sum(m.energies))
        self.assertEqual(state.read(m.full)['area'],str(target))

    def test_area_input_conflict_does_not_consume_last_report_slot(self):
        m=make([0,1,2],[0,2,0]);s=Session(m,reports([[0,2,2]]*63,3))
        before=s.current
        with self.assertRaises(SignalError):s.add(reports([[0,2,-2]],3,63))
        self.assertIs(s.current,before)
        accepted=s.add(reports([[0,2,2]],3,63))
        self.assertEqual(accepted['reports'],64)
        self.assertEqual(accepted['revision'],1)
        self.assertTrue(diagnostics(s,s.current)['observations_match'])

    def test_zero_knots_export_and_nonzero_stay_distinct(self):
        m=make([0,1,2,3,4],[0,0,0,1,0]);s=Session(m,())
        export=s.export(Window(0,2))
        self.assertEqual(export['samples'],(0,0,0))
        self.assertEqual(export['energy'],'0')
        self.assertEqual(len(s.current.locked),3)
        self.assertEqual(s.add(reports([[2,4,-1]],5))['samples'],(0,0,0,-1,0))
        self.assertTrue(diagnostics(s,s.current)['exports_match'])

    def test_overlapping_exports_record_same_actual_knots(self):
        m=make([0,1,2,3],[0,1,1,0]);s=Session(m,())
        first=s.export(Window(0,2))
        next_window=s.export(Window(1,3))
        self.assertEqual(first['samples'],(0,1,1))
        self.assertEqual(next_window['samples'],(1,1,0))
        self.assertEqual(s.current.locked,((0,0),(1,1),(2,1),(3,0)))
        self.assertEqual([x['revision'] for x in history(s,-1,3)['entries']],[0,1,2])
