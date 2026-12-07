"""Per-clip differentiable peaking-EQ experiment for the existing PA1 DSP chain."""
import numpy as np
import torch
from scipy.optimize import least_squares
from scipy.signal import sosfilt, sosfreqz, welch

CAP_DB = 18.0
BANDS = 10
INITIAL_EVALUATIONS = 20
REFINE_EVALUATIONS = 24


def response_db(parameters, frequencies, rate):
    centers, q, gain, level = parameters
    angle = 2 * torch.pi * centers / rate
    a = torch.exp(gain * (np.log(10) / 20))
    alpha = torch.sin(angle) / (2 * q)
    w = 2 * torch.pi * frequencies / rate
    real = 2 * (torch.cos(w)[None, :] - torch.cos(angle)[:, None])
    imaginary = 2 * alpha[:, None] * torch.sin(w)[None, :]
    top = real.square() + (a[:, None] * imaginary).square()
    bottom = real.square() + (imaginary / a[:, None]).square()
    return level + (10 / np.log(10)) * (torch.log(top) - torch.log(bottom)).sum(dim=0)


def design(x, target, rate):
    """Return fixed and adaptive filters with an equal two-stage fit budget."""
    f, powers = welch(np.concatenate((x, target), axis=1), fs=rate,
                     nperseg=min(8192, len(x)), axis=0)
    grid = np.geomspace(30, 18000, 180)
    a, b = (np.interp(grid, f, part.mean(axis=1)) for part in np.split(powers, 2, axis=1))
    weights = torch.from_numpy(np.sqrt(a / (a + max(a.max() * 1e-6, 1e-20))))
    desired = torch.from_numpy(np.clip(10*np.log10((b+1e-20)/(a+1e-20)), -CAP_DB, CAP_DB))
    frequencies = torch.from_numpy(grid)
    centers = torch.linspace(np.log(40), np.log(16000), BANDS, dtype=torch.float64)
    q0 = float(0.5 / (1 - np.exp(float(centers[-2] - centers[-1]))))

    def parameters(p, adaptive):
        offset = p[BANDS+1:2*BANDS+1] if adaptive else 0
        q = p[2*BANDS+1:].exp() if adaptive else torch.full_like(centers, q0)
        return (centers + offset).exp(), q, p[:BANDS], p[BANDS]

    def solve(start, adaptive, budget):
        extent = float(centers[1] - centers[0]) * 0.45
        lower = [-9.] * (BANDS + 1)
        upper = [9.] * (BANDS + 1)
        if adaptive:
            lower += [-extent] * BANDS + [np.log(.4)] * BANDS
            upper += [extent] * BANDS + [np.log(4.)] * BANDS

        def residual(p):
            curve = response_db(parameters(p, adaptive), frequencies, rate)
            return torch.cat((weights*(curve-desired), 10*(curve.abs()-CAP_DB).clamp_min(0)))

        derivative = torch.func.jacfwd(residual)
        result = least_squares(lambda p: residual(torch.from_numpy(p)).numpy(), start,
                               jac=lambda p: derivative(torch.from_numpy(p)).numpy(),
                               bounds=(lower, upper), max_nfev=budget)
        return result

    init = solve(np.zeros(BANDS+1), False, INITIAL_EVALUATIONS)
    fixed = solve(init.x, False, REFINE_EVALUATIONS)
    start = np.r_[init.x, np.zeros(BANDS), np.full(BANDS, np.log(q0))]
    free = solve(start, True, REFINE_EVALUATIONS)
    return {
        name: (parameters(torch.from_numpy(result.x), adaptive), float(result.cost), init.nfev + result.nfev)
        for name, result, adaptive in (("P1", fixed, False), ("P2", free, True))
    }


def render(x, parameters, rate):
    centers, q, gains, level = (p.numpy() for p in parameters)
    w = 2 * np.pi * centers / rate
    alpha = np.sin(w) / (2 * q)
    dense = np.union1d(np.linspace(0, rate/2, 16385), np.geomspace(10, rate/2, 8192))
    scale = 1.0
    for _ in range(32):
        a = 10**(gains * scale / 20)
        a0 = 1 + alpha / a
        middle = -2*np.cos(w)/a0
        sos = np.column_stack(((1+alpha*a)/a0, middle, (1-alpha*a)/a0,
                               np.ones_like(a0), middle, (1-alpha/a)/a0))
        _, h = sosfreqz(sos, worN=dense, fs=rate)
        curve = level*scale + 20*np.log10(abs(h))
        peak = float(np.max(np.abs(curve)))
        if peak <= CAP_DB:
            break
        scale *= 0.98 * CAP_DB / peak
    else:
        raise ValueError("Could not enforce full cascade gain limit")
    max_pole = max(float(abs(np.roots(section[3:])).max()) for section in sos)
    assert max_pole < 1
    y = sosfilt(sos, x, axis=0) * 10**(level * scale / 20)
    assert np.isfinite(y).all()
    return y.astype(np.float32), {
        "center_hz": centers.tolist(), "q": q.tolist(), "gain_db": (gains*scale).tolist(),
        "level_db": float(level*scale), "max_abs_response_db": peak, "max_pole": max_pole,
        "cap_scale": scale, "response_hz": dense[::64].tolist(), "response_db": curve[::64].tolist()
    }
