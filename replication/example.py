"""An invented two-plugin example. Uses only synthetic keys and counts."""
from estimates import record, summarise
import numpy as np

def demo():
    keys = {'Save', 'Export'}
    def pack(*labels):
        return {key: ('synthetic', True) for key in labels}
    old = pack('Save')
    recent = pack('Save','Export')
    baseline = (old, old, False)
    revised = (old, recent, True)
    unchanged = (recent, recent, False)
    no_target = record(keys, baseline, None)
    replaced = record(keys, baseline, revised)
    static = record(keys, baseline, unchanged)
    assert replaced == [2, 1, 1, 1, 1, 1, 1, 2, 1, 1]
    assert no_target[2:6] == no_target[6:]
    # Plugin 1 gains a new translation only in a later copy of the pack.
    # Plugin 2 has a genuine gain by the dated cutoff in both periods.
    sample = np.array([[[no_target], [replaced]], [[static], [static]]])
    _, _, _, gains = summarise(sample)
    change = (gains[:, 1, :] - gains[:, 0, :]).mean(axis=0)
    assert np.array_equal(change, [0, 25, 25, 0, 0])
    print("Dated change 0 pp, download change 25 pp, after screening 0 pp.")
    # A changed baseline affects the estimate even if target packs are dated.
    before = (old, recent, True)
    assert record(keys, before, unchanged) == [2, 1, 1, 2, 2, 1, 2, 2, 2, 2]
    assert record(keys, before, None)[2:6] == record(keys, before, None)[6:]
    assert record(keys, (old, old, False), (old, old, False))[6:] == [1, 1, 1, 1]

if __name__ == '__main__':
    demo()
