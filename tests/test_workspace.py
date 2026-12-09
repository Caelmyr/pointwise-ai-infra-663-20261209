import unittest
from pulse.measured_signal import Measurement,Window,SignalError,reports
from pulse.signal_session import Session
from pulse.signal_session.readbacks import comparison,history,diagnostics,locked,csv_data,vector_read,verify_samples


class TestSession(unittest.TestCase):
    def setUp(self):
        self.measure=Measurement.decode([0,2,4,6,8],[0,2,0,3,0],['8/3','8/3','6','6'])
        self.session=Session(self.measure,reports([[0,2,4]],5));self.first=Window(0,2);self.last=Window(2,4)

    def test_export_then_unlocked_right_window_can_change(self):
        s=self.session
        first=s.export(self.first)
        self.assertEqual(first['area'],'4')
        self.assertEqual(s.revision,1)
        self.assertEqual(s.add(reports([[2,4,-6]],5))['area'],'-2')
        self.assertEqual(s.read(self.first)['samples'],(0,2,0))
        self.assertEqual(s.read(self.last)['samples'],(0,-3,0))
        self.assertEqual(s.read(self.last,0)['samples'],(0,3,0))
        self.assertTrue(locked(s,s.current)['matches'])
        self.assertTrue(diagnostics(s,s.current)['observations_match'])

    def test_conflicting_calibration_reports_are_atomic(self):
        # TRAP-14: failing a report batch preserves every previous commitment.
        s=self.session
        s.export(self.first)
        prior=s.current
        with self.assertRaises(SignalError):s.add(reports([[2,4,-6],[2,4,6]],5))
        self.assertIs(s.current,prior)
        self.assertEqual(s.revision,1)
        self.assertEqual(s.read(self.last)['area'],'6')
        self.assertEqual(s.add(reports([[2,4,-6]],5))['revision'],2)

    def test_history_and_delta_checks(self):
        s=self.session
        s.export(self.first);s.add(reports([[2,4,-6]],5))
        page=history(s,-1,2)
        self.assertEqual(page['next_after'],1)
        self.assertEqual([entry['cause'] for entry in page['entries']],['open','export'])
        self.assertIsNone(history(s,1,2)['next_after'])
        result=comparison(s,0,2,s.measurement.full)
        self.assertEqual(result['difference'],'-12')
        self.assertEqual(result['changed'],[{'index':3,'tick':6,'before':3,'after':-3}])
        with self.assertRaises(SignalError):history(s,-1,65)

    def test_export_CSV_and_fractional_probe(self):
        s=self.session;s.export(self.first)
        report=csv_data(s,s.current,s.measurement.full)
        self.assertEqual(report['csv'].splitlines()[2],'1,2,2,2,yes')
        self.assertEqual(report['csv'].splitlines()[4],'3,6,3,3,no')
        self.assertEqual(report['area'],'10')
        positions=vector_read(s,s.current,[0,'3/2',6,8])
        self.assertEqual([p['value'] for p in positions['points']],['0','3/2','3','0'])

    def test_verify_independent_external_signal(self):
        s=self.session;s.export(self.first)
        checks=verify_samples(s,s.current,[0,-2,0,3,0])
        self.assertTrue(checks['energy_matches'])
        self.assertTrue(checks['magnitudes_match'])
        self.assertFalse(checks['areas_match'])
        self.assertFalse(checks['exports_match'])
        with self.assertRaises(SignalError):verify_samples(s,s.current,[0,True,0,3,0])
