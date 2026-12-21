#!/usr/bin/env python3
"""Test application-side barrier and generation policy; no Android claims."""
from oracle import fixtures, solve

class Reader:
    def __init__(self):
        self.generation = 0
        self.recreate()
    def recreate(self):
        self.generation += 1
        self.phase = 'constructed'
        self.events = ['construct-shell']
        return self.generation
    def observed(self, generation):
        if generation != self.generation or self.phase != 'constructed': return False
        self.phase = 'restoring'
        self.events.append('start-reader')
        return True
    def completed(self, generation, success):
        if generation != self.generation or self.phase != 'restoring': return False
        self.phase = 'ready' if success else 'failed'
        self.events.append('enable-chart-actions' if success else 'show-retry')
        return True
    def chart_action(self):
        if self.phase != 'ready': return False
        self.events.append('checked-chart-action'); return True
    def dictionary(self):
        if self.phase != 'ready': return False
        self.events.append('load-dictionary'); return True

r=Reader(); old=r.generation
assert not r.chart_action() and not r.completed(old, True) and r.events==['construct-shell']
assert r.observed(old) and not r.observed(old) and not r.chart_action()
new=r.recreate()
assert not r.completed(old, True) and r.phase=='constructed'
assert r.observed(new) and r.completed(new, False) and not r.chart_action()
new=r.recreate(); assert r.observed(new) and r.completed(new, True)
assert r.chart_action() and 'load-dictionary' not in r.events
assert r.dictionary()
# Verify order was derived from the declared graph, not from the runtime mock.
rows,_=solve(*fixtures()['reader'])
assert rows.index(('first','shell'))<rows.index(('after','checked_restore'))<rows.index(('after','chart_actions'))
print('construction-is-not-observation\tPASS\nstale-generation-refused\tPASS\nrestore-failure-disabled\tPASS\nchart-action-after-validation\tPASS\ndictionary-on-demand\tPASS')
