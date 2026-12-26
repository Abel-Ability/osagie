"""Headless CPD-EST pipeline shared by the Streamlit web interface."""
import math
import os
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


def save_uploads(files, folder, stem):
    """Save uploads under a fixed name; never trust the user's file name."""
    paths = {}
    for f in files:
        ext = os.path.splitext(f.name)[1].lower()
        paths[ext] = os.path.join(folder, stem + ext)
        with open(paths[ext], 'wb') as out:
            out.write(f.getbuffer())
    return paths


def shape_path(files, folder, stem):
    """Return the .shp or .gmt path from a set of shapefile uploads."""
    if not files:
        return None
    paths = save_uploads(files, folder, stem)
    return paths.get('.shp') or paths.get('.gmt')


def load_data(path):
    """Read any supported magnetic data file -> (data[N,3], col_names)."""
    return e.read_input(path)


def make_region(mode, box=None, area_files=None, folder=None):
    """Build an analysis Region from the selected mode."""
    if mode == 'Lon/lat range':
        if None in (box or []):
            raise ValueError('Enter all four lon/lat bounds.')
        return e.Region.from_box(*box)
    if mode == 'Shapefile':
        path = shape_path(area_files, folder, 'area')
        if not path:
            raise ValueError('Upload a .shp (with companions) or .gmt file.')
        return e.Region.from_file(path)
    return None


def prepare_grid(full, region=None, grid_method='mincurv', dx=2.8, dy=2.8,
                 lon0=0.0, lat0=0.0, tension=0.35, interp=None, max_void=0.5,
                 void=None, buffer_km=None):
    """Project and grid data, mirroring _grid_now() in the desktop app."""
    if full is None or len(full) == 0:
        raise ValueError('Load a data file first.')
    if dx <= 0 or dy <= 0:
        raise ValueError('Set grid spacing (dx, dy) to a positive value.')
    src = region.clip(full, buffer_km) if region is not None else full
    proj = e.project_data(src, lon0, lat0)
    kw = {}
    if grid_method == 'gmt':
        kw = {'tension': tension, 'interp': interp}
    grid, gxmin, gxmax, gymin, gymax = e.grid_data(
        proj[:, :2], proj[:, 2], dx, dy, method=grid_method, **kw)
    return {
        'full': full, 'src': src, 'proj': proj, 'grid': grid,
        'extents': (gxmin, gxmax, gymin, gymax),
        'lon0': lon0, 'lat0': lat0, 'dx': dx, 'dy': dy,
        'grid_method': grid_method, 'tension': tension, 'interp': interp,
        'region': region, 'void': void, 'max_void': max_void,
    }


def _data_bounds(proj, dx, dy):
    buf = max(dx, dy)
    return (proj[:, 0].min() - buf, proj[:, 0].max() + buf,
            proj[:, 1].min() - buf, proj[:, 1].max() + buf)


def _allowed_windows(ctx, lonlat, half_km):
    """Region / void / void-fraction mask for window centers."""
    region, void = ctx['region'], ctx['void']
    keep = np.ones(len(lonlat), bool)
    if region is not None and len(lonlat):
        keep &= region.contains(lonlat)
    if void is not None and len(lonlat):
        vf = e.user_void_fraction(lonlat, half_km, void)
        keep &= ~void.contains(lonlat) & (vf <= ctx['max_void'])
    return keep


