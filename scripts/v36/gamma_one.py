"""B2_gamma1 from the pinned v3 decoder; only its magnitude cap changes."""
import torch
import torch.nn.functional as F
from scripts.extension.v4_8_phase_utility import upsample_gate_to_stft
from scripts.extension.v4_models import istft_ms, ms_to_lr
from scripts.extension.v5_core import V5BlindRouteNet, extract_standalone_blind_features


class GammaOneV5(V5BlindRouteNet):
    @torch.amp.autocast("cuda", enabled=False)
    def _decode_blind_route(
        self,
        h: torch.Tensor,
        z_x: torch.Tensor,
        z_s: torch.Tensor,
        x_in: torch.Tensor,
        s_in: torch.Tensor,
        raw_stats: torch.Tensor,
    ) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
        n_samples = x_in.shape[-1]
        dec = self.decoder
        bsz, n_frames, _, _ = h.shape
        hs = dec.shared_mlp(h.float())
        z_x_c = z_x.to(torch.complex64)
        z_s_c = z_s.to(torch.complex64)

        dw0_list, g_m_list, g_s_list, r_m_list, r_s_list = [], [], [], [], []
        for b_idx, (s_b, e_b) in enumerate(dec.band_slices):
            w_b = e_b - s_b
            out_b = dec.per_bin_heads[b_idx](hs[:, :, b_idx, :])
            dw0_b = 2.0 * torch.tanh(out_b[:, :, : 8 * w_b]).reshape(bsz, n_frames, w_b, 8)
            g_raw = out_b[:, :, 8 * w_b : 10 * w_b].reshape(bsz, n_frames, w_b, 2)
            g_b = torch.sigmoid(g_raw + dec.gate_bias_init)
            dw0_list.append(dw0_b)
            g_m_list.append(g_b[..., 0].transpose(1, 2))
            g_s_list.append(g_b[..., 1].transpose(1, 2))

            r_raw = 2.0 * torch.tanh(out_b[:, :, 10 * w_b : 14 * w_b]).reshape(bsz, n_frames, w_b, 4)
            zx_b = z_x_c[:, :, s_b:e_b, :]
            zs_b = z_s_c[:, :, s_b:e_b, :]
            band_rms = torch.sqrt(
                torch.maximum(
                    zx_b.abs().square().mean(dim=(1, 2), keepdim=True),
                    zs_b.abs().square().mean(dim=(1, 2), keepdim=True),
                )
                + 1e-6
            )
            r_m_b = torch.complex(r_raw[..., 0].transpose(1, 2), r_raw[..., 1].transpose(1, 2)) * band_rms.squeeze(1)
            r_s_b = torch.complex(r_raw[..., 2].transpose(1, 2), r_raw[..., 3].transpose(1, 2)) * band_rms.squeeze(1)
            r_m_list.append(r_m_b)
            r_s_list.append(r_s_b)

        dw0 = torch.cat(dw0_list, dim=2)
        g_ms = torch.stack([torch.cat(g_m_list, dim=1), torch.cat(g_s_list, dim=1)], dim=1)
        r_ms = torch.stack([torch.cat(r_m_list, dim=1), torch.cat(r_s_list, dim=1)], dim=1)

        f_w = z_x_c + dec._apply_2x2_complex(dw0, z_x_c)
        mf_raw = 2.0 * torch.tanh(dec.mf_head(hs))
        mf_sub = mf_raw.reshape(bsz, n_frames, 96, dec.n_taps_other, 8)
        dwk_bins = mf_sub[:, :, dec.subband_map, :, :]
        for tap_idx, k_off in enumerate(dec.mf_offsets):
            if abs(k_off) >= n_frames:
                continue
            if k_off < 0:
                pad_l = -k_off
                z_shifted = F.pad(z_x_c[..., : n_frames - pad_l], (pad_l, 0))
            else:
                pad_r = k_off
                z_shifted = F.pad(z_x_c[..., pad_r:], (0, pad_r))
            f_w = f_w + dec._apply_2x2_complex(dwk_bins[:, :, :, tap_idx, :], z_shifted)

        with torch.no_grad():
            rms_x_raw = torch.exp(raw_stats[:, 0].float())
            feats = extract_standalone_blind_features(x_in.float(), s_in.float(), z_x_c, z_s_c, rms_x_raw=rms_x_raw)
            self.utility_net.eval()
            if self.use_iter_gamma:
                u_logits, g_logits = self.utility_net.forward_dual(feats)
                u_wb = torch.sigmoid(u_logits)
                g_delta_wb = 2.0 * torch.sigmoid(g_logits) - 1.0
                g_delta_tf = upsample_gate_to_stft(g_delta_wb, n_frames=n_frames, band_map_4=self.band_map_4)
            else:
                u_wb = torch.sigmoid(self.utility_net(feats))
                g_delta_tf = None
            u_loc = upsample_gate_to_stft(u_wb, n_frames=n_frames, band_map_4=self.band_map_4)
            dz_span = max(self.u_deadzone_hi - self.u_deadzone_lo, 1e-4)
            u_eff = torch.clamp((u_loc - self.u_deadzone_lo) / dz_span, 0.0, 1.0)

        mag_p = torch.sqrt(f_w.real**2 + f_w.imag**2 + 1e-12)
        mag_s = torch.sqrt(z_s_c.real**2 + z_s_c.imag**2 + 1e-12)
        u_p = f_w / mag_p
        u_s = z_s_c / mag_s

        if self.use_iter_gamma:
            base_logits = self.gamma_band_logits[dec.band_map][None, None, :, None]
            gamma_bins = 0.90 * torch.sigmoid(base_logits + self.gamma_cond_scale * g_delta_tf)
        else:
            gamma_band = 0.90 * torch.sigmoid(self.gamma_band_logits)
            gamma_bins = gamma_band[dec.band_map][None, None, :, None]
        gamma_bins = torch.ones_like(gamma_bins)
        gm_eff = g_ms + u_eff * gamma_bins * (1.0 - g_ms)
        gp = u_eff
        rg = 1.0 - u_eff

        mag_fused = (1.0 - gm_eff) * mag_p + gm_eff * mag_s
        u_mix = (1.0 - gp) * u_p + gp * u_s
        u_norm = torch.sqrt(u_mix.real**2 + u_mix.imag**2 + 1e-6)
        z_hat = mag_fused * (u_mix / u_norm) + dec.residual_scale * rg * r_ms
        y_hat = ms_to_lr(istft_ms(z_hat, length=n_samples, n_fft=self.n_fft, hop=self.hop))

        diag = {
            "g_mean_M": g_ms[:, 0].mean(),
            "g_mean_S": g_ms[:, 1].mean(),
            "gm_eff_mean": gm_eff.mean().detach(),
            "u_loc_mean": u_loc.mean().detach(),
            "u_eff_mean": u_eff.mean().detach(),
            "gamma_mean": gamma_bins.mean().detach(),
            "dw0_rms": torch.sqrt(torch.mean(dw0**2) + 1e-12),
            "dwk_rms": torch.sqrt(torch.mean(dwk_bins**2) + 1e-12),
            "res_rms": torch.sqrt(torch.mean(r_ms.abs() ** 2) + 1e-12).detach(),
            "u_eff_clip": u_eff.mean(dim=(1, 2, 3)).detach(),
            "u_eff_tf": u_eff.detach(),
        }
        if self.use_iter_gamma:
            diag["gamma_cond_scale"] = self.gamma_cond_scale.detach()
        return y_hat, diag
