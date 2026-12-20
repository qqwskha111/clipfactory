import numpy as np
SR = 24000

def bed(dur, seed=7):
    n = int(dur * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    chords = [[220, 277, 330], [196, 247, 294], [175, 220, 262], [196, 247, 294]]
    out = np.zeros(n, np.float32)
    seg = int(2.0 * SR)
    for i in range(0, n, seg):
        ch = chords[(i // seg) % 4]
        tt = np.arange(min(seg, n - i)) / SR
        env = np.exp(-tt * 1.2) * .5 + .5
        for f in ch:
            out[i:i + len(tt)] += np.sin(2 * np.pi * f * tt) * .05 * env
    for bt in np.arange(0, dur, .5):
        i = int(bt * SR); L = int(.12 * SR)
        if i + L < n:
            tt = np.arange(L) / SR
            out[i:i + L] += np.sin(2 * np.pi * (60 * np.exp(-tt * 18) + 40) * tt) * np.exp(-tt * 22) * .22
    for bt in np.arange(.25, dur, .5):
        i = int(bt * SR); L = int(.05 * SR)
        if i + L < n:
            out[i:i + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 90) * .04
    return out