def _spectrum(ctx, meth, p, log):
    """Compute the spectrum and fit ranges for one method."""
    grid, (gxmin, gxmax, gymin, gymax) = ctx['grid'], ctx['extents']
    dx, dy = ctx['dx'], ctx['dy']
    if meth == 'WFT':
        ws, st, dw, wm = (p['wft_winsize'], p['wft_step'], p['wft_dw'], p['wft_wmax'])
        spec, coords, _, _ = e.wft_spectrum(grid, gxmin, gxmax, gymin, gymax,
                                             ws, st, dw, wm, taper=e.WFT_TAPER)
        lines = int(wm / dw) + 1
        zt_kmin, zt_kmax = p['wft_zt_kmin'], p['wft_zt_kmax']
        z0_kmin, z0_kmax = p['wft_z0_kmin'], p['wft_z0_kmax']
        half_km = ws * dx / 2.0 if ws > 0 else float('nan')
        note = ''
    else:
        ws, vo, di = p['cwt_wvn0'], p['cwt_voice'], p['cwt_dist']
        spec, coords, _, _ = e.cwt_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, vo, di)
        actual_ns = len(spec[0][0]['wavenumber']) if spec and spec[0] else 1
        lines = actual_ns
        w_dw = p['wft_dw']
        bands = None
        if w_dw and w_dw > 0:
            bands = tuple(
                (2 * math.pi * (p[f'wft_{z}_kmin'] - 0.5) * w_dw,
                 2 * math.pi * (p[f'wft_{z}_kmax'] - 0.5) * w_dw)
                for z in ('z0', 'zt'))
        zt_kmin, zt_kmax, z0_kmin, z0_kmax, note = e.cwt_resolve_ranges(
            p['cwt_zt_kmin'], p['cwt_zt_kmax'], p['cwt_z0_kmin'], p['cwt_z0_kmax'],
            actual_ns, grid.shape[1], grid.shape[0], dx, dy, vo, bands)
        kax = spec[0][0]['wavenumber']
        k_lo = 2 * math.pi * float(kax[max(0, min(z0_kmin, zt_kmin) - 1)])
        half_km = e.cwt_footprint_halfwidth_km(k_lo, ws)
        band_note = e.cwt_band_report(kax, zt_kmin, zt_kmax, z0_kmin, z0_kmax)
        if band_note:
            log.append(band_note)
    log.append(f'{meth} spectrum: {coords.shape[0]} windows, {lines} scale bins')
    return (spec, coords, lines, zt_kmin, zt_kmax, z0_kmin, z0_kmax, half_km, note)


def _edge_filter(ctx, spec, coords, half_km):
    """Flatten spectra and apply data-extent + region/void window filters."""
    proj, dx, dy = ctx['proj'], ctx['dx'], ctx['dy']
    x0, x1, y0, y1 = _data_bounds(proj, dx, dy)
    valid = ((coords[:, 0] >= x0) & (coords[:, 0] <= x1) &
             (coords[:, 1] >= y0) & (coords[:, 1] <= y1))
    if not valid.any():
        raise ValueError('No windows inside the data extent.')
    flat = [s for row in spec for s in row]
    spec_f = [[flat[i]] for i in np.flatnonzero(valid)]
    coords_f = coords[valid]
    lonlat = e.inverse_project(coords_f, ctx['lon0'], ctx['lat0'])
    keep = _allowed_windows(ctx, lonlat, half_km)
    spec_f = [s for s, k in zip(spec_f, keep) if k]
    coords_f, lonlat = coords_f[keep], lonlat[keep]
    if not len(coords_f):
        raise ValueError('No usable windows. Use a larger area or reduce the void threshold.')
    return spec_f, coords_f, lonlat


def run_method(ctx, meth, p, use_auto_b=False, force_fixed_beta=False, log=None):
    """Run one spectral method, returning the full desktop-style result dict."""
    log = log if log is not None else []
    log.append(f'--- {meth} ---')
    spec, coords, lines, zt_kmin, zt_kmax, z0_kmin, z0_kmax, half_km, note = _spectrum(ctx, meth, p, log)
    spec, coords, lonlat = _edge_filter(ctx, spec, coords, half_km)
    log.append(f'After edge/area filter: {len(coords)} windows')

    B = p['B'] if meth == 'WFT' else p['cwt_B']
    auto = use_auto_b and not force_fixed_beta
    if auto:
        used = [s[0] for s in spec]
        B_array = auto_betas(used, zt_kmin, zt_kmax, z0_kmin, z0_kmax)
        B_array_z0 = np.full_like(B_array, B) if meth == 'CWT' else B_array
        log.append(f'Auto-beta: {np.nanmin(B_array):.2f}..{np.nanmax(B_array):.2f}')
    else:
        B_array = B_array_z0 = None

    zt, ztu, z0, z0u, zb, zbu, zt_mf, zt_r2, z0_mf, z0_r2 = e.calc_depth_from_spectra(
        spec, coords, B, lines, zt_kmin, zt_kmax, z0_kmin, z0_kmax, p['altitude'],
        B_array=B_array, B_array_z0=B_array_z0)
    zb = np.where(zb > 0, zb, np.nan)

    vf = None
    if np.isfinite(half_km) and half_km > 0 and len(lonlat):
        try:
            vf = e.void_fraction_series(lonlat, half_km, lon0=ctx['lon0'])
        except Exception:
            vf = None

    with np.errstate(invalid='ignore'):
        good = zb[np.isfinite(zb) & (zb > 0)]
    if len(good):
        log.append(f'{meth} CPD: min={good.min():.2f} max={good.max():.2f} mean={good.mean():.2f} km')
    if note:
        log.append(note)

    return {
        'spectra': spec, 'coords': coords, 'lonlat': lonlat,
        'nr': len(coords), 'nc': 1,
        'zt': zt, 'ztu': ztu, 'z0': z0, 'z0u': z0u, 'zb': zb, 'zbu': zbu,
        'zt_misfit': zt_mf, 'zt_r2': zt_r2, 'z0_misfit': z0_mf, 'z0_r2': z0_r2,
        'lines': lines, 'zt_kmin': zt_kmin, 'zt_kmax': zt_kmax,
        'z0_kmin': z0_kmin, 'z0_kmax': z0_kmax,
        'B_used': B, 'B_array': B_array, 'B_array_z0': B_array_z0,
        'void_fraction': vf, 'void_halfwidth_km': half_km,
    }


