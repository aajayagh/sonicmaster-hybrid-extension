"""Matched-capacity global radar for B5 with one score for a complete inference clip."""

from contextvars import ContextVar

import torch

from scripts.extension.v4_models import compute_track_norm, lr_to_ms, stft_ms
from scripts.extension.v5_core import (
    StandaloneBlindUtilityNet,
    V5BlindRouteNet,
    extract_standalone_blind_features,
)

_track_logit = ContextVar("v5_b5_track_logit", default=None)


class GlobalUtilityNet(StandaloneBlindUtilityNet):
    def pooled(self, features):
        hidden = self._encode_trunk(features)
        return self.out_proj(hidden.mean(dim=(1, 2), keepdim=True)).squeeze(-1)

    def forward(self, features):
        scoped = _track_logit.get()
        value = (
            scoped[1]
            if scoped is not None and scoped[0] is self
            else self.pooled(features)
        )
        return value.expand(*features.shape[:3])


class GlobalRouteNet(V5BlindRouteNet):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.utility_net = GlobalUtilityNet().requires_grad_(False).eval()

    def forward_track(self, x, s=None, **kwargs):
        if s is None:
            raise ValueError("B5 requires the same teacher signal as local v3")
        with torch.no_grad():
            xn, sn, _, stats = compute_track_norm(x, s)
            zx = stft_ms(lr_to_ms(xn), n_fft=self.n_fft, hop=self.hop)
            zs = stft_ms(lr_to_ms(sn), n_fft=self.n_fft, hop=self.hop)
            features = extract_standalone_blind_features(
                xn, sn, zx, zs, rms_x_raw=stats[:, 0].exp()
            )
            self.utility_net.eval()
            global_logit = self.utility_net.pooled(features)
        token = _track_logit.set((self.utility_net, global_logit))
        try:
            return super().forward_track(x, s, **kwargs)
        finally:
            _track_logit.reset(token)
