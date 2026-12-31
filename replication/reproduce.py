"""Recompute the reported gain counts and uncertainty intervals from aggregate data."""
from pathlib import Path
import csv
import hashlib
import math
import numpy as np
from estimates import ratio_interval
from guard import test as check_guard

ROOT = Path(__file__).resolve().parent


def read(name, group=None):
    filename = name if group is None else f'{name}_{group}'
    with (ROOT / 'data' / (filename+'.csv')).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def require(passed, message):
    if not passed:
        raise ValueError(message)


def close(x, y, error=0.0000001):
    if not math.isclose(float(x), float(y), abs_tol=error, rel_tol=0):
        raise ValueError(f'{x} disagrees with {y}')


def one(rows, **filters):
    matched = [r for r in rows if all(r[k] == str(v) for k, v in filters.items())]
    require(len(matched) == 1, f'Ambiguous selection {filters}')
    return matched[0]


def check_frequencies(group, seed, reps, probs):
    counts, freq = read('gains', group), read('gain_cells', group)
    for r in counts:
        rows = [f for f in freq if f['analysis'] == r['analysis'] and f['threshold'] == r['threshold']]
        fields = ['targets', 'dated', 'download', 'unmatched', 'missed']
        cells = [tuple(int(f[key]) for key in fields + ['frequency']) for f in rows]
        require(sum(c[-1] for c in cells) == int(r['units']), 'Incorrect number of units')
        for k, name in enumerate(fields):
            require(sum(c[k] * c[-1] for c in cells) == int(r[name]), f'Marginal mismatch in {name}')
        bounds, undefined = ratio_interval(cells, seed, reps, probs)
        require(undefined == int(r['undefined']), 'Undefined replicates disagree')
        for k, name in enumerate(('lower', 'upper')):
            close(bounds[k], r[name])
        if r['analysis'] == 'primary' and r['threshold'] == '0':
            num, den = int(r['unmatched']), int(r['download'])
            print(f"  Gains absent at cutoff: {num}/{den} = {100*num/den:.1f}% "
                  f"[{bounds[0]:.1f}, {bounds[1]:.1f}]")
    return one(counts, analysis='primary', threshold=0)


def check_sums(group, reps, probs, scale):
    sums, est = read('sums', group), read('estimates', group)
    samples = {}
    for r in read('resamples', group):
        key = (r['analysis'], r['measure'])
        require(int(r['count']) > 0, 'Nonpositive bin count')
        samples.setdefault(key, []).append((int(r['bin']), int(r['count'])))
    for r in est:
        close(float(r['later']) - float(r['earlier']), r['contrast'])
        if r['measure'] == 'shift':
            for field in ('earlier','later','contrast'):
                pair = [float(one(est, analysis=r['analysis'], measure=k)[field])
                        for k in ('dated','download')]
                close(pair[1] - pair[0], r[field])
        if r['analysis'] in ('primary', 'key_weighted') and r['measure'] in ('dated','download'):
            for t in ('earlier','later'):
                a = one(sums, source=r['measure'], window=t)
                if r['analysis'] == 'primary':
                    gain = (float(a['endpoint_sum']) - float(a['baseline_sum'])) / int(a['plugins'])
                else:
                    gain = (int(a['endpoint_hits']) - int(a['baseline_hits'])) / int(a['key_locale_pairs'])
                close(100 * gain, r[t])
    for (sample, measure), bins in samples.items():
        r = one(est, analysis=sample, measure=measure)
        samples_pp = np.repeat(*np.asarray(bins, dtype=np.int64).T) / scale
        require(len(samples_pp) == reps, 'Incomplete bootstrap histogram')
        q = np.quantile(samples_pp, probs, method='linear')
        for j, field in enumerate(('lower','upper')):
            close(q[j], r[field], 0.5/scale + 1e-8)
        if sample == 'primary' or sample == 'single_revision':
            print(f"  {sample:16} {measure:8} {float(r['contrast']):+6.2f} pp "
                  f"[{q[0]:.2f}, {q[1]:.2f}]")
    require(len(samples) == 8, 'Missing bootstrap distribution')
    return est