def grid_derived_quantities(ctx, result, log=None):
    """Grid positive CPD values into a map, mirroring _grid_derived_quantities()."""
    log = log if log is not None else []
    zb = result['zb']
    lonlat = result['lonlat']
    ok = np.isfinite(zb) & (zb > 0)
    if not ok.any():
        return None
    pts = np.column_stack([result['coords'][ok], zb[ok]])
    kw = {}
    if ctx['grid_method'] == 'gmt':
        kw = {'tension': ctx['tension'], 'interp': ctx['interp']}
    try:
        grid, gxmin, gxmax, gymin, gymax = e.grid_data(
            pts[:, :2], pts[:, 2], ctx['dx'], ctx['dy'],
            method=ctx['grid_method'], **kw)
    except Exception as ex:
        log.append(f'CPD gridding failed: {ex}')
        return None
    if ctx['region'] is not None or ctx['void'] is not None:
        gx = np.linspace(gxmin, gxmax, grid.shape[1])
        gy = np.linspace(gymin, gymax, grid.shape[0])
        XX, YY = np.meshgrid(gx, gy)
        centers = e.inverse_project(np.column_stack([XX.ravel(), YY.ravel()]),
                                    ctx['lon0'], ctx['lat0'])
        mask = _allowed_windows(ctx, centers, 0.0).reshape(grid.shape)
        grid = np.where(mask, grid, np.nan)
    return (grid, gxmin, gxmax, gymin, gymax)


def extended_extent(ctx, grid_extents):
    """Convert projected extent corners to geographic lon/lat bounds."""
    gxmin, gxmax, gymin, gymax = grid_extents
    corners = e.inverse_project(np.array([[gxmin, gymin], [gxmax, gymax]]),
                                ctx['lon0'], ctx['lat0'])
    return corners[0, 0], corners[1, 0], corners[0, 1], corners[1, 1]


def beta_sweep(results, betas, altitude):
    """Mean/median CPD vs beta for each available method (no re-transform)."""
    out = {'betas': np.asarray(betas, float)}
    for meth, r in results.items():
        means, medians = [], []
        for bv in out['betas']:
            zb = e.calc_depth_from_spectra(
                r['spectra'], r['coords'], bv, r['lines'],
                r['zt_kmin'], r['zt_kmax'], r['z0_kmin'], r['z0_kmax'], altitude)[4]
            good = zb[np.isfinite(zb) & (zb > 0)]
            means.append(float(good.mean()) if len(good) else np.nan)
            medians.append(float(np.median(good)) if len(good) else np.nan)
        out[meth] = {'mean': np.array(means), 'median': np.array(medians)}
    return out


def beta_stability(results, bA, bB, altitude):
    """Window-by-window CPD at two beta values."""
    out = {}
    for meth, r in results.items():
        zbA = e.calc_depth_from_spectra(
            r['spectra'], r['coords'], bA, r['lines'],
            r['zt_kmin'], r['zt_kmax'], r['z0_kmin'], r['z0_kmax'], altitude)[4]
        zbB = e.calc_depth_from_spectra(
            r['spectra'], r['coords'], bB, r['lines'],
            r['zt_kmin'], r['zt_kmax'], r['z0_kmin'], r['z0_kmax'], altitude)[4]
        out[meth] = {'zbA': zbA, 'zbB': zbB, 'lonlat': r['lonlat']}
    return out


