from fractions import Fraction
from pulse.measured_signal import SignalError,twice_area_prefix,coefficient_rows
from .search import observations


def choices(groups,locked,order=(1,-1)):
    defined=[]
    for group in groups:
        candidates=tuple(sign for sign in order if all(i not in locked or locked[i]==v*sign for i,v in group.terms))
        defined.append(candidates)
    return tuple(defined)


def equations_wire(measurement,groups,reports,locked):
    candidates=choices(groups,locked)
    out=[]
    for report,(row,target) in zip(reports,observations(measurement,groups,reports)):
        mins=0;maxs=0
        for weight,allowed in zip(row,candidates):
            if not allowed:
                raise SignalError('infeasible','exported values themselves conflict')
            values=[weight*sign for sign in allowed]
            mins+=min(values);maxs+=max(values)
        out.append({'window':report.window.wire(),'observed':str(report.value),
                    'weights':[str(Fraction(value,2)) for value in row],
                    'lower_bound':str(Fraction(mins,2)),'upper_bound':str(Fraction(maxs,2)),
                    'in_range':mins<=target<=maxs})
    return out


def constraint_errors(measurement,values,reports):
    items=[]
    prefix=twice_area_prefix(measurement.ticks,values)
    for report in reports:
        integrated=Fraction(prefix[report.window.stop]-prefix[report.window.start],2)
        items.append({'window':report.window.wire(),'expected':str(report.value),'actual':str(integrated),
                      'error':str(integrated-report.value),'matches':integrated==report.value})
    return items


def direction_table(measurement,groups,locked,window):
    weights=coefficient_rows(measurement.ticks,[window])[0]
    return [{'component':group.index,'effect':str(Fraction(group.influence(weights),2)),
             'signs':signs} for group,signs in zip(groups,choices(groups,locked))]


def report_groups(measurement,groups,reports):
    result={group.index:[] for group in groups}
    for index,(row,target) in enumerate(observations(measurement,groups,reports)):
        for group,weight in zip(groups,row):
            if weight:
                result[group.index].append({'report':index,'weight':str(Fraction(weight,2)),
                                            'observed':str(Fraction(target,2))})
    return [{'component':group.index,'reports':result[group.index]} for group in groups]


def interval_projection(measurement,groups,locked,window):
    weights=coefficient_rows(measurement.ticks,[window])[0]
    allowed=choices(groups,locked)
    rows=[]
    lo=0;hi=0
    for group,options in zip(groups,allowed):
        if not options:
            raise SignalError('infeasible','exported samples have incompatible local polarity')
        contribution=group.influence(weights)
        lower=min(sign*contribution for sign in options)
        upper=max(sign*contribution for sign in options)
        lo+=lower;hi+=upper
        rows.append({'index':group.index,'minimum':str(Fraction(lower,2)),
                     'maximum':str(Fraction(upper,2))})
    return {'window':window.wire(),'lower':str(Fraction(lo,2)),
            'upper':str(Fraction(hi,2)),'components':rows}
