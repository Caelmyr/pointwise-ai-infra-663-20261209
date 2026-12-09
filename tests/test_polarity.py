import unittest
from fractions import Fraction
from pulse.measured_signal import Measurement,Window,SignalError,reports
from pulse.polarity_solver import components,relative_signs,solve,observations,choices,equations_wire,constraint_errors,direction_table,report_groups,interval_projection


class TestPolarity(unittest.TestCase):
    def test_nonzero_adjacent_opposite_directions(self):
        m=Measurement.decode([0,4,6,7],[2,3,5,0],['28/3','38/3','25/3'])
        self.assertEqual(relative_signs(m),(-1,-1,None))
        self.assertEqual(components(m)[0].terms,((0,2),(1,-3),(2,5)))
        self.assertEqual(components(m)[0].wire()['knots'],[0,1,2])
        self.assertEqual(solve(m,components(m),reports([[0,3,'5/2']],4),{}),(2,-3,5,0))

    def test_zero_components_and_invalid_energy(self):
        m=Measurement.decode([0,2,3],[0,0,0],[0,0])
        self.assertEqual(components(m),())
        self.assertEqual(solve(m,(),(),{}),(0,0,0))
        with self.assertRaises(SignalError):relative_signs(Measurement.decode([0,1],[2,3],[0]))
        with self.assertRaises(SignalError):relative_signs(Measurement.decode([0,1],[0,0],[1]))

    def test_one_group_diagnostics_observe_exact_window(self):
        m=Measurement.decode([0,3,8],[0,2,0],[4,'20/3'])
        entries=reports([[0,2,-8]],3);g=components(m);lock={1:-2}
        self.assertEqual(choices(g,lock),((-1,),))
        self.assertEqual(observations(m,g,entries),(((16,),Fraction(-16)),))
        result=equations_wire(m,g,entries,lock)[0]
        self.assertEqual(result['lower_bound'],'-8')
        self.assertTrue(result['in_range'])
        self.assertEqual(direction_table(m,g,lock,m.full)[0]['effect'],'8')
        self.assertEqual(report_groups(m,g,entries)[0]['reports'][0]['observed'],'-8')
        self.assertEqual(interval_projection(m,g,lock,m.full)['upper'],'-8')

    def test_reports_check_actual_signed_values(self):
        m=Measurement.decode([0,1,2],[0,2,0],['4/3','4/3']);g=components(m)
        entries=reports([[0,2,-2]],3)
        self.assertEqual(constraint_errors(m,(0,2,0),entries)[0]['error'],'4')
        result=solve(m,g,entries,{})
        self.assertEqual(result,(0,-2,0))
        self.assertTrue(constraint_errors(m,result,entries)[0]['matches'])
        with self.assertRaises(SignalError):solve(m,g,reports([[0,2,1]],3),{})

    def test_zero_effect_constraint(self):
        m=Measurement.decode([0,2],[1,1],['2/3']);g=components(m)
        self.assertEqual(observations(m,g,reports([[0,1,0]],2)),(((0,),0),))
        self.assertIn(solve(m,g,reports([[0,1,0]],2),{}),((1,-1),(-1,1)))
        with self.assertRaises(SignalError):solve(m,g,reports([[0,1,2]],2),{})