def taper_sensitivity(ctx, p, log=None):
    """Compare untapered vs tapered WFT CPD on the same grid/windows."""
    log = log if log is not None else []
    grid, (gxmin, gxmax, gymin, gymax) = ctx['grid'], ctx['extents']
    ws, st, dw, wm = p['wft_winsize'], p['wft_step'], p['wft_dw'], p['wft_wmax']
    lines = int(wm / dw) + 1
    u_spec, coords, _, _ = e.wft_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, st, dw, wm, taper=False)
    t_spec, _, _, _ = e.wft_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, st, dw, wm, taper=True)
    u_spec, coords, lonlat = _edge_filter(ctx, u_spec, coords, ws * ctx['dx'] / 2.0)
    t_spec, _, _ = _edge_filter(ctx, t_spec, coords, ws * ctx['dx'] / 2.0)
    kw = dict(B=p['B'], lines_per_spec=lines, zt_kmin=p['wft_zt_kmin'], zt_kmax=p['wft_zt_kmax'],
              z0_kmin=p['wft_z0_kmin'], z0_kmax=p['wft_z0_kmax'], altitude=p['altitude'])
    zb_u = e.calc_depth_from_spectra(u_spec, coords, **kw)[4]
    zb_t = e.calc_depth_from_spectra(t_spec, coords, **kw)[4]
    return {'lonlat': lonlat, 'zb_u': zb_u, 'zb_t': zb_t, 'delta': zb_t - zb_u}


def gradient_and_heatflow(zb, zbu, p):
    """Surface heat flow and gradient from CPD, with propagated uncertainty."""
    return e.gradient_qs_uncertainties(
        zb, zbu, p['mg_Ts'], p['mg_Tc'], p['mg_A'], p['mg_D'], p['mg_k'],
        altitude=p.get('altitude', 0.0))


HEADER = 'Lon,Lat,Zt_km,Zt_unc,Z0_km,Z0_unc,Zb_km,Zb_unc,void_fraction'


def run(path, region=None, void=None, max_void=0.5, buffer_km=None,
        beta=3.0, altitude=4.0, methods=('WFT', 'CWT'), auto_beta=True,
        dx=None, dy=None, lon0=None, lat0=None):
    """Compact single-call analysis (kept for compatibility)."""
    full, _ = e.read_input(path)
    src = region.clip(full, buffer_km) if region is not None else full
    data = region.clip(full, strict=True) if region is not None else full
    lon0 = (round((data[:, 0].min() + data[:, 0].max()) / 2.0, 4)
            if lon0 is None else lon0)
    lat0 = (round((data[:, 1].min() + data[:, 1].max()) / 2.0, 4)
            if lat0 is None else lat0)
    dx, dy = (e.estimate_grid_spacing(data, lon0, lat0) if dx is None or dy is None
              else (dx, dy))
    proj = e.project_data(src, lon0, lat0)
    if np.ptp(proj[:, 0]) * 1.1 / dx * (np.ptp(proj[:, 1]) * 1.1 / dy) > 600_000:
        raise ValueError('Area too large for the web version. Select a smaller region.')
    ctx = prepare_grid(full, region=region, dx=dx, dy=dy, lon0=lon0, lat0=lat0,
                       max_void=max_void, void=void, buffer_km=buffer_km)
    p = e.auto_params(ctx['grid'].shape[1], ctx['grid'].shape[0], dx, dy)
    p.update(B=beta, cwt_B=beta, altitude=altitude, max_void=max_void,
             mg_Ts=32.0, mg_Tc=580.0, mg_A=2.5, mg_D=10.0, mg_k=2.5)
    out = {}
    for m in methods:
        r = run_method(ctx, m, p, use_auto_b=auto_beta)
        out[m] = np.column_stack([r['lonlat'], r['zt'], r['ztu'], r['z0'], r['z0u'],
                                  r['zb'], r['zbu'],
                                  r['void_fraction'] if r['void_fraction'] is not None
                                  else np.zeros(len(r['lonlat']))])
    return out
