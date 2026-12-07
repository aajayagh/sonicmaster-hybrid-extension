"""Compare a fixed blend with learned STFT blending and residual correction."""
import statistics

import torch
from torch import nn

from cache_diagnostic import load_fold
from prepare import write
from refiner import inverse, loss, stft


class Blend(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(8, 8, 1), nn.SiLU(),
            nn.Conv2d(8, 8, (3, 9), padding=(1, 4), groups=8), nn.SiLU(),
            nn.Conv2d(8, 5, 1),
        )
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self, x, s, correction):
        a, b = stft(x), stft(s)
        observation = torch.cat((a.real, a.imag, b.real, b.imag), dim=1) / 16
        features = self.net(observation)
        weight = features[:, :1].sigmoid()
        mixed = (1 - weight) * a + weight * b
        if correction:
            mixed = mixed + 16 * torch.complex(features[:, 1:3], features[:, 3:5])
        return inverse(mixed, x.shape[-1]), weight


def evaluate(validation, model=None, correction=False):
    with torch.no_grad():
        scores, weights = [], []
        for x, s, clean in validation:
            if model is None:
                estimate = (x + s) / 2
            else:
                estimate, weight = model(x, s, correction)
                energy = (stft(x).abs().square() + stft(s).abs().square()).sum(dim=1, keepdim=True)
                weights.append(float((weight * energy).sum() / energy.sum().clamp_min(1e-12)))
            scores.append(float(loss(clean, estimate)))
    result = {"mean_loss": statistics.mean(scores), "crop_losses": scores}
    if weights:
        result["mean_sonicmaster_weight_energy_weighted"] = statistics.mean(weights)
    return result


def run():
    folds = []
    for index in range(3):
        seed, steps, length, earlier, held, fit, validation, crops = load_fold(index)
        result = {
            "held": held["id"], "fit": [row["id"] for row in earlier],
            "seed": seed, "steps": steps, "crop_frames": length,
            "fixed_blend": evaluate(validation),
        }
        for name, correction in (("learned_blend", False), ("blend_and_correction", True)):
            torch.manual_seed(seed)
            model = Blend()
            x, s, _ = validation[0]
            with torch.no_grad():
                initial, weight = model(x, s, correction)
                assert torch.equal(weight, torch.full_like(weight, 0.5))
                torch.testing.assert_close(initial, (x+s)/2, atol=1e-6, rtol=1e-5)
            optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
            for source, offset in crops:
                x, s, clean = [wave[..., offset:offset+length] for wave in fit[source]]
                optimizer.zero_grad(set_to_none=True)
                estimate, _ = model(x, s, correction)
                value = loss(clean, estimate)
                assert torch.isfinite(value)
                value.backward()
                optimizer.step()
            result[name] = evaluate(validation, model, correction)
        folds.append(result)
        print(result["held"], [round(result[k]["mean_loss"], 6) for k in
              ("fixed_blend", "learned_blend", "blend_and_correction")], flush=True)
    write("blend_diagnostic.json", folds)


if __name__ == "__main__":
    run()
