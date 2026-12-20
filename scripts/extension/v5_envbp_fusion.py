"""B0 with track-wide EnvA0 and BP1 built into inference. Inputs are aligned LR."""
from pathlib import Path
import argparse
import torch
import torch.nn.functional as F
from .v4_models import BAND_WIDTHS, compute_track_norm, lr_to_ms, stft_ms
from .v5_3_core import FrozenB0, audio, mix


def _ms(x):
    return stft_ms(lr_to_ms(x))


def _ratio(y, s):
    def rms(w):
        return (w.square().mean((-1, -2), keepdim=True) + 1e-12).sqrt()
    a, b = rms(y), rms(s)
    return torch.where((a > 1e-6) & (b > 1e-6), b / a, torch.ones_like(a))


def _power(z):
    p = z.abs().square().mean(-1)
    return torch.stack([x.sum(-1) for x in p.split(BAND_WIDTHS, -1)], -1).clamp_min(1e-20)


def _gain(z, ref, kappa):
    """Per M/S channel. Linear gain interpolated along a log-frequency axis."""
    gains = (_power(ref) / _power(z)).pow(kappa / 2).clamp(10**(-.3), 10**.3)
    widths = z.real.new_tensor(BAND_WIDTHS, dtype=torch.float64)
    centers = (widths.cumsum(0) - (widths + 1) / 2).log()
    freq = torch.arange(z.size(-2), device=z.device, dtype=torch.float64).clamp_min(1).log()
    right = torch.searchsorted(centers, freq).clamp(1, len(centers)-1)
    left = right - 1
    frac = ((freq-centers[left]) / (centers[right]-centers[left])).clamp(0, 1)
    interp = torch.lerp(gains[..., left].double(), gains[..., right].double(), frac)
    return interp.to(z.real.dtype).unsqueeze(-1)


def _gate(s):
    # BP1 depends on absolute dBFS of the original teacher, never its normalized spectrum.
    e = F.avg_pool1d(s.square().mean(1, keepdim=True), 2048, 512, 1024)
    t = ((10 * torch.log10(e + 1e-12) + 70) / 20).clamp(0, 1)
    return t.square() * (3 - 2*t)


def _blocks(n, size, hop):
    if n <= size:
        return [0], 0, n
    stop = n + 2*hop - size
    starts = list(range(0, stop + 1, hop))
    if starts[-1] != stop:
        starts.append(stop)
    return starts, hop, size


class EnvBP1Fusion(FrozenB0):
    """Load with EnvBP1Fusion.load(device). No extra trainable parameters.

    matched: gain on the consistent spectrum, sample BP1 at final synthesis.
    decoder: track gain on decoder spectra, BP1 on overlap-add weights.
    """
    @torch.inference_mode()
    def forward_track(self, x, s=None, chunk_sec=8., overlap_ratio=.5, sr=44100,
                      force_identity=False, *, mode='matched', kappa=.5, bp1=True):
        if force_identity:
            return x, {}
        if mode not in ('matched','decoder') or not 0 <= kappa <= 1:
            raise ValueError('Expected matched or decoder, 0 <= kappa <= 1')
        if (s is None or x.ndim != 3 or x.shape != s.shape or x.shape[:2] != (1,2)
                or x.device != s.device or sr != 44100 or x.size(-1) <= 1024):
            raise ValueError('Expected one aligned pair [1,2,N], N > 1024 at 44.1 kHz')
        if not (torch.isfinite(x).all() and torch.isfinite(s).all()):
            raise ValueError('Non-finite audio')
        if self.training or self.infer_gamma_override != 1.:
            raise ValueError('Use the frozen B0 inference checkpoint with gamma=1')
        size = round(chunk_sec * sr)
        if size <= 1024 or not 0 < overlap_ratio < 1:
            raise ValueError('Invalid window or overlap')
        hop = max(1, round(size * (1-overlap_ratio)))
        if hop >= size:
            raise ValueError('Overlap must cover at least one sample')
        x,s = x.float(),s.float()
        y,diag = super().forward_track(x,s,chunk_sec,overlap_ratio,sr)
        z = _ms(y)
        gain = _gain(z, _ms(s), kappa)
        q = _gate(s)
        if not bp1:
            q = torch.ones_like(q)
        sample = F.interpolate(q, size=s.size(-1), mode='linear', align_corners=False)
        if mode == 'matched':
            wet = audio(z * gain, s.size(-1)) if kappa else y
            wet = (wet * _ratio(wet,s)).clamp(-1,1)
            result = sample * wet + (1-sample) * s
        else:
            result = self._decoder_fusion(x,s,size,hop,gain,sample)
        diag.update(protected=float((1-sample).mean()), gain_min=float(gain.min()),
                    gain_max=float(gain.max()))
        return result.clamp(-1,1),diag

    def _decoder_fusion(self,x,s,size,hop,gain,sample):
        # Recompute chunks rather than caching an entire song of complex spectra.
        # Q and G come from the full track and are shared across overlapping chunks.
        n = x.size(-1)
        starts,pad,size = _blocks(n,size,hop)
        xn,sn,scale,stats = compute_track_norm(x,s)
        def extend(w):
            return F.pad(w,(pad,pad),mode='reflect') if pad else w
        xp,sp = extend(xn),extend(sn)
        window = torch.hann_window(size,device=x.device) if pad else x.new_ones(size)
        total = x.new_zeros(n+2*pad)
        gate = extend(sample)
        acc = x.new_zeros(2,2,n+2*pad)
        for start in starts:
            sl = slice(start,start+size)
            b = self.parts(xp[...,sl],sp[...,sl],stats)
            wet = gain * mix(b,b.u,b.u)
            # Weight each synthesis sample, not the STFT frame center. The first
            # accumulator gives the same global RMS even when BP1 is active.
            wave = audio(wet,size)
            acc[:1,...,sl] += wave*window
            acc[1:,...,sl] += wave*(window*gate[...,sl])
            total[sl] += window
        rendered = acc[...,pad:pad+n]/total[pad:pad+n].clamp_min(1e-6)*scale
        full,active = rendered.split(1)
        # q*clamp(v,-1,1) == clamp(q*v,-q,q). Teacher bypass stays unscaled.
        limited = torch.clamp(active*_ratio(full,s), min=-sample, max=sample)
        return limited + (1-sample)*s


def main():
    import soundfile as sf
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input',type=Path)
    ap.add_argument('teacher',type=Path,help='SonicMaster, already aligned to input')
    ap.add_argument('output',type=Path)
    ap.add_argument('--mode',choices=['matched','decoder'],default='matched')
    ap.add_argument('--device',default='cuda' if torch.cuda.is_available() else 'cpu')
    args=ap.parse_args()
    def read(path):
        v,sr=sf.read(path,dtype='float32',always_2d=True)
        if sr!=44100 or v.shape[1]!=2:
            raise ValueError('Expected stereo at 44100 Hz')
        return torch.from_numpy(v.T.copy())[None].to(args.device)
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.output.suffix.lower() not in ('.wav','.flac'):
        ap.error('Choose WAV or FLAC')
    net=EnvBP1Fusion.load(args.device)
    y,info=net.forward_track(read(args.input),read(args.teacher),mode=args.mode)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    sf.write(args.output,y[0].T.cpu().numpy(),44100,subtype='PCM_24')
    print(args.mode,info)


if __name__=='__main__':
    main()
