"""R08. All quantities used for decisions are functions of the two observed signals and frozen utility."""


def modulation(signal):
    import librosa
    import numpy as np

    power = librosa.feature.melspectrogram(y=signal.mean(axis=1), sr=44100, n_fft=2048, hop_length=512,
                                          n_mels=128, center=True, power=2.0)
    envelope = np.sqrt(power.astype('float64').reshape(32, 4, -1).sum(axis=1))
    windows = np.lib.stride_tricks.sliding_window_view(envelope, 512, axis=-1)[:, ::256, :]
    centered = windows - windows.mean(axis=-1, keepdims=True)
    spectrum = np.abs(np.fft.rfft(centered*np.hanning(512), axis=-1))**2
    hz = np.fft.rfftfreq(512, 512/44100)
    e = spectrum.mean(axis=1)
    def band(lo, hi):
        return e[:, (hz >= lo) & (hz < hi)].sum(axis=1)
    fast, slow = band(20, 40), band(2, 12)
    floor = max(float(np.max(fast+slow))*1e-8, 1e-20)
    return 10*np.log10((fast+floor)/(slow+floor))


def measure(x, s):
    import numpy as np

    assert x.shape == s.shape and x.shape == (1320960, 2)
    a, b = modulation(x), modulation(s)
    assert a.shape == b.shape == (32,) and np.isfinite([a,b]).all()
    # Median paired change, not the change in marginal medians.
    return float(np.median(a)), float(np.median(b)), float(np.median(b-a))


def route(u, change_db, spec):
    import numpy as np

    assert u.shape == change_db.shape == (560,) and np.isfinite([u,change_db]).all()
    assert ((0 <= u) & (u <= 1)).all()
    shift = 1 - 10**(-np.maximum(change_db, 0.)/10)
    reverse = 1 - 10**(-np.maximum(-change_db, 0.)/10)
    risk = 1 - (1-u)*(1-shift)
    inverse = 1 - (1-u)*(1-reverse)
    rules = {}
    for t in spec['risk_cutoffs_percent']:
        theta = t/100
        rules[f'm{t}k5'] = (risk < theta, 'k05')
        rules[f'm{t}k0'] = (risk < theta, 'M0')
        rules[f'h{t}k5'] = (shift < theta, 'k05')
        rules[f'b{t}k5'] = (np.maximum(u, shift) < theta, 'k05')
        rules[f'n{t}k5'] = (inverse < theta, 'k05')
    return rules
