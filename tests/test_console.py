import unittest
from fractions import Fraction
from pulse.console import Console


class TestConsoleCommands(unittest.TestCase):
    def setUp(self):
        self.console=Console()
        self.base=self.call('open',ticks=[0,2,4,7,9],magnitudes=[0,2,0,3,0],
                            energy=['8/3','8/3',9,6],areas=[[0,2,4]])
        self.window={'start':0,'stop':4}

    def call(self,name,**kwargs):return self.console.dispatch({'op':name,**kwargs})

    def test_query_commands_read_same_trace(self):
        expected={'observations':'energy','history':'entries','inspect':'samples','components':'components',
                  'diagnostic':'reports','exports':'matches','reports':'areas','report_groups':'components'}
        for op,key in expected.items():
            with self.subTest(op=op):self.assertIn(key,self.call(op))
        self.assertEqual(self.call('inspect'),self.base)
        self.assertEqual(self.call('observations')['size'],5)
        self.assertEqual(len(self.call('components')['components']),2)
        self.assertEqual(self.call('reports')['areas'],[[0,2,'4']])

    def test_interval_and_statistics_use_real_signal(self):
        current=self.call('area',**self.window)
        expected=Fraction(23,2)
        self.assertEqual(Fraction(current['area']),expected)
        stats=self.call('statistics',**self.window)['result']
        self.assertEqual(Fraction(stats['mean']),expected/9)
        self.assertEqual(stats['max'],3)
        self.assertEqual(stats['min'],0)
        self.assertEqual(self.call('cumulative',**self.window)['result'][-1]['area'],current['area'])
        self.assertEqual(len(self.call('segments',**self.window)['result']),4)

    def test_time_queries_and_threshold_profile(self):
        self.assertEqual(self.call('point',time='3/2')['value'],'3/2')
        self.assertEqual(self.call('point',time='10')['error'],'invalid_time')
        points=self.call('probe',times=[0,2,4,7,9])['points']
        self.assertEqual([n['value'] for n in points],['0','2','0','3','0'])
        clipped=self.call('clip',begin=0,end=9)
        self.assertEqual(clipped['absolute_area'],clipped['area'])
        self.assertEqual(self.call('threshold_time',threshold=0,**self.window)['above'],'9')
        self.assertEqual(self.call('energy_profile',begin=0,end=9)['total_energy'],clipped['energy'])
        self.assertEqual(self.call('energy_moments',**self.window)['result']['energy'],clipped['energy'])

    def test_locked_interval_and_report_diagnostic(self):
        self.call('export',start=0,stop=2)
        state=self.call('interval_projection',**self.window)
        self.assertEqual(state['lower'],'-7/2')
        self.assertEqual(state['upper'],'23/2')
        groups=self.call('ranges',**self.window)['components']
        self.assertEqual(groups[0]['signs'],(1,))
        self.assertEqual(groups[1]['signs'],(1,-1))
        self.assertTrue(self.call('exports')['matches'])
        self.assertTrue(self.call('diagnostic')['observations_match'])
        self.assertEqual(self.call('history',after=0,limit=1)['entries'][0]['cause'],'export')

    def test_report_then_compare_from_requested_history(self):
        self.call('export',start=0,stop=2)
        accepted=self.call('add_areas',areas=[[2,4,'-15/2']])
        self.assertEqual(accepted['revision'],2)
        self.assertEqual(accepted['samples'],(0,2,0,-3,0))
        comparison=self.call('compare',first=1,second=2,**self.window)
        self.assertEqual(comparison['difference'],'-15')
        self.assertEqual(comparison['changed'],[{'index':3,'tick':7,'before':3,'after':-3}])
        self.assertEqual(self.call('area',revision=0,**self.window)['area'],'23/2')
        self.assertEqual(self.call('area',revision=2,**self.window)['area'],'-7/2')
        stored=self.call('csv',revision=2,**self.window)
        self.assertEqual(stored['csv'].splitlines()[4],'3,7,3,-3,no')

    def test_bad_arguments_leave_revision_unchanged(self):
        errors=[self.call('point',time=True),self.call('area',start=0,stop=0),
                self.call('probe',times=[]),self.call('clip',begin=9,end=0),self.call('inspect',revision=9),
                self.call('add_areas',areas=[]),self.call('history',after=True)]
        self.assertEqual([x['error'] for x in errors],['invalid_fraction','invalid_integer','invalid_times',
                         'invalid_time','unknown_revision','invalid_area','invalid_cursor'])
        self.assertTrue(all(x['revision']==0 for x in errors))
        self.assertEqual(self.call('inspect'),self.base)

    def test_explicit_close_and_restart(self):
        end=self.call('close')
        self.assertEqual(end['state'],'closed')
        self.assertEqual(end['area'],'23/2')
        self.assertEqual(self.call('inspect')['error'],'no_trace')
        fresh=self.call('open',ticks=[1,2],magnitudes=[4,4],energy=[16],areas=[[0,1,4]])
        self.assertEqual(fresh['samples'],(4,4))
        self.assertEqual(fresh['revision'],0)
