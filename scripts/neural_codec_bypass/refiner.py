"""Matched-budget stereo STFT refiner and CPU/GPU smoke benchmark."""
import argparse
import json
import time
from pathlib import Path

import torch
from torch import nn

FFT = 2048
HOP = 512
RATE = 44100


def stft(x, fft=FFT):
    return torch.stft(x.flatten(0,1), fft, fft//4, window=torch.hann_window(fft,device=x.device),
                      return_complex=True).unflatten(0, x.shape[:2])


def inverse(z, length):
    return torch.istft(z.flatten(0,1), FFT, HOP, window=torch.hann_window(FFT,device=z.device),
                       length=length).unflatten(0,z.shape[:2])


class Refiner(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Conv2d(8,8,1),nn.SiLU(),
                                 nn.Conv2d(8,8,(3,9),padding=(1,4),groups=8),nn.SiLU(),
                                 nn.Conv2d(8,4,1))

    def forward(self, x, s, arm, *, xs_anchor="input"):
        base = s if arm == "S" else x
        if arm == "XS" and xs_anchor == "sonicmaster":
            base = s
        a = stft(x) if arm != "S" else None
        b = stft(s) if arm != "X" else None
        reference = b if arm == "S" else a
        a = torch.zeros_like(reference) if a is None else a
        b = torch.zeros_like(reference) if b is None else b
        inp = torch.cat((a.real,a.imag,b.real,b.imag),dim=1)/16
        out = self.net(inp)*16
        return base + inverse(torch.complex(out[:,:2],out[:,2:]),base.shape[-1])


def loss(y, pred):
    spectrum = [torch.nn.functional.l1_loss(stft(y,n).abs().log1p(),stft(pred,n).abs().log1p())
                for n in (512,1024,2048,4096)]
    return sum(spectrum)/len(spectrum) + .2*(y-pred).abs().mean()


def smoke(dest, device):
    torch.manual_seed(20261120)
    torch.set_num_threads(4)
    model = Refiner().to(device)
    x = torch.randn(1,2,4*RATE,device=device)*.12
    s = .9*x.roll(1,dims=-1)
    y = .95*x
    for case in [x, torch.zeros_like(x), -x, x[:,:1].expand(-1,2,-1).contiguous(),
                 x.clamp(-.08,.08), x[...,:-347]]:
        rec = inverse(stft(case), case.shape[-1])
        assert (rec-case).norm()/case.norm().clamp_min(1e-8) < 1e-5
    with torch.no_grad():
        assert torch.equal(model(x,s,"X"),model(x,torch.zeros_like(s),"X"))
        assert torch.equal(model(x,s,"S"),model(torch.zeros_like(x),s,"S"))
        assert torch.isfinite(model(x*0,s*0,"XS")).all()
        long = x.repeat(1,1,8)[...,:30*RATE]
        assert model(long,long,"XS").shape == long.shape
    opt = torch.optim.AdamW(model.parameters(),lr=1e-3)
    times = {}
    for arm in ("X","S","XS"):
        start = time.perf_counter()
        for _ in range(3):
            opt.zero_grad(set_to_none=True)
            value = loss(y,model(x,s,arm))
            value.backward()
            assert all(torch.isfinite(p.grad).all() for p in model.parameters())
            opt.step()
        if device == "cuda":
            torch.cuda.synchronize()
        times[arm] = (time.perf_counter()-start)/3
    data = dict(status="smoke_pass",device=device,torch=torch.__version__,parameters=sum(p.numel() for p in model.parameters()),
                seconds_per_batch_1=times,estimated_hours_for_three_arms_2000_updates_batch_8=sum(times.values())*16000/3600)
    Path(dest).write_text(json.dumps(data,indent=2),encoding="utf8")
    print(json.dumps(data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output")
    smoke(parser.parse_args().output, "cuda" if torch.cuda.is_available() else "cpu")
