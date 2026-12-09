from dataclasses import dataclass
from fractions import Fraction
import re

MIN_KNOTS=2
MAX_KNOTS=12
MAX_MAGNITUDE=10**18
MAX_TICK=10**18
MAX_AREAS=64
RATIONAL=re.compile(r'-?(?:0|[1-9][0-9]{0,74})(?:/[1-9][0-9]{0,35})?\Z')


class SignalError(ValueError):
    def __init__(self,code,message):
        super().__init__(message)
        self.code=code


def integer(value,minimum,maximum,label):
    if type(value) is not int or not minimum<=value<=maximum:
        raise SignalError('invalid_integer',f'{label} must be an integer in [{minimum}, {maximum}]')
    return value


def exact(value):
    if type(value) is int and abs(value)<10**75:
        return Fraction(value)
    if isinstance(value,str) and RATIONAL.fullmatch(value):
        return Fraction(value)
    raise SignalError('invalid_fraction','expected a bounded integer or exact fraction')


def fields(obj,required,optional=()):
    if type(obj) is not dict or set(required)-obj.keys() or obj.keys()-set(required)-set(optional):
        raise SignalError('invalid_request','malformed operation fields')
    return obj


@dataclass(frozen=True,slots=True)
class Window:
    start: int
    stop: int

    @classmethod
    def decode(cls,begin,end,n):
        first=integer(begin,0,n-2,'start');last=integer(end,first+1,n-1,'stop')
        return cls(first,last)

    def wire(self):
        return [self.start,self.stop]


@dataclass(frozen=True,slots=True)
class AreaReport:
    window: Window
    value: Fraction

    @classmethod
    def decode(cls,row,n):
        if not isinstance(row,list) or len(row)!=3:
            raise SignalError('invalid_area','area report must be [start,stop,area]')
        return cls(Window.decode(row[0],row[1],n),exact(row[2]))

    def wire(self):
        return [*self.window.wire(),str(self.value)]


def reports(rows,n,existing=0):
    if not isinstance(rows,list) or len(rows)>MAX_AREAS-existing:
        raise SignalError('area_limit','at most 64 signed area reports per trace')
    return tuple(AreaReport.decode(row,n) for row in rows)


@dataclass(frozen=True,slots=True)
class Measurement:
    ticks: tuple[int,...]
    magnitudes: tuple[int,...]
    energies: tuple[Fraction,...]

    @classmethod
    def decode(cls,ticks,magnitudes,energy):
        if not isinstance(ticks,list) or not MIN_KNOTS<=len(ticks)<=MAX_KNOTS:
            raise SignalError('invalid_shape','trace needs two through twelve ticks')
        n=len(ticks)
        if not isinstance(magnitudes,list) or len(magnitudes)!=n or not isinstance(energy,list) or len(energy)!=n-1:
            raise SignalError('invalid_shape','one magnitude per tick and one energy per segment required')
        parsed_ticks=tuple(integer(t,0,MAX_TICK,'tick') for t in ticks)
        if any(b<=a for a,b in zip(parsed_ticks,parsed_ticks[1:])):
            raise SignalError('invalid_ticks','ticks must be strictly increasing')
        magnitudes=tuple(integer(n,0,MAX_MAGNITUDE,'magnitude') for n in magnitudes)
        measured=tuple(exact(n) for n in energy)
        if any(v<0 for v in measured):
            raise SignalError('invalid_energy','segment energy cannot be negative')
        return cls(parsed_ticks,magnitudes,measured)

    @property
    def size(self):
        return len(self.ticks)

    @property
    def full(self):
        return Window(0,self.size-1)

    def wire(self):
        return {'ticks':self.ticks,'magnitudes':self.magnitudes,'energy':[str(n) for n in self.energies],
                'size':self.size,'tick_span':self.ticks[-1]-self.ticks[0]}
