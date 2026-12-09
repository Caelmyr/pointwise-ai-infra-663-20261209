import random
import time
import resource
import unittest
from fractions import Fraction

from pulse.console import Console
from pulse.measured_signal import Measurement, Window, reports, area, SignalError
from pulse.polarity_solver import components, solve, constraint_errors
from pulse.signal_session import Session
from pulse.signal_session.readbacks import locked, history


def measured(ticks, values):
    energies = [str(Fraction((ticks[i + 1] - ticks[i])
                             * (values[i] ** 2 + values[i] * values[i + 1] + values[i + 1] ** 2), 3))
                for i in range(len(ticks) - 1)]
    return Measurement.decode(list(ticks), [abs(v) for v in values], energies)


def window_area(ticks, values, start, stop):
    return area(ticks, values, Window(start, stop))


TWO_GROUPS = dict(
    ticks=[0, 2, 4, 6, 8],
    magnitudes=[0, 2, 0, 3, 0],
    energy=['8/3', '8/3', '6', '6'],
)


class TestMultiComponentReconstruction(unittest.TestCase):
    def test_full_window_report_spanning_components_is_honored(self):
        # The original failure: per-segment energies are right, but a window that
        # crosses two independently flippable components was silently ignored.
        m = Measurement.decode(**TWO_GROUPS)
        entries = reports([[0, 4, '-10']], m.size)
        samples = solve(m, components(m), entries, {})
        self.assertEqual(samples, (0, -2, 0, -3, 0))
        self.assertTrue(all(row['matches'] for row in constraint_errors(m, samples, entries)))
        session = Session(m, entries)
        self.assertEqual(session.current.samples, (0, -2, 0, -3, 0))
        self.assertEqual(session.current.summary(m)['area'], '-10')

    def test_combined_equation_selects_unique_orientation(self):
        m = Measurement.decode(**TWO_GROUPS)
        groups = components(m)
        # Doubled coefficients are (8, 12); 8*s0 + 12*s1 = -20 only for (-1,-1).
        entries = reports([[0, 4, '-10']], m.size)
        self.assertEqual(solve(m, groups, entries, {}), (0, -2, 0, -3, 0))
        # The opposite observation is equally decisive the other way.
        entries_up = reports([[0, 4, '10']], m.size)
        self.assertEqual(solve(m, groups, entries_up, {}), (0, 2, 0, 3, 0))

    def test_inconsistent_multi_group_batch_raises_infeasible(self):
        m = Measurement.decode(**TWO_GROUPS)
        groups = components(m)
        entries = reports([[0, 4, '-10'], [0, 4, '10']], m.size)
        with self.assertRaises(SignalError):
            solve(m, groups, entries, {})

    def test_add_areas_satisfies_history_and_new_multi_windows(self):
        console = Console()
        opened = console.dispatch({'op': 'open', **TWO_GROUPS})
        self.assertEqual(opened['samples'], (0, 2, 0, 3, 0))
        added = console.dispatch({'op': 'add_areas', 'areas': [[0, 4, '-10']]})
        self.assertEqual(added['revision'], 1)
        self.assertEqual(added['samples'], (0, -2, 0, -3, 0))
        diagnostic = console.dispatch({'op': 'diagnostic'})
        self.assertTrue(diagnostic['observations_match'])
        self.assertTrue(diagnostic['exports_match'])
        # The historical revision zero still carries the original unconstrained read.
        old = console.dispatch({'op': 'area', 'revision': 0, 'start': 0, 'stop': 4})
        self.assertEqual(old['samples'], (0, 2, 0, 3, 0))
        self.assertEqual(old['area'], '10')
        current = console.dispatch({'op': 'area', 'start': 0, 'stop': 4})
        self.assertEqual(current['samples'], (0, -2, 0, -3, 0))
        self.assertEqual(current['area'], '-10')

    def test_exported_samples_are_hard_constraints_and_rejection_is_atomic(self):
        m = Measurement.decode(**TWO_GROUPS)
        session = Session(m, ())
        exported = session.export(Window(0, 4))
        self.assertEqual(exported['samples'], (0, 2, 0, 3, 0))
        current = session.current
        snapshot_count = len(session.snapshots)
        # This observation requires both components to flip, contradicting every
        # exported knot.  The batch must be rejected without touching history.
        with self.assertRaises(SignalError):
            session.add(reports([[0, 4, '-10']], m.size))
        self.assertIs(session.current, current)
        self.assertEqual(session.revision, 1)
        self.assertEqual(len(session.snapshots), snapshot_count)
        self.assertEqual(session.current.samples, (0, 2, 0, 3, 0))
        self.assertTrue(all(n == session.current.samples[i]
                           for i, n in session.current.locked))
        # Original readings, exports and history remain available.
        readback = session.read(Window(0, 4))
        self.assertEqual(readback['samples'], (0, 2, 0, 3, 0))
        self.assertTrue(locked(session, session.current)['matches'])
        page = history(session, -1, 64)
        self.assertEqual([e['revision'] for e in page['entries']], [0, 1])
        # A consistent follow-up still commits and advances.
        accepted = session.add(reports([[0, 4, '10']], m.size))
        self.assertEqual(accepted['revision'], 2)
        self.assertEqual(session.current.samples, (0, 2, 0, 3, 0))


