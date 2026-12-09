from dataclasses import dataclass
from pulse.measured_signal import SignalError,area,reading
from pulse.polarity_solver import components,solve


@dataclass(frozen=True,slots=True)
class Snapshot:
    revision: int
    samples: tuple
    reports: tuple
    locked: tuple
    cause: str

    def summary(self,measurement):
        return {'revision':self.revision,'samples':self.samples,'area':str(area(measurement.ticks,self.samples,measurement.full)),
                'reports':len(self.reports),'locked':len(self.locked),'cause':self.cause}


MAX_REVISIONS=256


class Session:
    def __init__(self,measurement,initial_reports):
        self.measurement=measurement
        self.groups=components(measurement)
        values=solve(measurement,self.groups,initial_reports,{})
        self.snapshots=[Snapshot(0,values,initial_reports,(),'open')]

    @property
    def current(self):
        return self.snapshots[-1]

    @property
    def revision(self):
        return self.current.revision

    def get(self,revision):
        if type(revision) is not int or not 0<=revision<=self.revision:
            raise SignalError('unknown_revision','no such trace revision')
        return self.snapshots[revision]

    def read(self,window,selected=None):
        revision=self.current if selected is None else self.get(selected)
        return {'revision':revision.revision,**reading(self.measurement,revision.samples,window)}

    def ensure_room(self):
        if len(self.snapshots)>=MAX_REVISIONS:
            raise SignalError('history_full','trace revision limit reached')

    def export(self,window):
        self.ensure_room()
        current=self.current;locked=dict(current.locked)
        locked.update((i,current.samples[i]) for i in range(window.start,window.stop+1))
        record=Snapshot(self.revision+1,current.samples,current.reports,tuple(sorted(locked.items())),'export')
        self.snapshots.append(record)
        return self.read(window)

    def add(self,incoming):
        self.ensure_room()
        if not incoming:
            raise SignalError('invalid_area','at least one additional report is required')
        prior=self.current;proposed=prior.reports+incoming
        samples=solve(self.measurement,self.groups,proposed,dict(prior.locked))
        new=Snapshot(self.revision+1,samples,proposed,prior.locked,'add_areas')
        self.snapshots.append(new)
        return new.summary(self.measurement)
