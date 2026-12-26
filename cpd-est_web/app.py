"""CPD-EST - Curie-Point Depth Estimator (web interface).

Mirrors the desktop cpd_est.py layout: top action bar, left control sidebar,
and right notebook with Data Preview, Grid, Spectra, Points, CPD, Histogram
and Sensitivity tabs. Uses cpd_engine.py for all calculations.
"""
import io
import os
import tempfile
import zipfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import streamlit as st
import cpd_engine as e
import cpd_run as r

st.set_page_config(page_title='CPD-EST - Curie-Point Depth Estimator',
                   layout='wide', initial_sidebar_state='expanded')

DARK = dict(bg='#0a0e17', panel='#1a1a2e', card='#111827', log='#020617',
            fg='#f1f5f9', muted='#94a3b8', accent='#22d3ee',
            title='#ffd93d', border='#334155', footer_bg='#f6f7f2',
            footer_fg='#14532d', btn='#e5eb44', tab='#00ff88')
LIGHT = dict(bg='#f0f0f0', panel='#FFFDD0', card='#F0F5EB', log='#1e1e1e',
             fg='#222222', muted='#4a4a4a', accent='#2c7bb6',
             title='#2c7bb6', border='#c8c8c8', footer_bg='#EBF5F0',
             footer_fg='#2c5f2d', btn='#14532d', tab='#2c7bb6')

SHAPE_TYPES = ['shp', 'shx', 'dbf', 'prj', 'gmt']

AUTO_KEYS = ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax', 'wft_zt_kmin',
             'wft_zt_kmax', 'wft_z0_kmin', 'wft_z0_kmax', 'cwt_wvn0', 'cwt_voice',
             'cwt_dist', 'cwt_zt_kmin', 'cwt_zt_kmax', 'cwt_z0_kmin', 'cwt_z0_kmax']

DEFAULTS = {
    'grid_dx': 2.8, 'grid_dy': 2.8, 'lon0': 0.0, 'lat0': 0.0, 'altitude': 4.0,
    'grid_method': 'mincurv', 'gmt_tension': 0.35, 'gmt_interp': '2.8/2.8',
    'opt_beta': 3.0, 'B': 3.0, 'cwt_B': 3.0,
    'auto_beta': True, 'auto_b_same_wins': False,
    'wft_winsize': 0, 'wft_step': 0, 'wft_dw': 0.0, 'wft_wmax': 0.0,
    'wft_z0_kmin': 0, 'wft_z0_kmax': 0, 'wft_zt_kmin': 0, 'wft_zt_kmax': 0,
    'cwt_wvn0': 5.336, 'cwt_voice': 4.0, 'cwt_dist': 0,
    'cwt_z0_kmin': 0, 'cwt_z0_kmax': 0, 'cwt_zt_kmin': 0, 'cwt_zt_kmax': 0,
    'mg_Ts': 32.0, 'mg_Tc': 580.0, 'mg_A': 2.5, 'mg_D': 10.0, 'mg_k': 2.5,
    'max_void': 0.5,
}


def init_state():
    if 'theme' not in st.session_state:
        st.session_state.theme = 'dark'
    if 'workdir' not in st.session_state:
        st.session_state.workdir = tempfile.mkdtemp(prefix='cpd_web_')
    if 'log' not in st.session_state:
        st.session_state.log = ['CPD-EST ready - open a magnetic data file to begin.']
    if 'data' not in st.session_state:
        st.session_state.data = None
        st.session_state.col_names = None
        st.session_state.loaded_name = None
    if 'ctx' not in st.session_state:
        st.session_state.ctx = None
    if 'results' not in st.session_state:
        st.session_state.results = {}
        st.session_state.gridded = {}
    if 'sens' not in st.session_state:
        st.session_state.sens = {}
    for k, v in DEFAULTS.items():
        if f'p_{k}' not in st.session_state:
            st.session_state[f'p_{k}'] = v
    if 'analysis_mode' not in st.session_state:
        st.session_state.analysis_mode = 'Full dataset'
    if 'box' not in st.session_state:
        st.session_state.box = [None, None, None, None]


def log(msg):
    st.session_state.log.append(str(msg))
    if len(st.session_state.log) > 300:
        st.session_state.log = st.session_state.log[-300:]


def params():
    return {k: st.session_state[f'p_{k}'] for k in DEFAULTS}


