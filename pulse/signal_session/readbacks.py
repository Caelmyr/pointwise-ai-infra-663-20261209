from io import StringIO
import csv
from pulse.measured_signal import SignalError,area,point,segments
from pulse.polarity_solver import constraint_errors,equations_wire,direction_table


def selected(session,request):
    return session.get(request['revision']) if 'revision' in request else session.current


def comparison(session,start,end,window):
    a,b=session.get(start),session.get(end)
    m=session.measurement
    before=area(m.ticks,a.samples,window)
    after=area(m.ticks,b.samples,window)
    changed=[]
    for i in range(window.start,window.stop+1):
        if a.samples[i]!=b.samples[i]:
            changed.append({'index':i,'tick':m.ticks[i],'before':a.samples[i],'after':b.samples[i]})
    return {'before_revision':start,'after_revision':end,'before_area':str(before),
            'after_area':str(after),'difference':str(after-before),'changed':changed}


def locked(session,record):
    values=dict(record.locked)
    return {'revision':record.revision,'samples':[{'index':i,'tick':session.measurement.ticks[i],
                'exported':n,'current':record.samples[i],'matches':n==record.samples[i]} for i,n in values.items()],
            'matches':all(n==record.samples[i] for i,n in values.items())}


def diagnostics(session,record):
    residuals=constraint_errors(session.measurement,record.samples,record.reports)
    state=locked(session,record)
    return {'revision':record.revision,'reports':residuals,'exports':state['samples'],
            'observations_match':all(r['matches'] for r in residuals),'exports_match':state['matches']}


def ranges(session,record,window):
    m=session.measurement
    return {'revision':record.revision,'components':direction_table(m,session.groups,dict(record.locked),window),
            'window':window.wire(),'constraints':equations_wire(m,session.groups,record.reports,dict(record.locked))}


def history(session,after,limit):
    if type(after) is not int or not -1<=after<=session.revision or type(limit) is not int or not 1<=limit<=64:
        raise SignalError('invalid_cursor','history cursor or limit outside valid range')
    items=session.snapshots[after+1:after+1+limit]
    end=after+len(items)
    return {'revision':session.revision,'entries':[r.summary(session.measurement) for r in items],
            'next_after':end if end<session.revision else None}


def csv_data(session,record,window):
    stream=StringIO(newline='')
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(('index','tick','magnitude','signed','exported'))
    report=dict(record.locked)
    for i in range(window.start,window.stop+1):
        writer.writerow((i,session.measurement.ticks[i],session.measurement.magnitudes[i],record.samples[i],
                         'yes' if i in report else 'no'))
    return {'revision':record.revision,'window':window.wire(),'csv':stream.getvalue(),
            'area':str(area(session.measurement.ticks,record.samples,window))}


def observed_reports(record):
    return {'revision':record.revision,'areas':[r.wire() for r in record.reports]}


def vector_read(session,record,raw_times):
    if not isinstance(raw_times,list) or not 1<=len(raw_times)<=32:
        raise SignalError('invalid_times','one through 32 probe times required')
    return {'revision':record.revision,'points':[point(session.measurement.ticks,record.samples,item) for item in raw_times]}


def verify_samples(session,record,proposed):
    observed=session.measurement
    if not isinstance(proposed,list) or len(proposed)!=observed.size or any(type(n) is not int or abs(n)>10**18 for n in proposed):
        raise SignalError('invalid_samples','expected one bounded signed integer per knot')
    e=segments(observed,proposed,observed.full)
    checks=constraint_errors(observed,proposed,record.reports)
    checks_energy=all(item['energy_matches'] for item in e)
    checks_magnitude=all(abs(a)==b for a,b in zip(proposed,observed.magnitudes))
    checks_exports=all(proposed[i]==n for i,n in record.locked)
    return {'magnitudes_match':checks_magnitude,'energy_matches':checks_energy,'areas_match':all(n['matches'] for n in checks),
            'exports_match':checks_exports,'reports':checks,'segment_energy':[n['energy'] for n in e]}
