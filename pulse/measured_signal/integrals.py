from fractions import Fraction
from .model import SignalError,exact


def area(ticks,values,window):
    twice=sum((ticks[i+1]-ticks[i])*(values[i]+values[i+1]) for i in range(window.start,window.stop))
    return Fraction(twice,2)


def twice_area_prefix(ticks,values):
    result=[0]
    for i,(a,b) in enumerate(zip(ticks,ticks[1:])):
        result.append(result[-1]+(b-a)*(values[i]+values[i+1]))
    return tuple(result)


def energy(ticks,values,window):
    triple=0
    for i in range(window.start,window.stop):
        x,y=values[i:i+2]
        triple+=(ticks[i+1]-ticks[i])*(x*x+x*y+y*y)
    return Fraction(triple,3)


def coefficient_rows(ticks,windows):
    rows=[]
    for window in windows:
        weights=[0]*len(ticks)
        for i in range(window.start,window.stop):
            length=ticks[i+1]-ticks[i]
            weights[i]+=length
            weights[i+1]+=length
        rows.append(tuple(weights))
    return tuple(rows)


def reading(measurement,samples,window):
    result={'start':window.start,'stop':window.stop,'ticks':measurement.ticks[window.start:window.stop+1],
            'samples':samples[window.start:window.stop+1],
            'area':str(area(measurement.ticks,samples,window))}
    result['energy']=str(energy(measurement.ticks,samples,window))
    return result


def interpolate(ticks,values,i,t):
    x0,x1=ticks[i:i+2];y0,y1=values[i:i+2]
    return y0+Fraction(y1-y0,x1-x0)*(t-x0)


def point(ticks,values,raw):
    t=exact(raw)
    if not ticks[0]<=t<=ticks[-1]:
        raise SignalError('invalid_time','time must be within the trace')
    i=next(index for index,upper in enumerate(ticks[1:]) if upper>=t)
    return {'time':str(t),'value':str(interpolate(ticks,values,i,t)),'segment':i}


def clipped(ticks,values,begin,end):
    a,b=exact(begin),exact(end)
    if not ticks[0]<=a<b<=ticks[-1]:
        raise SignalError('invalid_time','clipped window must have positive length within the trace')
    signed=Fraction(0);square=Fraction(0);absolute=Fraction(0)
    for i,(lo,hi) in enumerate(zip(ticks,ticks[1:])):
        low,high=max(a,lo),min(b,hi)
        if high<=low:
            continue
        x=interpolate(ticks,values,i,low);y=interpolate(ticks,values,i,high)
        width=high-low
        signed+=width*(x+y)/2
        square+=width*(x*x+x*y+y*y)/3
        if x*y<0:
            absolute+=width*(x*x+y*y)/(2*(abs(x)+abs(y)))
        else:
            absolute+=width*(abs(x)+abs(y))/2
    return {'start_time':str(a),'stop_time':str(b),'area':str(signed),'energy':str(square),
            'absolute_area':str(absolute),'mean':str(signed/(b-a))}
