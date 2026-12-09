from dataclasses import dataclass
from pulse.measured_signal import SignalError


def relative_signs(measurement):
    result=[]
    for i,observed in enumerate(measurement.energies):
        a,b=measurement.magnitudes[i:i+2]
        length=measurement.ticks[i+1]-measurement.ticks[i]
        mixed=3*observed-length*(a*a+b*b)
        product=length*a*b
        if product==0 and mixed==0:
            result.append(None)
        elif product and mixed in (product,-product):
            result.append(1 if mixed==product else -1)
        else:
            raise SignalError('energy_mismatch',f'measured energy at segment {i} has no compatible polarity')
    return tuple(result)


@dataclass(frozen=True,slots=True)
class Component:
    index: int
    terms: tuple

    def influence(self,weights):
        return sum(weights[i]*value for i,value in self.terms)

    def wire(self):
        return {'component':self.index,'knots':[i for i,value in self.terms],
                'reference':[value for i,value in self.terms]}


def components(measurement):
    ratios=relative_signs(measurement)
    result=[];current=[];parity=1
    for index,value in enumerate(measurement.magnitudes):
        if value==0:
            if current:
                result.append(Component(len(result),tuple(current)))
                current=[];parity=1
            continue
        if current:
            parity*=ratios[index-1]
        current.append((index,parity*value))
    if current:
        result.append(Component(len(result),tuple(current)))
    return tuple(result)


def materialize(size,groups,signs):
    values=[0]*size
    for group,sign in zip(groups,signs):
        for i,v in group.terms:
            values[i]=sign*v
    return tuple(values)