def check_audit(group, gains, estimates):
    frame, = read('frame', group)
    day, roles, signs = read('days', group), read('roles', group), read('direction', group)
    selection = read('selection')
    def count(stage):
        return int(one(selection,sample=group,stage=stage)['plugins'])
    require(count('complete') + count('incomplete') == count('planned'), 'Exclusion totals')
    require(count('complete') == int(frame['plugins']) == int(gains['plugins']), 'Sample size')
    influence, = read('influence', group)
    require(sum(int(influence[k]) for k in ('negative','unchanged','positive')) == count('complete'),
            'Number of individual period differences')
    sums = read('sums', group)
    for window in ('earlier','later'):
        d = one(day,window=window)
        total = int(d['targets'])
        require(0 <= int(d['same_day']) <= total, 'Dates outside offer count')
        require(total == sum(int(r['targets']) for r in signs if r['window'] == window),
                'Signed gains per period')
        require(total == int(one(roles, window=window, role='target')['assignments']),
                'Target assignments per period')
        for source in ('dated','download'):
            a = one(sums,window=window,source=source)
            require(total == int(a['targets']), 'Targets in sums table')
            require(int(a['plugins']) == count('complete'), 'Denominator of means')
            require(int(a['plugins'])*int(a['locales']) ==
                    int(one(roles,window=window,role='baseline')['assignments']), 'Baseline assignments')
    require(sum(int(r['targets']) for r in day) == int(gains['targets']), 'Offered targets')
    require(sum(int(r['targets']) for r in signs) == int(gains['targets']), 'Sign table denominator')
    for key, keep in [('dated',lambda a,b: a > 0), ('download',lambda a,b: b > 0),
                      ('unmatched',lambda a,b: b > 0 and a <= 0), ('missed',lambda a,b: a > 0 and b <= 0)]:
        total = sum(int(r['targets']) for r in signs if keep(int(r['dated_sign']), int(r['download_sign'])))
        require(total == int(gains[key]), f'Sign counts {key}')
    require(sum(int(r['assignments']) for r in roles) == int(frame['slots']), 'Assignment total')
    require(sum(int(r['targets']) for r in day) + 2 * int(frame['plugins']) * (1 if group == 'A' else 2)
            == int(frame['slots']), 'Baseline and endpoint total')
    audit = read('audit', group)
    for field in ('assignments', 'po_changes', 'mo_changes', 'content_changes', 'coverage_set_changes'):
        require(sum(int(r[field]) for r in roles) == sum(int(r[field]) for r in audit),
                f'Archive audit count for {field}')
    for r in audit + roles:
        keys = ('coverage_set_changes', 'content_changes', 'mo_changes','assignments')
        values = [int(r[k]) for k in keys]
        require(values[0] >= 0 and values == sorted(values), 'Inconsistent file comparisons')
        require(0 <= int(r['po_changes']) <= values[-1], 'Text change count')
    reuse = one(audit, rule='reuse')
    n = int(frame['slots'])
    shift = float(one(estimates, analysis='primary', measure='screen_residual')['contrast'])
    if int(reuse['mo_changes']) == 0:
        close(shift, 0)
        require(int(gains['screen_errors']) == 0, 'Inconsistent gain classifications')
    flagged = n-int(reuse['assignments'])
    flagged_matches = sum(int(r['mo_changes']) for r in audit if r['rule'] != 'reuse')
    extra_later = sum(int(r['targets']) for r in signs if r['window']=='later'
                      and int(r['download_sign'])==1 and int(r['dated_sign'])<=0)
    print(f"  Additional positive gains in later period: {extra_later}/{gains['unmatched']}")
    print(f"  Dated reads indicated: {flagged}/{n}, "
          f"unnecessary reads by binary comparison: {flagged-flagged_matches}, "
          f"missed binary changes: {reuse['mo_changes']}, residual: {shift:.4f} pp")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so the example assertions are active")
    if (ROOT / 'SHA256SUMS').exists():
        for item in (ROOT / 'SHA256SUMS').read_text().splitlines():
            expected, path = item.split('  ', 1)
            require(hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, 'Changed file '+path)
    check_guard()
    histories = read('history')
    require(sum(int(r['plugins']) for r in histories) ==
            sum(int(read('frame',g)[0]['plugins']) for g in ('A','B')), 'Log coverage')
    for group in ('A','B'):
        settings, = read('settings', group)
        seed, reps, scale = [int(settings[k]) for k in ('seed','resamples','bins_per_point')]
        probabilities = [float(settings[k]) for k in ('lower','upper')]
        print('One locale per plugin' if group == 'A' else 'Two locales per plugin')
        gains = check_frequencies(group, seed, reps, probabilities)
        est = check_sums(group, reps, probabilities, scale)
        check_audit(group, gains, est)
    print('All checks passed.')


if __name__ == '__main__':
    main()
