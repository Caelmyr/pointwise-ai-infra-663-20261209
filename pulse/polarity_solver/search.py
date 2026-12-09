from fractions import Fraction
from pulse.measured_signal import SignalError,twice_area_prefix
from .groups import materialize


def observations(measurement,groups,reports):
    prefixes=[]
    for group in groups:
        component=[0]*measurement.size
        for i,value in group.terms:
            component[i]=value
        prefixes.append(twice_area_prefix(measurement.ticks,component))
    equations=[]
    for report in reports:
        a,b=report.window.start,report.window.stop
        coefficients=tuple(prefix[b]-prefix[a] for prefix in prefixes)
        target=Fraction(report.value.numerator*2,report.value.denominator)
        equations.append((coefficients,target))
    return tuple(equations)

def solve(measurement,groups,reports,locked):
    selected=[1]*len(groups)
    known={}
    for row,target in observations(measurement,groups,reports):
        nonzero=[(i,n) for i,n in enumerate(row) if n]
        if not nonzero:
            if target:
                raise SignalError('infeasible','nonzero area on an exactly zero window')
            continue
        if len(nonzero)!=1:
            continue
        i,value=nonzero[0]
        if target not in (value,-value):
            raise SignalError('infeasible','reported area conflicts with trace magnitude')
        sign=1 if target==value else -1
        if i in known and known[i]!=sign:
            raise SignalError('infeasible','local area reports disagree')
        known[i]=sign
        selected[i]=sign
    return materialize(measurement.size,groups,selected)
