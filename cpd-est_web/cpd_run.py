"""One analysis run without a GUI (mirrors the desktop pipeline)."""
import math
import numpy as np
import cpd_engine as e


def auto_betas(flat, zt_a, zt_b, z0_a, z0_b):
    """Per-window beta, same range rules as the desktop 'Auto-beta' option."""
    betas = []
    for s in flat:
        w, lp = s['wavenumber'], s['log_power']
        nw = len(w)
        zt = sorted((zt_a / max(nw, 1), zt_b / max(nw, 1)))
        z0 = sorted((z0_a / max(nw, 1), z0_b / max(nw, 1)))
        if round(nw * (zt[1] - zt[0])) < 5 or zt[1] - zt[0] < 0.15:
            c = sum(zt) / 2.0
            zt = [max(0.05, c - 0.20), min(0.95, c + 0.20)]
        if round(nw * (z0[1] - z0[0])) < 5 or z0[1] - z0[0] < 0.15:
            c = sum(z0) / 2.0
            z0 = [max(0.02, c - 0.15), min(0.50, c + 0.15)]
        if zt[0] >= zt[1]:
            zt = [max(0.05, zt[0] - 0.10), min(0.95, zt[0] + 0.10)]
        if z0[0] >= z0[1]:
            z0 = [max(0.02, z0[0] - 0.10), min(0.50, z0[0] + 0.10)]
        betas.append(e.optimize_beta_cpd_est(w, lp, zt_range=tuple(zt), z0_range=tuple(z0))[0])
    return np.array(betas)


def run(path, region=None, void=None, max_void=0.5, buffer_km=None,
        beta=3.0, altitude=4.0, methods=('WFT', 'CWT'), auto_beta=True):
    full, _ = e.read_input(path)
    data = src = full
    if region is not None:
        src = region.clip(full, buffer_km)
        data = region.clip(full, strict=True)
    lon0 = round((data[:, 0].min() + data[:, 0].max()) / 2.0, 4)
    lat0 = round((data[:, 1].min() + data[:, 1].max()) / 2.0, 4)
    dx, dy = e.estimate_grid_spacing(data, lon0, lat0)
    ext = e.project_data(src, np.median(src[:, 0]), np.median(src[:, 1]))
    p = e.auto_params(int(np.ptp(ext[:, 0]) / dx) + 1, int(np.ptp(ext[:, 1]) / dy) + 1, dx, dy)
    proj = e.project_data(src, lon0, lat0)
    nx, ny = np.ptp(proj[:, 0]) * 1.1 / dx, np.ptp(proj[:, 1]) * 1.1 / dy
    if nx * ny > 600_000:
        raise ValueError('Area too large for the web version. Select a smaller region.')
    grid, x0, x1, y0, y1 = e.grid_data(proj[:, :2], proj[:, 2], dx, dy)
    out = {}
    for m in methods:
        if m == 'WFT':
            ws, dw, wm = p['wft_winsize'], p['wft_dw'], p['wft_wmax']
            spec, coords, _, _ = e.wft_spectrum(grid, x0, x1, y0, y1, ws, p['wft_step'], dw, wm,
                                                taper=e.WFT_TAPER)
            zt_a, zt_b = p['wft_zt_kmin'], p['wft_zt_kmax']
            z0_a, z0_b = p['wft_z0_kmin'], p['wft_z0_kmax']
            lines, half_km = int(wm / dw) + 1, ws * dx / 2.0
        else:
            wvn0, voice = p['cwt_wvn0'], p['cwt_voice']
            spec, coords, _, _ = e.cwt_spectrum(grid, x0, x1, y0, y1, wvn0, voice, p['cwt_dist'])
            lines = len(spec[0][0]['wavenumber'])
            bands = tuple(
                (2 * math.pi * (p[f'wft_{z}_kmin'] - 0.5) * p['wft_dw'],
                 2 * math.pi * (p[f'wft_{z}_kmax'] - 0.5) * p['wft_dw']) for z in ('z0', 'zt'))
            zt_a, zt_b, z0_a, z0_b, _ = e.cwt_resolve_ranges(
                p['cwt_zt_kmin'], p['cwt_zt_kmax'], p['cwt_z0_kmin'], p['cwt_z0_kmax'],
                lines, grid.shape[1], grid.shape[0], dx, dy, voice, bands)
            k_lo = 2 * math.pi * float(spec[0][0]['wavenumber'][max(0, min(z0_a, zt_a) - 1)])
            half_km = e.cwt_footprint_halfwidth_km(k_lo, wvn0)
        flat = [s for row in spec for s in row]
        buf = max(dx, dy)
        ok = ((coords[:, 0] >= proj[:, 0].min() - buf) & (coords[:, 0] <= proj[:, 0].max() + buf) &
              (coords[:, 1] >= proj[:, 1].min() - buf) & (coords[:, 1] <= proj[:, 1].max() + buf))
        idx = np.flatnonzero(ok)
        lonlat = e.inverse_project(coords[idx], lon0, lat0)
        keep = np.ones(len(idx), bool)
        if region is not None:
            keep &= region.contains(lonlat)
        vf = np.zeros(len(idx))
        if void is not None and len(idx):
            vf = e.user_void_fraction(lonlat, half_km, void)
            keep &= ~void.contains(lonlat) & (vf <= max_void)
        idx, lonlat, vf = idx[keep], lonlat[keep], vf[keep]
        if not len(idx):
            raise ValueError(f'{m}: no usable window. Use a larger area or buffer.')
        used = [flat[i] for i in idx]
        b_zt = b_z0 = None
        if auto_beta:
            b_zt = b_z0 = auto_betas(used, zt_a, zt_b, z0_a, z0_b)
            if m == 'CWT':  # as on the desktop, CWT Z0 keeps the fixed beta
                b_z0 = np.full_like(b_zt, beta)
        zt, ztu, z0, z0u, zb, zbu, *_ = e.calc_depth_from_spectra(
            [[s] for s in used], coords[idx], beta, lines, zt_a, zt_b, z0_a, z0_b, altitude,
            B_array=b_zt, B_array_z0=b_z0)
        zb = np.where(zb > 0, zb, np.nan)  # failed fits are blank, not zero
        out[m] = np.column_stack([lonlat, zt, ztu, z0, z0u, zb, zbu, vf])
    return out


HEADER = 'Lon,Lat,Zt_km,Zt_unc,Z0_km,Z0_unc,Zb_km,Zb_unc,void_fraction'