def inject_css(c):
    st.markdown(f"""
    <style>
      .stApp {{ background: {c['bg']} !important; color: {c['fg']} !important; }}
      [data-testid="stSidebar"] {{ background: {c['panel']} !important;
        border-right: 1px solid {c['border']} !important; }}
      [data-testid="stSidebar"] * {{ color: {c['fg']} !important; }}
      .cpd-top {{ background: {c['panel']}; border: 1px solid {c['border']};
        border-radius: 8px; padding: 10px 16px; display: flex;
        align-items: center; justify-content: space-between; margin-bottom: 12px; }}
      .cpd-top h1 {{ color: {c['title']}; font-size: 20px; margin: 0; font-weight: 700; }}
      .cpd-top span {{ color: {c['muted']}; font-size: 12px; }}
      .cpd-panel-label {{ color: {c['title']} !important; font-weight: 700 !important;
        font-size: 13px !important; letter-spacing: 0.02em; }}
      .cpd-log {{ background: {c['log']}; color: #e2e8f0; font-family: Consolas, monospace;
        font-size: 11px; padding: 10px; border-radius: 6px; border: 1px solid {c['border']};
        max-height: 190px; overflow-y: auto; white-space: pre-wrap; }}
      .cpd-footer {{ background: {c['footer_bg']}; color: {c['footer_fg']};
        padding: 8px 16px; border-radius: 6px; font-size: 12px; margin-top: 20px; }}
      .stTabs [data-baseweb="tab-list"] {{ gap: 2px; background: {c['panel']};
        border-bottom: 1px solid {c['border']}; }}
      .stTabs [data-baseweb="tab"] {{ color: {c['muted']} !important; font-size: 13px; }}
      .stTabs [aria-selected="true"] {{ color: {c['tab']} !important;
        border-bottom: 2px solid {c['accent']} !important; }}
      div.stButton > button {{ color: {c['btn']} !important; border-color: {c['border']} !important; }}
      div.stButton > button:hover {{ border-color: {c['accent']} !important; }}
      .stTextInput input, .stNumberInput input, .stSelectbox div, .stMultiSelect div {{
        background: {c['card']} !important; }}
    </style>
    """, unsafe_allow_html=True)


def style_fig(fig, title=None, xlabel=None, ylabel=None):
    fig.patch.set_facecolor(C['card'])
    for ax in fig.axes:
        ax.set_facecolor(C['log'])
        ax.tick_params(colors=C['muted'], labelsize=9)
        for spine in ax.spines.values():
            spine.set_color(C['border'])
        ax.title.set_color(C['fg'])
        ax.xaxis.label.set_color(C['muted'])
        ax.yaxis.label.set_color(C['muted'])
        if hasattr(ax, 'colorbar') and ax.colorbar:
            ax.colorbar.ax.yaxis.set_tick_params(color=C['muted'])
    return fig


def queue_auto_params(silent=False):
    """Queue WFT/CWT auto parameters to apply before widgets are instantiated."""
    if st.session_state.ctx is None:
        if not silent:
            st.warning('Load data and click "Grid Data" first.')
        return
    ctx = st.session_state.ctx
    ap = e.auto_params(ctx['grid'].shape[1], ctx['grid'].shape[0], ctx['dx'], ctx['dy'])
    st.session_state.pending_auto = ap
    log(f'Auto-optimised: WFT win={ap["wft_winsize"]} step={ap["wft_step"]} '
        f'CWT dist={ap["cwt_dist"]}')
    if not silent:
        st.rerun()


def do_grid(apply_auto=True):
    if st.session_state.data is None:
        st.warning('No data. Load a data file first.')
        return
    p = params()
    mode = st.session_state.analysis_mode
    box = st.session_state.box if mode == 'Lon/lat range' else None
    area_files = st.session_state.get('area_files') if mode == 'Shapefile' else None
    void_files = st.session_state.get('void_files')
    try:
        with tempfile.TemporaryDirectory(dir=st.session_state.workdir) as tmp:
            region = r.make_region(mode, box, area_files, tmp)
            void = e.load_void(r.shape_path(void_files, tmp, 'void')) if void_files else None
            ctx = r.prepare_grid(
                st.session_state.data, region=region,
                grid_method=p['grid_method'], dx=p['grid_dx'], dy=p['grid_dy'],
                lon0=p['lon0'], lat0=p['lat0'], tension=p['gmt_tension'],
                interp=p['gmt_interp'] if p['grid_method'] == 'gmt' else None,
                max_void=p['max_void'], void=void)
        st.session_state.ctx = ctx
        ny, nx = ctx['grid'].shape
        log(f'Grid ({p["grid_method"]}): {nx}x{ny}')
        if apply_auto:
            queue_auto_params(silent=True)
    except Exception as ex:
        log(f'Gridding failed: {ex}')
        st.error(str(ex))


