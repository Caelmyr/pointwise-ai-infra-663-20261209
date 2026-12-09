from pulse.measured_signal import Measurement,SignalError,Window,fields,reports,clipped,point,statistics,crossings,cumulative,segments,energy_moments,threshold_time,energy_profile
from pulse.polarity_solver import report_groups,interval_projection
from pulse.signal_session import Session
from pulse.signal_session.readbacks import selected,comparison,locked,diagnostics,ranges,history,csv_data,observed_reports,vector_read,verify_samples


class Console:
    def __init__(self):
        self.session=None
        self.operations={'area':self.area,'export':self.export,'add_areas':self.add_areas,
                         'inspect':self.inspect,'observations':self.observations,'history':self.history,
                         'point':self.point,'probe':self.probe,'clip':self.clip,'segments':self.segments,
                         'crossings':self.crossings,'statistics':self.statistics,'cumulative':self.cumulative,
                         'compare':self.compare,'exports':self.exports,'diagnostic':self.diagnostic,
                         'ranges':self.ranges,'csv':self.csv,'reports':self.reports,'verify':self.verify,
                         'components':self.components,'energy_moments':self.energy_moments,
                         'threshold_time':self.threshold_time,'energy_profile':self.energy_profile,
                         'report_groups':self.report_groups,'interval_projection':self.interval_projection,
                         'close':self.close}

    def dispatch(self,request):
        try:
            if not isinstance(request,dict) or type(request.get('op')) is not str:
                raise SignalError('invalid_request','expected object with operation name')
            if request['op']=='open':
                return self.open(request)
            operation=self.operations.get(request['op'])
            if operation is None:
                raise SignalError('unknown_operation','operation not supported')
            if self.session is None:
                raise SignalError('no_trace','open a laboratory trace first')
            return operation(request)
        except SignalError as error:
            reply={'error':error.code,'message':str(error)}
            if self.session is not None:
                reply['revision']=self.session.revision
            return reply
        except Exception as error:
            # Never let one surprising request tear down the continuous stream.
            reply={'error':'internal_error','message':f'{type(error).__name__}: {error}'}
            if self.session is not None:
                reply['revision']=self.session.revision
            return reply

    def open(self,request):
        q=fields(request,('op','ticks','magnitudes','energy'),('areas',))
        m=Measurement.decode(q['ticks'],q['magnitudes'],q['energy'])
        initial=reports(q.get('areas',[]),m.size)
        self.session=Session(m,initial)
        return self.session.current.summary(m)

    @property
    def measurement(self):
        return self.session.measurement

    def read_window(self,q):
        return Window.decode(q['start'],q['stop'],self.measurement.size)

    def area(self,request):
        q=fields(request,('op','start','stop'),('revision',))
        return self.session.read(self.read_window(q),selected(self.session,q).revision)

    def export(self,request):
        q=fields(request,('op','start','stop'))
        return self.session.export(self.read_window(q))

    def add_areas(self,request):
        q=fields(request,('op','areas'))
        return self.session.add(reports(q['areas'],self.measurement.size,len(self.session.current.reports)))

    def inspect(self,request):
        q=fields(request,('op',),('revision',))
        return selected(self.session,q).summary(self.measurement)

    def observations(self,request):
        fields(request,('op',))
        return self.measurement.wire()

    def history(self,request):
        q=fields(request,('op',),('after','limit'))
        return history(self.session,q.get('after',-1),q.get('limit',64))

    def point(self,request):
        q=fields(request,('op','time'),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,**point(self.measurement.ticks,s.samples,q['time'])}

    def probe(self,request):
        q=fields(request,('op','times'),('revision',))
        return vector_read(self.session,selected(self.session,q),q['times'])

    def clip(self,request):
        q=fields(request,('op','begin','end'),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,**clipped(self.measurement.ticks,s.samples,q['begin'],q['end'])}

    def window_analysis(self,request,compute):
        q=fields(request,('op','start','stop'),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,'result':compute(self.measurement,s.samples,self.read_window(q))}

    def segments(self,request):
        return self.window_analysis(request,segments)

    def crossings(self,request):
        return self.window_analysis(request,crossings)

    def statistics(self,request):
        return self.window_analysis(request,statistics)

    def cumulative(self,request):
        return self.window_analysis(request,cumulative)

    def compare(self,request):
        q=fields(request,('op','first','second','start','stop'))
        return comparison(self.session,q['first'],q['second'],self.read_window(q))

    def exports(self,request):
        q=fields(request,('op',),('revision',))
        return locked(self.session,selected(self.session,q))

    def diagnostic(self,request):
        q=fields(request,('op',),('revision',))
        return diagnostics(self.session,selected(self.session,q))

    def ranges(self,request):
        q=fields(request,('op','start','stop'),('revision',))
        return ranges(self.session,selected(self.session,q),self.read_window(q))

    def csv(self,request):
        q=fields(request,('op','start','stop'),('revision',))
        return csv_data(self.session,selected(self.session,q),self.read_window(q))

    def reports(self,request):
        q=fields(request,('op',),('revision',))
        return observed_reports(selected(self.session,q))

    def verify(self,request):
        q=fields(request,('op','samples'),('revision',))
        return verify_samples(self.session,selected(self.session,q),q['samples'])

    def components(self,request):
        fields(request,('op',))
        return {'components':[group.wire() for group in self.session.groups]}

    def energy_moments(self,request):
        return self.window_analysis(request,energy_moments)

    def threshold_time(self,request):
        q=fields(request,('op','start','stop','threshold'),('revision',));s=selected(self.session,q)
        results=threshold_time(self.measurement,s.samples,self.read_window(q),q['threshold'])
        return {'revision':s.revision,**results}

    def energy_profile(self,request):
        q=fields(request,('op','begin','end'),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,**energy_profile(self.measurement,s.samples,q['begin'],q['end'])}

    def report_groups(self,request):
        q=fields(request,('op',),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,'components':report_groups(self.measurement,self.session.groups,s.reports)}

    def interval_projection(self,request):
        q=fields(request,('op','start','stop'),('revision',));s=selected(self.session,q)
        return {'revision':s.revision,**interval_projection(self.measurement,self.session.groups,dict(s.locked),self.read_window(q))}

    def close(self,request):
        fields(request,('op',)); result=self.session.current.summary(self.measurement)
        self.session=None
        return result|{'state':'closed'}
