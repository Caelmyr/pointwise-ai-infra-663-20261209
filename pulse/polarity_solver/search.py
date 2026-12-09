from itertools import product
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
        # Coefficients are twice-area integer weights; the target is twice the
        # reported signed area as an exact reduced fraction.
        target=Fraction(report.value.numerator*2,report.value.denominator)
        equations.append((coefficients,target))
    return tuple(equations)


def _lock_map(locked):
    if locked is None:
        return {}
    if isinstance(locked,dict):
        return locked
    return dict(locked)


def _allowed_signs(groups,locked):
    """Canonical sign choices (positive first) still compatible with exports."""
    locked=_lock_map(locked)
    allowed=[]
    for group in groups:
        choices=[]
        for sign in (1,-1):
            if all(i not in locked or locked[i]==reference*sign
                   for i,reference in group.terms):
                choices.append(sign)
        if not choices:
            raise SignalError('infeasible',
                              'exported samples contradict the measured polarity of a component')
        allowed.append(tuple(choices))
    return tuple(allowed)


def solve(measurement,groups,reports,locked):
    """Find the deterministic canonical orientation satisfying every observation.

    The energy readings fix the relative orientation inside each component (a
    maximal nonzero knot run separated by zero-magnitude knots); only the global
    sign of each component is free.  There are at most six such components for
    twelve knots, so exhaustive exact enumeration is cheap and never guesses.
    Exported knots are hard constraints: an orientation that moves a released
    sample is rejected rather than stored.
    """
    equations=[]
    for row,target in observations(measurement,groups,reports):
        equations.append((row,target.numerator,target.denominator))
    candidates=_allowed_signs(groups,locked)
    for signs in product(*candidates):
        for coefficients,numerator,denominator in equations:
            doubled=sum(weight*sign for weight,sign in zip(coefficients,signs))
            if denominator*doubled != numerator:
                break
        else:
            return materialize(measurement.size,groups,signs)
    raise SignalError('infeasible',
                      'signed area observations cannot all hold with the measured energies and exported samples')
