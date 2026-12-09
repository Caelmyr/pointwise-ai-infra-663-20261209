from fractions import Fraction
from .model import SignalError,exact
from .integrals import interpolate


def power_at_origin(t0,t1,value0,value1):
    length=t1-t0
    if not length:
        raise SignalError('invalid_time','power segment needs positive length')
    a=value0*value0
    b=2*value0*(value1-value0)
    c=(value1-value0)*(value1-value0)
    return tuple(length*(a/Fraction(k+1)+b/Fraction(k+2)+c/Fraction(k+3))
                 for k in range(3))


def energy_moments(measurement,values,window):
    ticks=measurement.ticks
    origin=ticks[window.start]
    mass=Fraction(0)
    first=Fraction(0)
    second=Fraction(0)
    for i in range(window.start,window.stop):
        start,stop=ticks[i:i+2]
        a,b=values[i:i+2]
        local0,local1,local2=power_at_origin(start,stop,a,b)
        relative=start-origin
        length=stop-start
        mass+=local0
        first+=relative*local0+length*local1
        second+=relative*relative*local0+2*relative*length*local1+length*length*local2
    if not mass:
        return {'energy':'0','time_center':None,'time_variance':None,'origin':origin}
    mean=first/mass
    return {'energy':str(mass),'time_center':str(origin+mean),
            'time_variance':str(second/mass-mean*mean),'origin':origin}


def threshold_time(measurement,values,window,threshold):
    threshold=exact(threshold)
    ticks=measurement.ticks
    above=Fraction(0)
    below=Fraction(0)
    at=Fraction(0)
    for i in range(window.start,window.stop):
        a,b=values[i]-threshold,values[i+1]-threshold
        length=ticks[i+1]-ticks[i]
        if not a and not b:
            at+=length
        elif min(a,b)>=0:
            above+=length
        elif max(a,b)<=0:
            below+=length
        else:
            positive=max(a,b)
            negative=-min(a,b)
            above+=length*positive/(positive+negative)
            below+=length*negative/(positive+negative)
    return {'threshold':str(threshold),'above':str(above),'below':str(below),'exactly':str(at),
            'duration':ticks[window.stop]-ticks[window.start]}


def energy_profile(measurement,values,begin,end):
    lo,hi=map(exact,(begin,end));ticks=measurement.ticks
    if not ticks[0]<=lo<hi<=ticks[-1]:
        raise SignalError('invalid_time','range must be within the trace')
    terms=[]
    for i in range(measurement.size-1):
        left=max(lo,ticks[i]);right=min(hi,ticks[i+1])
        if left>=right:
            continue
        t0=interpolate(ticks,values,i,left)
        t1=interpolate(ticks,values,i,right)
        observed=power_at_origin(left,right,t0,t1)[0]
        terms.append({'segment':i,'bounds':[str(left),str(right)],'samples':[str(t0),str(t1)],
                      'energy':str(observed)})
    total=sum((Fraction(row['energy']) for row in terms),Fraction(0))
    return {'range':[str(lo),str(hi)],'segments':terms,'total_energy':str(total)}
