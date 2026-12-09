from fractions import Fraction
from random import Random
import unittest
from pulse.measured_signal import Window,Measurement,area,energy,clipped,reports
from pulse.polarity_solver import components,solve
from pulse.signal_session import Session


def independent_read(ticks,values,start,stop):
    integrated=Fraction(0)
    squared=Fraction(0)
    for i in range(start,stop):
        length=ticks[i+1]-ticks[i]
        middle=Fraction(values[i]+values[i+1],2)
        integrated+=length*middle
        squared+=Fraction(length,6)*(values[i]**2+4*middle**2+values[i+1]**2)
    return integrated,squared


def make(ticks,values):
    observed=[str(independent_read(ticks,values,i,i+1)[1]) for i in range(len(ticks)-1)]
    return Measurement.decode(ticks,list(map(abs,values)),observed)


class TestIndependentOracle(unittest.TestCase):
    def test_random_contiguous_irregular_components(self):
        gen=Random(491)
        for iteration in range(48):
            n=gen.randint(2,12)
            times=sorted(gen.sample(range(120),n))
            values=[gen.choice((-1,1))*gen.randint(1,30) for _ in times]
            m=make(times,values)
            k=next((i for i in range(n-1) if values[i]+values[i+1]!=0),None)
            if k is None:
                continue
            first_area,_=independent_read(times,values,k,k+1)
            known=reports([[k,k+1,str(first_area)]],n)
            selected=solve(m,components(m),known,{})
            self.assertEqual(selected,tuple(values))
            for i in range(n-1):
                for j in range(i+1,n):
                    expected_area,expected_energy=independent_read(times,values,i,j)
                    window=Window(i,j)
                    self.assertEqual(area(times,selected,window),expected_area)
                    self.assertEqual(energy(times,selected,window),expected_energy)

    def test_seeded_clipped_versus_exact_piecewise_quadrature(self):
        gen=Random(1719)
        ticks=[0,4,8,12,16]
        for _ in range(45):
            values=[gen.randint(-10,10) for _ in ticks]
            a,b=sorted(gen.sample(range(33),2))
            start,stop=Fraction(a,2),Fraction(b,2)
            cumulative_energy=Fraction(0)
            cumulative_area=Fraction(0)
            for i,(t0,t1) in enumerate(zip(ticks,ticks[1:])):
                left=max(start,t0);right=min(stop,t1)
                if right<=left:
                    continue
                value=lambda t: Fraction((t1-t)*values[i]+(t-t0)*values[i+1],t1-t0)
                mid=value(Fraction(left+right,2))
                cumulative_area+=(right-left)*mid
                cumulative_energy+=Fraction(right-left,6)*(value(left)**2+4*mid**2+value(right)**2)
            result=clipped(ticks,values,str(start),str(stop))
            self.assertEqual(Fraction(result['area']),cumulative_area)
            self.assertEqual(Fraction(result['energy']),cumulative_energy)
            self.assertGreaterEqual(Fraction(result['absolute_area']),abs(cumulative_area))

    def test_history_places_signed_integral_on_actual_Knots(self):
        ticks=[0,5,8,12,16,20,25]
        values=[0,3,0,4,0,2,0]
        m=make(ticks,values)
        initial=reports([[0,2,12],[2,4,16],[4,6,9]],m.size)
        session=Session(m,initial)
        self.assertEqual(session.current.samples,tuple(values))
        for window in (Window(0,2),Window(2,4),Window(4,6)):
            actual=session.export(window)
            expected=independent_read(ticks,values,window.start,window.stop)
            self.assertEqual(Fraction(actual['area']),expected[0])
            self.assertEqual(Fraction(actual['energy']),expected[1])
        self.assertEqual(session.revision,3)
        self.assertEqual(len(session.current.locked),7)
        self.assertEqual(session.read(m.full,0)['samples'],tuple(values))
