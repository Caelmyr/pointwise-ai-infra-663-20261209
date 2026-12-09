import io
import json
import sys
import subprocess
import unittest
from pulse.__main__ import MAX_LINE,run
from pulse.console import Console


def encode(rows):return b''.join(json.dumps(q).encode()+b'\n' for q in rows)


def execute(raw):
    sink=io.StringIO();run(io.BytesIO(raw),sink)
    return [json.loads(line) for line in sink.getvalue().splitlines()]


class TestEndpoint(unittest.TestCase):
    initial={'op':'open','ticks':[0,1,2],'magnitudes':[0,2,0],'energy':['4/3','4/3'],'areas':[[0,2,2]]}

    def test_multiple_syntax_errors_recover(self):
        q=encode([self.initial])+b'{"op":"area","op":"close"}\nNaN\n\xff\n'+encode([{'op':'inspect'}])
        value=execute(q)
        self.assertEqual([item['error'] for item in value[1:4]],['invalid_json']*3)
        self.assertEqual(value[0],value[-1])
        self.assertEqual(value[-1]['area'],'2')

    def test_oversized_data_boundary(self):
        # TRAP-31: discard a full oversized record, preserving later real requests.
        request={'op':'area','start':0,'stop':2}
        input_data=encode([self.initial])+b'x'*(MAX_LINE*2)+b'\n'+encode([request])
        answer=execute(input_data)
        self.assertEqual(len(answer),3)
        self.assertEqual(answer[1]['error'],'line_too_long')
        self.assertEqual(answer[2]['area'],'2')
        self.assertEqual(answer[2]['samples'],[0,2,0])

    def test_real_subprocess_stream(self):
        values=[self.initial,{'op':'export','start':0,'stop':2},{'op':'verify','samples':[0,2,0]},{'op':'close'}]
        proc=subprocess.run([sys.executable,'-B','-m','pulse'],input=encode(values),capture_output=True,check=True)
        self.assertEqual(proc.stderr,b'')
        r=[json.loads(x) for x in proc.stdout.splitlines()]
        self.assertEqual(len(r),4)
        self.assertEqual(r[1]['samples'],[0,2,0])
        self.assertTrue(r[2]['exports_match'])
        self.assertEqual(r[3]['state'],'closed')

    def test_capacity_fails_atomically_then_fresh_trace(self):
        rows=([self.initial]+[{'op':'export','start':0,'stop':2}]*256+
              [{'op':'inspect'},self.initial,{'op':'close'}])
        results=execute(encode(rows))
        self.assertEqual(results[255]['revision'],255)
        self.assertEqual(results[256]['error'],'history_full')
        self.assertEqual(results[257]['revision'],255)
        self.assertEqual(results[258]['revision'],0)
        self.assertEqual(results[259]['state'],'closed')

    def test_wrong_open_retains_old_current(self):
        c=Console();s=c.dispatch(self.initial)
        wrong=dict(self.initial);wrong['energy']=[0,0]
        self.assertEqual(c.dispatch(wrong)['error'],'energy_mismatch')
        self.assertEqual(c.dispatch({'op':'inspect'}),s)
        self.assertEqual(c.dispatch({'op':'unknown'})['error'],'unknown_operation')