def do_run(methods, beta_override=None):
    if st.session_state.ctx is None:
        st.warning('No grid. Click "Grid Data" first.')
        return
    p = params()
    if beta_override is not None:
        p['B'] = p['cwt_B'] = beta_override
    use_auto = p['auto_beta']
    try:
        for meth in methods:
            res = r.run_method(st.session_state.ctx, meth, p,
                               use_auto_b=use_auto, log=st.session_state.log)
            st.session_state.results[meth] = res
            st.session_state.gridded[meth] = r.grid_derived_quantities(
                st.session_state.ctx, res, log=st.session_state.log)
        log('Pipeline complete.')
    except Exception as ex:
        log(f'Run failed: {ex}')
        st.error(str(ex))


def do_optimise():
    p = params()
    if not (1.0 <= p['opt_beta'] <= 6.0):
        st.error('Beta must be between 1.0 and 6.0.')
        return
    do_grid(apply_auto=False)
    if st.session_state.ctx is None:
        return
    st.session_state.pending_optimise = p['opt_beta']
    queue_auto_params(silent=True)
    st.rerun()


def reset_all():
    for k in list(st.session_state.keys()):
        if k.startswith('p_') or k in ('data', 'col_names', 'loaded_name', 'ctx',
                                       'results', 'gridded', 'sens', 'log',
                                       'analysis_mode', 'box', 'area_files', 'void_files',
                                       'ref_model', 'data_upload', 'area_upload', 'void_upload',
                                       'pending_auto', 'pending_optimise'):
            del st.session_state[k]
    init_state()
    st.rerun()


def as_png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=160, facecolor=fig.get_facecolor())
    return buf.getvalue()


def results_zip():
    buf = io.BytesIO()
    p = params()
    header = ('Lon,Lat,Zt_km,Zt_unc,Z0_km,Z0_unc,Zb_km,Zb_unc,'
              'Gradient_degC_per_km,Gradient_unc_degC_per_km,Qs_mW_per_m2,Qs_unc_mW_per_m2')
    with zipfile.ZipFile(buf, 'w') as z:
        for meth, res in st.session_state.results.items():
            ll = res['lonlat']
            grad, grad_unc, qs, qs_unc = r.gradient_and_heatflow(res['zb'], res['zbu'], p)
            cols = [ll[:, 0], ll[:, 1], res['zt'], res['ztu'], res['z0'],
                    res['z0u'], res['zb'], res['zbu'], grad, grad_unc, qs, qs_unc]
            hdr = header
            if res['void_fraction'] is not None:
                cols.append(res['void_fraction'])
                hdr += ',void_fraction'
            table = np.column_stack(cols)
            csv = io.StringIO()
            np.savetxt(csv, table, delimiter=',', header=hdr, comments='', fmt='%.6f')
            z.writestr(f'cpd_{meth}.csv', csv.getvalue())
            if st.session_state.gridded.get(meth):
                z.writestr(f'cpd_{meth}_map.png',
                           as_png(map_figure(st.session_state.gridded[meth], f'{meth} CPD (km)')))
    return buf.getvalue()


def map_figure(grid_tuple, title, unit='nT'):
    grid, gxmin, gxmax, gymin, gymax = grid_tuple
    ctx = st.session_state.ctx
    lon0, lon1, lat0, lat1 = r.extended_extent(ctx, (gxmin, gxmax, gymin, gymax))
    fig = Figure(figsize=(6, 5))
    ax = fig.subplots()
    im = ax.imshow(grid, cmap='RdBu_r', aspect='equal', origin='lower',
                   extent=[lon0, lon1, lat0, lat1])
    fig.colorbar(im, ax=ax, label=unit)
    ax.set(title=title, xlabel='Lon', ylabel='Lat')
    return style_fig(fig)