class TestDeterministicContract(unittest.TestCase):
    def test_same_state_always_same_result(self):
        rng = random.Random(663)
        for _ in range(64):
            n = rng.randint(2, 12)
            ticks = tuple(sorted(rng.sample(range(400), n)))
            values = [0 if rng.random() < 0.25 else rng.choice((-1, 1)) * rng.randint(1, 30)
                      for _ in ticks]
            if not any(values):
                values[0] = 1
            m = measured(ticks, values)
            rows = []
            for _ in range(rng.randint(0, 6)):
                a = rng.randrange(n - 1)
                b = rng.randint(a + 1, n - 1)
                rows.append([a, b, str(window_area(ticks, values, a, b))])
            entries = reports(rows, n)
            groups = components(m)
            first = solve(m, groups, entries, {})
            for _ in range(3):
                self.assertEqual(solve(m, groups, entries, {}), first)
            s1 = Session(m, entries)
            s2 = Session(m, entries)
            self.assertEqual(s1.current.samples, s2.current.samples)
            self.assertEqual(s1.current.samples, first)


def build_full_session(seed):
    """One valid 12-knot session with several components and mixed windows."""
    rng = random.Random(seed)
    n = 12
    ticks = tuple(sorted(rng.sample(range(0, 4000), n)))
    truth = [0 if rng.random() < 0.25 else rng.choice((-1, 1)) * rng.randint(1, 500)
             for _ in range(n)]
    if not any(truth):
        truth[0] = 1
    m = measured(ticks, truth)
    groups = components(m)
    pin = []
    for group in groups:
        idxs = [i for i, _ in group.terms]
        lo, hi = min(idxs), max(idxs)
        a, b = max(0, lo - 1), min(n - 1, hi + 1)
        pin.append([a, b, str(window_area(ticks, truth, a, b))])
    assert solve(m, groups, reports(pin, n), {}) == tuple(truth)

    def window():
        a = rng.randrange(n - 1)
        return a, rng.randint(a + 1, n - 1)

    open_areas = list(pin)
    for _ in range(2):
        a, b = window()
        open_areas.append([a, b, str(window_area(ticks, truth, a, b))])
    requests = [{'op': 'open', 'ticks': list(ticks), 'magnitudes': list(map(abs, truth)),
                 'energy': [str(e) for e in m.energies], 'areas': open_areas}]
    requests.append({'op': 'inspect'})
    a, b = window()
    requests.append({'op': 'export', 'start': a, 'stop': b})
    extra = []
    for _ in range(2):
        a, b = window()
        extra.append([a, b, str(window_area(ticks, truth, a, b))])
    requests.append({'op': 'add_areas', 'areas': extra})
    requests.append({'op': 'area', 'start': 0, 'stop': n - 1})
    requests.append({'op': 'point', 'time': str(Fraction(ticks[5] + ticks[6], 2))})
    requests.append({'op': 'csv', 'start': 0, 'stop': n - 1})
    requests.append({'op': 'diagnostic'})
    requests.append({'op': 'history', 'after': -1, 'limit': 64})
    requests.append({'op': 'close'})
    return requests


class TestThroughputContract(unittest.TestCase):
    def test_128_full_twelve_knot_sessions_within_limits(self):
        sessions = [build_full_session(700 + i) for i in range(128)]
        console = Console()
        started = time.perf_counter()
        for requests in sessions:
            for request in requests:
                reply = console.dispatch(request)
                self.assertNotIn('error', reply, reply)
        elapsed = time.perf_counter() - started
        rss_kib = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        self.assertLess(elapsed, 0.75, f'128 sessions took {elapsed:.3f}s')
        self.assertLess(rss_kib, 32 * 1024, f'peak RSS {rss_kib} KiB')


if __name__ == '__main__':
    unittest.main()
