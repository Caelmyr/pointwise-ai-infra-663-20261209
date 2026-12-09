from fractions import Fraction
from .integrals import area,energy,clipped


def segments(measurement,values,window):
    ticks=measurement.ticks
    rows=[]
    for index in range(window.start,window.stop):
        t0,t1=ticks[index:index+2]
        x,y=values[index:index+2]
        slope=Fraction(y-x,t1-t0)
        square=Fraction((t1-t0)*(x*x+x*y+y*y),3)
        signed=Fraction((t1-t0)*(x+y),2)
        rows.append({'index':index,'ticks':[t0,t1],'samples':[x,y],'slope':str(slope),
                     'area':str(signed),'energy':str(square),'observed_energy':str(measurement.energies[index]),
                     'energy_matches':square==measurement.energies[index]})
    return rows


def crossings(measurement,values,window):
    ticks=measurement.ticks
    roots=[];plateaus=[]
    for i in range(window.start,window.stop+1):
        if values[i]==0:
            roots.append(str(ticks[i]))
        if i==window.stop:
            break
        a,b=values[i:i+2]
        if a==b==0:
            if plateaus and plateaus[-1][-1]==ticks[i]:
                plateaus[-1][-1]=ticks[i+1]
            else:
                plateaus.append([ticks[i],ticks[i+1]])
        elif a*b<0:
            root=ticks[i]+Fraction(-a*(ticks[i+1]-ticks[i]),b-a)
            roots.append(str(root))
    return {'roots':roots,'zero_spans':plateaus}


def statistics(measurement,values,window):
    ticks=measurement.ticks
    subset=values[window.start:window.stop+1]
    first,last=ticks[window.start],ticks[window.stop]
    length=last-first
    signed=area(ticks,values,window)
    square=energy(ticks,values,window)
    mean=signed/length
    return {'min':min(subset),'max':max(subset),'duration':length,'mean':str(mean),
            'mean_square':str(square/length),'variance':str(square/length-mean*mean),
            'area':str(signed),'absolute_area':clipped(ticks,values,first,last)['absolute_area']}


def cumulative(measurement,values,window):
    signed=Fraction(0);squared=Fraction(0);result=[]
    for row in segments(measurement,values,window):
        signed+=Fraction(row['area'])
        squared+=Fraction(row['energy'])
        result.append({'tick':row['ticks'][1],'area':str(signed),'energy':str(squared)})
    return result