def main():
    init_state()
    pending = st.session_state.pop('pending_auto', None)
    if pending:
        for k in AUTO_KEYS:
            if k in pending:
                st.session_state[f'p_{k}'] = pending[k]
    if st.session_state.get('pending_optimise') is not None and st.session_state.ctx is not None:
        beta = st.session_state.pop('pending_optimise')
        log(f'Running both methods with beta = {beta:.1f}...')
        do_run(['WFT', 'CWT'], beta_override=beta)
        st.session_state.sens = {}
    global C
    C = LIGHT if st.session_state.theme == 'light' else DARK
    inject_css(C)

    c1, c2 = st.columns([4, 1])
    with c1:
        st.markdown(f'<div class="cpd-top"><h1>CPD-EST - Curie-Point Depth Estimator</h1>'
                    f'<span>Web interface &middot; WFT / CWT spectral analysis</span></div>',
                    unsafe_allow_html=True)
    with c2:
        st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
        if st.button('Light Mode' if st.session_state.theme == 'dark' else 'Dark Mode',
                     width='stretch'):
            st.session_state.theme = 'light' if st.session_state.theme == 'dark' else 'dark'
            st.rerun()

    # ---- Top action bar: data / shapefile / void / reset ----
    top = st.columns([3, 2, 2, 1])
    with top[0]:
        up = st.file_uploader('Open Data (.xyz, .csv, .dat, .txt, .grd)',
                              type=['xyz', 'csv', 'dat', 'txt', 'grd'], key='data_upload')
        if up is not None and st.session_state.loaded_name != up.name:
            with tempfile.TemporaryDirectory(dir=st.session_state.workdir) as tmp:
                path = r.save_uploads([up], tmp, 'data')['.' + up.name.rsplit('.', 1)[-1].lower()]
                data, names = r.load_data(path)
            st.session_state.data = data
            st.session_state.col_names = names
            st.session_state.loaded_name = up.name
            st.session_state.ctx = None
            st.session_state.results = {}
            st.session_state.gridded = {}
            log(f'Loaded {up.name}: {len(data)} points')
    with top[1]:
        st.session_state.area_files = st.file_uploader('Upload Shapefile (.shp/.shx/.dbf/.prj or .gmt)',
                                                       type=SHAPE_TYPES, accept_multiple_files=True,
                                                       key='area_upload') or ()
    with top[2]:
        st.session_state.void_files = st.file_uploader('Upload Void Shape (optional)',
                                                       type=SHAPE_TYPES, accept_multiple_files=True,
                                                       key='void_upload') or ()
    with top[3]:
        st.markdown('<div style="height:26px"></div>', unsafe_allow_html=True)
        if st.button('Reset', width='stretch'):
            reset_all()

    status = (f'Data: {st.session_state.loaded_name or "none"}  |  '
              f'Grid: {"x".join(map(str, st.session_state.ctx["grid"].shape[::-1])) if st.session_state.ctx else "--"}  |  '
              f'Results: {", ".join(st.session_state.results) or "--"}')
    st.caption(status)

    # ---- Left control sidebar ----
    with st.sidebar:
        st.markdown('<div class="cpd-panel-label">Gridding &amp; Projection</div>', unsafe_allow_html=True)
        g = st.columns(4)
        with g[0]:
            st.number_input('dx (km)', key='p_grid_dx', min_value=0.1, max_value=100.0, step=0.1, format='%.2f')
        with g[1]:
            st.number_input('dy (km)', key='p_grid_dy', min_value=0.1, max_value=100.0, step=0.1, format='%.2f')
        with g[2]:
            st.number_input('lon0', key='p_lon0', format='%.3f')
        with g[3]:
            st.number_input('lat0', key='p_lat0', format='%.3f')
        g2 = st.columns([1, 2, 1])
        with g2[0]:
            st.number_input('Alt (km)', key='p_altitude', min_value=0.0, max_value=50.0, step=0.5, format='%.2f')
        with g2[1]:
            st.radio('Gridding', ['mincurv', 'gmt'], horizontal=True,
                     key='p_grid_method',
                     format_func=lambda v: 'MinCurv' if v == 'mincurv' else 'RBF')
        with g2[2]:
            st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
            if st.button('Grid Data', width='stretch'):
                do_grid()
                st.rerun()
        if st.session_state['p_grid_method'] == 'gmt':
            gw = st.columns(2)
            with gw[0]:
                st.number_input('Tension (-T)', key='p_gmt_tension', min_value=0.0, max_value=1.0,
                                step=0.05, format='%.2f')
            with gw[1]:
                st.text_input('Grid spacing (-I)', key='p_gmt_interp')

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Analysis Area</div>', unsafe_allow_html=True)
        st.selectbox('Area', ['Full dataset', 'Lon/lat range', 'Shapefile'],
                     key='analysis_mode')
        if st.session_state.analysis_mode == 'Lon/lat range':
            b = st.columns(4)
            labels = ['Min lon', 'Max lon', 'Min lat', 'Max lat']
            for i, (col, lab) in enumerate(zip(b, labels)):
                with col:
                    st.session_state.box[i] = st.number_input(lab, value=st.session_state.box[i],
                                                              format='%.4f')
        st.slider('Skip windows above void fraction', 0.0, 1.0, key='p_max_void', step=0.05)

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Survey Info &amp; Optimisation</div>', unsafe_allow_html=True)
        so = st.columns([1, 2])
        with so[0]:
            st.number_input('Beta (1-6)', key='p_opt_beta', min_value=1.0, max_value=6.0, step=0.25)
        with so[1]:
            st.markdown('<div style="height:6px"></div>', unsafe_allow_html=True)
            if st.button('Auto-Optimise Parameters', width='stretch'):
                do_optimise()

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Spectral Methods &amp; Lsfit</div>', unsafe_allow_html=True)
        scal = st.columns(2)
        with scal[0]:
            st.markdown('**CWT**')
            st.number_input('Centre Wavenumber', key='p_cwt_wvn0', format='%.3f')
            st.number_input('Voice', key='p_cwt_voice', format='%.2f')
            st.number_input('Step (dist)', key='p_cwt_dist', step=1)
            st.number_input('Beta (CWT)', key='p_cwt_B', min_value=1.0, max_value=6.0, step=0.25)
            st.number_input('Z0 min', key='p_cwt_z0_kmin', step=1)
            st.number_input('Z0 max', key='p_cwt_z0_kmax', step=1)
            st.number_input('Zt min', key='p_cwt_zt_kmin', step=1)
            st.number_input('Zt max', key='p_cwt_zt_kmax', step=1)
            if st.button('Run CWT', width='stretch'):
                do_run(['CWT'])
                st.rerun()
        with scal[1]:
            st.markdown('**WFT**')
            st.number_input('Window Size', key='p_wft_winsize', step=4)
            st.number_input('Step', key='p_wft_step', step=1)
            st.number_input('dw (1/km)', key='p_wft_dw', format='%.5f')
            st.number_input('wmax (1/km)', key='p_wft_wmax', format='%.5f')
            st.number_input('Z0 min', key='p_wft_z0_kmin', step=1)
            st.number_input('Z0 max', key='p_wft_z0_kmax', step=1)
            st.number_input('Zt min', key='p_wft_zt_kmin', step=1)
            st.number_input('Zt max', key='p_wft_zt_kmax', step=1)
            st.number_input('Beta (WFT)', key='p_B', min_value=1.0, max_value=6.0, step=0.25)
            st.checkbox('Auto-beta', key='p_auto_beta')
            if st.button('Run WFT', width='stretch'):
                do_run(['WFT'])
                st.rerun()

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Run &amp; Export</div>', unsafe_allow_html=True)
        run_b = st.columns(3)
        with run_b[0]:
            if st.button('Run Both', width='stretch'):
                do_run(['WFT', 'CWT'])
                st.rerun()
        with run_b[1]:
            if st.button('Auto Params', width='stretch'):
                queue_auto_params()
        with run_b[2]:
            if st.button('Export ZIP', width='stretch'):
                if st.session_state.results:
                    st.download_button('Download results', results_zip(), 'cpd_results.zip')
                else:
                    st.warning('No results to export.')

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Geotherm Parameters</div>', unsafe_allow_html=True)
        gm = st.columns(5)
        with gm[0]:
            st.number_input('Ts', key='p_mg_Ts', format='%.1f')
        with gm[1]:
            st.number_input('Tc', key='p_mg_Tc', format='%.1f')
        with gm[2]:
            st.number_input('A', key='p_mg_A', format='%.2f')
        with gm[3]:
            st.number_input('D', key='p_mg_D', format='%.2f')
        with gm[4]:
            st.number_input('k', key='p_mg_k', format='%.2f')

        st.markdown('---')
        st.markdown('<div class="cpd-panel-label">Log</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="cpd-log">{chr(10).join(st.session_state.log[-40:])}</div>',
                    unsafe_allow_html=True)

    # ---- Right notebook tabs ----
    tabs = st.tabs(['Data Preview', 'Grid', 'Spectra', 'Points', 'CPD',
                    'Histogram', 'Sensitivities'])
    results = st.session_state.results
    ctx = st.session_state.ctx

    # Data Preview
    with tabs[0]:
        if st.session_state.data is not None:
            d = st.session_state.data
            st.caption(f'{len(d)} points; lon {d[:,0].min():.3f}..{d[:,0].max():.3f}, '
                       f'lat {d[:,1].min():.3f}..{d[:,1].max():.3f}, '
                       f'value {np.nanmin(d[:,2]):.2f}..{np.nanmax(d[:,2]):.2f}')
            st.dataframe(d[:500], width='stretch')
        else:
            st.info('Open a magnetic data file to preview.')

    # Grid
    with tabs[1]:
        if ctx is not None:
            fig = map_figure((ctx['grid'], *ctx['extents']), 'Gridded Magnetic Anomaly')
            st.pyplot(fig)
        else:
            st.info('Click "Grid Data" to create a grid.')

    # Spectra
    with tabs[2]:
        if results:
            meth = st.selectbox('Method', list(results), key='spec_method')
            res = results[meth]
            win = st.number_input('Window', 0, max(len(res['spectra']) - 1, 0), key='spec_win')
            s = res['spectra'][win][0]
            fig = Figure(figsize=(9, 4.5))
            ax = fig.subplots()
            k, lp = s['wavenumber'], s['log_power']
            ax.plot(k, lp, 'o-', ms=3, color=C['accent'], label='Observed ln(A(k))')
            for a, b, col, lab in [(res['z0_kmin'], res['z0_kmax'], '#fdae61', 'Z0 band'),
                                   (res['zt_kmin'], res['zt_kmax'], '#abd9e9', 'Zt band')]:
                a, b = max(0, min(a, len(k) - 1)), max(0, min(b, len(k) - 1))
                ax.axvspan(k[a], k[b], color=col, alpha=0.25, label=lab)
            zb = res['zb'][win]
            ax.set(title=f'{meth} spectrum - window {win}, Zb={zb:.2f} km',
                   xlabel='Wavenumber k (1/km)', ylabel='ln(A(k))')
            ax.legend(fontsize=8)
            style_fig(fig)
            st.pyplot(fig)
        else:
            st.info('Run a method to view spectra.')

    # Points
    with tabs[3]:
        if results:
            meth = st.selectbox('Method', list(results), key='depth_method')
            res = results[meth]
            zb = np.where(np.isfinite(res['zb']) & (res['zb'] > 0), res['zb'], np.nan)
            ll = res['lonlat']
            fig = Figure(figsize=(7, 5))
            ax = fig.subplots()
            ok = np.isfinite(zb)
            sc = ax.scatter(ll[ok, 0], ll[ok, 1], c=zb[ok], cmap='RdBu_r', vmin=0, s=15)
            fig.colorbar(sc, ax=ax, label='Cpd (km)')
            ax.set(title=f'Curie-Point Depth ({meth})', xlabel='Lon', ylabel='Lat')
            style_fig(fig)
            st.pyplot(fig)
            vals = zb[ok]
            if len(vals):
                st.caption(f'n={len(vals)}  min={vals.min():.2f}  max={vals.max():.2f}  '
                           f'mean={vals.mean():.2f}  std={vals.std():.2f} km')
        else:
            st.info('Run a method to view depth points.')

    # CPD gridded map
    with tabs[4]:
        if any(st.session_state.gridded.values()):
            meth = st.selectbox('Method', [m for m, g in st.session_state.gridded.items() if g],
                                key='cpd_method')
            g = st.session_state.gridded.get(meth)
            if g:
                st.pyplot(map_figure(g, 'Curie-Point Depth (km)', 'km'))
        else:
            st.info('Run a method to grid the CPD map.')

    # Histogram + Q-Q + stats
    with tabs[5]:
        if results:
            meth = st.selectbox('Method', list(results), key='hist_method')
            res = results[meth]
            zb = res['zb'][np.isfinite(res['zb']) & (res['zb'] > 0)]
            if len(zb) < 2:
                st.warning('Not enough valid depth values.')
            else:
                fig = Figure(figsize=(7, 7))
                ax1, ax2 = fig.subplots(2, 1)
                ax1.hist(zb, bins=30, color=C['accent'], alpha=0.8)
                ax1.set(title='CPD Distribution Histogram', xlabel='Curie-Point Depth (km)',
                        ylabel='Frequency')
                from scipy import stats as sps
                osm, osr = sps.probplot(zb, dist='norm', fit=False)
                ax2.plot(osm, osr, 'o', ms=3, color=C['accent'])
                lo, hi = min(osm.min(), osr.min()), max(osm.max(), osr.max())
                ax2.plot([lo, hi], [lo, hi], '--', color=C['title'], lw=1)
                ax2.set(title='Q-Q Plot', xlabel='Theoretical quantiles', ylabel='Ordered values')
                style_fig(fig)
                st.pyplot(fig)
                q1, q3 = np.percentile(zb, [25, 75])
                st.caption(f'n={len(zb)}  mean={zb.mean():.2f}  median={np.median(zb):.2f}  '
                           f'std={zb.std():.2f}  IQR={q3-q1:.2f}  '
                           f'P10={np.percentile(zb,10):.2f}  P90={np.percentile(zb,90):.2f} km')
        else:
            st.info('Run a method to view the histogram.')

    # Sensitivities (nested sub-tabs)
    with tabs[6]:
        st.markdown('<div class="cpd-panel-label">Sensitivity Analyses</div>', unsafe_allow_html=True)
        subs = st.tabs(['Qs Sensitivity', 'Beta Sensitivity', 'Beta Stability',
                        'Taper Sensitivity', 'Validation'])
        p = params()

        with subs[0]:
            pooled = np.concatenate([r['zb'][np.isfinite(r['zb']) & (r['zb'] > 0)]
                                     for r in results.values()]) if results else np.array([])
            zb = float(np.median(pooled)) if len(pooled) else 20.0
            out = e.sensitivity_heatflow(zb, Ts=p['mg_Ts'], Tc=p['mg_Tc'],
                                         A_microW=p['mg_A'], b_km=p['mg_D'], k=p['mg_k'])
            st.caption(f'One-at-a-time Qs sensitivity at Zb = {zb:.2f} km; '
                       f'reference Qs = {out["reference"]:.2f} mW/m^2')
            st.dataframe([{'Parameter': d['param'], 'Base': d['base'],
                           'Qs minus': round(d['minus'], 3), 'Qs plus': round(d['plus'], 3),
                           'Delta minus': round(d['dqs_minus'], 3),
                           'Delta plus': round(d['dqs_plus'], 3),
                           'Rel minus %': round(d['rel_minus'], 2),
                           'Rel plus %': round(d['rel_plus'], 2)}
                          for d in out['results']], width='stretch')
            st.caption('Sensitivity order: ' + ', '.join(out['sensitivity_order']))

        with subs[1]:
            if results:
                bmin, bmax, bstep = st.columns(3)
                with bmin:
                    vmin = st.number_input('Beta min', 1.0, 6.0, 1.5, 0.25)
                with bmax:
                    vmax = st.number_input('Beta max', 1.0, 6.0, 4.5, 0.25)
                with bstep:
                    vstep = st.number_input('Beta step', 0.05, 2.0, 0.25, 0.05)
                if st.button('Run Beta Sweep') and vmax > vmin and vstep > 0:
                    betas = np.arange(vmin, vmax + vstep / 2, vstep)
                    st.session_state.sens['beta'] = r.beta_sweep(results, betas, p['altitude'])
                data = st.session_state.sens.get('beta')
                if data:
                    bs = data['betas']
                    fig = Figure(figsize=(8, 4))
                    ax = fig.subplots()
                    for meth, vals in [(m, v) for m, v in data.items() if m != 'betas']:
                        ax.plot(bs, vals['mean'], '-o', ms=3, label=f'{meth} mean')
                        ax.plot(bs, vals['median'], '--', label=f'{meth} median')
                    ax.set(title='CPD vs Beta', xlabel='Beta', ylabel='CPD (km)')
                    ax.legend(fontsize=8)
                    style_fig(fig)
                    st.pyplot(fig)
            else:
                st.info('Run a method first.')

        with subs[2]:
            if results:
                cA, cB = st.columns(2)
                with cA:
                    bA = st.number_input('Beta A', 1.0, 6.0, 3.0, 0.25, key='stab_bA')
                with cB:
                    bB = st.number_input('Beta B', 1.0, 6.0, 4.0, 0.25, key='stab_bB')
                if st.button('Run Stability Test'):
                    st.session_state.sens['stab'] = r.beta_stability(results, bA, bB, p['altitude'])
                data = st.session_state.sens.get('stab')
                if data:
                    fig = Figure(figsize=(8, 4))
                    ax = fig.subplots()
                    for meth, vals in data.items():
                        ok = (vals['zbA'] > 0) & (vals['zbB'] > 0)
                        if ok.any():
                            ax.hist(vals['zbB'][ok] - vals['zbA'][ok], bins=25, alpha=0.5,
                                    label=f'{meth} delta')
                    ax.axvline(0, color=C['title'], ls='--')
                    ax.set(title='Beta Stability: Delta CPD', xlabel='Zb(B) - Zb(A) (km)',
                           ylabel='Frequency')
                    ax.legend(fontsize=8)
                    style_fig(fig)
                    st.pyplot(fig)
            else:
                st.info('Run a method first.')

        with subs[3]:
            if ctx is not None and p['wft_dw'] > 0:
                if st.button('Run Taper Sensitivity'):
                    st.session_state.sens['taper'] = r.taper_sensitivity(ctx, p, st.session_state.log)
                data = st.session_state.sens.get('taper')
                if data:
                    ok = (data['zb_u'] > 0) & (data['zb_t'] > 0)
                    fig = Figure(figsize=(8, 4))
                    ax = fig.subplots()
                    if ok.any():
                        ax.hist(data['delta'][ok], bins=25, color=C['accent'], alpha=0.8)
                    ax.axvline(0, color=C['title'], ls='--')
                    ax.set(title='WFT Taper Sensitivity', xlabel='Zb(tapered) - Zb(untapered) (km)',
                           ylabel='Frequency')
                    style_fig(fig)
                    st.pyplot(fig)
                    st.caption(f'Matched windows: {int(ok.sum())}')
            else:
                st.info('Grid data and run WFT first.')

        with subs[4]:
            ref = st.file_uploader('Reference CPD model (CSV: Lon,Lat,CPD)',
                                   type=['csv', 'txt'], key='ref_model')
            if ref is not None and results:
                from scipy.interpolate import griddata
                ref_arr = np.loadtxt(ref, delimiter=',', skiprows=1)
                meth = st.selectbox('Method', list(results), key='val_method')
                res = results[meth]
                pts = res['lonlat']
                interp = griddata(ref_arr[:, :2], ref_arr[:, 2], pts, method='linear')
                nan = ~np.isfinite(interp)
                if nan.any() and interp.size:
                    interp[nan] = griddata(ref_arr[:, :2], ref_arr[:, 2], pts[nan],
                                           method='nearest')
                ok = np.isfinite(res['zb']) & (res['zb'] > 0) & np.isfinite(interp)
                if ok.any():
                    delta = interp[ok] - res['zb'][ok]
                    fig = Figure(figsize=(7, 5))
                    ax = fig.subplots()
                    sc = ax.scatter(pts[ok, 0], pts[ok, 1], c=delta, cmap='RdBu_r')
                    fig.colorbar(sc, ax=ax, label='CPD - Reference (km)')
                    ax.set(title=f'Validation residuals ({meth}, n={ok.sum()})',
                           xlabel='Lon', ylabel='Lat')
                    style_fig(fig)
                    st.pyplot(fig)
                    st.caption(f'Mean residual = {delta.mean():.2f} km, '
                               f'RMS = {np.sqrt(np.mean(delta**2)):.2f} km')
            else:
                st.info('Upload a reference model CSV and run a method.')

    st.markdown('<div class="cpd-footer">© 2026 Capacity Building and Support (CBS). '
                'All rights reserved.</div>', unsafe_allow_html=True)


if __name__ == '__main__':
    main()
