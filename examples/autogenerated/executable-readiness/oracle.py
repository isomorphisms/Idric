#!/usr/bin/env python3
"""Independent DFS oracle for the review fixtures; not an Idriç compiler."""
from pathlib import Path
import json
import sys


def solve(root, jobs):
    names = [j[0] for j in jobs]
    if len(set(names)) != len(names):
        raise ValueError('duplicate-name')
    graph = {n: (deps, pref) for n, deps, pref in jobs}
    if root not in graph or any(d not in graph for _, ds, _ in jobs for d in ds):
        raise ValueError('unknown-name')
    # Check cycles in *all* phases, not just the reachable startup closure.
    seen, active = set(), set()
    def visit(n):
        if n in active:
            raise ValueError('cycle')
        if n not in seen:
            active.add(n)
            for d in graph[n][0]:
                visit(d)
            active.remove(n)
            seen.add(n)
    for n in names:
        visit(n)
    def why(roots):
        paths = {}
        def walk(n, path):
            if n not in paths:
                paths[n] = path + [n]
                for d in graph[n][0]:
                    walk(d, paths[n])
        for n in roots:
            walk(n, [])
        return paths
    first = why([root])
    later = why([n for n, _, pref in jobs if pref == 'after'])
    if any(graph[n][1] != 'infer' for n in first):
        raise ValueError('first-result-conflict')
    if any(graph[n][1] == 'demand' for n in later):
        raise ValueError('after-result-conflict')
    # Declaration-order tie breaker; topological result, not scheduling priority.
    order = []
    while len(order) != len(names):
        order.append(next(n for n in names if n not in order and all(d in order for d in graph[n][0])))
    phases = {'first': [], 'after': [], 'demand': []}
    explanations = {}
    for n in order:
        phase = 'first' if n in first else 'after' if n in later else 'demand'
        phases[phase].append(n)
        explanations[n] = {'phase': phase, 'path': first.get(n, later.get(n)), 'preference': graph[n][1], 'reason': ('root or transitive prerequisite' if n in first or n in later else 'explicit on demand' if graph[n][1] == 'demand' else 'unused by earlier roots; default on demand')}
    return [(p, n) for p, ns in phases.items() for n in ns], explanations


def fixtures():
    def w(n, ds=(), p='infer'):
        return n, list(ds), p
    shell = [w('platform'), w('font'), w('shell', ['platform','font'])]
    def reader(p):
        return shell + [w('lua',['platform']),w('checked_dex',['platform']),w('application',['lua','checked_dex']),w('checked_restore',['application']),w('render_chart',['checked_restore']),w('chart_view',['render_chart','platform','font']),w('chart_actions',['chart_view'],p),w('dictionary',['application'],'demand')]
    return {
        'reader': ('shell',reader('after')),
        'reader-override': ('chart_actions',reader('infer')),
        'search': ('search', [
            w('search', ['input', 'titles']),
            w('open_chart', ['titles', 'parse_chart'], 'demand'),
            w('refresh_catalogue', ['titles'], 'after'),
            w('parse_chart', ['storage']), w('titles', ['storage']),
            w('input', ['platform']), w('storage', ['platform']), w('platform')]),
        'cli': ('write_answer',[w('arguments'),w('parse',['arguments']),w('answer',['parse']),w('write_answer',['answer']),w('diagnostics',['arguments'],'demand')]),
        'first-conflict': ('chart_actions',reader('after')),
        'transitive-first-conflict': ('out',[w('out',['mid']),w('mid',['x']),w('x',p='demand')]),
        'after-conflict': ('out',[w('out'),w('later',['x'],'after'),w('x',p='demand')]),
        'cycle': ('out',[w('out'),w('a',['b'],'demand'),w('b',['a'],'demand')]),
        'missing': ('out',[w('out',['ghost'])]),
        'duplicate': ('out',[w('out'),w('out')]),
        'unknown-root': ('absent',[w('out')]),
    }


def main():
    results, details = [], {}
    for label,(root,jobs) in fixtures().items():
        try:
            rows, reasons = solve(root,jobs)
            details[label] = reasons
        except ValueError as e:
            rows = [('ERROR', str(e))]
        results.extend('\t'.join((label,p,n)) for p,n in rows)
    actual = '\n'.join(results)+'\n'
    assert actual == Path(__file__).with_name('expected.tsv').read_text(), actual
    print(actual,end='')
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(details,indent=2)+'\n')

if __name__ == '__main__':
    main()
