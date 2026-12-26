#!/usr/bin/env python3
"""
cpd_est.py - Curie-Point Depth (CPD) Estimator GUI

Single-window Curie-Point Depth estimation from aeromagnetic data.

Uses Windowed Fourier Transform (WFT) or Continuous Wavelet Transform (CWT)
on a single gridded window for quick CPD estimates.

Pipeline flow:
  Load data -> Grid -> Detrend -> RASS (radially averaged spectrum) ->
  Fractal correction -> Select wavenumber ranges -> Linear fit ->
  CPD = 2*Z0 - Zt - altitude

Dependencies: numpy, matplotlib, scipy, shapefile (pyshp)
"""

# =============================================================================
# CPD-EST CODE READING GUIDE AND LITERATURE
# =============================================================================
# This source is documented to make the scientific assumptions, numerical
# operations, units, inputs, outputs and implementation dependencies explicit.
#
# SCIENTIFIC METHOD
# -----------------
# Spectral Curie-point-depth (CPD) estimation relates the radial power
# spectrum of magnetic anomalies to source depth [R1]-[R5].  The workflow in
# this program combines spatial preparation, WFT/CWT spectral estimation,
# detrending/tapering, spectral-range selection, regression, fractal
# correction, CPD calculation, and geothermal post-processing.
#
# REFERENCE KEY
# -------------
# [R1] Spector, A. & Grant, F. S. (1970). Statistical models for interpreting
#      aeromagnetic data. Geophysics, 35(2), 293-302.
#      DOI: 10.1190/1.1440092.
# [R2] Bhattacharyya, B. K. & Leu, L. K. (1975). Spectral analysis of gravity
#      and magnetic anomalies due to two-dimensional structures. Geophysics,
#      40, 993-1013. DOI: 10.1190/1.1440580.
# [R3] Shuey, R. T., Schellinger, D. K., Tripp, A. C. & Alley, L. B. (1977).
#      Curie depth determination from aeromagnetic spectra. Geophysical
#      Journal of the Royal Astronomical Society, 50(1), 75-101.
# [R4] Tanaka, A., Okubo, Y. & Matsubayashi, O. (1999). Curie point depth
#      based on spectrum analysis of the magnetic anomaly data in East and
#      Southeast Asia. Tectonophysics, 306(3-4), 461-470.
#      DOI: 10.1016/S0040-1951(99)00072-4.
# [R5] Ravat, D., Pignatelli, A., Nicolosi, I. & Li, Y. (2007). A study of
#      spectral methods of estimating the depth to the bottom of magnetic
#      sources from near-surface magnetic anomaly data. Geophysical Journal
#      International, 169(2), 421-434.
# [R6] Bouligand, C., Glen, J. M. G. & Blakely, R. J. (2009). Mapping Curie
#      depth variation across the United States using geophysical methods.
#      Journal of Geophysical Research: Solid Earth, 114, B11107.
# [R7] Harris, F. J. (1978). On the use of windows for harmonic analysis with
#      the discrete Fourier transform. Proceedings of the IEEE, 66, 51-83.
#      DOI: 10.1109/PROC.1978.10837.
# [R8] Daubechies, I. (1992). Ten Lectures on Wavelets. SIAM.
# [R9] Addison, P. S. (2002). The Illustrated Wavelet Transform Handbook.
#      Institute of Physics Publishing.
# [R10] Sen, P. K. (1968). Estimates of the regression coefficient based on
#       Kendall's tau. Journal of the American Statistical Association,
#       63(324), 1379-1389. DOI: 10.1080/01621459.1968.10480934.
# [R11] Press, W. H., Teukolsky, S. A., Vetterling, W. T. & Flannery, B. P.
#       Numerical Recipes: The Art of Scientific Computing. Cambridge
#       University Press.
# [R12] Snyder, J. P. (1987). Map Projections - A Working Manual. USGS
#       Professional Paper 1395.
# [R13] Wessel, P. & Smith, W. H. F. (1998). New, improved version of Generic
#       Mapping Tools released. Eos, Transactions AGU, 79(47), 579.
# [R14] NumPy documentation for ndarray operations, FFTs, regression and
#       numerical array processing.
# [R15] Virtanen, P. et al. (2020). SciPy 1.0: Fundamental Algorithms for
#       Scientific Computing in Python. Nature Methods, 17, 261-272.
#       DOI: 10.1038/s41592-019-0686-2.
# [R16] Hunter, J. D. (2007). Matplotlib: A 2D graphics environment.
#       Computing in Science & Engineering, 9(3), 90-95.
#       DOI: 10.1109/MCSE.2007.55.
# [R17] Python Software Foundation. Python standard-library documentation for
#       csv, json, threading, tkinter, traceback and related facilities.
# [R18] Spatial interpolation and masking are implemented using scipy and the
#       explicit algorithms documented in this source; numerical behaviour
#       therefore follows the implementation and SciPy interpolation API.
#
# UNITS AND VARIABLE CONVENTIONS
# ------------------------------
# * Longitude and latitude are decimal degrees.
# * Projected x/y coordinates are kilometres unless stated otherwise.
# * Spectral angular wavenumber k is rad/km where the CPD equations require it.
# * Zt is the top depth of the magnetic-source ensemble; Z0 is centroid depth;
#   Zb is bottom depth/Curie-point depth. Depth is positive downward.
# * Flight altitude is kept separate from ground-level depth and is only
#   removed/added where the relevant function explicitly states it.
# * A0 is surface radiogenic heat production in microW/m^3.
# * b is the heat-production e-folding depth in km or m, as stated locally.
# * k (thermal) is thermal conductivity in W/m/K; do not confuse it with
#   spectral wavenumber k.
# * Heat flow is mW/m^2 and temperature is °C.
# * NaN represents missing/invalid data; 99999 and 88888 are dataset sentinels.
#
# DOCUMENTATION POLICY
# --------------------
# Every function below has a generated reading header immediately before its
# definition.  The header identifies the purpose, parameters and literature
# basis.  The function docstring remains the authoritative detailed contract.
# Intermediate variables are explained near their first substantive use.
# Python does not require declarations before assignment, so "define before
# use" here means that the meaning and units of a variable are stated before
# the calculation in which it first becomes scientifically relevant.
# =============================================================================

# ===========================================================================
# SECTION 1: DATA I/O - Reading various geophysical file formats
# ===========================================================================
# -------------------------------------------------
# Standard library imports
# -------------------------------------------------
import os, sys, math, csv, json, threading, io, traceback, gc
import numpy as np
from scipy import stats
import shapefile  # pyshp - reads ESRI Shapefiles for map overlay
from matplotlib.path import Path

# --- Web stand-ins for tkinter (no display on the server) ---
import types
import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
import matplotlib.pyplot as plt


class _Widget:
    """Accepts any widget call; keeps the text and table rows the page shows."""
    def __init__(self, *a, **k):
        self.kw, self.rows, self.heads, self.text = dict(k), [], {}, ''

    def configure(self, *a, **k):
        self.kw.update(k)
    config = configure

    def __setitem__(self, key, value):
        self.kw[key] = value

    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return lambda *a, **k: _Widget()

    def heading(self, key, text=''):
        self.heads[key] = text

    def insert(self, *a, values=None, **k):
        if values is not None:
            self.rows.append(list(values))
        elif len(a) > 1:
            self.text += str(a[1])

    def delete(self, *a):
        self.rows, self.text = [], ''

    def get_children(self):
        return []
    winfo_children = pack_slaves = get_children

    def winfo_screenwidth(self):
        return 1920
    winfo_screenheight = winfo_reqwidth = winfo_screenwidth

    def after(self, ms, fn=None, *args):
        if ms == 0 and fn:
            fn(*args)


class StringVar:
    def __init__(self, *a, value=''):
        self._v = value

    def get(self):
        return self._v

    def set(self, value):
        self._v = value

    def trace_add(self, *a):
        pass


class DoubleVar(StringVar):
    def get(self):
        return float(self._v)


class IntVar(StringVar):
    def get(self):
        return int(float(self._v))


class BooleanVar(StringVar):
    def get(self):
        return bool(self._v)


class _Toolkit:
    StringVar, DoubleVar, IntVar, BooleanVar = StringVar, DoubleVar, IntVar, BooleanVar

    def __getattr__(self, name):
        return name.lower() if name.isupper() else _Widget


tk = ttk = _Toolkit()


class FigureCanvasTkAgg(_Widget):
    def __init__(self, figure, master=None):
        super().__init__()
        self.figure = figure


NavigationToolbar2Tk = _Widget

# Answers to the desktop's dialogs, filled in by the web page.
SHIM = types.SimpleNamespace(open_path='', outdir='', inside=False, limit=0.5,
                             region_choice='full', notices=[], sens_tab=None)


def _notice(kind):
    return lambda title, message, **k: SHIM.notices.append((kind, f'{title}: {message}'))


messagebox = types.SimpleNamespace(
    showinfo=_notice('info'), showwarning=_notice('warning'), showerror=_notice('error'),
    askyesno=lambda *a, **k: True, askyesnocancel=lambda *a, **k: SHIM.inside)
filedialog = types.SimpleNamespace(
    askopenfilename=lambda **k: SHIM.open_path,
    askdirectory=lambda **k: SHIM.outdir,
    asksaveasfilename=lambda **k: os.path.join(SHIM.outdir, k.get('initialfile', 'preset.json')))
simpledialog = types.SimpleNamespace(askfloat=lambda *a, **k: SHIM.limit)


class _SyncThread:
    """Run 'background' work at once: a web request has no event loop."""
    def __init__(self, target, args=(), daemon=None):
        self.start = lambda: target(*args)


threading = types.SimpleNamespace(Thread=_SyncThread)

# Agg (non-interactive) backend is also imported so we can export PNGs
# without exhausting tkinter bitmap resources on long export loops.
import matplotlib.backends.backend_agg

# ===========================================================================
# DATA-VOID MASK (formerly p_void_mask.py)
# ===========================================================================
# Raster cell size (degrees) used when converting the polygon rings to a
# boolean mask.  0.01 deg (~1.1 km) is finer than the 0.05 deg source grid and
# gives smooth area-fraction estimates for multi-km windows.
DEFAULT_RESOLUTION = 0.01


# ---------------------------------------------------------------------------
# Polygon parsing
# ---------------------------------------------------------------------------
def read_polygons(path):
    """Parse a GMT/OGR polygon dump into a list of ring arrays (N, 2).

    A ring begins on a line whose first character is ``>``; every following
    line contributes one ``lon lat`` pair (any extra columns, e.g. the ``z``
    contour value, are ignored).  Empty/comment lines are skipped.

    Returns
    -------
    list of (N, 2) ndarray
        Each ring is an ``N x 2`` array of (lon, lat) vertices in degrees.
    """
    rings = []
    current = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line.startswith('>'):
                if current is not None:
                    rings.append(np.asarray(current))
                current = []
                continue
            parts = line.replace(',', ' ').split()
            if len(parts) >= 2:
                try:
                    current.append([float(parts[0]), float(parts[1])])
                except ValueError:
                    continue
    if current is not None and current:
        rings.append(np.asarray(current))
    return rings


# ---------------------------------------------------------------------------
# Rasterisation (scanline even-odd fill)
# ---------------------------------------------------------------------------
def _close_ring(ring, lon_min, lon_max, lat_min, lat_max):
    """Return a closed ring, extending open grdcontour contours to the frame.

    ``grdcontour`` leaves a contour open where the void region touches the
    edge of the gridded region; the ring's last vertex must be joined back to
    its first along the *region frame* rather than a straight chord (a chord
    would cut off the void sliver that reaches the frame's corner).  The two
    frame arcs between the endpoints are considered and the one yielding the
    smaller polygon (the void cap) is used; the larger polygon is its
    complement across the frame.

    Parameters
    ----------
    ring : (N, 2) ndarray
        Ring vertices in (lon, lat) degrees.
    lon_min, lon_max, lat_min, lat_max : float
        Region frame (the gridding region of the source GMT grid).

    Returns
    -------
    (M, 2) ndarray
        Closed ring (first vertex == last vertex).
    """
    ring = np.asarray(ring, dtype=float)
    if len(ring) < 3:
        return ring
    if np.allclose(ring[0], ring[-1]):
        return ring

    xi, xa = lon_min, lon_max
    yi, ya = lat_min, lat_max
    W = xa - xi
    H = ya - yi
    P = 2.0 * (W + H)

    def perimeter_t(p):
        """Clockwise frame coordinate in [0, P) starting at (xi, yi)."""
        x, y = p
        if np.isclose(y, ya):            # top edge, moving west
            return W + H + (xa - x)
        if np.isclose(x, xi):            # left edge, moving south
            return 2 * W + H + (ya - y)
        if np.isclose(y, yi):            # bottom edge, moving east
            return x - xi
        if np.isclose(x, xa):            # right edge, moving north
            return W + (y - yi)
        return 0.0

    def frame_point(t):
        """Point on the frame at clockwise perimeter offset t in [0, P)."""
        t = np.mod(t, P)
        if t < W:
            return np.array([xi + t, yi])       # bottom: east
        if t < W + H:
            return np.array([xa, yi + t - W])   # right: north
        if t < 2 * W + H:
            return np.array([xa - (t - W - H), ya])  # top: west
        return np.array([xi, ya - (t - 2 * W - H)])  # left: south

    def frame_arc(t0, t1):
        """Polyline of the clockwise frame arc from t0 to t1 (t in [0, P)).

        The arc is a sequence of straight axis-aligned segments, so only the
        frame corners strictly between the endpoints (plus the endpoints)
        are needed -- no dense stepping.
        """
        dt = np.mod(t1 - t0, P)
        corners = sorted([W, W + H, 2 * W + H])
        ticks = [t0]
        tmax = t0 + dt
        for c in corners:
            for cfull in (c, c + P):
                if t0 < cfull < tmax - 1e-12:
                    ticks.append(cfull)
        ticks.append(tmax)
        return np.array([frame_point(t) for t in ticks])

    t_start = perimeter_t(ring[-1])   # where the ring last touches the frame
    t_stop = perimeter_t(ring[0])     # where the ring first touches the frame
    # Clockwise-increasing-frame arc from ring[-1] to ring[0].
    arc_cw = frame_arc(t_start, t_stop)
    # Counter-clockwise arc (reverse of the clockwise arc from ring[0] to
    # ring[-1]), also running from ring[-1] back to ring[0].
    arc_ccw = frame_arc(t_stop, t_start)[::-1]
    if arc_cw.ndim != 2 or arc_ccw.ndim != 2 or len(arc_cw) < 2 or len(arc_ccw) < 2:
        return np.vstack([ring, ring[0]])   # fallback: straight chord

    poly_cw = np.vstack([ring, arc_cw[1:]])
    poly_ccw = np.vstack([ring, arc_ccw[1:]])

    def signed_area(poly):
        x = poly[:, 0]
        y = poly[:, 1]
        return 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])

    # The two frame arcs between the endpoints partition the frame, so the
    # two candidate polygons are "void cap" and "(whole frame minus cap)".
    # The void is the *smaller* of the two (grdcontour rings enclose the
    # small edge-touching holes; a ring that would fill most of the region is
    # the complement).  grdcontour does not guarantee a fixed winding, so
    # compare magnitudes, not signs.
    a_cw = signed_area(poly_cw)
    a_ccw = signed_area(poly_ccw)
    if abs(a_cw) <= abs(a_ccw):
        return poly_cw
    return poly_ccw


def rasterize_rings(rings, lon_min, lon_max, lat_min, lat_max, resolution):
    """Rasterise polygon rings onto a boolean mask using scanline fill.

    Each ring is closed with :func:`_close_ring` (open grdcontour contours are
    extended back to the frame edge).  A horizontal scan line is drawn through
    the centre of every latitude row and, for each ring, the x-coordinates
    where it crosses ring edges are collected and sorted; cells between
    successive crossings are filled (even-odd rule, which natively renders
    islands/holes inside a ring).

    Parameters
    ----------
    rings : list of (N, 2) arrays
        Ring vertices in (lon, lat) degrees.
    lon_min, lon_max, lat_min, lat_max : float
        Geographic extent of the mask grid.
    resolution : float
        Raster cell size in degrees.

    Returns
    -------
    mask : ndarray (ny, nx), bool
        True where a cell centre lies inside a void polygon.
    lon_centers : ndarray (nx,)
        Longitude of each cell centre (degrees).
    lat_centers : ndarray (ny,)
        Latitude of each cell centre (degrees).
    """
    nx = int(round((lon_max - lon_min) / resolution)) + 1
    ny = int(round((lat_max - lat_min) / resolution)) + 1
    lon_centers = lon_min + np.arange(nx) * resolution
    lat_centers = lat_min + np.arange(ny) * resolution

    mask = np.zeros((ny, nx), dtype=bool)

    for ring in rings:
        ring = np.asarray(ring, dtype=float)
        if len(ring) < 3:
            continue
        ring = _close_ring(ring, lon_min, lon_max, lat_min, lat_max)
        # Edge segments (first vertex == last vertex after closing).
        x1 = ring[:-1, 0]
        y1 = ring[:-1, 1]
        x2 = ring[1:, 0]
        y2 = ring[1:, 1]
        lo = np.minimum(y1, y2)
        hi = np.maximum(y1, y2)

        for iy, y in enumerate(lat_centers):
            # Edges straddling this scan line (half-open rule avoids double
            # counting a crossing exactly on a vertex).
            use = (y >= lo) & (y < hi) & (hi > lo)
            if not use.any():
                continue
            t = (y - y1[use]) / (y2[use] - y1[use])
            xs = x1[use] + t * (x2[use] - x1[use])
            xs = np.sort(xs)
            # Pair intersections; fill cells between consecutive crossings.
            for k in range(0, xs.size - 1, 2):
                xa, xb = xs[k], xs[k + 1]
                jj = np.flatnonzero((lon_centers >= xa) & (lon_centers <= xb))
                if jj.size:
                    mask[iy, jj] = True
    return mask, lon_centers, lat_centers


def _ring_bounds(rings):
    """Union bounding box of every ring, with a half-cell margin."""
    xs = np.concatenate([r[:, 0] for r in rings]) if rings else np.array([0.0])
    ys = np.concatenate([r[:, 1] for r in rings]) if rings else np.array([0.0])
    return (float(xs.min()), float(xs.max()),
            float(ys.min()), float(ys.max()))


# ---------------------------------------------------------------------------
# Public interface used by cpd_est.py
# ---------------------------------------------------------------------------
def default_mask(path=None, resolution=DEFAULT_RESOLUTION):
    """Load the void polygons and rasterise them onto a uniform mask grid.

    Parameters
    ----------
    path : str, optional
        Path to the OGR/GMT polygon file (``void_polygons.gmt``).  Defaults to
        ``void_polygons.gmt`` next to this module.
    resolution : float, optional
        Raster cell size in degrees (default 0.01).

    Returns
    -------
    mask : ndarray (ny, nx), bool
        True where the cell centre lies inside a void polygon.
    lon_edges : ndarray (nx + 1,)
        Longitude grid edges (degrees), cell ``j`` spans ``[edges[j], edges[j+1]]``.
    lat_edges : ndarray (ny + 1,)
        Latitude grid edges (degrees), cell ``i`` spans ``[edges[i], edges[i+1]]``.
    """
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'void_polygons.gmt')
    rings = read_polygons(path)
    if not rings:
        raise ValueError(f'No polygon segments found in {path}')
    lon_min, lon_max, lat_min, lat_max = _ring_bounds(rings)
    mask, lon_centers, lat_centers = rasterize_rings(
        rings, lon_min, lon_max, lat_min, lat_max, resolution)
    # Rebuild as edge-anchored cell grid (cell centres = midpoint of edges).
    nx = mask.shape[1]
    ny = mask.shape[0]
    lon_edges = lon_centers[0] - resolution / 2.0 + np.arange(nx + 1) * resolution
    lat_edges = lat_centers[0] - resolution / 2.0 + np.arange(ny + 1) * resolution
    return mask, lon_edges, lat_edges


def window_mask_fraction(mask, lon_edges, lat_edges, lon, lat, hw_lon, hw_lat):
    """Fraction of a square window footprint that falls inside void polygons.

    The window is centred on (``lon``, ``lat``) with half-widths ``hw_lon``
    (degrees of longitude) and ``hw_lat`` (degrees of latitude).  The fraction
    is estimated by sampling the rasterised mask on every mask-cell centre
    that lies inside the window footprint:

        fraction = (# void cells inside window) / (# cells inside window)

    A window fully on valid data returns 0; one fully covering a void area
    returns 1.

    Parameters
    ----------
    mask : ndarray (ny, nx), bool
        Void mask from :func:`default_mask`.
    lon_edges, lat_edges : ndarray
        Grid edge coordinates (degrees).
    lon, lat : float
        Window centre (degrees).
    hw_lon, hw_lat : float
        Window half-widths along lon/lat in degrees (>= 0).

    Returns
    -------
    float
        Void fraction in [0, 1].
    """
    if hw_lon <= 0 or hw_lat <= 0:
        return 0.0
    lon_centers = 0.5 * (lon_edges[:-1] + lon_edges[1:])
    lat_centers = 0.5 * (lat_edges[:-1] + lat_edges[1:])
    jj = np.flatnonzero((lon_centers >= lon - hw_lon) & (lon_centers <= lon + hw_lon))
    ii = np.flatnonzero((lat_centers >= lat - hw_lat) & (lat_centers <= lat + hw_lat))
    if ii.size == 0 or jj.size == 0:
        return 0.0
    sub = mask[np.ix_(ii, jj)]
    total = sub.size
    voided = int(sub.sum())
    return voided / total


def export_shapefile(shp_path=None, gmt_path=None):
    """Write the void polygons to an ESRI Shapefile using pyshp.

    Each GMT ring is closed along the region frame (the small polygon is
    kept), so the .shp geometry matches the rasterised void mask exactly.

    Parameters
    ----------
    shp_path : str, optional
        Output .shp path (or base path without extension). Defaults to
        ``void_polygons.shp`` next to the GMT source.
    gmt_path : str, optional
        Source OGR/GMT polygon file. Defaults to ``void_polygons.gmt``
        next to this module.

    Returns
    -------
    str
        Path of the written .shp file (.shx and .dbf written alongside).
    """
    if gmt_path is None:
        gmt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                'void_polygons.gmt')
    rings = read_polygons(gmt_path)
    if not rings:
        raise ValueError(f'No polygon segments found in {gmt_path}')
    if shp_path is None:
        shp_path = os.path.join(os.path.dirname(os.path.abspath(gmt_path)),
                                'void_polygons.shp')
    if not os.path.isdir(os.path.dirname(os.path.abspath(shp_path))):
        raise ValueError(f'Output directory does not exist: {os.path.dirname(shp_path)}')
    lon_min, lon_max, lat_min, lat_max = _ring_bounds(rings)
    try:
        import shapefile
    except ImportError:
        raise ImportError('pyshp is required for shapefile export '
                          '(pip install pyshp)')
    base = os.path.splitext(shp_path)[0]
    w = shapefile.Writer(base, shapeType=shapefile.POLYGON)
    w.field('id', 'N', size=10)
    w.field('level', 'F', size=10, decimal=4)
    for k, ring in enumerate(rings):
        r = _close_ring(np.asarray(ring, float),
                        lon_min, lon_max, lat_min, lat_max)
        w.poly([r.tolist()])
        w.record(k, 0.5)
    w.close()
    return shp_path


# ===========================================================================
# REGION SELECTION (lon/lat box or polygon file)
# ===========================================================================
KM_PER_DEG = 111.32
BUFFER_FRACTION = 0.125   # shapefile buffer / shorter side of its enclosing rectangle


class _Shape:
    """Same attributes as a pyshp polygon, so cpd_est can draw it."""
    shapeType = 5

    def __init__(self, points, parts=(0,)):
        self.points, self.parts = list(points), list(parts)


class Region:
    def __init__(self, shapes, name):
        self.shapes, self.name = shapes, name
        pts = np.array([p[:2] for s in shapes for p in s.points], float)
        self.bounds = (*pts.min(0), *pts.max(0))  # lon_min, lat_min, lon_max, lat_max
        x0, y0, x1, y1 = self.bounds
        if not (-180 <= x0 < x1 <= 180 and -90 <= y0 < y1 <= 90):
            raise ValueError(f'Region is not valid lon/lat: {self.bounds}. '
                             'Check min < max, or reproject the shapefile to WGS84.')

    @classmethod
    def from_box(cls, lon_min, lon_max, lat_min, lat_max):
        if lon_min >= lon_max or lat_min >= lat_max:
            raise ValueError('Each minimum must be smaller than its maximum.')
        ring = [(lon_min, lat_min), (lon_min, lat_max), (lon_max, lat_max),
                (lon_max, lat_min), (lon_min, lat_min)]
        return cls([_Shape(ring)], 'lon/lat box')

    @classmethod
    def from_file(cls, path):
        if path.lower().endswith('.gmt'):
            shapes = [_Shape(r) for r in read_polygons(path) if len(r) >= 3]
        else:
            import shapefile
            prj = os.path.splitext(path)[0] + '.prj'
            if os.path.exists(prj):
                with open(prj, errors='ignore') as f:
                    if f.read().lstrip().upper().startswith(('PROJCS', 'PROJCRS')):
                        raise ValueError('Shapefile uses projected coordinates. '
                                         'Reproject it to geographic WGS84 first.')
            with shapefile.Reader(path) as sf:
                shapes = [_Shape(s.points, s.parts) for s in sf.shapes()
                          if s.shapeType in (5, 15, 25)]
        shapes = [s for s in shapes if len(s.points) >= 3]
        if not shapes:
            raise ValueError('No polygons found in the file.')
        return cls(shapes, os.path.basename(path))

    def contains(self, lonlat):
        """True where a point is inside any polygon; rings within one are holes."""
        lonlat = np.asarray(lonlat, float)[:, :2]
        inside = np.zeros(len(lonlat), bool)
        for s in self.shapes:
            one = np.zeros(len(lonlat), bool)
            ends = list(s.parts) + [len(s.points)]
            for a, b in zip(ends[:-1], ends[1:]):
                if b - a >= 3:
                    ring = np.array([p[:2] for p in s.points[a:b]], float)
                    near = np.all((lonlat >= ring.min(0)) & (lonlat <= ring.max(0)), axis=1)
                    if near.any():
                        one[near] ^= Path(ring).contains_points(lonlat[near])
            inside |= one
        return inside

    def size_km(self):
        """(width, height, area) of the region: bounding-box sides and polygon area."""
        x0, y0, x1, y1 = self.bounds
        kx = KM_PER_DEG * np.cos(np.radians((y0 + y1) / 2.0))
        area = 0.0
        for s in self.shapes:
            signed = 0.0  # holes wind the other way, so they subtract
            ends = list(s.parts) + [len(s.points)]
            for a, b in zip(ends[:-1], ends[1:]):
                if b - a >= 3:
                    p = np.array([q[:2] for q in s.points[a:b]], float)
                    x, y = (p[:, 0] - x0) * kx, (p[:, 1] - y0) * KM_PER_DEG
                    signed += 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
            area += abs(signed)
        return (x1 - x0) * kx, (y1 - y0) * KM_PER_DEG, area

    def auto_buffer_km(self):
        """Buffer added on every side of the enclosing rectangle, proportional to
        the shape's size.  With the automatic WFT window (1/5 of the shorter side
        of the loaded area), 1/8 of the shape's shorter side is half a window."""
        width, height, _ = self.size_km()
        return float(BUFFER_FRACTION * min(width, height))

    def clip(self, data, margin_km=0.0):
        """Rows of (lon, lat, z) inside the smallest lon/lat rectangle enclosing
        the region, optionally widened by margin_km on every side."""
        lon, lat = data[:, 0], data[:, 1]
        if np.abs(lon).max() > 180 or np.abs(lat).max() > 90:
            raise ValueError('Data coordinates are not lon/lat degrees.')
        x0, y0, x1, y1 = self.bounds
        dlat = margin_km / KM_PER_DEG
        top = min(max(abs(y0), abs(y1)) + dlat, 89.0)
        dlon = dlat / np.cos(np.radians(top))
        keep = ((lon >= x0 - dlon) & (lon <= x1 + dlon) &
                (lat >= y0 - dlat) & (lat <= y1 + dlat))
        if not keep.any():
            raise ValueError(
                f'No data inside the region. Data covers lon {lon.min():.3f}..{lon.max():.3f}, '
                f'lat {lat.min():.3f}..{lat.max():.3f}.')
        return data[keep]


def ask_region(root, data, filename, shape_path=''):
    """Ask what to load from an opened file.

    Returns 'full', (Region, margin_km), or None if cancelled.
    """
    from tkinter import ttk, filedialog, messagebox
    win = tk.Toplevel(root)
    win.title('What should be loaded?')
    win.configure(bg=ttk.Style().lookup('TFrame', 'background') or BG_PANEL)
    win.transient(root)
    win.resizable(False, False)
    extent = (data[:, 0].min(), data[:, 0].max(), data[:, 1].min(), data[:, 1].max())
    ttk.Label(win, text=f'{filename}: {len(data)} points\n'
                        f'Longitude {extent[0]:.4f} to {extent[1]:.4f}\n'
                        f'Latitude {extent[2]:.4f} to {extent[3]:.4f}').grid(
        row=0, column=0, columnspan=2, sticky='w', padx=10, pady=8)
    labels = ['Min longitude', 'Max longitude', 'Min latitude', 'Max latitude']
    entries = []
    for i, (text, value) in enumerate(zip(labels, extent)):
        ttk.Label(win, text=text).grid(row=i + 1, column=0, sticky='w', padx=10, pady=2)
        e = ttk.Entry(win, width=16)
        e.insert(0, f'{value:.4f}')
        e.grid(row=i + 1, column=1, padx=10, pady=2)
        entries.append(e)
    shp, result = tk.StringVar(value=shape_path), []

    def browse():
        p = filedialog.askopenfilename(parent=win, filetypes=[('Polygons', '*.shp *.gmt')])
        if p:
            shp.set(p)

    ttk.Button(win, text='Choose shapefile...', command=browse).grid(row=5, column=0, padx=10, pady=6)
    ttk.Button(win, text='Clear shapefile', command=lambda: shp.set('')).grid(row=5, column=1)
    ttk.Label(win, textvariable=shp, wraplength=360).grid(row=6, column=0, columnspan=2, padx=10)
    ttk.Label(win, text='With a shapefile, the rectangle enclosing it is loaded.').grid(
        row=7, column=0, columnspan=2)
    ttk.Label(win, text='Buffer (km, blank = auto for shapefile)').grid(row=8, column=0, sticky='w', padx=10)
    buffer_entry = ttk.Entry(win, width=16)
    buffer_entry.grid(row=8, column=1, padx=10, pady=4)
    def load_area():
        try:
            region = (Region.from_file(shp.get()) if shp.get() else
                      Region.from_box(*(float(e.get()) for e in entries)))
            text = buffer_entry.get().strip()
            auto = region.auto_buffer_km() if shp.get() else 0.0
            margin = float(text) if text else auto
            if margin < 0:
                raise ValueError('Buffer cannot be negative.')
            region.clip(data, margin)  # fails early if no data inside
        except Exception as ex:
            messagebox.showerror('Region', str(ex), parent=win)
            return
        result.append((region, margin))
        win.destroy()

    def load_full():
        result.append('full')
        win.destroy()

    bar = ttk.Frame(win)
    bar.grid(row=10, column=0, columnspan=2, pady=10)
    ttk.Button(bar, text='Load selected area', command=load_area).pack(side='left', padx=4)
    ttk.Button(bar, text='Load full dataset', command=load_full).pack(side='left', padx=4)
    ttk.Button(bar, text='Cancel', command=win.destroy).pack(side='left', padx=4)
    win.update_idletasks()  # centre over the main window
    win.geometry(f'+{root.winfo_rootx() + (root.winfo_width() - win.winfo_reqwidth()) // 2}'
                 f'+{root.winfo_rooty() + (root.winfo_height() - win.winfo_reqheight()) // 3}')
    win.wait_visibility()
    win.grab_set()
    root.wait_window(win)
    return result[0] if result else None


# -------------------------------------------------------------------
# FUNCTION: read_grd(path)
# PURPOSE: Read a Surfer DSAA ASCII grid file (.grd).
# PARAMETERS: path
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# --------------------------------------------------------------------
def read_grd(path):
    """Read a Surfer DSAA ASCII grid file (.grd).

    The DSAA format is a five-line ASCII header followed by the grid values:
        Line 1: 'DSAA' (format identifier)
        Line 2: nx ny (number of columns and rows)
        Line 3: xmin xmax (x-axis range)
        Line 4: ymin ymax (y-axis range)
        Line 5: zmin zmax (value range, informational only)
        Remaining lines: grid values in row-major order (ny rows, nx columns)

    Parameters
    ----------
    path : str
        Path to the .grd file.

    Returns
    -------
    data : ndarray (ny, nx)
        Grid of values read from the file.
    xmin, xmax : float
        Minimum and maximum x-coordinates.
    ymin, ymax : float
        Minimum and maximum y-coordinates.
    """
    with open(path) as f:
        assert f.readline().strip() == 'DSAA'
        nx, ny = map(int, f.readline().split())
        xmin, xmax = map(float, f.readline().split())
        ymin, ymax = map(float, f.readline().split())
        zmin, zmax = map(float, f.readline().split())
        data = np.loadtxt(f)
    data = data.reshape((ny, nx))
    data[data == 99999.0] = np.nan
    data[data == 88888.0] = np.nan
    return data, xmin, xmax, ymin, ymax


# ===========================================================================
# SECTION 2: SPECTRAL ANALYSIS ENGINE
# Contains the core geophysical algorithms:
#   - Fractal exponent (β) optimization for CPD-EST
#   - Geotherm computation
#   - Map projection (Transverse Mercator)
#   - Windowed Fourier Transform (WFT) and Continuous Wavelet Transform (CWT)
#   - Linear spectral fitting for source depth estimation
#   - Curie-Point Depth (CPD) calculation
# ===========================================================================
# -----------------------------------------------------------------------------
# FUNCTION: optimize_beta_cpd_est(wavenumber, log_power, beta_range=None, zt_range=None, z0_range=None)
# PURPOSE: Find the optimal fractal exponent β for a CPD-EST power spectrum.
# PARAMETERS: wavenumber, log_power, beta_range, zt_range, z0_range
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def optimize_beta_cpd_est(wavenumber, log_power, beta_range=None, zt_range=None, z0_range=None):
    """Find the optimal fractal exponent β for a CPD-EST power spectrum.

    The fractal-corrected spectral model assumes the power spectrum of a
    fractal magnetic source ensemble follows P(k)  k^{-β}, where β >= 0
    is the fractal exponent (spectral slope parameter).  The defractal
    correction modifies the observed log-power spectrum by adding a
    correction term:

        Top-depth (Zt) at high wavenumber:
            y = ln(P) + (β - 1)/2 * ln(k)

        Centroid-depth (Z0) at low wavenumber:
            y = ln(P) + (β - 1)/2 * ln(k) - ln(k)

    Three modes are supported:

    1. **Random magnetisation** (β = 0): No fractal correction applied.
       The spectrum is used as-is for the Zt and Z0 linear fits.

    2. **Fixed β**: The user supplies a constant fractal exponent.

    3. **Auto-β** (iterative Newton-Raphson):
       a. An initial estimate at β = 0 is obtained via OLS regression of
          the defractured spectrum to yield preliminary Zt and Z0 values.
       b. A coarse grid search over β in [1.0, 4.0] in steps of 0.1 tests
          each candidate, with corrected spectra fitted by linear
          regression across the Zt and Z0 wavenumber ranges and evaluated
          by R^2, selecting the β that minimises the residual standard
          error (misfit) of the Zt fit, using the average R^2 of Zt and Z0
          as a tiebreaker.
       c. β is then updated through a Newton-Raphson step, informed by the
          slope of the log-power versus log-k relationship across the full
          wavenumber range (with a bisection fallback to ensure monotonic
          improvement).
       d. Iterated until the R^2 of the Zt regression exceeds 0.995 or a
          maximum of 30 iterations is reached.

    Parameters
    ----------
    wavenumber : ndarray
        Wavenumber array (1/km) from the windowed spectrum.
    log_power : ndarray
        ln(power) spectrum values.
    β_range : array-like, optional
        Candidate β values for the coarse grid search.  Default 1.0-4.0
        in 0.1 steps.
    zt_range : tuple (start_frac, end_frac), optional
        Fractional index range for Zt (high-wavenumber) fitting.
    z0_range : tuple (start_frac, end_frac), optional
        Fractional index range for Z0 (low-wavenumber) fitting.

    Returns
    -------
    best_b : float
        Optimal fractal exponent (0 if random-magnetisation model is
        selected by the caller).
    best_r2 : float
        Average R^2 of the Zt and Z0 fits at best_b.
    best_misfit : float
        Residual standard error of the Zt fit at best_b.
    """
    # --- Convert fractional range specs into integer bin indices ---
    # nw: total number of wavenumber bins in the spectrum
    nw = len(wavenumber)

    # zt_s, zt_e: start/end bin indices for Zt (high-wavenumber, shallow source) fitting
    if zt_range is None:
        zt_s, zt_e = max(1, int(nw * 0.30)), min(nw, int(nw * 0.70))
    else:
        lo, hi = min(zt_range), max(zt_range)
        zt_s, zt_e = max(1, int(nw * lo)), min(nw, int(nw * hi))

    # z0_s, z0_e: start/end bin indices for Z0 (low-wavenumber, centroid depth) fitting
    if z0_range is None:
        z0_s, z0_e = max(1, int(nw * 0.05)), min(nw, int(nw * 0.25))
    else:
        lo, hi = min(z0_range), max(z0_range)
        z0_s, z0_e = max(1, int(nw * lo)), min(nw, int(nw * hi))

    # idx_zt: boolean mask selecting Zt wavenumber bins (high-wavenumber range)
    # idx_z0: boolean mask selecting Z0 wavenumber bins (low-wavenumber range)
    idx_zt = np.zeros(nw, dtype=bool); idx_zt[zt_s:zt_e] = True
    idx_z0 = np.zeros(nw, dtype=bool); idx_z0[z0_s:z0_e] = True

    # Need at least 3 data points in each range for a meaningful linear regression
    if idx_zt.sum() < 3 or idx_z0.sum() < 3:
        return 3.0, np.nan, np.nan

    # valid: boolean mask - True where log_power is not a sentinel/NaN value
    valid = log_power > -9990

    # k: internal wavenumber in rad/km for β optimisation (k = 2IEUR x freq)
    #    Small epsilon (1e-30) prevents log(0) in subsequent calculations
    k = wavenumber * 2.0 * np.pi + 1e-30

    # ln_k: precomputed ln(k) array used in the fractal correction terms
    ln_k = np.log(k)

    # ------------------------------------------------------------------
    # Helper: Zt misfit (residual std error) at a given β
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _zt_misfit(b)
# PURPOSE: Compute residual standard error of the Zt linear fit for fractal exponent b.
# PARAMETERS: b
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _zt_misfit(b):
        """Compute residual standard error of the Zt linear fit for fractal exponent b.

        Applies the fractal correction: y = ln(P) + (b-1)/2 * ln(k)
        Then fits a line y = slope*k + intercept in the Zt wavenumber range.
        The slope must be negative (physically: deeper sources -> steeper decay).
        Returns inf if the fit is degenerate or slope is non-negative.

        Parameters
        ----------
        b : float
            Fractal exponent β candidate value.

        Returns
        -------
        float
            Root-mean-square residual of the linear fit (inf if degenerate).
        """
        # y_zt: fractal-corrected log-amplitude in the Zt wavenumber range
        y_zt = log_power[idx_zt] + (b - 1) / 2.0 * ln_k[idx_zt]

        # v: boolean mask - True where y_zt is finite, not sentinel, and not NaN
        v = np.isfinite(y_zt) & valid[idx_zt] & (y_zt > -9990)
        if v.sum() < 3:
            return np.inf

        # kt: wavenumber values (rad/km) within the Zt range, valid points only
        kt = k[idx_zt][v]
        # yt: fractal-corrected log-amplitude values, valid points only
        yt = y_zt[v]

        # coeffs: linear fit coefficients [slope, intercept] via OLS
        #   slope ~= -Zt (negative for physically meaningful depth)
        coeffs = np.polyfit(kt, yt, 1)
        if coeffs[0] >= 0:
            return np.inf  # Physically invalid: slope must be negative for depth estimation

        # ss_res: sum of squared residuals (observed - fitted)
        ss_res = np.sum((yt - np.polyval(coeffs, kt)) ** 2)
        # Return root-mean-square residual as misfit measure
        return np.sqrt(ss_res / len(kt))

    # ------------------------------------------------------------------
    # Helper: R^2 of Zt fit at a given β
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _zt_r2(b)
# PURPOSE: Compute R^2 (coefficient of determination) of the Zt linear fit.
# PARAMETERS: b
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _zt_r2(b):
        """Compute R^2 (coefficient of determination) of the Zt linear fit.

        Parameters
        ----------
        b : float
            Fractal exponent β candidate value.

        Returns
        -------
        float
            R^2 value (-1 if fit is degenerate).
        """
        # y_zt: fractal-corrected log-amplitude in the Zt wavenumber range
        y_zt = log_power[idx_zt] + (b - 1) / 2.0 * ln_k[idx_zt]
        v = np.isfinite(y_zt) & valid[idx_zt] & (y_zt > -9990)
        if v.sum() < 3:
            return -1.0
        kt = k[idx_zt][v]
        yt = y_zt[v]
        coeffs = np.polyfit(kt, yt, 1)
        if coeffs[0] >= 0:
            return -1.0
        # ss_res: sum of squared residuals (observed - fitted)
        ss_res = np.sum((yt - np.polyval(coeffs, kt)) ** 2)
        # ss_tot: total sum of squares (observed - mean)
        ss_tot = np.sum((yt - yt.mean()) ** 2)
        # R^2 = 1 - ss_res/ss_tot (1.0 = perfect fit, 0.0 = no better than mean)
        return 1 - ss_res / ss_tot if ss_tot > 0 else 0

    # ------------------------------------------------------------------
    # Helper: full Zt + Z0 evaluation (returns misfit, avg_r2)
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _eval(b)
# PURPOSE: Evaluate both Zt and Z0 fits simultaneously for a given β.
# PARAMETERS: b
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _eval(b):
        """Evaluate both Zt and Z0 fits simultaneously for a given β.

        Returns (misfit, avg_r2) where misfit is the Zt residual std error
        and avg_r2 is the average of Zt and Z0 R^2 values.

        Parameters
        ----------
        b : float
            Fractal exponent β candidate value.

        Returns
        -------
        misfit : float
            Residual standard error of the Zt linear fit.
        avg_r2 : float
            Average of Zt and Z0 R^2 values.
        """
        # y_full: fractal-corrected log-amplitude for the entire wavenumber range
        y_full = log_power + (b - 1) / 2.0 * ln_k

        # --- Zt fit (high-wavenumber, shallow source) ---
        kt = k[idx_zt]
        yt = y_full[idx_zt]
        v = np.isfinite(yt) & valid[idx_zt] & (yt > -9990)
        if v.sum() < 3:
            return np.inf, -1.0
        # coeffs_zt: linear fit [slope, intercept] - slope ~= -Zt
        coeffs_zt = np.polyfit(kt[v], yt[v], 1)
        if coeffs_zt[0] >= 0:
            return np.inf, -1.0
        ss_res = np.sum((yt[v] - np.polyval(coeffs_zt, kt[v])) ** 2)
        ss_tot = np.sum((yt[v] - yt[v].mean()) ** 2)
        r2_zt = 1 - ss_res / ss_tot if ss_tot > 0 else 0
        misfit = np.sqrt(ss_res / len(kt[v]))

        # --- Z0 fit (low-wavenumber, centroid depth) ---
        # y0: additional -ln(k) term for centroid depth estimation (Eq. 12)
        y0 = y_full[idx_z0] - ln_k[idx_z0]
        k0 = k[idx_z0]
        v0 = np.isfinite(y0) & valid[idx_z0] & (y0 > -9990)
        if v0.sum() >= 3:
            # coeffs_z0: linear fit [slope, intercept] - slope ~= -Z0
            coeffs_z0 = np.polyfit(k0[v0], y0[v0], 1)
            if coeffs_z0[0] >= 0:
                r2_z0 = r2_zt  # Fall back to Zt R^2 if Z0 fit is degenerate
            else:
                ss_res0 = np.sum((y0[v0] - np.polyval(coeffs_z0, k0[v0])) ** 2)
                ss_tot0 = np.sum((y0[v0] - y0[v0].mean()) ** 2)
                r2_z0 = 1 - ss_res0 / ss_tot0 if ss_tot0 > 0 else 0
        else:
            r2_z0 = r2_zt
        return misfit, (r2_zt + r2_z0) / 2.0

    # ==================================================================
    # Phase 1: Initial estimate at β = 0 via OLS regression
    #   The defractured spectrum at β = 0 is:
    #       y = ln(P) - 1/2 ln(k)
    #   A preliminary OLS fit of y vs k in the Zt range gives initial
    #   depth estimates that anchor the Newton-Raphson search.
    # ==================================================================

    # y_zt_0: defractured spectrum at β = 0 (no fractal correction, just -0.5*ln(k))
    y_zt_0 = log_power[idx_zt] - 0.5 * ln_k[idx_zt]

    # v0: boolean mask - True where y_zt_0 is finite and valid
    v0 = np.isfinite(y_zt_0) & valid[idx_zt] & (y_zt_0 > -9990)
    if v0.sum() >= 3:
        # coeffs_prelim: OLS fit [slope, intercept] of defractured spectrum vs k
        coeffs_prelim = np.polyfit(k[idx_zt][v0], y_zt_0[v0], 1)
        # Use the preliminary slope to estimate an initial β:
        # slope ~= -(β+1)/2 * mean(ln k) in the Zt range, so
        # β_init ~= -2*slope/mean(ln k) - 1  (rough but serviceable)
        mean_lnk = np.mean(ln_k[idx_zt][v0])
        if abs(mean_lnk) > 1e-10 and coeffs_prelim[0] < 0:
            b_init = float(np.clip(-2.0 * coeffs_prelim[0] / mean_lnk - 1.0,
                                   1.0, 4.0))
        else:
            b_init = 2.0  # Default if slope is non-negative or degenerate
    else:
        b_init = 2.0  # Default if insufficient valid points

    # ==================================================================
    # Phase 2: Coarse grid search over β in [1.0, 4.0] in 0.1 steps
    #   Tests each candidate, selecting the β that minimises the Zt
    #   misfit (residual standard error), using average R^2 of Zt and Z0
    #   as a tiebreaker.
    # ==================================================================
    if beta_range is None:
        beta_range = np.arange(1.0, 4.05, 0.1)

    # best_b_grid: best β found during grid search ( initialised to Phase 1 estimate)
    best_b_grid = b_init
    # best_misfit_grid: minimum Zt misfit found so far (inf initially)
    best_misfit_grid = _zt_misfit(b_init)
    # best_r2_grid: best average R^2 found so far (used as tiebreaker)
    best_r2_grid = -1.0

    for b in beta_range:
        # m: Zt residual standard error for this candidate β
        m = _zt_misfit(b)
        if m < best_misfit_grid:
            # New best: strictly lower misfit
            best_misfit_grid = m
            best_b_grid = b
            _, avg_r2 = _eval(b)
            best_r2_grid = avg_r2
        elif np.isclose(m, best_misfit_grid, rtol=0.01):
            # Tie: misfit within 1% - use higher average R^2 as tiebreaker
            _, avg_r2 = _eval(b)
            if avg_r2 > best_r2_grid:
                best_r2_grid = avg_r2
                best_b_grid = b

    # ==================================================================
    # Phase 3: Newton-Raphson refinement
    #   Informed by the gradient of the Zt misfit w.r.t. β in the Zt
    #   wavenumber range.  Bisection fallback ensures monotonic
    #   improvement.  Iterated until R^2(Zt) > 0.995 or max 30
    #   iterations.
    # ==================================================================

    # eps: step size for central-difference approximation of dA*/dβ
    eps = 0.01
    # max_nr_iter: maximum number of Newton-Raphson iterations
    max_nr_iter = 30
    # r2_target: convergence threshold - stop when Zt R^2 exceeds this
    r2_target = 0.995
    # b: current β value (starts at grid-search best)
    b = best_b_grid

    for _iter in range(max_nr_iter):
        # m_curr: Zt misfit (residual std error) at current β
        m_curr = _zt_misfit(b)
        # r2_curr: Zt R^2 at current β
        r2_curr = _zt_r2(b)

        # Convergence: R^2 of Zt regression exceeds target
        if r2_curr >= r2_target:
            break

        if m_curr == np.inf:
            break

        # --- Analytical gradient of misfit w.r.t. β ---
        # y_zt: fractal-corrected spectrum at current β in the Zt range
        y_zt = log_power[idx_zt] + (b - 1) / 2.0 * ln_k[idx_zt]
        v = np.isfinite(y_zt) & valid[idx_zt] & (y_zt > -9990)
        if v.sum() < 3:
            break

        # kt: wavenumber values (rad/km) in the Zt range, valid points only
        kt = k[idx_zt][v]
        # yt: fractal-corrected log-amplitude values, valid points only
        yt = y_zt[v]
        # coeffs: linear fit [slope, intercept] - slope ~= -Zt
        coeffs = np.polyfit(kt, yt, 1)
        if coeffs[0] >= 0:
            break

        # r: residuals (observed - fitted values from the linear regression)
        r = yt - np.polyval(coeffs, kt)
        # dydb: dy/dβ = 1/2 ln(k) - derivative of the fractal correction w.r.t. β
        dydb = 0.5 * ln_k[idx_zt][v]

        # --- dA*/dβ via central difference on fitted line values ---
        # y_plus/y_minus: fractal-corrected spectrum at β+/-epsilon
        y_plus = log_power[idx_zt] + (b + eps - 1) / 2.0 * ln_k[idx_zt]
        y_minus = log_power[idx_zt] + (b - eps - 1) / 2.0 * ln_k[idx_zt]
        # coeffs_p/coeffs_m: linear fits at β+epsilon and β-epsilon
        coeffs_p = np.polyfit(kt, y_plus[v], 1)
        coeffs_m = np.polyfit(kt, y_minus[v], 1)
        # yhat_p/yhat_m: fitted line values at β+epsilon and β-epsilon
        yhat_p = np.polyval(coeffs_p, kt)
        yhat_m = np.polyval(coeffs_m, kt)
        # dyhat_db: numerical derivative of fitted values w.r.t. β
        dyhat_db = (yhat_p - yhat_m) / (2.0 * eps)

        # n_v: number of valid data points in the Zt range
        n_v = len(kt)
        # grad: gradient of the misfit function w.r.t. β
        grad = np.sum(r * (dydb - dyhat_db)) / (n_v * m_curr)

        if abs(grad) < 1e-12:
            break

        # --- Damped gradient step ---
        # step: β update, damped by current misfit magnitude and clipped to +/-0.5
        step = -grad * min(1.0, abs(m_curr))
        step = np.clip(step, -0.5, 0.5)
        # b_new: candidate β, clipped to valid range [1, 4]
        b_new = float(np.clip(b + step, 1.0, 4.0))

        # m_new: misfit at the candidate β
        m_new = _zt_misfit(b_new)

        if m_new < m_curr:
            # Step improved misfit - accept
            b = b_new
        else:
            # --- Bisection fallback for monotonic improvement ---
            # lo_b, hi_b: bracket around the improved region
            lo_b = min(b, b_new)
            hi_b = max(b, b_new)
            improved = False
            for _ in range(12):
                # mid: bisection midpoint
                mid = (lo_b + hi_b) / 2.0
                m_mid = _zt_misfit(mid)
                if m_mid < m_curr:
                    b = mid
                    improved = True
                    break
                if m_mid > m_curr:
                    hi_b = mid
                else:
                    lo_b = mid
            if not improved:
                break

    # best_b: final optimised β (rounded to nearest 0.1 for consistency)
    best_b = b
    # best_misfit, best_r2: final Zt misfit and average R^2 at best_b
    best_misfit, best_r2 = _eval(best_b)

    # Round to nearest 0.1 step for consistency with the grid search
    best_b = round(best_b * 10) / 10.0

    return best_b, best_r2, best_misfit


# ------------------------------------------------------------------
# geotherm: 1-D steady-state geotherm calculation
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: geotherm(Zc, Ts, Tc, A_microW, b_km, k, Zb)
# PURPOSE: Compute 1D steady-state geotherm.
# PARAMETERS: Zc, Ts, Tc, A_microW, b_km, k, Zb
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def geotherm(Zc, Ts, Tc, A_microW, b_km, k, Zb):
    """Compute 1D steady-state geotherm.

    Solves the steady-state heat equation with exponentially decaying
    radiogenic heat production: A(z) = Amicro exp(-z/b).

    Parameters
    ----------
    Zc : flight altitude (km) - subtracted to get ground-level CPD
    Ts : surface temperature (°C)
    Tc : Curie temperature (°C), default 580 for magnetite)
    A_microW : surface heat production (microW/m^3)
    b_km : heat production e-folding depth (km)
    k : thermal conductivity (W/mK)
    Zb : Curie Point Depth (km, uncorrected for flight altitude)

    Returns
    -------
    z_km : depth array in km (from surface to Zb)
    T : temperature profile in °C
    qs_mW : surface heat flow in mW/m^2
    zb_corrected : CPD corrected for flight altitude (km)
    """
    # A: surface heat production converted to W/m^3
    A = A_microW * 1e-6
    # b: heat production e-folding depth in metres
    b = b_km * 1000
    # zb_corrected: ground-level CPD = Zb - altitude
    zb_corrected = Zb - Zc
    # Zb_m: ground-level CPD in metres
    Zb_m = zb_corrected * 1000

    # --- Surface heat flow (Qs) from the 1-D steady-state geotherm ---
    # Qs = k*(Tc-Ts)/Zb + Amicro*b - (Amicro*b^2/Zb)*(1 - exp(-Zb/b))
    # This accounts for both the conductive gradient and radiogenic heat production
    qs = k * (Tc - Ts) / Zb_m + A * b - (A * b**2 / Zb_m) * (1 - np.exp(-Zb_m / b))
    # qs_mW: surface heat flow converted to mW/m^2
    qs_mW = qs * 1000

    # --- Depth grid for temperature profile ---
    # dlim: depth limit in km (rounded up to even or multiple of 5)
    if zb_corrected < 20:
        dlim = int(np.ceil(zb_corrected / 2) * 2)   # 2 km steps for shallow CPD
    else:
        dlim = int(np.ceil(zb_corrected / 5) * 5)   # 5 km steps for deep CPD

    # z: depth array from surface to dlim, in metres
    z = np.arange(0, dlim * 1000 + 1)
    # z_km: depth array in km (returned for plotting)
    z_km = z / 1000
    # T: temperature at depth z, °C
    # T(z) = Ts + (Qs*z/k) + Amicro*b*(b-z)/k - Amicro*b^2*exp(-z/b)/k
    T = Ts + z * qs / k + A * b * (b - z) / k - A * b**2 * np.exp(-z / b) / k

    return z_km, T, qs_mW, zb_corrected


# ------------------------------------------------------------------
# gradient_qs_uncertainties: propagate CPD uncertainty to gradient/heat flow
#
# The manuscript (3.1/iii, 4.4) reports that the per-window CPD standard
# errors (sigmaZb) are propagated analytically through the geothermal gradient
# and Eq. (12) to gradient/heat-flow uncertainties for every window.
# Gradient (linear):      G = 580 / Zb   ->  sigmaG = 580*sigmaZb / Zb^2
# Heat flow (Eq. 12):     dQs/dZb = 1000*[ -k(Tc-Ts)/Zb_m^2
#                                     + A*b^2*(exp(-Zb_m/b)(1+Zb_m/b)-1)/Zb_m^2 ]
#                         (analytic derivative wrt Zb_km; Zb_m in metres)
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: gradient_qs_uncertainties(zb_km, zbu_km, Ts, Tc, A_microW, b_km, k, altitude=0.0)
# PURPOSE: Propagate CPD standard error to gradient and surface heat flow.
# PARAMETERS: zb_km, zbu_km, Ts, Tc, A_microW, b_km, k, altitude
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def gradient_qs_uncertainties(zb_km, zbu_km, Ts, Tc, A_microW, b_km, k,
                              altitude=0.0):
    """Propagate CPD standard error to gradient and surface heat flow.

    Parameters
    ----------
    zb_km : float or ndarray
        Ground-level Curie-point depth (km).
    zbu_km : float or ndarray
        CPD standard error (km).
    Ts, Tc : float
        Surface and Curie temperatures (°C).
    A_microW : float
        Surface heat production (muW/m^3).
    b_km : float
        Heat production e-folding depth (km).
    k : float
        Thermal conductivity (W/mK).
    altitude : float
        Sensor altitude (km); added back to recover the uncorrected CPD
        used by Eq. (12). Default 0 for ground-level depths.

    Returns
    -------
    grad : float or ndarray
        Geothermal gradient (°C/km, linear approximation 580/Zb).
    grad_unc : float or ndarray
        Gradient standard error (°C/km).
    qs_mW : float or ndarray
        Surface heat flow (mW/m^2) from the 1D steady-state geotherm.
    qs_unc_mW : float or ndarray
        Heat-flow standard error (mW/m^2).
    """
    zb_km = np.asarray(zb_km, dtype=float)
    zbu_km = np.asarray(zbu_km, dtype=float)
    with np.errstate(divide='ignore', invalid='ignore'):
        # Linear gradient: G = 580/Zb  ->  sigmaG = 580*sigmaZb / Zb^2
        grad = 580.0 / zb_km
        grad_unc = np.abs(-580.0 / zb_km ** 2) * zbu_km
        # Eq. (12) using the flight-uncorrected CPD consistent with geotherm()
        A = A_microW * 1e-6          # W/m^3
        b = b_km * 1000              # m
        Zb_m = (zb_km + altitude) * 1000
        qs = (k * (Tc - Ts) / Zb_m + A * b
              - (A * b ** 2 / Zb_m) * (1 - np.exp(-Zb_m / b)))
        qs_mW = qs * 1000
        # dQs/dZb_km (analytic, in mW/m^2 per km)
        dqs = (1000 * (-k * (Tc - Ts) / Zb_m ** 2
                       + A * b ** 2 * (np.exp(-Zb_m / b) * (1 + Zb_m / b) - 1)
                       / Zb_m ** 2))
        qs_unc_mW = np.abs(dqs) * zbu_km
    # scalar passthrough for single values
    if grad.ndim == 0:
        return float(grad), float(grad_unc), float(qs_mW), float(qs_unc_mW)
    return grad, grad_unc, qs_mW, qs_unc_mW


# ------------------------------------------------------------------
# sensitivity_heatflow: one-at-a-time heat-flow parameter sensitivity
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: sensitivity_heatflow(Zb, Ts=32.0, Tc=580.0, A_microW=2.5, b_km=10.0, k=2.5, Zc=0.0, rel_steps=(0.2, 0.4, 2.0, 2.0, 0.2), params=('k', 'A_microW', 'Ts', 'Tc', 'b_km'))
# PURPOSE: One-at-a-time sensitivity of the surface heat flow Qs.
# PARAMETERS: Zb, Ts, Tc, A_microW, b_km, k, Zc, rel_steps, params
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def sensitivity_heatflow(Zb, Ts=32.0, Tc=580.0, A_microW=2.5, b_km=10.0, k=2.5,
                         Zc=0.0, rel_steps=(0.2, 0.4, 2.0, 2.0, 0.2),
                         params=("k", "A_microW", "Ts", "Tc", "b_km")):
    """One-at-a-time sensitivity of the surface heat flow Qs.

    Varies each heat-flow model parameter independently while holding the
    others at their reference values, and reports how the surface heat flow
    Qs (mW/m^2) at a given Curie-point depth Zb responds to a relative
    perturbation of each parameter.  This implements the parameter-
    sensitivity analysis described in Section 4.4 of the manuscript and the
    responses to the reviewers' request that Section 3.7's promised
    analysis be delivered.

    Parameters
    ----------
    Zb : float
        Curie Point Depth in km (uncorrected for flight altitude).
    Ts : float
        Reference surface temperature (°C, default 32).
    Tc : float
        Reference Curie temperature (°C, default 580).
    A_microW : float
        Reference surface heat production (microW/m^3, default 2.5).
    b_km : float
        Reference heat-production e-folding depth (km, default 10).
    k : float
        Reference crustal thermal conductivity (W/mK, default 2.5).
    Zc : float
        Flight altitude in km (default 0).
    rel_steps : tuple
        Perturbation (+/-) applied to each parameter, in the same order as
        `params`.  For the fractional parameters (k, A_microW, b_km) this is
        a relative multiplier; for the temperature parameters (Ts, Tc) it is
        an absolute offset in °C.  The defaults reproduce the ranges of
        Table 3 of the manuscript: k +/-20 % (2.0-3.0 W m> K>), Amicro +/-40 %
        (1.5-3.5 microW m>^3), Ts +/-2 °C, Tc +/-2 °C, b +/-20 %.
    params : tuple
        Parameter names to perturb, each matching a keyword argument of
        :func:`geotherm`.

    Returns
    -------
    dict
        Keys:
        ``reference`` : reference (unperturbed) Qs at Zb in mW/m^2.
        ``results`` : list of dicts, one per parameter, each with keys
        ``param``, ``base``, ``minus``, ``plus``, ``dqs_minus``,
        ``dqs_plus`` (absolute change in mW/m^2), and ``rel_minus``,
        ``rel_plus`` (relative change in %, signed).
        ``sensitivity_order`` : list of parameter names ranked by the
        larger of |rel_minus|, |rel_plus|, descending.
    """
    base_vals = dict(Ts=Ts, Tc=Tc, A_microW=A_microW, b_km=b_km, k=k)

# -----------------------------------------------------------------------------
# FUNCTION: _qs(**kw)
# PURPOSE: Internal implementation function: _qs.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _qs(**kw):
        kwargs = dict(base_vals)
        kwargs.update(kw)
        _, _, qs_mW, _ = geotherm(Zc, kwargs["Ts"], kwargs["Tc"],
                                  kwargs["A_microW"], kwargs["b_km"],
                                  kwargs["k"], Zb)
        return qs_mW

    qs_ref = _qs()

    results = []
    for name, step in zip(params, rel_steps):
        if name in ("Ts", "Tc"):
            base = base_vals[name]
            lo = base - step
            hi = base + step
        else:
            base = base_vals[name]
            lo = max(0.0, base * (1.0 - step))
            hi = base * (1.0 + step)
        qs_lo = _qs(**{name: lo})
        qs_hi = _qs(**{name: hi})
        d_minus = qs_lo - qs_ref
        d_plus = qs_hi - qs_ref
        rel_minus = (d_minus / qs_ref) * 100.0
        rel_plus = (d_plus / qs_ref) * 100.0
        results.append({
            "param": name,
            "base": base,
            "minus": lo,
            "plus": hi,
            "dqs_minus": d_minus,
            "dqs_plus": d_plus,
            "rel_minus": rel_minus,
            "rel_plus": rel_plus,
        })

    results.sort(key=lambda r: max(abs(r["rel_minus"]), abs(r["rel_plus"])))
    results.reverse()
    sensitivity_order = [r["param"] for r in results]

    return {
        "reference": qs_ref,
        "results": results,
        "sensitivity_order": sensitivity_order,
    }


# ------------------------------------------------------------------
# TransverseMercator: Map projection for converting geographic coords
# to flat (km) coordinates suitable for spectral analysis.
# Uses Clarke 1866 ellipsoid parameters matching the Fortran Proj.F90
# reference implementation.
# ------------------------------------------------------------------
class TransverseMercator:
    """Ellipsoidal Transverse Mercator projection (forward and inverse).

    Converts between geographic coordinates (lon/lat in degrees) and
    projected coordinates (x/y in km) using the Clarke 1866 ellipsoid.
    Used to project aeromagnetic survey data into a flat coordinate system
    suitable for spectral analysis.

    Class constants match the Fortran Proj.F90 reference implementation:
        a = 6378.2064 km (semi-major axis)
        e = 0.0822719 (eccentricity)
        k0 = 0.9996 (central meridian scale factor)
    """
    a = 6378.2064
    e = 0.0822719
    esq = 0.00676866
    k0 = 0.9996
    deg2rad = math.pi / 180.0
    rad2deg = 180.0 / math.pi

# -----------------------------------------------------------------------------
# FUNCTION: __init__(self, lon0, lat0)
# PURPOSE: Initialise the projection with a central meridian and base latitude.
# PARAMETERS: self, lon0, lat0
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def __init__(self, lon0, lat0):
        """Initialise the projection with a central meridian and base latitude.

        Parameters
        ----------
        lon0 : float
            Central meridian longitude in degrees.
        lat0 : float
            Base latitude (false origin) in degrees.
        """
        self.lam0 = lon0 * self.deg2rad
        self.phi0 = lat0 * self.deg2rad
        e = self.e
        esq = e * e
        c0 = 1.0 - esq / 4.0 - 3.0 * esq ** 2 / 64.0 - 5.0 * esq ** 3 / 256.0
        c2 = 3.0 * esq / 8.0 + 3.0 * esq ** 2 / 32.0 + 45.0 * esq ** 3 / 1024.0
        c4 = 15.0 * esq ** 2 / 256.0 + 45.0 * esq ** 3 / 1024.0
        c6 = 35.0 * esq ** 3 / 3072.0
        self.c0, self.c2, self.c4, self.c6 = c0, c2, c4, c6
        self.epsq = esq / (1.0 - esq)
        self.m0 = self.a * (c0 * self.phi0 - c2 * math.sin(2.0 * self.phi0) +
                            c4 * math.sin(4.0 * self.phi0) - c6 * math.sin(6.0 * self.phi0))

# -----------------------------------------------------------------------------
# FUNCTION: forward(self, lon_deg, lat_deg)
# PURPOSE: Forward projection: geographic (lon, lat) to projected (x, y) in km.
# PARAMETERS: self, lon_deg, lat_deg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def forward(self, lon_deg, lat_deg):
        """Forward projection: geographic (lon, lat) to projected (x, y) in km."""
        lam = lon_deg * self.deg2rad
        phi = lat_deg * self.deg2rad
        a, e2 = self.a, self.esq
        sinp, cosp = math.sin(phi), math.cos(phi)
        n = a / math.sqrt(1.0 - e2 * sinp * sinp)
        tn = math.tan(phi)
        t, c = tn * tn, self.epsq * cosp * cosp
        biga = cosp * (lam - self.lam0)
        m = self.a * (self.c0 * phi - self.c2 * math.sin(2.0 * phi) +
                      self.c4 * math.sin(4.0 * phi) - self.c6 * math.sin(6.0 * phi))
        x = self.k0 * n * (biga + (1.0 - t + c) * biga ** 3 / 6.0 +
                           (5.0 - 18.0 * t + t ** 2 + 72.0 * c - 58.0 * self.epsq) * biga ** 5 / 120.0)
        y = self.k0 * (m - self.m0 + n * tn * (
            0.5 * biga ** 2 + (5.0 - t + 9.0 * c + 4.0 * c ** 2) * biga ** 4 / 24.0 +
            (61.0 - 58.0 * t + t ** 2 + 600.0 * c - 330.0 * self.epsq) * biga ** 6 / 720.0))
        return x, y

# -----------------------------------------------------------------------------
# FUNCTION: inverse(self, x_km, y_km)
# PURPOSE: Inverse projection: projected (x, y) in km to geographic (lon, lat) in degrees.
# PARAMETERS: self, x_km, y_km
# LITERATURE / IMPLEMENTATION BASIS: [R12].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def inverse(self, x_km, y_km):
        """Inverse projection: projected (x, y) in km to geographic (lon, lat) in degrees."""
        a, e2, k0 = self.a, self.esq, self.k0
        m = self.m0 + y_km / k0
        e1 = (1.0 - math.sqrt(1.0 - e2)) / (1.0 + math.sqrt(1.0 - e2))
        mu = m / (a * (1.0 - e2 / 4.0 - 3.0 * e2 ** 2 / 64.0 - 5.0 * e2 ** 3 / 256.0))
        phi1 = mu + (3.0 * e1 / 2.0 - 27.0 * e1 ** 3 / 32.0) * math.sin(2.0 * mu) + \
               (21.0 * e1 ** 2 / 16.0 - 55.0 * e1 ** 4 / 32.0) * math.sin(4.0 * mu) + \
               (151.0 * e1 ** 3 / 96.0) * math.sin(6.0 * mu)
        sinp1, cosp1 = math.sin(phi1), math.cos(phi1)
        c1, t1 = self.epsq * cosp1 * cosp1, math.tan(phi1) ** 2
        n1 = a / math.sqrt(1.0 - e2 * sinp1 * sinp1)
        r1 = a * (1.0 - e2) / ((1.0 - e2 * sinp1 * sinp1) * math.sqrt(1.0 - e2 * sinp1 * sinp1))
        d = x_km / (n1 * k0)
        phi = phi1 - (n1 * math.tan(phi1) / r1) * (
            d ** 2 / 2.0 - (5.0 + 3.0 * t1 + 10.0 * c1 - 4.0 * c1 ** 2 -
                            9.0 * self.epsq) * d ** 4 / 24.0 +
            (61.0 + 90.0 * t1 + 298.0 * c1 + 45.0 * t1 ** 2 -
             252.0 * self.epsq - 3.0 * c1 ** 2) * d ** 6 / 720.0)
        lam = self.lam0 + (d - (1.0 + 2.0 * t1 + c1) * d ** 3 / 6.0 +
                           (5.0 - 2.0 * c1 + 28.0 * t1 - 3.0 * c1 ** 2 +
                            8.0 * self.epsq + 24.0 * t1 ** 2) * d ** 5 / 120.0) / cosp1
        return lam * self.rad2deg, phi * self.rad2deg

# ------------------------------------------------------------------
# GMT polygon file support - read and represent polygon overlays
# for visualisation on maps (e.g., study area boundaries).
# ------------------------------------------------------------------
class _GmtShape:
    """Minimal shape-like object for .gmt polygon files.

    Mimics the pyshp shape object interface used by _plot_shapes():
      .points  - list of (lon, lat) tuples
      .parts   - list of part start indices
      .shapeType - integer (5 = polygon)
    """
# -----------------------------------------------------------------------------
# FUNCTION: __init__(self)
# PURPOSE: Internal implementation function: __init__.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def __init__(self):
        self.points = []
        self.parts = []
        self.shapeType = 5  # polygon

# -----------------------------------------------------------------------------
# FUNCTION: read_gmt(path)
# PURPOSE: Parse a GMT polygon file (.gmt) into a list of shape-like objects.
# PARAMETERS: path
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def read_gmt(path):
    """Parse a GMT polygon file (.gmt) into a list of shape-like objects.

    GMT format:
      # comment lines (ignored)
      >              - marks start of a new polygon segment
      lon lat        - coordinate pair, one per line

    Returns list of _GmtShape objects compatible with _plot_shapes().
    """
    shapes = []
    current = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if line == '>':
                if current is not None and current.points:
                    shapes.append(current)
                current = _GmtShape()
                current.parts = [0]
                continue
            parts = line.split()
            if len(parts) >= 2:
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                    if current is None:
                        current = _GmtShape()
                        current.parts = [0]
                    current.points.append((lon, lat))
                except ValueError:
                    continue
    if current is not None and current.points:
        shapes.append(current)
    return shapes

# ------------------------------------------------------------------
# Grid conversion and data I/O helpers
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _grid_to_points(grid, xmin, xmax, ymin, ymax)
# PURPOSE: Convert a 2D gridded array to a 3-column point array (x, y, z).
# PARAMETERS: grid, xmin, xmax, ymin, ymax
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _grid_to_points(grid, xmin, xmax, ymin, ymax):
    """Convert a 2D gridded array to a 3-column point array (x, y, z).

    Used when reading Surfer .grd files to produce the same format as
    irregular point data for downstream gridding and projection.
    """
    ny, nx = grid.shape
    xs = np.linspace(xmin, xmax, nx)
    ys = np.linspace(ymin, ymax, ny)
    xx, yy = np.meshgrid(xs, ys)
    return np.column_stack([xx.ravel(), yy.ravel(), grid.ravel()])

# ------------------------------------------------------------------
# _drop_sentinels: Remove dataset sentinel values that would otherwise
# corrupt the interpolated grid (and hence CPD estimates).
# Some datasets mark void/no-data cells with values such as 99999 or
# 88888 (cf. 02_voidPolygons.bat, which clips these to NaN in GMT).
# Dropping the rows lets gridding fill the holes via interpolation
# rather than treating the sentinel as a real anomaly.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _drop_sentinels(data)
# PURPOSE: Return `data` with rows whose z column is a sentinel kept as NaN.
# PARAMETERS: data
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _drop_sentinels(data):
    """Return `data` with rows whose z column is a sentinel kept as NaN."""
    if data is None or data.size == 0:
        return data
    z = data[:, 2] if data.ndim > 1 and data.shape[1] >= 3 else data[:, -1]
    keep = ~((z == 99999) | (z == 88888))
    data = data[keep]
    z = data[:, 2] if data.ndim > 1 and data.shape[1] >= 3 else data[:, -1]
    data = data[np.isfinite(z)]
    return data

# ------------------------------------------------------------------
# read_input: Multi-format data reader
# Supports .grd (Surfer DSAA), .tif/.tiff (GeoTIFF), and text
# formats (.xyz, .csv, .dat, .txt) with auto-detection of
# delimiters, headers, and column ordering.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: read_input(path)
# PURPOSE: Read 3-column file with optional header. Returns (data, col_names).     Supports .grd (Surfer DSAA), .tif/.tiff (via PIL), and text formats.
# PARAMETERS: path
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def read_input(path):
    """Read 3-column file with optional header. Returns (data, col_names).
    Supports .grd (Surfer DSAA), .tif/.tiff (via PIL), and text formats."""
    ext = os.path.splitext(path)[1].lower()

    if ext == '.grd':
        grid, xmin, xmax, ymin, ymax = read_grd(path)
        return _drop_sentinels(_grid_to_points(grid, xmin, xmax, ymin, ymax)), ['X', 'Y', 'z']

    if ext in ('.tif', '.tiff'):
        from PIL import Image
        im = Image.open(path)
        arr = np.array(im).astype(float)
        if arr.ndim == 3:
            arr = arr[:, :, 0]
        ny, nx = arr.shape
        # Try to extract georeferencing from TIFF tags
        tiepoint = im.tag_v2.get(33922)  # ModelTiepointTag
        pixscale = im.tag_v2.get(33550)  # ModelPixelScaleTag
        if tiepoint and pixscale:
            x0, y0 = tiepoint[3], tiepoint[4]
            sx, sy = pixscale[0], pixscale[1]
            xs = x0 + np.arange(nx) * sx
            ys = y0 + np.arange(ny) * sy
        else:
            xs = np.arange(nx)
            ys = np.arange(ny)
            ys = ys[::-1]
            if hasattr(im, '_getexif'):
                pass
        xx, yy = np.meshgrid(xs, ys)
        data = np.column_stack([xx.ravel(), yy.ravel(), arr.ravel()])
        return _drop_sentinels(data), ['lon', 'lat', 'z']

# -----------------------------------------------------------------------------
# FUNCTION: detect_header(path)
# PURPOSE: Internal implementation function: detect_header.
# PARAMETERS: path
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def detect_header(path):
        with open(path, newline='') as f:
            first = f.readline().strip()
        fields = first.replace(',', ' ').split()
        numeric = sum(1 for f in fields if _is_float(f))
        return len(fields) != numeric

# -----------------------------------------------------------------------------
# FUNCTION: _is_float(s)
# PURPOSE: Internal implementation function: _is_float.
# PARAMETERS: s
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _is_float(s):
        try:
            float(s); return True
        except ValueError:
            return False

    has_header = detect_header(path)
    col_names = ['lon', 'lat', 'z']
    if has_header:
        with open(path, newline='') as f:
            header = f.readline().strip()
        delim = ',' if ',' in header else None
        import csv as _csv
        raw_fields = next(_csv.reader([header], delimiter=delim)) if delim == ',' else header.split()
        raw_lower = [f.lower().replace('(deg)', '').replace('(degrees)', '').strip()
                     for f in raw_fields]
        lon_idx = next((i for i, n in enumerate(raw_lower) if 'lon' in n), 0)
        lat_idx = next((i for i, n in enumerate(raw_lower) if 'lat' in n), 1)
        z_idx = next((i for i, n in enumerate(raw_lower) if 'mag' in n or 'z' in n), 2)
        col_names = [raw_fields[lon_idx], raw_fields[lat_idx], raw_fields[z_idx]]
        data = np.loadtxt(path, delimiter=delim, skiprows=1)
        if data.ndim == 1:
            data = data.reshape(1, -1)
        data = data[:, [lon_idx, lat_idx, z_idx]]
    else:
        with open(path) as f:
            sample = f.read(4096)
        delim = ',' if ',' in sample and '\t' not in sample else None
        data = np.loadtxt(path, delimiter=delim)
        if data.ndim == 1:
            data = data.reshape(1, -1)
        if data.shape[1] < 3:
            raise ValueError(f'Need at least 3 columns, got {data.shape[1]}')
        data = data[:, :3]
    return _drop_sentinels(data), col_names

# ------------------------------------------------------------------
# Gridding functions - convert scattered point data onto regular grids
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _assign_points_to_grid(points, values, nx, ny, xmin, ymin, dx, dy)
# PURPOSE: Bin-scatter irregular points onto a regular grid by cell averaging.
# PARAMETERS: points, values, nx, ny, xmin, ymin, dx, dy
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _assign_points_to_grid(points, values, nx, ny, xmin, ymin, dx, dy):
    """Bin-scatter irregular points onto a regular grid by cell averaging.

    Each point is assigned to the nearest grid cell. Multiple points in the
    same cell are averaged. Empty cells receive NaN.
    """
    mask = ((points[:, 0] >= xmin) & (points[:, 0] <= xmin + (nx - 1) * dx) &
            (points[:, 1] >= ymin) & (points[:, 1] <= ymin + (ny - 1) * dy))
    pts, vals = points[mask], values[mask]
    if len(pts) == 0:
        return np.zeros((ny, nx))
    gi = np.clip(((pts[:, 0] - xmin) / dx + 0.5).astype(int), 0, nx - 1)
    gj = np.clip(((pts[:, 1] - ymin) / dy + 0.5).astype(int), 0, ny - 1)
    idx = gj * nx + gi
    sum_v = np.bincount(idx, weights=vals, minlength=nx * ny).astype(float)
    cnt_v = np.bincount(idx, minlength=nx * ny).astype(float)
    cnt_v[cnt_v == 0] = 1.0
    grid = (sum_v / cnt_v).reshape(ny, nx)
    return np.where(cnt_v.reshape(ny, nx) >= 1, grid, np.nan)

# -----------------------------------------------------------------------------
# FUNCTION: _grid_nanfill(grid)
# PURPOSE: Fill NaN cells in a grid using nearest-neighbour interpolation.
# PARAMETERS: grid
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _grid_nanfill(grid):
    """Fill NaN cells in a grid using nearest-neighbour interpolation.

    For each NaN cell, copies the value of the closest non-NaN cell.
    """
    mask = np.isnan(grid)
    if not np.any(mask):
        return grid
    yi, xi = np.where(~mask)
    if len(yi) == 0:
        return np.zeros_like(grid)
    known = grid[~mask]
    for ky, kx in zip(*np.where(mask)):
        dist2 = (kx - xi) ** 2 + (ky - yi) ** 2
        grid[ky, kx] = known[np.argmin(dist2)]
    return grid

# -----------------------------------------------------------------------------
# FUNCTION: _scipy_grid(points, values, xmin, xmax, ymin, ymax, dx, dy)
# PURPOSE: Grid irregular points using scipy griddata (cubic with linear fallback).
# PARAMETERS: points, values, xmin, xmax, ymin, ymax, dx, dy
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _scipy_grid(points, values, xmin, xmax, ymin, ymax, dx, dy):
    """Grid irregular points using scipy griddata (cubic with linear fallback).

    Uses cubic interpolation for small datasets (<10k points) and linear
    for larger ones. Returns a 2D array with NaN filled as 0.
    """
    from scipy.interpolate import griddata
    nx = int((xmax - xmin) / dx) + 1
    ny = int((ymax - ymin) / dy) + 1
    xi = np.linspace(xmin, xmax, nx)
    yi = np.linspace(ymin, ymax, ny)
    XI, YI = np.meshgrid(xi, yi)
    if len(points) < 10000:
        grid = griddata(points, values, (XI, YI), method='cubic')
        if np.any(np.isnan(grid)):
            grid = griddata(points, values, (XI, YI), method='linear')
    else:
        grid = griddata(points, values, (XI, YI), method='linear')
    return np.nan_to_num(grid, nan=0.0)

# ------------------------------------------------------------------
# mincurv_grid: Minimum-curvature-style gridding (scipy griddata
# with nearest-neighbour fallback). This is the default gridding
# method used by the GUI.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: mincurv_grid(points, values, xmin, xmax, ymin, ymax, dx, dy)
# PURPOSE: Grid irregularly spaced data using minimum-curvature style interpolation.
# PARAMETERS: points, values, xmin, xmax, ymin, ymax, dx, dy
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def mincurv_grid(points, values, xmin, xmax, ymin, ymax, dx, dy):
    """Grid irregularly spaced data using minimum-curvature style interpolation.

    Tries scipy griddata first (recommended), then falls back to a simple
    nearest-neighbour + cell-averaging approach.
    """
    nx = int((xmax - xmin) / dx) + 1
    ny = int((ymax - ymin) / dy) + 1
    try:
        return _scipy_grid(points, values, xmin, xmax, ymin, ymax, dx, dy)
    except ImportError:
        pass
    grid = _assign_points_to_grid(points, values, nx, ny, xmin, ymin, dx, dy)
    if np.any(np.isnan(grid)):
        grid = _grid_nanfill(grid)
    return grid

# ===========================================================================
# SECTION 3: SPECTRAL METHODS - Windowed Fourier Transform (WFT) and
# Continuous Wavelet Transform (CWT) for computing radial power spectra
# from gridded magnetic anomaly data.
# ===========================================================================

# ------------------------------------------------------------------
# wft_spectrum: Sliding-window FFT with radial averaging
# Produces a 1D log-power vs wavenumber spectrum for each window
# position on the grid. The radial average removes directional bias
# and gives a single curve per window that encodes source depths.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: hann2d(ws)
# PURPOSE: 2-D separable Hann (Hanning) window of size ws x ws.
# PARAMETERS: ws
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def hann2d(ws):
    """2-D separable Hann (Hanning) window of size ws x ws.

    Used by the taper sensitivity test (Section 4.2 / Fig. 9 of the
    manuscript); multiplication of a windowed block by this array before
    the 2-D FFT applies the same two-dimensional Hann taper used in the
    published comparison.
    """
    return np.outer(np.hanning(ws), np.hanning(ws))


# -----------------------------------------------------------------------------
# FUNCTION: fmt_num(x)
# PURPOSE: Format a float for the statistics tables; '-' when not finite.
# PARAMETERS: x
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def fmt_num(x):
    """Format a float for the statistics tables; '-' when not finite."""
    if x is None or not np.isfinite(x):
        return '─'
    return f'{x:.3f}'


# -----------------------------------------------------------------------------
# FUNCTION: summarise_values(vals)
# PURPOSE: Summary statistics of a 1-D numeric array (non-finite values ignored).
# PARAMETERS: vals
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def summarise_values(vals):
    """Summary statistics of a 1-D numeric array (non-finite values ignored).

    Returns dict with keys n, mean, median, std, iqr, p10, p90.
    """
    vals = np.asarray(vals, float)
    vals = vals[np.isfinite(vals)]
    n = int(len(vals))
    if n == 0:
        return {'n': 0, 'mean': None, 'median': None, 'std': None,
                'iqr': None, 'p10': None, 'p90': None}
    p10, p25, p75, p90 = np.percentile(vals, [10, 25, 75, 90])
    return {'n': n, 'mean': float(vals.mean()), 'median': float(np.median(vals)),
            'std': float(vals.std()), 'iqr': float(p75 - p25),
            'p10': float(p10), 'p90': float(p90)}


# -----------------------------------------------------------------------------
# FUNCTION: wft_spectrum(grid, xmin, xmax, ymin, ymax, winsize, step, dw, wmax, taper=False)
# PURPOSE: Compute the Windowed Fourier Transform (WFT) radial power spectrum.
# PARAMETERS: grid, xmin, xmax, ymin, ymax, winsize, step, dw, wmax, taper
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def wft_spectrum(grid, xmin, xmax, ymin, ymax, winsize, step, dw, wmax,
                 taper=False):
    """Compute the Windowed Fourier Transform (WFT) radial power spectrum.

    Slides a window across the gridded magnetic anomaly, computes a 2D FFT
    in each window, then radially averages the amplitude spectrum to produce
    a 1D log-power vs wavenumber curve per window.

    Parameters
    ----------
    grid : ndarray (ny, nx)
        Gridded magnetic anomaly data.
    xmin, xmax, ymin, ymax : float
        Grid extent in km (projected coordinates).
    winsize : int
        Window size in grid cells.
    step : int
        Step size (stride) between windows.
    dw : float
        Wavenumber bin width (1/km).
    wmax : float
        Maximum wavenumber to include (1/km).
    taper : bool
        If True, multiply each mean-removed block by a 2-D Hann window
        before the FFT (taper sensitivity test, Fig. 9 of the manuscript).

    Returns
    -------
    spectra : list of list of dict
        Nested list [row][col] of dicts with 'wavenumber' and 'log_power' arrays.
    coords : ndarray (N, 2)
        Window centre coordinates (x_km, y_km).
    nrows, ncols : int
        Number of window rows and columns.
    """
    # ny, nx: grid dimensions (rows, columns) in cells
    ny, nx = grid.shape
    # dx, dy: grid cell spacing in km
    dx = (xmax - xmin) / (nx - 1)
    dy = (ymax - ymin) / (ny - 1)
    # spectra: nested list [row][col] of per-window spectral dictionaries
    # coords: list of window centre (x_km, y_km) coordinates
    # nrows, ncols: number of window positions in y and x directions
    spectra, coords, nrows, ncols = [], [], 0, 0

    # Slide a window across the grid in both x and y directions
    for j in range(0, ny, step):
        if j + winsize > ny:
            break
        nrows += 1
        row_spec = []  # row_spec: all spectra for this row of windows
        for i in range(0, nx, step):
            if i + winsize > nx:
                break
            if nrows == 1:
                ncols += 1

            # window: extracted sub-grid, detrended by subtracting its mean
            window = grid[j:j + winsize, i:i + winsize].copy()
            window -= window.mean()
            # taper: optional 2-D Hann window applied before the FFT
            if taper:
                window = window * hann2d(winsize)

            # fft: 2D Fourier transform, shifted so DC (zero frequency) is at centre
            fft = np.fft.fftshift(np.fft.fft2(window))
            # amp: amplitude spectrum |F(kx, ky)|
            amp = np.abs(fft)
            # cx, cy: index of the DC component (centre of the FFT array)
            cx = cy = winsize // 2

            # --- Radial averaging: bin FFT amplitudes by distance from centre ---
            # kw: number of wavenumber bins up to wmax
            kw = int(wmax / dw) + 1
            # sum_amp: cumulative amplitude sum in each radial bin
            sum_amp = np.zeros(kw + 1)
            # count: number of FFT cells falling in each radial bin
            count = np.zeros(kw + 1, dtype=int)

            for ky in range(winsize):
                for kx in range(winsize):
                    if ky == cy and kx == cx:
                        continue  # skip DC component
                    # wv: radial wavenumber (1/km) of this FFT cell
                    wv = math.hypot((kx - cx) / (winsize * dx), (ky - cy) / (winsize * dy))
                    if wv > wmax:
                        continue
                    # ki: bin index for this wavenumber
                    ki = int(wv / dw)
                    if ki < kw:
                        sum_amp[ki] += amp[ky, kx]
                        count[ki] += 1

            # --- Build the 1D radial spectrum ---
            # n_sp: number of wavenumber bins (= kw)
            n_sp = kw
            # freqs: bin-centre wavenumber values (1/km)
            freqs = np.zeros(n_sp)
            # log_power: ln(average amplitude / N^2); -9999 = empty/invalid bin
            log_power = np.full(n_sp, -9999.0)
            for k in range(n_sp):
                # freqs[k]: wavenumber at centre of bin k (1/km)
                freqs[k] = (k + 0.5) * dw
                if count[k] > 0:
                    # ma: mean amplitude in this bin, normalised by N^2 (window area)
                    ma = sum_amp[k] / count[k] / (winsize * winsize)
                    if ma > 0:
                        log_power[k] = math.log(ma)  # ln(amplitude), not ln(power)

            row_spec.append({'wavenumber': freqs, 'log_power': log_power})
            # Window centre coordinate in km (projected)
            coords.append([xmin + (i + winsize / 2) * dx, ymin + (j + winsize / 2) * dy])
        spectra.append(row_spec)

    return spectra, np.array(coords), nrows, ncols

# ------------------------------------------------------------------
# _morlet_kernel: Admissible Morlet wavelet in Fourier space
# Includes the admissibility correction (DC subtraction) and
# non-negativity clipping following Gregotski et al. (1991) and
# Ndeg+/-ez Demarco et al. (2020).  The admissibility correction
# removes the non-zero DC component, ensuring the wavelet has
# zero mean - a prerequisite for valid CWT spectral slopes in
# the depth estimation.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _morlet_kernel(KX, KY, scale, wvn0, theta)
# PURPOSE: Construct an admissible 2-D Morlet wavelet in Fourier space.
# PARAMETERS: KX, KY, scale, wvn0, theta
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _morlet_kernel(KX, KY, scale, wvn0, theta):
    """Construct an admissible 2-D Morlet wavelet in Fourier space.

    Parameters
    ----------
    KX, KY : ndarray (ny, nx)
        Wavenumber grids in rad/km (from fftfreq * 2IEUR).
    scale : float
        Wavelet scale (dimensionless).
    wvn0 : float
        Centre wavenumber (typically 5.336).
    theta : float
        Orientation angle in radians.

    Returns
    -------
    kpsi : ndarray (ny, nx)
        Normalised wavelet kernel in Fourier space.
    """
    u0 = wvn0 * math.cos(theta)
    v0 = wvn0 * math.sin(theta)
    k2 = KX ** 2 + KY ** 2
    # Main Gaussian centred at (u0, v0) in wavenumber space
    kpsi = np.exp(-((scale * KX - u0) ** 2 + (scale * KY - v0) ** 2) / 2.0)
    # Admissibility correction: subtract DC Gaussian to enforce zero mean
    kpsi -= np.exp(-(scale ** 2 * k2 + wvn0 ** 2) / 2.0)
    # Clip negative lobes (ensures strictly non-negative kernel)
    kpsi = np.maximum(kpsi, 0.0)
    # Unit-energy normalisation
    norm = math.sqrt(kpsi.size / max(np.sum(kpsi ** 2), 1e-30))
    kpsi *= norm
    return kpsi


# ===========================================================================
# CWT CONFIGURATION AND HELPERS  (revision: CWT range / edge handling fixes)
#
# Summary of what changed relative to the previous CWT implementation:
#   1. The GUI / preset CWT fit ranges were silently overwritten in
#      _run_thread() by fixed fractions of the scale axis (25 / 82 / 91 %).
#      They are now honoured (CWT_HONOUR_GUI_RANGES).
#   2. Default CWT ranges are derived from PHYSICAL wavenumber bands (rad/km)
#      instead of index fractions of a geometric axis, so they no longer
#      depend on grid size, and Z0 / Zt use different bands
#      (Nunez Demarco et al., 2021, GJI 224, Sect. 2.1).
#   3. The transform now removes a best-fit plane and mirror-pads / tapers the
#      grid before the FFT, instead of only removing the mean, so the FFT's
#      periodic wrap-around no longer injects edge / regional energy at low k.
#   4. The void footprint used for the CWT is the wavelet footprint at the
#      lowest fitted wavenumber, not the output step.
#
# To reproduce results from the previous version exactly:
#   CWT_DETREND = False; CWT_PAD_FRAC = 0.0
#   CWT_RANGE_MODE = 'legacy'; CWT_HONOUR_GUI_RANGES = False
# ===========================================================================
CWT_DETREND = True            # True: remove best-fit plane; False: remove mean only
CWT_PAD_FRAC = 0.25           # mirror-pad + cosine-taper each side by this fraction of the grid (0 = off)
CWT_HONOUR_GUI_RANGES = True  # False: always recompute ranges (previous behaviour)
CWT_RANGE_MODE = 'match_wft'  # default ranges: 'match_wft' | 'literature' | 'legacy'
CWT_MIN_K_FACTOR = 2.0        # lowest usable CWT wavenumber = factor * 2*pi / L  (rad/km)
CWT_MAX_NYQ_FRAC = 0.8        # highest usable CWT wavenumber = frac * Nyquist
# Wavenumber bands recommended by Nunez Demarco et al. (2021), Table 1 / Sect. 2.1.2 (rad/km):
LIT_Z0_BAND_RAD = (0.0, 0.10)   # centroid (Z0): ~0-0.05 to ~0-0.1
LIT_ZT_BAND_RAD = (0.10, 0.50)  # top (Zt):      ~0.1-0.5

# WFT edge taper used by the GUI run.  False = previous behaviour (untapered boxcar windows).
# True applies the Hann taper already implemented in wft_spectrum().  On EMAG2v3 over Nigeria the
# untapered WFT reads Zt several km too shallow (spectral leakage); with taper=True it agrees with
# the CWT to within a few percent.  Default kept False so existing WFT results are unchanged.
WFT_TAPER = False

# Zb above this depth (km) is reported in the run log as deeper than typical crustal thickness
# (seismic Moho beneath Nigeria is roughly 20-26 km in the Niger Delta / Benue / Chad basins and
# ~36 km under the Basement Complex).  Such values usually signal an unresolved Z0 (check B and
# the Z0 band), not a real Curie depth below the Moho.  Set to None to disable.
ZB_WARN_KM = 45.0

# Resolution (dpi) of PNG images written by the Histogram / Sensitivities export menus.
PNG_EXPORT_DPI = 200


# -----------------------------------------------------------------------------
# FUNCTION: _fast_len(n)
# PURPOSE: Smallest integer >= n whose only prime factors are 2, 3 and 5 (fast FFT size).
# PARAMETERS: n
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _fast_len(n):
    """Smallest integer >= n whose only prime factors are 2, 3 and 5 (fast FFT size)."""
    n = int(n)
    while True:
        m = n
        for p in (2, 3, 5):
            while m % p == 0:
                m //= p
        if m == 1:
            return n
        n += 1


# -----------------------------------------------------------------------------
# FUNCTION: _plane_detrend(g)
# PURPOSE: Remove the least-squares plane a + b*x + c*y from a 2-D grid.
# PARAMETERS: g
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _plane_detrend(g):
    """Remove the least-squares plane a + b*x + c*y from a 2-D grid."""
    ny, nx = g.shape
    yy, xx = np.mgrid[0:ny, 0:nx]
    A = np.column_stack([np.ones(g.size), xx.ravel() / nx, yy.ravel() / ny])
    coef = np.linalg.lstsq(A, g.ravel(), rcond=None)[0]
    return g - (A @ coef).reshape(ny, nx)


# -----------------------------------------------------------------------------
# FUNCTION: _pad_reflect_taper(g, py, px)
# PURPOSE: Mirror-pad a grid by (py, px) cells per side and fade the padding to zero.
# PARAMETERS: g, py, px
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _pad_reflect_taper(g, py, px):
    """Mirror-pad a grid by (py, px) cells per side and fade the padding to zero.

    The cosine ramp brings the padded edge to zero, so the periodic wrap-around
    implicit in the FFT sees no step discontinuity (a step leaks ~1/k amplitude
    across the whole spectrum and, for a whole-grid CWT, contaminates the low-k
    scales that Z0 depends on).
    """
    gp = np.pad(g, ((py, py), (px, px)), mode='reflect')

# -----------------------------------------------------------------------------
# FUNCTION: ramp(n_tot, p)
# PURPOSE: Internal implementation function: ramp.
# PARAMETERS: n_tot, p
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def ramp(n_tot, p):
        w = np.ones(n_tot)
        if p > 0:
            r = 0.5 * (1.0 - np.cos(np.pi * (np.arange(p) + 0.5) / p))
            w[:p] = r
            w[-p:] = r[::-1]
        return w

    return gp * np.outer(ramp(gp.shape[0], py), ramp(gp.shape[1], px))


# -----------------------------------------------------------------------------
# FUNCTION: cwt_k_axis(nx, ny, dx, dy, voice)
# PURPOSE: Wavenumber axis (cycles/km) produced by cwt_spectrum(): k_j = 2**(j/voice) / L.
# PARAMETERS: nx, ny, dx, dy, voice
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_k_axis(nx, ny, dx, dy, voice):
    """Wavenumber axis (cycles/km) produced by cwt_spectrum(): k_j = 2**(j/voice) / L."""
    ds = 1.0 / voice
    lam_max = max((nx - 1) * dx, (ny - 1) * dy)
    lam_min = 2.0 * min(dx, dy)
    ns = int(1 + math.log(lam_max / lam_min) / (ds * math.log(2.0)))
    if ns < 10:
        ns = 10
    return 2.0 ** (np.arange(ns) * ds) / lam_max


# -----------------------------------------------------------------------------
# FUNCTION: cwt_footprint_halfwidth_km(k_rad, wvn0)
# PURPOSE: Power-weighted RMS radius (km) of the Morlet wavelet centred on k_rad (rad/km).
# PARAMETERS: k_rad, wvn0
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_footprint_halfwidth_km(k_rad, wvn0):
    """Power-weighted RMS radius (km) of the Morlet wavelet centred on k_rad (rad/km).

    The envelope of the wavelet is Gaussian with sigma = wvn0/k in amplitude, i.e.
    wvn0/(sqrt(2)*k) in power (about 0.6 x wavelength).  At 0.03 rad/km this is
    ~125 km, larger than a typical WFT window.
    """
    return float(wvn0) / (math.sqrt(2.0) * max(float(k_rad), 1e-9))


# -----------------------------------------------------------------------------
# FUNCTION: cwt_index_range(k_axis_cyc, lo_rad, hi_rad, min_points=5)
# PURPOSE: 1-based (kmin_idx, kmax_idx) covering CWT scales with lo_rad <= k <= hi_rad (rad/km).
# PARAMETERS: k_axis_cyc, lo_rad, hi_rad, min_points
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_index_range(k_axis_cyc, lo_rad, hi_rad, min_points=5):
    """1-based (kmin_idx, kmax_idx) covering CWT scales with lo_rad <= k <= hi_rad (rad/km).

    Widened to at least `min_points` scales; the two highest scales are never
    used (lsfit_spectrum cannot reach them).
    """
    k = 2.0 * math.pi * np.asarray(k_axis_cyc, float)
    n = len(k)
    last = n - 3                      # highest usable 0-based index
    inside = np.where((k >= lo_rad * 0.999) & (k <= hi_rad * 1.001))[0]
    if len(inside) == 0:
        i0 = i1 = int(np.argmin(np.abs(np.log(k) - math.log(max(lo_rad, 1e-9)))))
    else:
        i0, i1 = int(inside[0]), int(inside[-1])
    i1 = min(i1, last)
    i0 = min(i0, i1)
    while (i1 - i0 + 1) < min_points:
        if i1 < last:
            i1 += 1
        elif i0 > 0:
            i0 -= 1
        else:
            break
    return i0 + 1, i1 + 1


# -----------------------------------------------------------------------------
# FUNCTION: _cwt_legacy_ranges(ns)
# PURPOSE: Previous default ranges: fixed fractions of the scale axis (kept for reproducibility).
# PARAMETERS: ns
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _cwt_legacy_ranges(ns):
    """Previous default ranges: fixed fractions of the scale axis (kept for reproducibility)."""
    z0_kmin = max(2, int(ns * 0.25))
    z0_kmax = min(ns - 3, max(z0_kmin + 4, int(ns * 0.82)))
    zt_kmin = max(2, int(ns * 0.25))
    zt_kmax = min(ns - 3, max(zt_kmin + 2, int(ns * 0.91)))
    if zt_kmax > ns:
        zt_kmax = ns
    if (zt_kmax - zt_kmin) < 5:
        zt_kmax = min(ns, zt_kmin + 5)
    if z0_kmax <= z0_kmin or zt_kmax <= zt_kmin:
        z0_kmin = max(2, int(ns * 0.25))
        z0_kmax = max(z0_kmin + 3, min(ns - 4, int(ns * 0.55)))
        zt_kmin = max(2, int(ns * 0.25))
        zt_kmax = ns
    return z0_kmin, z0_kmax, zt_kmin, zt_kmax


# -----------------------------------------------------------------------------
# FUNCTION: cwt_default_ranges(nx, ny, dx, dy, voice, wft_bands_rad=None, mode=None)
# PURPOSE: Default CWT fit ranges as 1-based scale indices (z0_kmin, z0_kmax, zt_kmin, zt_kmax).
# PARAMETERS: nx, ny, dx, dy, voice, wft_bands_rad, mode
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_default_ranges(nx, ny, dx, dy, voice, wft_bands_rad=None, mode=None):
    """Default CWT fit ranges as 1-based scale indices (z0_kmin, z0_kmax, zt_kmin, zt_kmax).

    mode 'match_wft'  : fit the CWT over the same physical wavenumber bands as the
                        WFT (wft_bands_rad = ((z0_lo, z0_hi), (zt_lo, zt_hi)) in rad/km),
                        so the two estimators are compared over identical spectral bands.
    mode 'literature' : Z0 in LIT_Z0_BAND_RAD, Zt in LIT_ZT_BAND_RAD.
    mode 'legacy'     : previous fixed index fractions (25 / 82 / 91 % of ns).
    Bands are clipped to [CWT_MIN_K_FACTOR * 2*pi/L, CWT_MAX_NYQ_FRAC * Nyquist].
    """
    mode = mode or CWT_RANGE_MODE
    k_axis = cwt_k_axis(nx, ny, dx, dy, voice)
    if mode == 'legacy':
        return _cwt_legacy_ranges(len(k_axis))
    L = max((nx - 1) * dx, (ny - 1) * dy)
    k_floor = CWT_MIN_K_FACTOR * 2.0 * math.pi / L
    k_ceil = CWT_MAX_NYQ_FRAC * math.pi / min(dx, dy)          # Nyquist = pi/dx (rad/km)
    if mode == 'match_wft' and wft_bands_rad is not None:
        z0_band, zt_band = wft_bands_rad
    else:
        z0_band, zt_band = LIT_Z0_BAND_RAD, LIT_ZT_BAND_RAD
    z0_band = (max(z0_band[0], k_floor), min(z0_band[1], k_ceil))
    zt_band = (max(zt_band[0], k_floor), min(zt_band[1], k_ceil))
    z0_kmin, z0_kmax = cwt_index_range(k_axis, *z0_band)
    zt_kmin, zt_kmax = cwt_index_range(k_axis, *zt_band)
    return z0_kmin, z0_kmax, zt_kmin, zt_kmax


# -----------------------------------------------------------------------------
# FUNCTION: cwt_resolve_ranges(zt_kmin, zt_kmax, z0_kmin, z0_kmax, ns, nx, ny, dx, dy, voice, wft_bands_rad=None)
# PURPOSE: Return (zt_kmin, zt_kmax, z0_kmin, z0_kmax, note) ready for lsfit_spectrum().
# PARAMETERS: zt_kmin, zt_kmax, z0_kmin, z0_kmax, ns, nx, ny, dx, dy, voice, wft_bands_rad
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_resolve_ranges(zt_kmin, zt_kmax, z0_kmin, z0_kmax, ns, nx, ny, dx, dy, voice,
                       wft_bands_rad=None):
    """Return (zt_kmin, zt_kmax, z0_kmin, z0_kmax, note) ready for lsfit_spectrum().

    User / preset values are clamped to the valid scale range and used when
    CWT_HONOUR_GUI_RANGES is True; otherwise (or if unusable) the defaults from
    cwt_default_ranges() are used.
    """
# -----------------------------------------------------------------------------
# FUNCTION: clamp(a, b)
# PURPOSE: Internal implementation function: clamp.
# PARAMETERS: a, b
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def clamp(a, b):
        a2, b2 = max(1, int(a)), min(int(b), ns - 2)
        return a2, b2, (b2 - a2) >= 4

    z0a, z0b, ok0 = clamp(z0_kmin, z0_kmax)
    zta, ztb, okt = clamp(zt_kmin, zt_kmax)
    if CWT_HONOUR_GUI_RANGES and ok0 and okt:
        note = '(user/preset ranges)'
        if (z0a, z0b, zta, ztb) != (int(z0_kmin), int(z0_kmax), int(zt_kmin), int(zt_kmax)):
            note = '(user/preset ranges, clamped to available scales)'
        return zta, ztb, z0a, z0b, note
    z0a, z0b, zta, ztb = cwt_default_ranges(nx, ny, dx, dy, voice, wft_bands_rad)
    why = 'ranges unusable' if CWT_HONOUR_GUI_RANGES else 'CWT_HONOUR_GUI_RANGES off'
    return zta, ztb, z0a, z0b, f"(defaults, mode={CWT_RANGE_MODE}; {why})"


# -----------------------------------------------------------------------------
# FUNCTION: cwt_band_report(kax, zt_kmin, zt_kmax, z0_kmin, z0_kmax)
# PURPOSE: One-line description of the physical wavenumber bands (rad/km) actually fitted.
# PARAMETERS: kax, zt_kmin, zt_kmax, z0_kmin, z0_kmax
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_band_report(kax, zt_kmin, zt_kmax, z0_kmin, z0_kmax):
    """One-line description of the physical wavenumber bands (rad/km) actually fitted."""
    nb = len(kax)

# -----------------------------------------------------------------------------
# FUNCTION: band(a, b)
# PURPOSE: Internal implementation function: band.
# PARAMETERS: a, b
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def band(a, b):
        i0 = max(0, min(a - 1, nb - 2))
        i1 = max(i0, min(b, nb - 1) - 1)
        return 2.0 * math.pi * kax[i0], 2.0 * math.pi * kax[i1]

    z0 = band(z0_kmin, z0_kmax)
    zt = band(zt_kmin, zt_kmax)
    msg = (f'  CWT fit bands (rad/km): Z0 {z0[0]:.3f}-{z0[1]:.3f} | Zt {zt[0]:.3f}-{zt[1]:.3f}'
           f'  [literature: Z0 <~0.05-0.1, Zt ~0.1-0.5]')
    if z0[1] > zt[0]:
        msg += '  NOTE: Z0 and Zt bands overlap'
    return msg
# ------------------------------------------------------------------
# cwt_spectrum: Continuous Wavelet Transform power spectrum
# Uses an admissible Morlet wavelet (Gregotski et al. 1991,
# Ndeg+/-ez Demarco et al. 2020) to compute orientation-averaged
# wavelet power at each grid point.
# Unlike WFT, CWT adapts its window size to the scale being analysed.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: cwt_spectrum(grid, xmin, xmax, ymin, ymax, wvn0, voice, steplen, detrend=None, pad_frac=None)
# PURPOSE: Compute the Continuous Wavelet Transform (CWT) power spectrum.
# PARAMETERS: grid, xmin, xmax, ymin, ymax, wvn0, voice, steplen, detrend, pad_frac
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def cwt_spectrum(grid, xmin, xmax, ymin, ymax, wvn0, voice, steplen,
                 detrend=None, pad_frac=None):
    """Compute the Continuous Wavelet Transform (CWT) power spectrum.

    Uses an admissible Morlet wavelet kernel with DC subtraction,
    non-negativity clipping, and unit-energy normalisation to compute
    the orientation-averaged wavelet power at each grid point.

    Pre-processing: the best-fit plane is removed (detrend=True) and the grid
    is mirror-padded with a cosine taper (pad_frac) before the FFT, so the
    periodic wrap-around of the FFT does not inject edge / regional energy
    into the low-wavenumber scales.  Set detrend=False, pad_frac=0 for the
    previous mean-removal-only behaviour.

    Note on locality: the Morlet wavelet is not local.  Its power-weighted
    spatial RMS radius is wvn0 / (sqrt(2) * k) km, i.e. ~0.6 x wavelength,
    so the low-k scales used for Z0 average over areas larger than a WFT
    window (see cwt_footprint_halfwidth_km).

    Parameters
    ----------
    grid : ndarray (ny, nx)
        Gridded magnetic anomaly data.
    xmin, xmax, ymin, ymax : float
        Grid extent in km.
    wvn0 : float
        Centre wavenumber of the Morlet wavelet (typically 5.336).
    voice : float
        Number of voices per octave (resolution of scale sampling).
    steplen : int
        Step between output grid points.
    detrend : bool or None
        Remove best-fit plane (None -> CWT_DETREND).
    pad_frac : float or None
        Mirror-pad fraction per side (None -> CWT_PAD_FRAC).

    Returns
    -------
    spectra, coords, nrows, ncols
        Same structure as wft_spectrum.  spectra[r][c]['wavenumber'] is in
        cycles/km, ['log_power'] is ln(amplitude).
    """
    if detrend is None:
        detrend = CWT_DETREND
    if pad_frac is None:
        pad_frac = CWT_PAD_FRAC
    ny, nx = grid.shape
    # dx, dy: grid cell spacing in km
    dx = (xmax - xmin) / (nx - 1)
    dy = (ymax - ymin) / (ny - 1)
    # ds: scale increment per voice (fraction of an octave)
    ds = 1.0 / voice
    # lam_max, lam_min: largest and smallest resolvable wavelengths (km)
    lam_max = max((nx - 1) * dx, (ny - 1) * dy)
    lam_min = 2.0 * min(dx, dy)
    # ns: total number of CWT scales (voices x octaves + 1)
    ns = int(1 + math.log(lam_max / lam_min) / (ds * math.log(2.0)))
    if ns < 10:
        ns = 10
    # s_max: maximum wavelet scale (corresponds to the largest wavelength)
    s_max = wvn0 / (2.0 * math.pi / lam_max)
    # scales: array of CWT scales, logarithmically spaced from s_max downward
    scales = np.array([s_max * 2.0 ** (-(k - 1) * ds) for k in range(1, ns + 1)])

    # --- Pre-processing: detrend, mirror-pad, taper, pad to a fast FFT size ---
    g = _plane_detrend(grid) if detrend else grid - grid.mean()
    py = min(int(round(pad_frac * ny)), ny - 1)
    px = min(int(round(pad_frac * nx)), nx - 1)
    if py > 0 or px > 0:
        g = _pad_reflect_taper(g, py, px)
    NY, NX = g.shape
    FY, FX = _fast_len(NY), _fast_len(NX)
    if (FY, FX) != (NY, NX):
        gz = np.zeros((FY, FX))
        gz[:NY, :NX] = g      # taper is already ~0 at the border, so zeros are seamless
        g = gz

    # --- Wavenumber grids for kernel construction (rad/km) ---
    kx = np.fft.fftfreq(FX, d=dx) * 2.0 * math.pi
    ky = np.fft.fftfreq(FY, d=dy) * 2.0 * math.pi
    KX, KY = np.meshgrid(kx, ky)

    # --- Orientation averaging setup ---
    # theta_step: angular increment (rad) chosen so the wavelet support at 75%
    #   amplitude overlaps between adjacent orientations
    theta_step = 2.0 * math.sqrt(-2.0 * math.log(0.75)) / wvn0
    # n_theta: number of equally spaced orientations in [0, pi)
    n_theta = max(2, int(math.pi / theta_step))
    # thetas: orientation angles (rad) for rotational averaging
    thetas = np.linspace(0, math.pi, n_theta, endpoint=False)

    # data_fft: 2D FFT of the pre-processed grid (computed once, reused for all scales)
    data_fft = np.fft.fft2(g)

    # Output grid positions (stepped)
    # step_is, step_js: column and row indices where spectra are computed
    step_is = list(range(0, nx, steplen))
    step_js = list(range(0, ny, steplen))
    # rows/cols: positions of the output points inside the padded array
    rows = np.array(step_js) + py
    cols = np.array(step_is) + px

    # Initialise spectra array with sentinel values
    spectra = []
    for j in step_js:
        row = [{'wavenumber': np.zeros(ns), 'log_power': np.full(ns, -9999.0)}
               for _ in step_is]
        spectra.append(row)

    # coords: output grid centre coordinates (km)
    coords = []
    for j in step_js:
        for i in step_is:
            coords.append([xmin + (i + 0.5) * dx, ymin + (j + 0.5) * dy])

    # --- Main CWT loop over scales ---
    for k_idx, scale in enumerate(scales):
        # freq: wavenumber (1/km = cycles/km) corresponding to this scale
        freq = wvn0 / scale / (2.0 * math.pi)
        # power_map: 2D map of wavelet power (summed over orientations) at this scale
        power_map = np.zeros((FY, FX))
        for theta in thetas:
            # kernel: admissible 2D Morlet wavelet in Fourier space
            kernel = _morlet_kernel(KX, KY, scale, wvn0, theta)
            # w: inverse FFT of (data x kernel) - complex wavelet coefficients
            w = np.fft.ifft2(data_fft * kernel)
            # Accumulate |w|^2 (power) for this orientation
            power_map += w.real ** 2 + w.imag ** 2
        # Average power over all orientations
        power_map /= n_theta

        # Sample the output points; store ln(amplitude) = 0.5 * ln(power)
        # (-9999 marks zero / invalid power)
        sub = power_map[np.ix_(rows, cols)]
        pos = sub > 0
        logv = np.where(pos, 0.5 * np.log(np.where(pos, sub, 1.0)), -9999.0)
        for rj in range(len(step_js)):
            rs = spectra[rj]
            for ri in range(len(step_is)):
                rs[ri]['wavenumber'][k_idx] = freq
                rs[ri]['log_power'][k_idx] = logv[rj, ri]

    return spectra, np.array(coords), len(step_js), len(step_is)

# ===========================================================================
# SECTION 4: SPECTRAL FITTING - Linear regression on fractal-corrected
# spectra to extract source depths (Zt and Z0), then compute CPD (Zb).
# ===========================================================================

# ------------------------------------------------------------------
# _theil_sen_fit: Robust linear regression (Theil-Sen estimator)
#
# Computes the median of all pairwise slopes between data points.
# Resistant to up to ~29% outlier contamination, making it ideal for
# the Z0 fitting range where CWT spectra at the largest scales can be
# noisy due to edge effects and finite domain size.
#
# Returns (slope, intercept, uncertainty) identical to lstsq output.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _theil_sen_fit(x, y)
# PURPOSE: Theil-Sen robust linear regression.
# PARAMETERS: x, y
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _theil_sen_fit(x, y):
    """Theil-Sen robust linear regression.

    Computes the median of all pairwise slopes (y_j - y_i)/(x_j - x_i)
    for i < j.  The intercept is the median of (y - slope * x).

    Parameters
    ----------
    x, y : array-like
        Wavenumber and defractured log-amplitude arrays (same length).

    Returns
    -------
    slope : float
        Robust slope estimate (should be negative for valid depths).
    intercept : float
        Robust intercept estimate.
    uncertainty : float
        Standard error of the slope estimate.
    """
    n = len(x)
    if n < 2:
        return 0.0, 0.0, 0.0
    # Pairwise slopes: (y[j] - y[i]) / (x[j] - x[i]) for all i < j
    # For n points, this gives n*(n-1)/2 slopes
    slopes = np.empty(n * (n - 1) // 2)
    idx = 0
    for i in range(n):
        dx = x[i + 1:] - x[i]
        # Avoid division by zero for coincident x values
        valid = np.abs(dx) > 1e-30
        dy = y[i + 1:] - y[i]
        s = np.full_like(dx, np.nan)
        s[valid] = dy[valid] / dx[valid]
        count = min(int(valid.sum()), n - 1 - i)
        slopes[idx:idx + count] = s[valid][:count]
        idx += count
    slopes = slopes[:idx]
    slopes = slopes[np.isfinite(slopes)]
    if len(slopes) == 0:
        return 0.0, 0.0, 0.0
    # slope: median of all pairwise slopes
    slope = float(np.median(slopes))
    # intercept: median of (y - slope * x) - the corresponding median residual
    intercept = float(np.median(y - slope * x))
    # uncertainty: IQR-based estimate of slope standard error
    #   SE ~= 1.2533 x IQR / sqrt(n)  (asymptotic efficiency for normal data)
    q75, q25 = np.percentile(slopes, [75, 25])
    iqr = q75 - q25
    uncertainty = 1.2533 * iqr / math.sqrt(len(slopes)) if len(slopes) > 0 else 0.0
    return slope, intercept, uncertainty

# ------------------------------------------------------------------
# _detect_zt_linear_start: Find the first reliable bin for Zt fitting
#
# Ndeg+/-ez Demarco et al. (2020) show that Zt can only be calculated
# confidently in the purely linear high-wavenumber regime, away from
# the inflection point where the Z0 contribution causes curvature.
#
# This function scans the defractured spectrum from high to low
# wavenumber and finds where the curvature (second derivative)
# changes sign - marking the start of the mixed Z0+Zt zone.
# Bins below this point are excluded from the Zt fit.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _detect_zt_linear_start(k, y, min_start=0)
# PURPOSE: Detect the first reliable bin for Zt fitting by finding the inflection point.
# PARAMETERS: k, y, min_start
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _detect_zt_linear_start(k, y, min_start=0):
    """Detect the first reliable bin for Zt fitting by finding the inflection point.

    Ndeg+/-ez Demarco et al. (2020) show that Zt is only valid in the purely
    linear high-wavenumber regime. At lower wavenumbers, the Z0 contribution
    causes the spectrum to curve, contaminating the Zt estimate.

    This function finds where the defractured spectrum transitions from
    the mixed Z0+Zt regime to the pure Zt regime by detecting where
    the local slope stabilises at its steepest (most negative) value.

    Parameters
    ----------
    k : ndarray
        Wavenumber array in 1/km (ascending order).
    y : ndarray
        Defractured log-amplitude: ln|F(k)| + (B-1)/2 * ln(k).
    min_start : int
        Minimum allowable start index (to prevent trimming the entire range).

    Returns
    -------
    adj_start : int
        Adjusted start index - the first bin in the linear regime.
    """
    n = len(y)
    if n < 6:
        return min_start

    # Compute local slope using a sliding window of ~20% of the range
    win = max(3, n // 5)
    half = win // 2
    slopes = np.full(n, np.nan)
    for i in range(half, n - half):
        seg = y[i - half:i + half + 1]
        seg_k = k[i - half:i + half + 1]
        # Simple linear slope via endpoint difference (fast, robust)
        slopes[i] = (seg[-1] - seg[0]) / (seg_k[-1] - seg_k[0]) if seg_k[-1] != seg_k[0] else 0

    # Only consider bins where slope is computed
    valid = np.isfinite(slopes)
    if valid.sum() < 3:
        return min_start

    # The Zt slope is the steepest negative slope. Find where the
    # running slope first stabilises at values close to this steepest slope.
    valid_slopes = slopes[valid]
    steepest = np.nanmin(valid_slopes)  # most negative slope
    # Relative tolerance: slopes within 30% of steepest are "linear"
    tol = 0.30 * abs(steepest) if abs(steepest) > 1e-10 else 1e-10

    # Scan from high-k (right) toward low-k (left) to find the first bin
    # where the slope deviates from the steepest regime
    adj_start = min_start
    for i in range(n - 1, -1, -1):
        if not valid[i]:
            continue
        if slopes[i] > steepest + tol:
            # Slope is shallower than the linear regime - mark the start
            # The linear regime starts one bin to the right (higher k)
            adj_start = min(i + 1, n - 1)
            break
    else:
        # Entire range is in the linear regime - no trimming needed
        return min_start

    # Ensure we keep at least half the range for a meaningful fit
    min_bins = max(3, n // 3)
    if (n - adj_start) < min_bins:
        adj_start = max(min_start, n - min_bins)

    return adj_start

# ------------------------------------------------------------------
# lsfit_spectrum: Least-squares linear fit to extract source depth
# from the slope of the fractal-corrected spectrum.
#
# The key relationship (amplitude spectrum with fractal correction):
#   ln(P^1/2) + (B-1)/2 * ln(k) = intercept - Zt*k   (high wavenumber)
#   ln(P^1/2) + (B-1)/2 * ln(k) - ln(k) = intercept - Z0*k  (low wavenumber)
#
# Depth from slope:
#   Zt = |slope| / (2*pi)  (k in cycles/km; Zt = |slope| if k is in rad/km)
#   Z0 = |slope| / (2*pi)  (same convention)
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: lsfit_spectrum(spectra, mode, B, lines_per_spec, kmin_idx, kmax_idx, B_array=None)
# PURPOSE: Fit a linear model to the corrected spectrum to extract source depth.
# PARAMETERS: spectra, mode, B, lines_per_spec, kmin_idx, kmax_idx, B_array
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def lsfit_spectrum(spectra, mode, B, lines_per_spec, kmin_idx, kmax_idx, B_array=None):
    """Fit a linear model to the corrected spectrum to extract source depth.

    Performs a robust Theil-Sen fit of y = slope * k + intercept on the
    fractal-corrected spectrum. The absolute slope gives the source depth:
        Zt = |slope| / (2*pi)  (mode='Zt', high wavenumber, shallow source; k in cycles/km)
        Z0 = |slope| / (2*pi)  (mode='Z0', low wavenumber, centroid depth; k in cycles/km)

    References
    ----------
    Ndeg+/-ez Demarco et al. (2020) "Review of Curie point depth determination
    through different spectral methods applied to magnetic data"
    Geophysical Journal International, 224(1), 17-39.

    Key equations from Ndeg+/-ez Demarco et al. (2020):
    - Eq. (4): ln[P(|n|)] = ln[A] - 2Zt|n| + 2ln[1 - exp(-|n|(Zb-Zt))]
    - Eq. (5): ln[P(|n|)] = ln[A] - 2Zt|n|  (for medium to high n)
    - Eq. (6): ln[P(n)^1/2] = B - Zt|n|  (amplitude spectrum form)
    - For Z0: Use scaled amplitude spectrum [P(n)]^1/2 / |n|
    - Spectra carry k in cycles/km, hence Z = slope/(2*pi); with k in rad/km, Z = slope
    - Z0 and Zt must be fitted in DIFFERENT wavenumber bands (Nunez Demarco et al. 2021, GJI 224, 17-39,
      Sect. 2.1.2): Z0 is valid only at low k (~0-0.05 to ~0-0.1 rad/km), Zt at ~0.1-0.5 rad/km

    Parameters
    ----------
    spectra : list of list of dict
        Windowed spectra with 'wavenumber' and 'log_power' arrays.
    mode : str
        'Zt' for shallow source depth, 'Z0' for centroid depth.
    B : float
        Fractal exponent (default if B_array is None).
    lines_per_spec : int
        Number of wavenumber bins per spectrum.
    kmin_idx, kmax_idx : int
        1-based wavenumber index range for fitting.
    B_array : ndarray, optional
        Per-window B values (overrides fixed B).

    Returns
    -------
    depths : ndarray
        Fitted depth for each spectrum window.
    uncertainties : ndarray
        Standard error of the depth estimate.
    misfits : ndarray
        Residual standard error (RMS) of the linear fit per window.
    r2s : ndarray
        Coefficient of determination (R^2) of the linear fit per window.
    """
    # n_spec: total number of spectra (rows x columns)
    n_spec = len(spectra) * len(spectra[0]) if spectra else 0
    # depths: array of fitted depths (Zt or Z0) for each spectrum
    depths = np.zeros(n_spec)
    # uncertainties: standard error of the depth estimate for each spectrum
    uncertainties = np.zeros(n_spec)
    # misfits: residual standard error of the linear fit per window
    misfits = np.full(n_spec, np.nan)
    # r2s: coefficient of determination per window
    r2s = np.full(n_spec, np.nan)
    idx = 0  # running index into depths/uncertainties arrays

    for row in spectra:
        for spec in row:
            # w: wavenumber array (1/km) for this spectrum
            # lp: ln(amplitude) array (-9999 = invalid/empty bin)
            w, lp = spec['wavenumber'], spec['log_power']
            # Bi: fractal exponent for this window (per-window if auto-B, else fixed B)
            Bi = B_array[idx] if B_array is not None and idx < len(B_array) else B
            # nb: number of wavenumber bins in this spectrum
            nb = len(w)
            # i0, i1: fitting range indices (1-based kmin/kmax converted to 0-based slice)
            i0 = max(0, min(kmin_idx - 1, nb - 2))
            i1 = min(kmax_idx, nb - 1)
            if i1 <= i0:
                i1 = i0 + 1
            # eps: tiny constant to prevent log(0)
            eps = 1e-30

            if mode == 'Zt':
                # Eq. (6) Ndeg+/-ez Demarco et al. (2020):
                # ln|F(k)| + (B-1)/2 * ln(k) = intercept - Zt * k
                #
                # Ndeg+/-ez Demarco et al. (2020) recommend fitting Zt only in
                # the purely linear high-wavenumber regime, above the
                # inflection point where the Z0 contribution causes curvature.
                # Detect and trim the inflection region before fitting.
                k_full = w[i0:i1] + eps
                y_full = lp[i0:i1] + (Bi - 1) / 2.0 * np.log(k_full)
                # Detect inflection point - find where curvature changes sign
                adj = _detect_zt_linear_start(k_full, y_full, min_start=0)
                k = k_full[adj:]
                y = y_full[adj:]
                # fallback: record the untrimmed range so that if inflection
                # trimming leaves too few usable bins the fit still runs on
                # the full Zt range instead of producing a zero depth
                k_full_z = k_full
                y_full_z = y_full

            elif mode == 'Z0':
                # Eq. (12) / Eq. (9) Ndeg+/-ez Demarco et al. (2020):
                # ln|F(k)| + (B-1)/2 * ln(k) - ln(k) = intercept - Z0 * k
                # kf: full wavenumber range in 1/km (for the -ln(k) shift)
                kf = w + eps
                # yf: defractured spectrum with -ln(k) term for centroid depth
                yf = lp + (Bi - 1) / 2.0 * np.log(kf) - np.log(kf)
                # Shift fitting window if the spectrum is rising at z0_kmin
                if i1 + 1 <= nb - 1 and yf[kmin_idx] > yf[kmin_idx - 1]:
                    i0 = max(0, i0 + 1)
                    i1 = min(nb - 1, i1 + 1)
                # k: wavenumber in 1/km for the Z0 fitting range
                k = w[i0:i1] + eps
                # y: defractured ln(amplitude) with -ln(k) correction
                y = lp[i0:i1] + (Bi - 1) / 2.0 * np.log(k) - np.log(k)

            # valid: boolean mask - True for finite, non-sentinel data points
            valid = np.isfinite(k) & np.isfinite(y) & (y > -9990)
            k, y = k[valid], y[valid]

            if len(k) < 5 and mode == 'Zt':
                # Inflection trimming reduced the usable range below the
                # 5-point minimum; fall back to the full Zt range so that
                # noisy/short WFT spectra still yield a Zt instead of zero.
                k, y = k_full_z, y_full_z
                valid = np.isfinite(k) & np.isfinite(y) & (y > -9990)
                k, y = k[valid], y[valid]

            if len(k) < 5:
                depths[idx] = uncertainties[idx] = 0
            elif mode == 'Zt':
                # Zt uses Theil-Sen robust regression: after inflection
                # trimming, residual outliers from noisy CWT scales or
                # windowing artefacts are still possible.
                slope, intercept, unc = _theil_sen_fit(k, y)
                if slope > 0:
                    slope = 0
                depths[idx] = abs(slope) / (2.0 * math.pi)
                uncertainties[idx] = unc / (2.0 * math.pi)
                yhat = slope * k + intercept
                residuals = y - yhat
                ss_res = np.sum(residuals ** 2)
                ss_tot = np.sum((y - y.mean()) ** 2)
                misfits[idx] = np.sqrt(ss_res / len(k)) if len(k) > 0 else np.nan
                r2s[idx] = (1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
            else:
                # Z0 uses Theil-Sen robust regression, matching the
                # uncertainty treatment of Zt (interquartile-based slope
                # standard error). Residuals are computed from the robust
                # fit for misfit and R^2 diagnostics.
                slope, intercept, unc = _theil_sen_fit(k, y)
                if slope > 0:
                    slope = 0
                depths[idx] = abs(slope) / (2.0 * math.pi)
                uncertainties[idx] = unc / (2.0 * math.pi)
                if len(k) > 2:
                    yhat = slope * k + intercept
                    residuals = y - yhat
                    ss_res = np.sum(residuals ** 2)
                    ss_tot = np.sum((y - y.mean()) ** 2)
                    s2 = ss_res / (len(k) - 2)
                    misfits[idx] = math.sqrt(s2) if s2 > 0 else 0.0
                    r2s[idx] = (1.0 - ss_res / ss_tot) if ss_tot > 0 else 0.0
            idx += 1

    return depths, uncertainties, misfits, r2s

# ------------------------------------------------------------------
# calc_depth_from_spectra: Master CPD calculation
# Combines Zt (top of magnetic layer) and Z0 (centroid depth) to
# compute the Curie-Point Depth (Zb) using the formula:
#   Zb = 2*Z0 - Zt - altitude
#
# Physical interpretation:
#   - Zt: depth to the top of the magnetic source layer
#   - Z0: depth to the centroid (centre of mass) of the magnetic layer
#   - Zb: depth to the bottom (Curie isotherm, ~580°C for magnetite)
#   - altitude: sensor height (subtracted to reference to ground level)
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: calc_depth_from_spectra(spectra, coordinates, B, lines_per_spec, zt_kmin, zt_kmax, z0_kmin, z0_kmax, altitude=4.0, B_array=None, B_array_z0=None, zt_r2_min=None, z0_r2_min=0.0, zb_max=None)
# PURPOSE: Compute Curie-Point Depth (Zb) from spectral analysis results.
# PARAMETERS: spectra, coordinates, B, lines_per_spec, zt_kmin, zt_kmax, z0_kmin, z0_kmax, altitude, B_array, B_array_z0, zt_r2_min, z0_r2_min, zb_max
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def calc_depth_from_spectra(spectra, coordinates, B, lines_per_spec,
                            zt_kmin, zt_kmax, z0_kmin, z0_kmax, altitude=4.0,
                            B_array=None, B_array_z0=None,
                            zt_r2_min=None, z0_r2_min=0.0, zb_max=None):
    """Compute Curie-Point Depth (Zb) from spectral analysis results.

    The CPD formula: Zb = 2*Z0 - Zt - altitude
      Zt = shallow source depth (from high-wavenumber slope)
      Z0 = centroid depth (from low-wavenumber slope)
      Zb = Curie-Point Depth (base of magnetic layer)
      altitude = sensor clearance above terrain (subtracted to get
                 ground-level depth)

    Parameters
    ----------
    spectra : list of list of dict
        Each dict has 'wavenumber' and 'log_power' arrays.
    B : float
        Fractal exponent (typically 3.0 for WFT/CWT).
    B_array : ndarray, optional
        Per-window B values for Zt. If provided, overrides fixed B for Zt.
    B_array_z0 : ndarray, optional
        Per-window B values for Z0. If provided, overrides B_array for Z0.
        CWT uses fixed B for Z0 (Auto-B over-corrects low-k spectrum).
    altitude : float
        Sensor altitude in km (default 4.0 for aeromagnetic surveys).
    zt_r2_min : float
        Minimum R^2 for Zt fit; windows below this are rejected (depth=0).
    z0_r2_min : float
        Minimum R^2 for Z0 fit; windows below this are rejected (depth=0).
    zb_max : float or None
        Geological maximum Zb in km; values above this are clamped.
        None means no clamp.

    Returns
    -------
    zt, ztu : ndarray
        Shallow source depth and its uncertainty.
    z0, z0u : ndarray
        Centroid depth and its uncertainty.
    zb, zbu : ndarray
        Curie-Point Depth and its uncertainty.
    zt_misfit, zt_r2 : ndarray
        Per-window misfit and R^2 of the Zt linear fit.
    z0_misfit, z0_r2 : ndarray
        Per-window misfit and R^2 of the Z0 linear fit.
    """
    # zt, ztu: shallow source depth and its uncertainty (from high-k fit)
    # z0, z0u: centroid depth and its uncertainty (from low-k fit)
    # zb, zbu: Curie-Point Depth and its uncertainty
    zt, ztu, zt_misfit, zt_r2 = lsfit_spectrum(spectra, 'Zt', B, lines_per_spec, zt_kmin, zt_kmax, B_array=B_array)
    z0, z0u, z0_misfit, z0_r2 = lsfit_spectrum(spectra, 'Z0', B, lines_per_spec, z0_kmin, z0_kmax, B_array=B_array_z0)
    # n: number of valid spectra (take minimum of all array lengths)
    n = min(len(zt), len(z0), len(coordinates))
    # zb: CPD = 2xZ0 - Zt - altitude (Eq. 16), clamped to >= 0
    zb = np.maximum(2.0 * z0[:n] - zt[:n] - altitude, 0.0)
    # Reject windows with poor fit quality (R^2 below threshold)
    bad_fit = np.zeros(n, dtype=bool)
    if zt_r2_min is not None:
        bad_fit |= ~np.isfinite(zt_r2[:n]) | (zt_r2[:n] < zt_r2_min)
    if z0_r2_min is not None:
        bad_fit |= ~np.isfinite(z0_r2[:n]) | (z0_r2[:n] < z0_r2_min)
    zb[bad_fit] = 0.0
    # Clamp Zb to geological maximum (disabled by default)
    if zb_max is not None:
        zb = np.minimum(zb, zb_max)
    # zbu: propagated uncertainty - sigma(Zb) = sqrt(4*sigma^2(Z0) + sigma^2(Zt))
    zbu = np.sqrt(4.0 * z0u[:n] ** 2 + ztu[:n] ** 2)
    return (zt[:n], ztu[:n], z0[:n], z0u[:n], zb, zbu,
            zt_misfit[:n], zt_r2[:n], z0_misfit[:n], z0_r2[:n])

# ------------------------------------------------------------------
# auto_params: Automatically compute sensible default spectral
# parameters based on the grid dimensions and resolution.
# Takes into account:
#   - Nyquist frequency of the grid
#   - Window size relative to grid extent
#   - Wavenumber bin resolution
#   - Fitting range calibration from literature
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: auto_params(grid_nx, grid_ny, dx, dy)
# PURPOSE: Compute default WFT and CWT parameters from grid dimensions.
# PARAMETERS: grid_nx, grid_ny, dx, dy
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def auto_params(grid_nx, grid_ny, dx, dy):
    """Compute default WFT and CWT parameters from grid dimensions.

    Automatically selects window size, step, wavenumber bin width, and
    fitting ranges based on the grid size and resolution. Produces
    reasonable defaults for most aeromagnetic survey configurations.

    Returns
    -------
    dict
        Keys: wft_winsize, wft_step, wft_dw, wft_wmax, wft_lines,
        wft_zt_kmin/kmax, wft_z0_kmin/kmax,
        cwt_wvn0, cwt_voice, cwt_dist, cwt_lines,
        cwt_zt_kmin/kmax, cwt_z0_kmin/kmax.
    """
    # km_x, km_y: total grid extent in km
    km_x, km_y = grid_nx * dx, grid_ny * dy
    # cell_min: smallest grid cell dimension (km)
    cell_min = min(dx, dy)
    # short_km: shortest grid dimension (km) - drives window size selection
    short_km = min(km_x, km_y)

    # --- WFT window size (Ndeg+/-ez Demarco et al. 2021) ---
    # win_km: target window size in km ~= 1/5 of shortest grid dimension
    win_km = short_km / 5.0
    # winsize: window size in cells, clamped to [32, 512], rounded down to multiple of 4
    winsize = max(32, min(512, (int(round(win_km / cell_min)) // 4) * 4))
    # step: stride between windows (1/3 of window size -> ~67% overlap)
    step = max(1, winsize // 3)

    # --- Wavenumber parameters (all in 1/km = cycles/km) ---
    # nyquist: Nyquist wavenumber (1/km) = 1/(2*Δx)
    nyquist = 0.5 / cell_min
    # wmax: maximum wavenumber = min(80% Nyquist, 0.15 1/km)
    wmax = min(0.8 * nyquist, 0.15)
    # dw: wavenumber bin width (1/km) = 1/(N*Δx)
    dw = 1.0 / (winsize * cell_min) if winsize * cell_min > 0 else 0.006
    # n_bins_wft: total number of wavenumber bins
    n_bins_wft = int(wmax / dw) + 1
    if n_bins_wft < 10:
        dw = wmax / 15
        n_bins_wft = 16
    if n_bins_wft > 100:
        dw = wmax / 50
        n_bins_wft = 51

    # --- WFT fitting ranges (percentage of n_bins_wft) ---
    # Z0: low-wavenumber range (centroid depth) - bins 2 to ~25% of total
    wft_z0_kmax = max(2, n_bins_wft // 4)
    wft_z0_kmin = 2
    # Zt: high-wavenumber range (shallow source) - bins from ~20% to ~73%
    wft_zt_kmin = max(2, n_bins_wft // 5)
    wft_zt_kmax = min(n_bins_wft - 2, max(wft_zt_kmin + 3, int(n_bins_wft * 0.73)))

    # --- CWT default parameters ---
    # wvn0: Morlet centre wavenumber (standard value 5.336)
    cwt_wvn0 = 5.336
    # voice: number of voices per octave (scale resolution)
    cwt_voice = 4.0
    # cwt_dist: step between output grid points (in cells)
    cwt_dist = max(3, min(grid_nx, grid_ny) // 20)

    # --- CWT scale count ---
    # lam_min, lam_max: wavelength bounds for CWT (km)
    lam_min = 2.0 * cell_min
    lam_max = max(km_x, km_y)
    # ns_cwt: total number of CWT scales
    ns_cwt = int(1 + math.log(lam_max / lam_min) / ((1.0 / cwt_voice) * math.log(2.0)))
    if ns_cwt < 10:
        cwt_voice = max(1.0, (ns_cwt - 1) * math.log(2.0) / math.log(lam_max / lam_min))
        ns_cwt = int(1 + math.log(lam_max / lam_min) / ((1.0 / cwt_voice) * math.log(2.0)))

    # CWT spectrum: index 0 = low wavenumber (large scale), index ns-1 = high wavenumber (small scale)
    # Fit ranges are derived from PHYSICAL wavenumber bands (rad/km), not from fixed
    # fractions of the geometric scale axis, so they do not drift with grid size or
    # spacing, and Z0 / Zt use different bands (Nunez Demarco et al. 2021, Sect. 2.1).
    # See CWT_RANGE_MODE and cwt_default_ranges().
    # WFT bin b (1-based) covers freq (b - 0.5) * dw cycles/km -> rad/km below.
    wft_z0_band = (2.0 * math.pi * (wft_z0_kmin - 0.5) * dw, 2.0 * math.pi * (wft_z0_kmax - 0.5) * dw)
    wft_zt_band = (2.0 * math.pi * (wft_zt_kmin - 0.5) * dw, 2.0 * math.pi * (wft_zt_kmax - 0.5) * dw)
    cwt_z0_kmin, cwt_z0_kmax, cwt_zt_kmin, cwt_zt_kmax = cwt_default_ranges(
        grid_nx, grid_ny, dx, dy, cwt_voice, wft_bands_rad=(wft_z0_band, wft_zt_band))

    return {
        'wft_winsize': winsize, 'wft_step': step, 'wft_dw': dw, 'wft_wmax': wmax,
        'wft_lines': n_bins_wft,
        'wft_zt_kmin': wft_zt_kmin, 'wft_zt_kmax': wft_zt_kmax,
        'wft_z0_kmin': wft_z0_kmin, 'wft_z0_kmax': max(6, wft_z0_kmax),  # fit needs >= 5 points
        'cwt_wvn0': cwt_wvn0, 'cwt_voice': cwt_voice, 'cwt_dist': cwt_dist,
        'cwt_lines': ns_cwt,
        'cwt_zt_kmin': cwt_zt_kmin, 'cwt_zt_kmax': cwt_zt_kmax,
        'cwt_z0_kmin': cwt_z0_kmin, 'cwt_z0_kmax': cwt_z0_kmax,
    }

# ------------------------------------------------------------------
# Projection wrappers - thin convenience functions around
# TransverseMercator for batch-forward/inverse projection of arrays.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: estimate_grid_spacing(data, lon0, lat0)
# PURPOSE: Estimate optimal grid spacing (dx, dy) from data density.
# PARAMETERS: data, lon0, lat0
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def estimate_grid_spacing(data, lon0, lat0):
    """Estimate optimal grid spacing (dx, dy) from data density.

    Projects data to km coordinates, computes the median nearest-neighbour
    distance, and returns that distance as the suggested grid spacing.
    This matches the data resolution without over/under-sampling.

    Returns
    -------
    dx, dy : float
        Suggested grid spacing in km (same value for both axes).
    """
    from scipy.spatial import KDTree
    proj = project_data(data, lon0, lat0)
    xy = proj[:, :2]
    tree = KDTree(xy)
    dists, _ = tree.query(xy, k=2)
    nn_dists = dists[:, 1]
    median_nn = float(np.median(nn_dists))
    spacing = round(median_nn, 2)
    spacing = max(0.5, min(20.0, spacing))
    return spacing, spacing

# -----------------------------------------------------------------------------
# FUNCTION: project_data(data, lon0, lat0)
# PURPOSE: Forward-project 3-column (lon, lat, z) data to (x_km, y_km, z).
# PARAMETERS: data, lon0, lat0
# LITERATURE / IMPLEMENTATION BASIS: [R12].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def project_data(data, lon0, lat0):
    """Forward-project 3-column (lon, lat, z) data to (x_km, y_km, z)."""
    tm = TransverseMercator(lon0, lat0)
    n = len(data)
    out = np.zeros_like(data)
    for i in range(n):
        out[i, 0], out[i, 1], out[i, 2] = *tm.forward(data[i, 0], data[i, 1]), data[i, 2]
    return out

# -----------------------------------------------------------------------------
# FUNCTION: inverse_project(coords, lon0, lat0)
# PURPOSE: Inverse-project (x_km, y_km) coordinates back to (lon, lat) degrees.
# PARAMETERS: coords, lon0, lat0
# LITERATURE / IMPLEMENTATION BASIS: [R12].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def inverse_project(coords, lon0, lat0):
    """Inverse-project (x_km, y_km) coordinates back to (lon, lat) degrees."""
    tm = TransverseMercator(lon0, lat0)
    n = len(coords)
    out = np.zeros((n, 2))
    for i in range(n):
        out[i, 0], out[i, 1] = tm.inverse(coords[i, 0], coords[i, 1])
    return out


# -----------------------------------------------------------------------------
# FUNCTION: window_angular_halfwidth(lon0, lat0, halfwidth_km)
# PURPOSE: Angular half-width (degrees) of a square window centred on (lon0, lat0).
# PARAMETERS: lon0, lat0, halfwidth_km
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def window_angular_halfwidth(lon0, lat0, halfwidth_km):
    """Angular half-width (degrees) of a square window centred on (lon0, lat0).

    Converts a half-width expressed in projected km into the corresponding
    longitude/latitude extent in degrees, so a window footprint defined on the
    flat (Transverse Mercator) grid can be measured on the geographic grid
    used by the void mask.

    Parameters
    ----------
    lon0, lat0 : float
        Projection origin (degrees), equal to the window centre for local
        projections.
    halfwidth_km : float
        Half of the window extent (km) along one axis.

    Returns
    -------
    halfwidth_lon, halfwidth_lat : float
        Half-widths in degrees of longitude and latitude.
    """
    tm = TransverseMercator(lon0, lat0)
    # Project the origin, then offset by the km half-width in x and y
    x0, y0 = tm.forward(lon0, lat0)
    lon_e, lat_e = tm.inverse(x0 + halfwidth_km, y0)
    lon_n, lat_n = tm.inverse(x0, y0 + halfwidth_km)
    return abs(lon_e - lon0), abs(lat_n - lat0)


# ------------------------------------------------------------------
# Void mask cache (built once, reused across runs to avoid re-reading
# the polygon file and re-rasterising on every analysis).
# ------------------------------------------------------------------
_VOID_MASK_CACHE = None


# -----------------------------------------------------------------------------
# FUNCTION: _get_void_mask(mask_path=None)
# PURPOSE: Return the cached (mask, lon_edges, lat_edges) for the data voids.
# PARAMETERS: mask_path
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def _get_void_mask(mask_path=None):
    """Return the cached (mask, lon_edges, lat_edges) for the data voids."""
    global _VOID_MASK_CACHE
    if _VOID_MASK_CACHE is None:
        here = os.path.dirname(os.path.abspath(__file__))
        _VOID_MASK_CACHE = default_mask(
            path=mask_path or os.path.join(here, 'void_polygons.gmt'))
    return _VOID_MASK_CACHE


# -----------------------------------------------------------------------------
# FUNCTION: void_fraction_series(lonlat, halfwidth_km, lon0=None)
# PURPOSE: Per-window void fraction for a set of window centres.
# PARAMETERS: lonlat, halfwidth_km, lon0
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
USER_VOID = None     # Region loaded with 'Upload Void Shape'; used for void_fraction
VOID_SAMPLES = 41    # sample points per window side for the user void fraction


def load_void(path):
    """Read a void polygon file. Open grdcontour (.gmt) rings are closed along the frame."""
    void = Region.from_file(path)
    if path.lower().endswith('.gmt'):
        x0, y0, x1, y1 = void.bounds
        void.shapes = [_Shape(_close_ring(np.array(s.points, float)[:, :2], x0, x1, y0, y1))
                       for s in void.shapes]
    return void


def user_void_fraction(lonlat, halfwidth_km):
    """Fraction of each square window footprint that lies inside USER_VOID."""
    step = np.linspace(-1.0, 1.0, VOID_SAMPLES)
    ox, oy = (a.ravel() for a in np.meshgrid(step, step))
    dlat = halfwidth_km / KM_PER_DEG
    out = np.zeros(len(lonlat))
    for i, (lon, lat) in enumerate(np.asarray(lonlat, float)[:, :2]):
        dlon = dlat / max(np.cos(np.radians(lat)), 0.01)
        out[i] = USER_VOID.contains(np.c_[lon + ox * dlon, lat + oy * dlat]).mean()
    return out


def void_fraction_series(lonlat, halfwidth_km, lon0=None):
    """Per-window void fraction for a set of window centres.

    Parameters
    ----------
    lonlat : ndarray (N, 2)
        Window centre geographic coordinates (lon, lat) in degrees.
    halfwidth_km : float
        Half of the (square) window extent in km along one axis.
    lon0 : float, optional
        Projection central meridian used to convert km to degrees. Defaults
        to the median longitude, a good approximation for local projections.

    Returns
    -------
    ndarray (N,)
        Void fraction in [0, 1] for each window.
    """
    # Voids come only from an uploaded void shapefile ('Upload Void Shape').
    if USER_VOID is None:
        return np.zeros(len(lonlat))
    return user_void_fraction(lonlat, halfwidth_km)


# ------------------------------------------------------------------
# Void assessment helpers: window classification, town-site lookup and
# exclusion (robustness) statistics reported when analysing outputs
# against the void mask (earlier "reviewer" requests).
# ------------------------------------------------------------------
TOWN_COORDS = {
    'Kontagora':  (10.42, 5.47),
    'Zuru':       (11.43, 5.24),
    'New Bussa':  (9.89, 4.51),
}


# -----------------------------------------------------------------------------
# FUNCTION: void_classify_counts(vf, dominated_thr=0.5)
# PURPOSE: Count windows by void-fraction class.
# PARAMETERS: vf, dominated_thr
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def void_classify_counts(vf, dominated_thr=0.5):
    """Count windows by void-fraction class.

    Classes: ``clear`` (f = 0), ``overlap`` (0 < f < dominated_thr),
    ``dominated`` (f >= dominated_thr).

    Returns a dict {'clear', 'overlap', 'dominated'}.
    """
    vf = np.asarray(vf, float)
    vf = vf[np.isfinite(vf)]
    return {
        'clear': int((vf == 0).sum()),
        'overlap': int(((vf > 0) & (vf < dominated_thr)).sum()),
        'dominated': int((vf >= dominated_thr).sum()),
    }


# -----------------------------------------------------------------------------
# FUNCTION: nearest_window(lonlat, target_deg)
# PURPOSE: Index and distance (km) of the window nearest to a (lat, lon) target.
# PARAMETERS: lonlat, target_deg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def nearest_window(lonlat, target_deg):
    """Index and distance (km) of the window nearest to a (lat, lon) target.

    Uses a flat lon/lat approximation: 111 km/deg lat, 111*cos(lat) km/deg lon.
    Returns (index, dist_km, lonlat[index]).
    """
    lonlat = np.asarray(lonlat, float)
    lat_t, lon_t = float(target_deg[0]), float(target_deg[1])
    dlon = (lonlat[:, 0] - lon_t) * 111.0 * np.cos(np.radians(lat_t))
    dlat = (lonlat[:, 1] - lat_t) * 111.0
    d2 = dlon * dlon + dlat * dlat
    i = int(np.argmin(d2))
    return i, float(np.sqrt(d2[i])), lonlat[i]


# -----------------------------------------------------------------------------
# FUNCTION: exclusion_stats(values, vf, keep_thr=0.5)
# PURPOSE: Robustness summary for a quantity before/after dropping windows.
# PARAMETERS: values, vf, keep_thr
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def exclusion_stats(values, vf, keep_thr=0.5):
    """Robustness summary for a quantity before/after dropping windows.

    ``values`` and ``vf`` must be aligned arrays. Windows with
    ``vf <= keep_thr`` are kept; the rest are dropped.

    Returns dict: {'all': {mean, median, std, n}, 'kept': {...},
                   'n_dropped': int}.
    """
    v = np.asarray(values, float)
    vf = np.asarray(vf, float)
    ok = np.isfinite(v) & np.isfinite(vf)
    v, vf = v[ok], vf[ok]
    keep = vf <= keep_thr

# -----------------------------------------------------------------------------
# FUNCTION: stats(x)
# PURPOSE: Internal implementation function: stats.
# PARAMETERS: x
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def stats(x):
        if len(x) == 0:
            return {'mean': np.nan, 'median': np.nan, 'std': np.nan, 'n': 0}
        return {'mean': float(np.mean(x)), 'median': float(np.median(x)),
                'std': float(np.std(x)), 'n': int(len(x))}

    return {'all': stats(v), 'kept': stats(v[keep]),
            'n_dropped': int((~keep).sum())}


# -----------------------------------------------------------------------------
# FUNCTION: assess_voids_from_csv(path)
# PURPOSE: Run the full void assessment on an exported ``out_*_3.csv`` file.
# PARAMETERS: path
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def assess_voids_from_csv(path):
    """Run the full void assessment on an exported ``out_*_3.csv`` file.

    Computes the three-class window counts, the nearest-window void
    fraction/depth at the Kontagora, Zuru and New Bussa sites, and the
    before/after (all vs. f <= 0.5) statistics for Zb and Qs.

    Returns a nested dict (see TOWN_COORDS) or None if the file has no
    usable void_fraction column.
    """
    import csv

    if not os.path.isfile(path):
        raise IOError(f'File not found: {path}')
    with open(path, encoding='utf-8', errors='replace', newline='') as f:
        rows = [r for r in f if not r.lstrip().startswith('#')]
    rd = csv.DictReader(rows)
    recs = [r for r in rd]
    if not recs or 'void_fraction' not in recs[0]:
        return None

    num = lambda r, k: (float(r[k])
                        if r.get(k) not in (None, '', 'nan', 'NaN') else np.nan)
    lonlat = np.array([[num(r, 'Lon'), num(r, 'Lat')] for r in recs], float)
    zb = np.array([num(r, 'Zb') for r in recs], float)
    qs = np.array([num(r, 'Qs_mW_per_m2') for r in recs], float)
    vf = np.array([num(r, 'void_fraction') for r in recs], float)

    counts = void_classify_counts(vf)
    valid_zb = zb > 0
    towns = {}
    for name, target in TOWN_COORDS.items():
        idx, d, pt = nearest_window(lonlat, target)
        towns[name] = {
            'lon': float(pt[0]), 'lat': float(pt[1]), 'dist_km': d,
            'vf': float(vf[idx]),
            'zb': float(zb[idx]) if np.isfinite(zb[idx]) else None,
            'qs': float(qs[idx]) if np.isfinite(qs[idx]) else None,
        }
    qs_pos = np.where(valid_zb, qs, np.nan)
    zb_excl = exclusion_stats(zb[valid_zb], vf[valid_zb])
    qs_excl = exclusion_stats(qs_pos[valid_zb], vf[valid_zb])
    return {
        'path': os.path.basename(path), 'n_total': len(recs),
        'n_valid_zb': int(valid_zb.sum()), 'counts': counts,
        'towns': towns, 'zb_exclusion': zb_excl, 'qs_exclusion': qs_excl,
    }


# -----------------------------------------------------------------------------
# FUNCTION: format_void_report(result)
# PURPOSE: Pretty-print a void assessment dict (from assess_voids_from_csv).
# PARAMETERS: result
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def format_void_report(result):
    """Pretty-print a void assessment dict (from assess_voids_from_csv)."""
    if not result:
        return 'No void_fraction column found.'
    L = []
    L.append(f"=== Void assessment: {result['path']} ===")
    L.append(f"Windows total: {result['n_total']}  (Zb>0: {result['n_valid_zb']})")
    c = result['counts']
    L.append(f"Classification: clear (f=0) {c['clear']}, "
             f"overlap (0<f<0.5) {c['overlap']}, "
             f"dominated (f>=0.5) {c['dominated']}")
    L.append('Nearest window at each site:')
    for name, t in result['towns'].items():
        L.append(f"  {name:<10} ({t['lon']:.3f}, {t['lat']:.3f})  "
                 f"{t['dist_km']:5.1f} km from target  f={t['vf']:.3f}  "
                 f"Zb={t['zb']:.2f} km  Qs={t['qs']:.2f} mW/m2")
    for var, ex in (('Zb', result['zb_exclusion']), ('Qs', result['qs_exclusion'])):
        a, k = ex['all'], ex['kept']
        L.append(f"{var}: all n={a['n']} mean={a['mean']:.2f} "
                 f"median={a['median']:.2f} std={a['std']:.2f} | "
                 f"kept(f<=0.5) n={k['n']} mean={k['mean']:.2f} "
                 f"median={k['median']:.2f} std={k['std']:.2f} "
                 f"(dropped {ex['n_dropped']})")
    return '\n'.join(L)


# ------------------------------------------------------------------
# grid_data_gmt: RBF (Radial Basis Function) interpolation.
# Named "GMT" because it approximates GMT's surface behaviour,
# but uses scipy's RBFInterpolator internally (no GMT dependency).
# Tension maps to smoothing: 0 = smoothest, 1 = follows data closely.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: grid_data_gmt(points, values, dx, dy, tension=0.35, interp=None)
# PURPOSE: Grid irregularly spaced data using RBF interpolation (no GMT required).
# PARAMETERS: points, values, dx, dy, tension, interp
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def grid_data_gmt(points, values, dx, dy, tension=0.35, interp=None):
    """Grid irregularly spaced data using RBF interpolation (no GMT required).

    Approximates GMT surface behaviour using scipy's RBFInterpolator.
    Tension maps to smoothing: 0 = smoothest, 1 = follows data closely.
    Returns: grid (ny x nx), gxmin, gxmax, gymin, gymax
    """
    from scipy.interpolate import RBFInterpolator

    if interp is not None:
        parts = interp.split('/')
        idx = float(parts[0])
        idy = float(parts[1]) if len(parts) > 1 else idx
    else:
        idx, idy = dx, dy

    xmin, xmax = points[:, 0].min(), points[:, 0].max()
    ymin, ymax = points[:, 1].min(), points[:, 1].max()
    pad_x = (xmax - xmin) * 0.05
    pad_y = (ymax - ymin) * 0.05
    gxmin, gxmax = xmin - pad_x, xmax + pad_x
    gymin, gymax = ymin - pad_y, ymax + pad_y

    nx = int((gxmax - gxmin) / idx) + 1
    ny = int((gymax - gymin) / idy) + 1

    xi = np.linspace(gxmin, gxmax, nx)
    yi = np.linspace(gymin, gymax, ny)
    XI, YI = np.meshgrid(xi, yi)
    query = np.column_stack([XI.ravel(), YI.ravel()])

    smoothing = max(0.0, min(1.0, tension)) * 1e-6
    kernel = 'thin_plate_spline' if tension < 0.5 else 'multiquadric'
    max_rbf_pts = 8000
    if len(points) > max_rbf_pts:
        rng = np.random.default_rng(42)
        idx = rng.choice(len(points), max_rbf_pts, replace=False)
        rbf = RBFInterpolator(points[idx], values[idx], kernel=kernel, smoothing=smoothing)
    else:
        rbf = RBFInterpolator(points, values, kernel=kernel, smoothing=smoothing)
    z_vals = rbf(query).reshape(ny, nx)

    return z_vals.astype(np.float32), gxmin, gxmax, gymin, gymax

# ------------------------------------------------------------------
# load_data: Quick file loader for .grd and .tif formats.
# Returns the 2D array and spatial resolution in degrees.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: load_data(filepath)
# PURPOSE: Load magnetic data from a file. Returns 2D ndarray and resolution in km.
# PARAMETERS: filepath
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def load_data(filepath):
    """Load magnetic data from a file. Returns 2D ndarray and resolution in km."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.tif':
        from PIL import Image
        im = Image.open(filepath)
        arr = np.array(im).astype(float)
        if arr.ndim == 3:
            arr = arr[:, :, 0]
        return arr, None
    elif ext == '.grd':
        grid, xmin, xmax, ymin, ymax = read_grd(filepath)
        # Calculate resolution
        nx, ny = grid.shape[1], grid.shape[0]
        dx_km = (xmax - xmin) / (nx - 1) if nx > 1 else 1.0
        dy_km = (ymax - ymin) / (ny - 1) if ny > 1 else 1.0
        # Approximate km per degree at center latitude
        lat_center = (ymin + ymax) / 2
        km_per_deg = 111.0 * np.cos(np.radians(lat_center))
        res_km = ((dx_km / km_per_deg) + (dy_km / km_per_deg)) / 2
        return grid, res_km
    else:
        raise ValueError(f'Unsupported file format: {ext}')

# ------------------------------------------------------------------
# grid_data: Main gridding entry point.
# Dispatches to either RBF ("gmt" method) or minimum-curvature
# (scipy griddata) based on the user's selection.
# Adds 5% padding around the data extent for cleaner edges.
# ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: grid_data(points, values, dx, dy, method='mincurv', tension=0.35, interp=None)
# PURPOSE: Grid scattered points onto a regular grid.
# PARAMETERS: points, values, dx, dy, method, tension, interp
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def grid_data(points, values, dx, dy, method='mincurv', tension=0.35, interp=None):
    """Grid scattered points onto a regular grid.

    Parameters
    ----------
    points : ndarray (N, 2)
        x, y coordinates in km.
    values : ndarray (N,)
        Magnetic anomaly values.
    dx, dy : float
        Grid spacing in km.
    method : str
        'mincurv' (scipy-based) or 'gmt' (GMT surface).

    Returns
    -------
    grid : ndarray (ny, nx)
        Gridded values.
    gxmin, gxmax, gymin, gymax : float
        Grid extent in km.
    """
    xmin, xmax = points[:, 0].min(), points[:, 0].max()
    ymin, ymax = points[:, 1].min(), points[:, 1].max()
    pad_x, pad_y = (xmax - xmin) * 0.05, (ymax - ymin) * 0.05
    if method == 'gmt':
        return grid_data_gmt(points, values, dx, dy, tension=tension, interp=interp)
    grid = mincurv_grid(points, values, xmin - pad_x, xmax + pad_x,
                        ymin - pad_y, ymax + pad_y, dx, dy)
    return grid, xmin - pad_x, xmax + pad_x, ymin - pad_y, ymax + pad_y

# ===========================================================================
# SECTION 5: GUI - tkinter Application
# ===========================================================================

# --- Colour palette and padding constants for the GUI ---
# The UI supports two themes, selected via a top-bar toggle button and
# persisted across sessions. Widgets read colours from the active palette.
DARK_THEME = {
    # Professional dark theme matching geoextract.py
    'BG_MAIN': '#0a0e17', 'BG_PANEL': '#111827', 'BG_CARD': '#1e293b',
    'BG_INPUT': '#0f172a', 'BG_LOG': '#020617',
    'TEXT_PRIMARY': '#f1f5f9', 'TEXT_SECONDARY': '#94a3b8',
    'TEXT_MUTED': '#64748b', 'TEXT_DISABLED': '#475569', 'TEXT_LOG': '#e2e8f0',
    'ACCENT': '#22d3ee', 'ACCENT_HOVER': '#67e8f9',
    'ACCENT_BG': '#164e63', 'ACCENT_DIM': '#0e7490',
    'BORDER': '#334155', 'BORDER_LIGHT': '#475569',
    'BAR_BG': '#1a1a2e', 'PANEL_TITLE': '#ffd93d',
    'FOOTER_BG': '#f6f7f2', 'FOOTER_FG': '#14532d',
    'CHECK_SEL': '#d8ed79', 'TAB_FG': '#00ff88', 'BUTTON_FG': '#e5eb44',
    'SPINE': 'black',
}

LIGHT_THEME = {
    # Light theme mirroring the dark structure with light surfaces:
    # creme sidebar/panels, blue panel titles, dark log, light menu/footer.
    'BG_MAIN': '#f0f0f0', 'BG_PANEL': '#F0F5EB', 'BG_CARD': '#ffffff',
    'BG_INPUT': '#ffffff', 'BG_LOG': '#1e1e1e',
    'TEXT_PRIMARY': '#222222', 'TEXT_SECONDARY': '#4a4a4a',
    'TEXT_MUTED': '#888888', 'TEXT_DISABLED': '#bbbbbb', 'TEXT_LOG': '#e2e8f0',
    'ACCENT': '#2c7bb6', 'ACCENT_HOVER': '#3a8ec7',
    'ACCENT_BG': '#cfe3f2', 'ACCENT_DIM': '#2c7bb6',
    'BORDER': '#c8c8c8', 'BORDER_LIGHT': '#dcdcdc',
    'BAR_BG': '#FFFDD0', 'PANEL_TITLE': '#2c7bb6',
    'FOOTER_BG': '#EBF5F0', 'FOOTER_FG': '#2c5f2d',
    'CHECK_SEL': '#d8ed79', 'TAB_FG': '#2c7bb6', 'BUTTON_FG': '#14532d',
    'SPINE': 'black',
}

# Active palette. `_set_theme` reassigns this with a `global` statement.
T = dict(DARK_THEME)
DEFAULT_THEME = 'dark'

# Convenience constants that always mirror the ACTIVE palette. Widget
# construction reads these bare names; _set_theme reassigns them (plus the
# aliases PANEL_*/RUN_*/PANE_BG/CREME) when the theme is switched.
BG_MAIN      = T['BG_MAIN']
BG_PANEL     = T['BG_PANEL']
BG_CARD      = T['BG_CARD']
BG_INPUT     = T['BG_INPUT']
BG_LOG       = T['BG_LOG']
TEXT_PRIMARY   = T['TEXT_PRIMARY']
TEXT_SECONDARY = T['TEXT_SECONDARY']
TEXT_MUTED   = T['TEXT_MUTED']
TEXT_DISABLED  = T['TEXT_DISABLED']
TEXT_LOG     = T['TEXT_LOG']
ACCENT       = T['ACCENT']
ACCENT_HOVER = T['ACCENT_HOVER']
ACCENT_BG    = T['ACCENT_BG']
ACCENT_DIM   = T['ACCENT_DIM']
BORDER       = T['BORDER']
BORDER_LIGHT = T['BORDER_LIGHT']
SPINE        = T['SPINE']
BAR_BG       = T['BAR_BG']
PANEL_TITLE  = T['PANEL_TITLE']
FOOTER_BG    = T['FOOTER_BG']
FOOTER_FG    = T['FOOTER_FG']
CHECK_SEL    = T['CHECK_SEL']
TAB_FG       = T['TAB_FG']
BUTTON_FG    = T['BUTTON_FG']

COLORS = {
    'bg': BG_MAIN, 'fg': TEXT_PRIMARY,
    'accent': PANEL_TITLE,
}
PAD = {'padx': 5, 'pady': 2}
PANEL_BG = BAR_BG
PANEL_FG = PANEL_TITLE
RUN_BG = BAR_BG
RUN_FG = PANEL_TITLE
PANE_BG = BAR_BG
CREME = BAR_BG

# Native menu dropdown lists always use the light palette for readability,
# regardless of the active theme. (The bar strip itself stays themed.)
MENU_BG = LIGHT_THEME['BG_PANEL']
MENU_FG = LIGHT_THEME['TEXT_PRIMARY']
MENU_ACTIVE_BG = LIGHT_THEME['ACCENT_BG']
MENU_ACTIVE_FG = LIGHT_THEME['TEXT_PRIMARY']

# Path to the configuration file that remembers the last-used theme.
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           'cpd_est_config.json')


# -----------------------------------------------------------------------------
# FUNCTION: load_theme_setting()
# PURPOSE: Return the last-used theme name ('dark' or 'light') from the config file.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def load_theme_setting():
    """Return the last-used theme name ('dark' or 'light') from the config file."""
    try:
        with open(CONFIG_FILE, 'r') as fh:
            cfg = json.load(fh)
        name = cfg.get('theme', DEFAULT_THEME)
        if name in ('dark', 'light'):
            return name
    except Exception:
        pass
    return DEFAULT_THEME


# -----------------------------------------------------------------------------
# FUNCTION: save_theme_setting(name)
# PURPOSE: Persist the active theme name to the config file.
# PARAMETERS: name
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def save_theme_setting(name):
    """Persist the active theme name to the config file."""
    try:
        with open(CONFIG_FILE, 'w') as fh:
            json.dump({'theme': name}, fh)
    except Exception:
        pass
    try:
        with open(CONFIG_FILE, 'r') as fh:
            cfg = json.load(fh)
        name = cfg.get('theme', DEFAULT_THEME)
        if name in ('dark', 'light'):
            return name
    except Exception:
        pass
    return DEFAULT_THEME


class BetaVar(tk.StringVar):
    """Entry variable for beta: blank (read as 0.0) until the user selects a value."""
    def get(self):
        try:
            return float(super().get())
        except ValueError:
            return 0.0

    def set(self, value):
        super().set('' if value in (0, '', None) else value)


def beta_label(beta):
    """3.0 -> '3', 3.5 -> '3-5' (used in export file names)."""
    return f'{float(beta):g}'.replace('.', '-')

# -----------------------------------------------------------------------------
# FUNCTION: save_theme_setting(name)
# PURPOSE: Persist the active theme name to the config file.
# PARAMETERS: name
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def save_theme_setting(name):
    """Persist the active theme name to the config file."""
    try:
        with open(CONFIG_FILE, 'w') as fh:
            json.dump({'theme': name}, fh)
    except Exception:
        pass

# --- Built-in parameter presets for specific survey regions ---
# These save users from manually entering grid spacing, projection,
# and spectral fitting parameters for well-known aeromagnetic surveys.
DEFAULT_PRESETS = {
    'Nigeria (dmag)': {
        'grid_dx': 2.8, 'grid_dy': 2.8,
        'lon0': 9.08, 'lat0': 8.68, 'B': 3.0,
        'wft_winsize': 112, 'wft_step': 37, 'wft_dw': 0.003189, 'wft_wmax': 0.1429,
        'wft_zt_kmin': 18, 'wft_zt_kmax': 43, 'wft_z0_kmin': 1, 'wft_z0_kmax': 11,
        'cwt_wvn0': 5.336, 'cwt_voice': 4.0, 'cwt_dist': 20,
        'cwt_zt_kmin': 25, 'cwt_zt_kmax': 33, 'cwt_z0_kmin': 10, 'cwt_z0_kmax': 26,
    },
}

class CPDINGUI:
    """Main GUI application for Curie-Point Depth estimation.

    Provides a single-window interface with:
    - Left sidebar: parameter controls for gridding, spectral methods, and fitting
    - Right notebook: tabbed plot views (Data Preview, Grid, Spectra, Points, CPD, Histogram)
    - Menu bar: File (open/export), Run (CWT/WFT/Both), Presets, View

    Workflow:
    1. Load data file (xyz/csv/grd/tif)
    2. Grid the data (MinCurv or GMT surface)
    3. Run spectral analysis (CWT or WFT)
    4. View results in Points/CPD/Histogram tabs
    5. Export results to CSV or PNG
    """

# -----------------------------------------------------------------------------
# FUNCTION: __init__(self)
# PURPOSE: Initialise the main application window and all state variables.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def __init__(self):
        """Initialise the main application window and all state variables.

        Sets up:
        - The tkinter root window with geometry and icon
        - All tkinter variable holders (DoubleVar, IntVar, etc.) for
          every user-adjustable parameter
        - Internal state: data arrays, grids, results, plot handles
        - Builds the UI, menus, and binds keyboard shortcuts
        """
        self.root = tk.Tk()
        self.root.title('CPD-EST - Curie-Point Depth Estimator')
        self.root.configure(bg=COLORS['bg'])

        # --- Theme state ---
        # Widgets that need explicit recolouring on a theme switch are
        # collected here (ttk widgets are handled by reconfiguring styles).
        self._theme_widgets = []
        self._theme_name = load_theme_setting()

        try:
            icon_path = 'CBS_Logo_green.png'
            if hasattr(sys, '_MEIPASS'):
                icon_path = os.path.join(sys._MEIPASS, icon_path)
            img = tk.PhotoImage(file=icon_path)
            self.root.iconphoto(True, img)
        except Exception:
            pass
        w = int(self.root.winfo_screenwidth() * 0.72)
        h = int(self.root.winfo_screenheight() * 0.56)
        self.root.geometry(f'{w}x{h}')
        self.root.configure(bg=COLORS['bg'])

        # --- Application state variables ---
        self.data = None       # Raw input data array (N x 3): [lon, lat, value]
        self.col_names = None  # Column names from input file header
        self.context = None    # area + buffer points used for gridding
        self.data_full = None  # data as read, before clipping to an analysis area
        self.void = None       # void Region uploaded by the user
        self.max_void = 0.5    # windows with a larger void_fraction are skipped
        self.area = None       # shape whose enclosing rectangle is loaded
        self.pending_shape = ''  # shapefile uploaded before any data
        self.proj = None       # Projected data array (N x 3): [x_km, y_km, value]
        self.grid = None       # 2D gridded magnetic anomaly array
        self.gxmin = self.gxmax = self.gymin = self.gymax = 0  # Grid extent in km
        self.lon0 = self.lat0 = 0  # Projection origin (central meridian, base latitude)
        self.results = {}      # Analysis results by method: {'CWT': {...}, 'WFT': {...}}
        self.gridded = {}      # Gridded derivative products by method
        self.current_method = 'CWT'
        self.selected_win_idx = 0  # Index of currently viewed spectrum window
        self.dragging = None   # Currently dragged range marker on spectrum plot
        self.spec_lines = {}   # Dict of draggable range-marker lines on spectrum plot
        self.spec_fit_line = None
        self.depth_scatter = None
        self.shapes = []       # Loaded shapefile/GMT polygon features for overlay
        self.shape_visible = tk.BooleanVar(value=True)  # Toggle shapefile visibility

        # --- User-adjustable parameters (all bound to tkinter variables) ---
        # Grid: dx/dy = cell spacing in km, lon0/lat0 = projection origin
        # Spectral: B = fractal exponent, wft_* = WFT params, cwt_* = CWT params
        # Geotherm: mg_Ts = surface temp, mg_Tc = Curie temp, mg_A = heat production,
        #   mg_D = heat production depth, mg_k = thermal conductivity
        self.params = {
            'grid_dx': tk.DoubleVar(value=2.8),
            'grid_dy': tk.DoubleVar(value=2.8),
            'lon0': tk.DoubleVar(value=0),
            'lat0': tk.DoubleVar(value=0),
            'B': BetaVar(value=3.0),
            'cwt_B': BetaVar(value=3.0),
            'opt_beta': BetaVar(value=3.0),
            'wft_winsize': tk.IntVar(value=0),
            'wft_step': tk.IntVar(value=0),
            'wft_dw': tk.DoubleVar(value=0),
            'wft_wmax': tk.DoubleVar(value=0),
            'wft_zt_kmin': tk.IntVar(value=0),
            'wft_zt_kmax': tk.IntVar(value=0),
            'wft_z0_kmin': tk.IntVar(value=0),
            'wft_z0_kmax': tk.IntVar(value=0),
            'cwt_wvn0': tk.DoubleVar(value=5.336),
            'cwt_voice': tk.DoubleVar(value=4.0),
            'cwt_dist': tk.IntVar(value=0),
            'cwt_zt_kmin': tk.IntVar(value=0),
            'cwt_zt_kmax': tk.IntVar(value=0),
            'cwt_z0_kmin': tk.IntVar(value=0),
            'cwt_z0_kmax': tk.IntVar(value=0),
            'gmt_tension': tk.DoubleVar(value=0.35),
            'gmt_interp': tk.StringVar(value='2.8/2.8'),
            'altitude': tk.DoubleVar(value=4.0),
            'mg_Ts': tk.DoubleVar(value=32.0),
            'mg_Tc': tk.DoubleVar(value=580.0),
            'mg_A': tk.DoubleVar(value=2.5),
            'mg_D': tk.DoubleVar(value=10.0),
            'mg_k': tk.DoubleVar(value=2.5),
        }

        if self._theme_name == 'dark':
            self._set_theme(DARK_THEME, 'dark')
        else:
            self._set_theme(LIGHT_THEME, 'light')

        self._build_ui()
        self._build_menubar()
        self._bind_events()
        if self._theme_name == 'dark':
            self.btn_theme.configure(text='Light Mode')
        else:
            self.btn_theme.configure(text='Dark Mode')
        self.log('CPD_EST GUI ready. Load a file to begin.')
    # ================================================================
    # UI Construction
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _set_theme(self, palette, name)
# PURPOSE: Apply a colour palette and refresh every widget's colours.
# PARAMETERS: self, palette, name
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _set_theme(self, palette, name):
        """Apply a colour palette and refresh every widget's colours.

        `palette` is one of the theme dicts ({'KEY': hex, ...}). All ttk
        widget styles are reconfigured from it, and any plain-tk widgets
        queued in ``self._theme_widgets`` are recoloured explicitly.
        """
        global T
        T = dict(palette)
        self._theme_name = name
        save_theme_setting(name)

        # Refresh the convenience constants so widgets created AFTER a switch
        # (pop-out sidebars, dialogs, later panels) use the new palette.
        for _key, _val in T.items():
            globals()[_key] = _val
        globals()['PANEL_BG'] = T['BAR_BG']
        globals()['PANEL_FG'] = T['PANEL_TITLE']
        globals()['RUN_BG'] = T['BAR_BG']
        globals()['RUN_FG'] = T['PANEL_TITLE']
        globals()['PANE_BG'] = T['BAR_BG']
        globals()['CREME'] = T['BAR_BG']

        style = ttk.Style()
        style.theme_use('clam')

# -----------------------------------------------------------------------------
# FUNCTION: c(key)
# PURPOSE: Internal implementation function: c.
# PARAMETERS: key
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def c(key):
            return T[key]

        # Base
        style.configure('.', background=c('BG_MAIN'), foreground=c('TEXT_PRIMARY'),
                         font=('Segoe UI', 9))

        # Frames
        style.configure('TFrame', background=c('BG_MAIN'))

        # Labels
        style.configure('TLabel', background=c('BG_PANEL'), foreground=c('TEXT_PRIMARY'))

        # Buttons
        style.configure('TButton', background=c('BG_CARD'), foreground=c('BUTTON_FG'),
                         bordercolor=c('BORDER'), lightcolor=c('BG_CARD'), darkcolor=c('BG_CARD'),
                         focusthickness=0, focuscolor=c('ACCENT'), padding=3)
        style.map('TButton',
                   background=[('active', c('ACCENT_BG')), ('pressed', c('ACCENT')), ('disabled', c('BG_PANEL'))],
                   foreground=[('active', c('ACCENT')), ('pressed', c('BG_MAIN')), ('disabled', c('TEXT_MUTED'))],
                   bordercolor=[('active', c('ACCENT')), ('pressed', c('ACCENT'))])

        # Theme toggle button - filled with the palette's accent colour so it
        # stands out from ordinary buttons, in both dark and light modes.
        style.configure('Theme.TButton', background=c('ACCENT'), foreground=c('BG_MAIN'),
                         bordercolor=c('ACCENT'), lightcolor=c('ACCENT'), darkcolor=c('ACCENT'),
                         focusthickness=0, focuscolor=c('ACCENT'), padding=3)
        style.map('Theme.TButton',
                   background=[('active', c('ACCENT_HOVER')), ('pressed', c('ACCENT_DIM'))],
                   foreground=[('active', c('BG_MAIN')), ('pressed', c('BG_MAIN'))],
                   bordercolor=[('active', c('ACCENT_HOVER')), ('pressed', c('ACCENT_DIM'))])

        # Entries
        style.configure('TEntry', fieldbackground=c('BG_INPUT'), foreground=c('TEXT_PRIMARY'),
                         insertcolor=c('TEXT_PRIMARY'), bordercolor=c('BORDER'),
                         lightcolor=c('BG_INPUT'), darkcolor=c('BG_INPUT'))
        style.map('TEntry', bordercolor=[('focus', c('ACCENT')), ('active', c('BORDER_LIGHT'))])

        # Combobox
        style.configure('TCombobox', fieldbackground=c('BG_INPUT'), foreground=c('BUTTON_FG'),
                         background=c('BG_CARD'), arrowcolor=c('TEXT_PRIMARY'),
                         bordercolor=c('BORDER'), lightcolor=c('BG_INPUT'), darkcolor=c('BG_INPUT'))
        style.map('TCombobox',
                   fieldbackground=[('readonly', c('BG_INPUT')), ('active', c('BG_INPUT'))],
                   selectbackground=[('readonly', c('ACCENT_BG'))],
                   selectforeground=[('readonly', c('TEXT_PRIMARY'))],
                   arrowcolor=[('active', c('ACCENT'))])

        # Notebook
        style.configure('TNotebook', background=c('BG_MAIN'), tabmargins=[2, 5, 2, 0])
        style.configure('TNotebook.Tab', background=c('BG_PANEL'), foreground=c('TAB_FG'),
                         padding=[12, 3], font=('Segoe UI', 9))
        style.map('TNotebook.Tab',
                   background=[('selected', c('BG_CARD')), ('active', c('BG_CARD'))],
                   foreground=[('selected', c('TAB_FG')), ('active', c('TAB_FG'))],
                   expand=[('selected', [2, 2, 2, 0])])

        # Checkbutton
        style.configure('TCheckbutton', background=c('BAR_BG'), foreground=c('BUTTON_FG'),
                         indicatorbackground=c('BG_CARD'), indicatorforeground=c('ACCENT'),
                         indicatorsize=14)
        style.map('TCheckbutton',
                   background=[('active', c('ACCENT_BG')), ('pressed', c('ACCENT')), ('disabled', c('BAR_BG'))],
                   indicatorbackground=[('selected', c('CHECK_SEL')), ('active', c('BG_CARD')), ('pressed', c('ACCENT_BG'))],
                   indicatorforeground=[('selected', c('BG_MAIN'))])

        # Scrollbar
        style.configure('TScrollbar', background=c('BG_CARD'), troughcolor=c('BG_MAIN'),
                         bordercolor=c('BORDER'), arrowcolor=c('TEXT_MUTED'), gripcount=0)
        style.map('TScrollbar', background=[('active', c('ACCENT_BG')), ('pressed', c('ACCENT'))])

        # Separator
        style.configure('TSeparator', background=c('BORDER'))

        # PanedWindow
        style.configure('TPanedwindow', background=c('BG_MAIN'))

        # Progressbar
        style.configure('TProgressbar', background=c('ACCENT'), troughcolor=c('BG_PANEL'))

        # Recolour queued plain-tk widgets from the active palette.
        for widget, bg_key, fg_key in self._theme_widgets:
            try:
                kw = {}
                if bg_key is not None:
                    kw['bg'] = T[bg_key]
                if fg_key is not None:
                    kw['fg'] = T[fg_key]
                widget.configure(**kw)
                if isinstance(widget, tk.Menu):
                    widget.configure(activebackground=T['ACCENT_BG'],
                                     activeforeground=T['TEXT_PRIMARY'])
            except tk.TclError:
                pass

        # Keep the COLORS dict and any late-referenced aliases in sync.
        COLORS['bg'] = c('BG_MAIN')
        COLORS['fg'] = c('TEXT_PRIMARY')
        COLORS['accent'] = c('PANEL_TITLE')

        if hasattr(self, 'btn_theme'):
            if self._theme_name == 'dark':
                self.btn_theme.configure(text='Light Mode')
            else:
                self.btn_theme.configure(text='Dark Mode')

        # lbl_shape switches between primary (loaded) and muted (empty) text.
        if hasattr(self, '_shape_loaded'):
            if self._shape_loaded:
                self.lbl_shape.configure(fg=T['TEXT_PRIMARY'])
            else:
                self.lbl_shape.configure(fg=T['TEXT_MUTED'])

        self.root.configure(bg=c('BG_MAIN'))

# -----------------------------------------------------------------------------
# FUNCTION: _toggle_theme(self)
# PURPOSE: Switch between the dark and light palettes.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _toggle_theme(self):
        """Switch between the dark and light palettes."""
        if self._theme_name == 'dark':
            self._set_theme(LIGHT_THEME, 'light')
        else:
            self._set_theme(DARK_THEME, 'dark')
        self.log(f'Theme switched to {self._theme_name}.')

# -----------------------------------------------------------------------------
# FUNCTION: _queue_theme_widget(self, widget, bg_key, fg_key=None)
# PURPOSE: Register a plain-tk widget for recolouring on theme switches.
# PARAMETERS: self, widget, bg_key, fg_key
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _queue_theme_widget(self, widget, bg_key, fg_key=None):
        """Register a plain-tk widget for recolouring on theme switches.

        `bg_key`/`fg_key` are the active-palette keys to read (or None to
        leave that attribute unchanged) and are resolved by ``_set_theme``.
        """
        self._theme_widgets.append((widget, bg_key, fg_key))

    # ------------------------------------------------------------------
    # _build_ui: Constructs the entire main window layout.
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _build_ui(self)
# PURPOSE: Construct the main GUI layout.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_ui(self):
        """Construct the main GUI layout.

        Layout structure:
        - Top bar: shapefile controls, reset, pop-out sidebar button
        - PanedWindow (horizontal):
          - Left: scrollable sidebar with grid/spectral/run/log panels
          - Right: notebook with plot tabs (Preview, Grid, Spectra, Points, CPD, Histogram)
        - Bottom: status bar and footer with logo
        """
        root = self.root

        top_bar = tk.Frame(root, bg=BAR_BG, highlightthickness=0)
        top_bar.pack(fill=tk.X, side=tk.TOP, padx=6, pady=(6, 2))
        self._queue_theme_widget(top_bar, 'BAR_BG', None)
        ttk.Button(top_bar, text='Open Data...',
                   command=self._open_file).pack(side=tk.LEFT, padx=(4, 16))
        ttk.Button(top_bar, text='Upload Shapefile',
                   command=self._load_shapefile).pack(side=tk.LEFT, padx=4)
        self.lbl_shape = tk.Label(top_bar, text='No shapefile loaded',
                                   bg=BAR_BG, fg=TEXT_MUTED, font=('Segoe UI', 9))
        self.lbl_shape.pack(side=tk.LEFT, padx=4)
        self._queue_theme_widget(self.lbl_shape, 'BAR_BG', None)
        ttk.Checkbutton(top_bar, text='Show', variable=self.shape_visible,
                        command=self._redraw_maps).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_bar, text='Remove',
                   command=self._remove_shapefile).pack(side=tk.LEFT, padx=4)
        ttk.Button(top_bar, text='Upload Void Shape',
                   command=self._load_void).pack(side=tk.LEFT, padx=(16, 4))
        self.lbl_void = tk.Label(top_bar, text='No void shape',
                                 bg=BAR_BG, fg=TEXT_MUTED, font=('Segoe UI', 9))
        self.lbl_void.pack(side=tk.LEFT, padx=4)
        self._queue_theme_widget(self.lbl_void, 'BAR_BG', None)
        ttk.Button(top_bar, text='Remove Void',
                   command=self._remove_void).pack(side=tk.LEFT, padx=4)
        self.mb_sens = tk.Menubutton(top_bar, text='Sensitivities \u25be', relief=tk.FLAT,
                                     bg=BAR_BG, fg=BUTTON_FG, font=('Segoe UI', 10),
                                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        msens = tk.Menu(self.mb_sens, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                        activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        self.mb_sens.config(menu=msens)
        msens.add_command(label='Qs Sensitivity Analysis', command=self._run_sensitivity)
        msens.add_command(label='Beta Sensitivity', command=self._run_beta_sensitivity)
        msens.add_command(label='Taper Sensitivity', command=self._run_taper_sensitivity)
        msens.add_command(label='Beta Stability', command=self._run_beta_stability)
        msens.add_command(label='Validation vs Reference', command=self._run_validation)
        self.mb_sens.pack(side=tk.LEFT, padx=4)
        self._queue_theme_widget(self.mb_sens, 'BAR_BG', 'BUTTON_FG')
        ttk.Separator(top_bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=6)
        ttk.Button(top_bar, text='Reset',
                   command=self._reset).pack(side=tk.LEFT, padx=4)
        self.btn_theme = ttk.Button(top_bar, text='Dark Mode', style='Theme.TButton',
                                    command=self._toggle_theme)
        self.btn_theme.pack(side=tk.RIGHT, padx=4)
        self.btn_pop_sidebar = ttk.Button(top_bar, text='Pop Out Sidebar',
                                          command=self._pop_sidebar)
        self.btn_pop_sidebar.pack(side=tk.RIGHT, padx=4)

# -----------------------------------------------------------------------------
# FUNCTION: _bind_mw_recursive(w, cb)
# PURPOSE: Internal implementation function: _bind_mw_recursive.
# PARAMETERS: w, cb
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _bind_mw_recursive(w, cb):
            try:
                w.bind('<MouseWheel>', cb, add='+')
            except Exception:
                pass
            for c in w.winfo_children():
                _bind_mw_recursive(c, cb)

        # Footer with logo and copyright - pack first so it stays at bottom
        footer = tk.Frame(root, bg=FOOTER_BG, height=32)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)
        self._queue_theme_widget(footer, 'FOOTER_BG', None)
        footer_inner = tk.Frame(footer, bg=FOOTER_BG)
        footer_inner.pack(expand=True)
        self._queue_theme_widget(footer_inner, 'FOOTER_BG', None)
        info_label = None
        try:
            self._footer_img = tk.PhotoImage(file='CBS_Logo_green.png')
            self._footer_img = self._footer_img.subsample(22, 22)
            logo_label = tk.Label(footer_inner, image=self._footer_img, bg=FOOTER_BG)
            logo_label.pack(side=tk.LEFT, padx=(0, 6), pady=2)
            self._queue_theme_widget(logo_label, 'FOOTER_BG', None)
        except Exception:
            pass
        info_label = tk.Label(footer_inner, text='\u00a9 2026 Capacity Building and Support (CBS). All rights reserved.',
                 bg=FOOTER_BG, fg=FOOTER_FG, font=('Segoe UI', 10))
        info_label.pack(side=tk.LEFT, pady=2)
        self._queue_theme_widget(info_label, 'FOOTER_BG', 'FOOTER_FG')

        self.status_var = tk.StringVar(value='Ready — use File \u2192 Open to load data')
        status_bar = ttk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN,
                               anchor=tk.W, padding=(6, 2))
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.pw = ttk.PanedWindow(root, orient=tk.HORIZONTAL)
        self.pw.pack(fill=tk.BOTH, expand=True)

        # Left sidebar with notebook tabs
        left_frame = tk.Frame(self.pw, bg=PANE_BG)
        self.pw.add(left_frame, weight=1)
        self._queue_theme_widget(left_frame, 'BAR_BG', None)
        self._left_frame = left_frame

        # --- CPD-EST tab ---

        cpd_est_scroll = ttk.Scrollbar(left_frame, orient=tk.VERTICAL)
        self._cpd_est_scroll = cpd_est_scroll
        cpd_est_canvas = tk.Canvas(left_frame, highlightthickness=0,
                                  bg=PANE_BG, borderwidth=0,
                                  yscrollcommand=cpd_est_scroll.set)
        self._cpd_est_canvas = cpd_est_canvas
        cpd_est_scroll.config(command=cpd_est_canvas.yview)
        self._queue_theme_widget(cpd_est_canvas, 'BAR_BG', None)

        cpd_est_canvas.grid(row=0, column=0, sticky='nsew')
        cpd_est_scroll.grid(row=0, column=1, sticky='ns')
        left_frame.grid_rowconfigure(0, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)

        self.scroll_frame = tk.Frame(cpd_est_canvas, bg=PANE_BG)
        self.scroll_frame.bind('<Configure>',
                                lambda e: cpd_est_canvas.configure(scrollregion=cpd_est_canvas.bbox('all')))
        cpd_est_canvas.create_window((0, 0), window=self.scroll_frame, anchor='nw')
        self._queue_theme_widget(self.scroll_frame, 'BAR_BG', None)

# -----------------------------------------------------------------------------
# FUNCTION: _mw_cpd_est(e)
# PURPOSE: Internal implementation function: _mw_cpd_est.
# PARAMETERS: e
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _mw_cpd_est(e):
            cpd_est_canvas.yview_scroll(int(-1 * (e.delta / 120)), 'units')
            return 'break'
        for w in [cpd_est_canvas, self.scroll_frame]:
            w.bind('<MouseWheel>', _mw_cpd_est, add='+')

        # --- Build each sidebar panel inside the scrollable frame ---
        sf = self.scroll_frame
        self._build_grid_panel(sf)
        self._build_survey_panel(sf)
        self._build_wft_panel(sf)
        self._build_log_panel(sf)
        ttk.Separator(sf, orient='horizontal').pack(fill=tk.X, pady=1)
        spacer = tk.Frame(sf, height=20, bg=PANE_BG)
        spacer.pack(fill=tk.X)
        self._queue_theme_widget(spacer, 'BAR_BG', None)
        for w in sf.winfo_children():
            _bind_mw_recursive(w, _mw_cpd_est)
        sf.update_idletasks()
        cpd_est_canvas.configure(scrollregion=cpd_est_canvas.bbox('all'))

        # Right notebook - disable scroll-to-switch-tabs so scrolling
        # only affects the left sidebar panels
        right_frame = ttk.Frame(self.pw, width=475)
        self.pw.add(right_frame, weight=0)
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self.notebook.bind('<MouseWheel>', lambda e: 'break')

        # --- Notebook tabs: Data Preview -> Grid -> Spectra -> Points -> CPD -> Histogram ---
        self.tab_preview = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_preview, text='Data Preview')
        self._build_preview_tab()

        self.tab_grid = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_grid, text='Grid')
        self._build_grid_tab()

        self.tab_spectrum = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_spectrum, text='Spectra')
        self._build_spectrum_tab()

        self.tab_depth = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_depth, text='Points')
        self._build_depth_tab()

        self.tab_cpd = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_cpd, text='CPD')
        self._build_cpd_tab()

        self.tab_histogram = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_histogram, text='Histogram')
        self._build_histogram_tab()

        # --- Sensitivity analyses: grouped under a single "Sensitivities"
        # --- tab with its own nested notebook, so the top-level tab strip
        # --- stays compact and new analyses slot in as extra sub-tabs.
        self.tab_sensitivities = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_sensitivities, text='Sensitivities')
        self.sens_notebook = ttk.Notebook(self.tab_sensitivities)
        self.sens_notebook.pack(fill=tk.BOTH, expand=True)
        self.sens_notebook.bind('<MouseWheel>', lambda e: 'break')
        self._add_fig_action_bar(
            self.tab_sensitivities,
            pop_cmd=self._sens_pop_out,
            export_items=[('Current tab - one image...', lambda: self._sens_export_current(False)),
                          ('Current tab - each panel separately...', lambda: self._sens_export_current(True)),
                          (None, None),
                          ('All tabs - one image per tab...', lambda: self._sens_export_all(False)),
                          ('All tabs - every panel separately...', lambda: self._sens_export_all(True))],
            before=self.sens_notebook)

        self.tab_sensitivity = ttk.Frame(self.sens_notebook)
        self.sens_notebook.add(self.tab_sensitivity, text='Qs Sensitivity Analysis')
        self._build_sensitivity_tab()

        self.tab_beta_sens = ttk.Frame(self.sens_notebook)
        self.sens_notebook.add(self.tab_beta_sens, text='Beta Sensitivity')
        self._build_beta_sensitivity_tab()

        self.tab_taper = ttk.Frame(self.sens_notebook)
        self.sens_notebook.add(self.tab_taper, text='Taper Sensitivity')
        self._build_taper_tab()

        self.tab_beta_stability = ttk.Frame(self.sens_notebook)
        self.sens_notebook.add(self.tab_beta_stability, text='Beta Stability')
        self._build_beta_stability_tab()

        self.tab_validation = ttk.Frame(self.sens_notebook)
        self.sens_notebook.add(self.tab_validation, text='Validation')
        self._build_validation_tab()

        for _tab, _cv in ((self.tab_histogram, self.hist_canvas),
                          (self.tab_sensitivity, self.sens_canvas),
                          (self.tab_beta_sens, self.beta_sens_canvas),
                          (self.tab_taper, self.taper_canvas),
                          (self.tab_beta_stability, self.beta_stab_canvas),
                          (self.tab_validation, self.val_canvas)):
            self._pin_footer(_tab, _cv)

# -----------------------------------------------------------------------------
# FUNCTION: _post_init()
# PURPOSE: Internal implementation function: _post_init.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _post_init():
            self.root.update_idletasks()
            self._cpd_est_canvas.configure(scrollregion=self._cpd_est_canvas.bbox('all'))
            self.pw.sashpos(0, 420)
        self.root.after(50, _post_init)

        # Reposition sash on window resize to prevent gaps
# -----------------------------------------------------------------------------
# FUNCTION: _on_resize(event)
# PURPOSE: Internal implementation function: _on_resize.
# PARAMETERS: event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _on_resize(event):
            if event.widget == self.root and event.width > 100:
                left_w = min(420, event.width - 400)
                self.pw.sashpos(0, max(350, left_w))
        self.root.bind('<Configure>', _on_resize)

# -----------------------------------------------------------------------------
# FUNCTION: _pop_sidebar(self)
# PURPOSE: Pop the current sidebar panel into a separate top-level window.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _pop_sidebar(self):
        """Pop the current sidebar panel into a separate top-level window."""
        win = tk.Toplevel(self.root)
        win.title('Sidebar')
        win.configure(bg=PANE_BG)
        self._queue_theme_widget(win, 'BAR_BG', None)
        cv = tk.Canvas(win, highlightthickness=0, bg=PANE_BG,
                       borderwidth=2, relief='sunken')
        self._queue_theme_widget(cv, 'BAR_BG', None)
        sc = ttk.Scrollbar(win, orient=tk.VERTICAL, command=cv.yview)
        f = tk.Frame(cv, bg=PANE_BG)
        self._queue_theme_widget(f, 'BAR_BG', None)
        f.bind('<Configure>', lambda e: cv.configure(scrollregion=cv.bbox('all')))
        cv.create_window((0, 0), window=f, anchor='nw')
        cv.configure(yscrollcommand=sc.set)
        cv.grid(row=0, column=0, sticky='nsew')
        sc.grid(row=0, column=1, sticky='ns')
        win.grid_rowconfigure(0, weight=1)
        win.grid_columnconfigure(0, weight=1)
# -----------------------------------------------------------------------------
# FUNCTION: _mw(e)
# PURPOSE: Internal implementation function: _mw.
# PARAMETERS: e
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _mw(e):
            cv.yview_scroll(int(-1 * (e.delta / 120)), 'units')
            return 'break'
        cv.bind('<MouseWheel>', _mw, add='+')
# -----------------------------------------------------------------------------
# FUNCTION: _bind_mw(w)
# PURPOSE: Internal implementation function: _bind_mw.
# PARAMETERS: w
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _bind_mw(w):
            try: w.bind('<MouseWheel>', _mw, add='+')
            except: pass
            for c in w.winfo_children(): _bind_mw(c)
        saved = {a: getattr(self, a, None) for a in
                 ['btn_run_cwt', 'btn_run_wft', 'btn_run_both',
                   'btn_grid', 'lbl_grid_result',
                   'gmt_frame', 'log_text']}
        try:
            if True:
                self._build_grid_panel(f)
                self._build_survey_panel(f)
                self._build_wft_panel(f)
                self._build_log_panel(f)
            tk.Frame(f, height=20, bg=PANE_BG).pack(fill=tk.X)
            _bind_mw(f)
            cv.configure(scrollregion=cv.bbox('all'))
            # size window to content + scrollbar
            win.update_idletasks()
            bw = f.winfo_reqwidth() + sc.winfo_reqwidth() + 4
            win.geometry(f'{bw}x700')
        finally:
            for a, v in saved.items():
                if v is not None:
                    setattr(self, a, v)
        win.protocol('WM_DELETE_WINDOW', win.destroy)

# -----------------------------------------------------------------------------
# FUNCTION: _load_shapefile(self)
# PURPOSE: Load a shapefile or GMT polygon file for overlay on plots.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _load_shapefile(self):
        """Upload a polygon file.

        Before analysis, the data are cropped to the rectangle enclosing the
        shape.  After analysis, the shape is only attached, so that exports can
        be limited to the windows inside it.
        """
        path = filedialog.askopenfilename(
            title='Open Shapefile or GMT file',
            filetypes=[('Shapefile/GMT', '*.shp *.gmt'), ('All files', '*.*')])
        if not path:
            return
        try:
            area = Region.from_file(path)
            if self.data_full is not None and not self.results:
                self._set_area(area)
                return
            self.shapes = list(area.shapes)
            self.shape_visible.set(True)
            self.hist_filter_shape_var.set(False)
            if self.data_full is None:
                self.pending_shape = path
                text, note = f'Shapefile: {area.name}', 'open the data to load its rectangle.'
            else:
                text = f'Export shape: {area.name}'
                note = 'results unchanged; you can now export only the points inside it.'
            self.lbl_shape.configure(text=text, foreground=TEXT_PRIMARY)
            self.log(f'Loaded {area.name}: {note}')
            self._sync_inside_option()
            self._redraw_maps()
        except Exception as e:
            self.log(f'ERROR loading shapefile: {e}')
            messagebox.showerror('Shapefile Error', str(e))

    def _grid_source(self):
        """Points used for gridding: the area plus buffer, or everything loaded."""
        return self.data if self.context is None else self.context

    def _set_area(self, area):
        """Load the rectangle enclosing `area` and discard the old grid and results."""
        full, names = self.data_full, self.col_names
        buf = area.auto_buffer_km()
        data = area.clip(full, buf)  # raises before anything is changed
        self._reset(internal=True)
        self.data, self.col_names, self.data_full = data, names, full
        self.area, self.shapes, self.area_buffer_km = area, list(area.shapes), buf
        self.shape_visible.set(True)
        self.lbl_shape.configure(text=f'Rectangle of: {area.name}', foreground=TEXT_PRIMARY)
        self._prepare_data()
        self.log(f'{area.name}: loaded {len(data)} of {len(full)} points in the enclosing '
                 f'rectangle plus a {buf:.1f} km buffer. Click "Grid Data", then run.')
        self._check_buffer_data(area, full, buf)

    def _prepare_data(self):
        """Set projection, spacing and spectral parameters for self.data."""
        lon0 = (self.data[:, 0].min() + self.data[:, 0].max()) / 2.0
        lat0 = (self.data[:, 1].min() + self.data[:, 1].max()) / 2.0
        self.params['lon0'].set(round(lon0, 4))
        self.params['lat0'].set(round(lat0, 4))
        dx, dy = estimate_grid_spacing(self.data, lon0, lat0)
        self.params['grid_dx'].set(dx)
        self.params['grid_dy'].set(dy)
        self._auto_params()
        self._update_grid_est()
        self._plot_preview()

    def _load_void(self):
        """Upload a void polygon; windows mostly inside it are skipped."""
        global USER_VOID
        path = filedialog.askopenfilename(
            title='Open void shape',
            filetypes=[('Shapefile/GMT', '*.shp *.gmt'), ('All files', '*.*')])
        if not path:
            return
        try:
            void = load_void(path)
        except Exception as e:
            messagebox.showerror('Void shape', str(e))
            return
        limit = simpledialog.askfloat(
            'Void limit', 'Skip windows whose void_fraction is above (0 to 1):',
            initialvalue=self.max_void, minvalue=0.0, maxvalue=1.0)
        if limit is None:
            return
        USER_VOID, self.void, self.max_void = void, void, limit
        self.lbl_void.configure(text=f'Void: {void.name} (> {limit:g})', foreground=TEXT_PRIMARY)
        self._void_changed(f'Void shape {void.name} loaded, limit {limit:g}.')

    def _remove_void(self):
        global USER_VOID
        USER_VOID = self.void = None
        self.lbl_void.configure(text='No void shape', foreground=TEXT_MUTED)
        self._void_changed('Void shape removed.')

    def _void_changed(self, message):
        """Old results used another void, so drop them (the grid is still valid)."""
        self.results.clear()
        self.gridded.clear()
        self._sync_inside_option()
        self._redraw_maps()
        for canvas in (self.depth_canvas, self.spec_canvas, self.cpd_canvas):
            canvas.figure.clf()
            canvas.draw()
        self.log(message + ' Run the analysis again.')

    def _allowed_windows(self, lonlat, halfwidth_km):
        """Windows not dominated by the void."""
        ok = np.ones(len(lonlat), dtype=bool)
        if self.void is not None:
            ok &= ~self.void.contains(lonlat)
            if ok.any() and halfwidth_km > 0:
                ok[ok] = user_void_fraction(lonlat[ok], halfwidth_km) <= self.max_void
        return ok

# -----------------------------------------------------------------------------
# FUNCTION: _remove_shapefile(self)
# PURPOSE: Remove the loaded shapefile and refresh all plots.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _remove_shapefile(self):
        """Remove the shape; if the data were cropped to it, restore the full dataset."""
        self.pending_shape = ''
        if self.area is not None:
            full, names = self.data_full, self.col_names
            self._reset(internal=True)
            self.data, self.col_names, self.data_full = full, names, full
            self._prepare_data()
            self.log('Shapefile removed; full dataset restored. Grid again before running.')
        self.shapes = []
        self._shape_loaded = False
        self.lbl_shape.configure(text='No shapefile loaded', foreground=TEXT_MUTED)
        self._sync_inside_option()
        self._redraw_maps()

# -----------------------------------------------------------------------------
# FUNCTION: _plot_shapes(self, ax)
# PURPOSE: Overlay shapefile polygons/lines on a matplotlib axes.
# PARAMETERS: self, ax
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _plot_shapes(self, ax):
        """Overlay shapefile polygons/lines on a matplotlib axes.

        Draws polygon outlines (shapeType 5/15/25) as unfilled shapes,
        and other shape types as lines.
        """
        if not self.shape_visible.get():
            return
        for shp in (self.void.shapes if self.void else []):
            ends = list(shp.parts) + [len(shp.points)]
            for a, b in zip(ends[:-1], ends[1:]):
                ax.plot([p[0] for p in shp.points[a:b]], [p[1] for p in shp.points[a:b]],
                        color='red', linewidth=0.9, zorder=4)
        for shp in self.shapes:
            parts = (shp.parts.tolist() if hasattr(shp.parts, 'tolist') else list(shp.parts)) + [len(shp.points)]
            for pi in range(len(parts) - 1):
                pts = shp.points[parts[pi]:parts[pi + 1]]
                if len(pts) < 2:
                    continue
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                shape_type = shp.shapeType
                if shape_type in (5, 15, 25):
                    ax.fill(xs, ys, facecolor='none', edgecolor='#333',
                            linewidth=0.6, zorder=3)
                else:
                    ax.plot(xs, ys, color='#333', linewidth=0.6, zorder=3)

# -----------------------------------------------------------------------------
# FUNCTION: _redraw_maps(self)
# PURPOSE: Refresh all plot tabs after data or shapefile changes.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _redraw_maps(self):
        """Refresh all plot tabs after data or shapefile changes."""
        self._plot_preview()
        for m in list(self.results):
            self._grid_derived_quantities(m)
        self._update_depth_plot()
        self._update_cpd_plot()
        self._update_spectrum_plot()
        self._update_histogram()

    # ------------------------------------------------------------------
    # Sidebar panels: Gridding, Survey, Spectral Methods, Run, Log
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _build_grid_panel(self, parent)
# PURPOSE: Build the 'Gridding & Projection' sidebar panel.
# PARAMETERS: self, parent
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_grid_panel(self, parent):
        """Build the 'Gridding & Projection' sidebar panel.

        Two-row compact layout:
        Row 0: dx, dy, lon0, lat0
        Row 1: altitude, gridding method, Grid Data button, grid info
        """
        f = tk.LabelFrame(parent, text='Gridding & Projection', padx=5, pady=5,
                          bg=PANEL_BG, fg=PANEL_FG)
        self._queue_theme_widget(f, 'BAR_BG', 'PANEL_TITLE')
        f.pack(fill=tk.X, **PAD)
        p = self.params
        # Row 0: dx, dy, lon0, lat0
        ttk.Label(f, text='dx:').grid(row=0, column=0, sticky='e')
        ttk.Entry(f, textvariable=p['grid_dx'], width=5).grid(row=0, column=1)
        ttk.Label(f, text='dy:').grid(row=0, column=2, sticky='e')
        ttk.Entry(f, textvariable=p['grid_dy'], width=5).grid(row=0, column=3)
        ttk.Label(f, text='lon0:').grid(row=0, column=4, sticky='e')
        ttk.Entry(f, textvariable=p['lon0'], width=7).grid(row=0, column=5)
        ttk.Label(f, text='lat0:').grid(row=0, column=6, sticky='e')
        ttk.Entry(f, textvariable=p['lat0'], width=7).grid(row=0, column=7)
        # Row 1: altitude, method radios, Grid Data button, grid info
        ttk.Label(f, text='Alt:').grid(row=1, column=0, sticky='e')
        ttk.Entry(f, textvariable=p['altitude'], width=5).grid(row=1, column=1)
        self.grid_method = tk.StringVar(value='mincurv')
        ttk.Radiobutton(f, text='MinCurv', variable=self.grid_method,
                        value='mincurv').grid(row=1, column=2, columnspan=2, sticky='w')
        ttk.Radiobutton(f, text='RBF', variable=self.grid_method,
                        value='gmt').grid(row=1, column=4, sticky='w')
        self.btn_grid = ttk.Button(f, text='Grid Data', command=self._grid_now)
        self.btn_grid.grid(row=1, column=5, sticky='ew')
        self.lbl_grid_result = ttk.Label(f, text='--', foreground=TEXT_MUTED)
        self.lbl_grid_result.grid(row=1, column=6, columnspan=2, sticky='w')
        self._queue_theme_widget(self.lbl_grid_result, None, 'TEXT_MUTED')
        # RBF-specific options (hidden by default)
        self.gmt_frame = ttk.Frame(f)
        self.gmt_frame.grid(row=3, column=0, columnspan=8, sticky='ew')
        ttk.Label(self.gmt_frame, text='Tension (-T):', width=9, anchor='e').grid(row=0, column=0, **PAD)
        ttk.Entry(self.gmt_frame, textvariable=p['gmt_tension'], width=6).grid(row=0, column=1, **PAD)
        ttk.Label(self.gmt_frame, text='Grid spacing (-I):', width=13, anchor='e').grid(row=0, column=2, **PAD)
        ttk.Entry(self.gmt_frame, textvariable=p['gmt_interp'], width=8).grid(row=0, column=3, **PAD)
        self.gmt_frame.grid_remove()
        self.grid_method.trace_add('write', self._toggle_gmt_opts)

# -----------------------------------------------------------------------------
# FUNCTION: _build_survey_panel(self, parent)
# PURPOSE: Build the 'Survey Info & Optimisation' sidebar panel.
# PARAMETERS: self, parent
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_survey_panel(self, parent):
        """Build the 'Survey Info & Optimisation' sidebar panel.

        Contains:
        - β value entry (1-6) for the optimise workflow
        - "Auto-optimise" button - computes optimal WFT/CWT settings
          from grid dimensions and runs both methods in one step
        """
        f = tk.LabelFrame(parent, text='Survey Info & Optimisation', padx=5, pady=5,
                          bg=PANEL_BG, fg=PANEL_FG)
        self._queue_theme_widget(f, 'BAR_BG', 'PANEL_TITLE')
        f.pack(fill=tk.X, **PAD)
        p = self.params
        r = 0
        ttk.Label(f, text='β value (1-6):').grid(row=r, column=0, sticky='e', **PAD)
        ttk.Entry(f, textvariable=p['opt_beta'], width=7).grid(row=r, column=1, **PAD)
        ttk.Button(f, text='Auto-Optimise Parameters',
                   command=self._optimise_from_cpd_range).grid(
                       row=r, column=2, columnspan=2, sticky='ew', **PAD)

# -----------------------------------------------------------------------------
# FUNCTION: _beta_scan(self, spec_wft, spec_cwt, coords_wft, coords_cwt, lines_wft, lines_cwt, wft_zt_km, wft_zt_kx, wft_z0_km, wft_z0_kx, cwt_zt_km, cwt_zt_kx, cwt_z0_km, cwt_z0_kx, altitude, beta_values)
# PURPOSE: Scan multiple beta values and evaluate depth consistency between WFT and CWT.
# PARAMETERS: self, spec_wft, spec_cwt, coords_wft, coords_cwt, lines_wft, lines_cwt, wft_zt_km, wft_zt_kx, wft_z0_km, wft_z0_kx, cwt_zt_km, cwt_zt_kx, cwt_z0_km, cwt_z0_kx, altitude, beta_values
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _beta_scan(self, spec_wft, spec_cwt, coords_wft, coords_cwt,
                   lines_wft, lines_cwt,
                   wft_zt_km, wft_zt_kx, wft_z0_km, wft_z0_kx,
                   cwt_zt_km, cwt_zt_kx, cwt_z0_km, cwt_z0_kx,
                   altitude, beta_values):
        """Scan multiple beta values and evaluate depth consistency between WFT and CWT.

        For each β, computes Zb via both methods and picks the β that gives
        the most consistent results (smallest WFT-CWT Zb discrepancy).

        Uses separate fitting ranges for WFT and CWT since they have
        different wavenumber spacings.

        Returns
        -------
        best_beta : float
        results_table : list of dict  (for the summary dialog)
        """
        best_beta = beta_values[0]
        # best_discrepancy: smallest |median(WFT Zb) - median(CWT Zb)| seen so far
        best_discrepancy = float('inf')
        # results_table: list of per-β summary dicts for the summary dialog
        results_table = []

        for bv in beta_values:
            try:
                # Compute CPD via both methods at this β
                zt_w, _, z0_w, _, zb_w, *_ = calc_depth_from_spectra(
                    spec_wft, coords_wft, bv, lines_wft,
                    wft_zt_km, wft_zt_kx, wft_z0_km, wft_z0_kx, altitude)
                zt_c, _, z0_c, _, zb_c, *_ = calc_depth_from_spectra(
                    spec_cwt, coords_cwt, bv, lines_cwt,
                    cwt_zt_km, cwt_zt_kx, cwt_z0_km, cwt_z0_kx, altitude)

                # Filter to physically valid CPD values (Zb > 0)
                zb_w_valid = zb_w[zb_w > 0]
                zb_c_valid = zb_c[zb_c > 0]
                # med_w, med_c: median CPD from WFT and CWT respectively
                med_w = float(np.median(zb_w_valid)) if len(zb_w_valid) > 0 else float('nan')
                med_c = float(np.median(zb_c_valid)) if len(zb_c_valid) > 0 else float('nan')
                # std_w, std_c: standard deviation of CPD within each method
                std_w = float(np.std(zb_w_valid)) if len(zb_w_valid) > 0 else float('nan')
                std_c = float(np.std(zb_c_valid)) if len(zb_c_valid) > 0 else float('nan')

                # discrepancy: absolute difference between median CPDs
                discrepancy = abs(med_w - med_c) if np.isfinite(med_w) and np.isfinite(med_c) else float('inf')

                results_table.append({
                    'beta': bv, 'wft_median': med_w, 'cwt_median': med_c,
                    'wft_std': std_w, 'cwt_std': std_c, 'discrepancy': discrepancy,
                    'wft_n': len(zb_w_valid), 'cwt_n': len(zb_c_valid),
                })

                if discrepancy < best_discrepancy:
                    best_discrepancy = discrepancy
                    best_beta = bv
            except Exception:
                results_table.append({
                    'beta': bv, 'wft_median': float('nan'), 'cwt_median': float('nan'),
                    'wft_std': float('nan'), 'cwt_std': float('nan'),
                    'discrepancy': float('inf'), 'wft_n': 0, 'cwt_n': 0,
                })

        return best_beta, results_table

# -----------------------------------------------------------------------------
# FUNCTION: _optimise_from_cpd_range(self)
# PURPOSE: Auto-optimise WFT/CWT settings and run both methods.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _optimise_from_cpd_range(self):
        """Auto-optimise WFT/CWT settings and run both methods.

        1. Projects and grids the data (or re-grids if already gridded)
        2. Computes optimal WFT/CWT fitting ranges from grid dimensions
        3. Applies those settings to all GUI fields
        4. Runs both WFT and CWT with the user-specified β

        Allows rapid β-comparison: change the β entry, click again.
        """
        try:
            if self.data is None:
                messagebox.showwarning('No Data', 'Load a data file first.')
                return
            dx = self.params['grid_dx'].get()
            dy = self.params['grid_dy'].get()
            if dx <= 0 or dy <= 0:
                messagebox.showwarning('Invalid Spacing',
                                       'Set grid spacing (dx, dy) to a positive value first.')
                return
            lon0 = self.params['lon0'].get()
            lat0 = self.params['lat0'].get()

            if not 1.0 <= self.params['opt_beta'].get() <= 6.0:
                messagebox.showwarning('Select \u03b2', 'Enter a \u03b2 value between 1.0 and 6.0 first.')
                return

            # --- Grid the data ---
            self.log('Optimising: projecting...')
            proj = project_data(self._grid_source(), lon0, lat0)
            self.proj = proj
            self.log('Optimising: gridding...')
            grid, gxmin, gxmax, gymin, gymax = grid_data(
                proj[:, :2], proj[:, 2], dx, dy)
            self.grid = grid
            self.gxmin, self.gxmax, self.gymin, self.gymax = gxmin, gxmax, gymin, gymax
            ny, nx = grid.shape
            self.lbl_grid_result.configure(text=f'Gridded: {nx}x{ny}')
            self.log(f'  Grid: {nx}x{ny}  ({gxmin:.1f}..{gxmax:.1f}, {gymin:.1f}..{gymax:.1f})')
            self.lbl_grid_result.configure(text=f'Grid: {nx}x{ny}')

            # --- Compute optimal parameters from grid dimensions ---
            ap = auto_params(nx, ny, dx, dy)
            for k in ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax',
                       'wft_zt_kmin', 'wft_zt_kmax', 'wft_z0_kmin', 'wft_z0_kmax',
                       'cwt_wvn0', 'cwt_voice', 'cwt_dist',
                       'cwt_zt_kmin', 'cwt_zt_kmax', 'cwt_z0_kmin', 'cwt_z0_kmax']:
                self.params[k].set(ap[k])
            self.log(f'Auto-optimised: WFT win={ap["wft_winsize"]} step={ap["wft_step"]}  '
                     f'CWT dist={ap["cwt_dist"]}')

            # --- Run both methods with the user's β ---
            B_opt = self.params['opt_beta'].get()
            self.params['B'].set(B_opt)
            self.params['cwt_B'].set(B_opt)
            self.log(f'Running both methods with β = {B_opt:.1f}...')
            self._run_pipeline('BOTH', force_fixed_beta=True)

            self._beta_scan_results = None
            self._beta_scan_best = 3.0

        except Exception as e:
            self.log(f'Optimise failed: {e}')
            messagebox.showerror('Error', f'Optimisation failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _build_wft_panel(self, parent)
# PURPOSE: Build the 'Spectral Methods & Lsfit' sidebar panel.
# PARAMETERS: self, parent
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_wft_panel(self, parent):
        """Build the 'Spectral Methods & Lsfit' sidebar panel.

        Two-column layout with vertical separator:
        Left (CWT): 6 rows | Right (WFT): 6 rows
        """
        f = tk.LabelFrame(parent, text='Spectral Methods & Lsfit', padx=5, pady=5,
                          bg=PANEL_BG, fg=PANEL_FG)
        self._queue_theme_widget(f, 'BAR_BG', 'PANEL_TITLE')
        f.pack(fill=tk.X, **PAD)
        p = self.params
        f.grid_columnconfigure(0, weight=1, uniform='half')
        f.grid_columnconfigure(1, weight=0)
        f.grid_columnconfigure(2, weight=1, uniform='half')

        # --- CWT side ---
        cwt_frame = ttk.Frame(f)
        cwt_frame.grid(row=0, column=0, sticky='nsew')
        ttk.Label(cwt_frame, text='CWT', font=('', 9, 'bold')).pack(anchor='w')

        cwt_cwrow = ttk.Frame(cwt_frame)
        cwt_cwrow.pack(anchor='w')
        ttk.Label(cwt_cwrow, text='Centre Wavenumber:').pack(side=tk.LEFT)
        ttk.Entry(cwt_cwrow, textvariable=p['cwt_wvn0'], width=5).pack(side=tk.LEFT, padx=(2, 0))

        cwt_voicerow = ttk.Frame(cwt_frame)
        cwt_voicerow.pack(anchor='w')
        ttk.Label(cwt_voicerow, text='Voice:').pack(side=tk.LEFT)
        ttk.Entry(cwt_voicerow, textvariable=p['cwt_voice'], width=5).pack(side=tk.LEFT, padx=(2, 0))

        cwt_steprow = ttk.Frame(cwt_frame)
        cwt_steprow.pack(anchor='w')
        ttk.Label(cwt_steprow, text='Step:').pack(side=tk.LEFT)
        ttk.Entry(cwt_steprow, textvariable=p['cwt_dist'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(cwt_steprow, text='\u03b2:').pack(side=tk.LEFT, padx=(6, 0))
        ttk.Entry(cwt_steprow, textvariable=p['cwt_B'], width=5).pack(side=tk.LEFT)

        cwt_z0row = ttk.Frame(cwt_frame)
        cwt_z0row.pack(anchor='w')
        ttk.Label(cwt_z0row, text='Z0 min:').pack(side=tk.LEFT)
        ttk.Entry(cwt_z0row, textvariable=p['cwt_z0_kmin'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(cwt_z0row, text='max:').pack(side=tk.LEFT, padx=(4, 0))
        ttk.Entry(cwt_z0row, textvariable=p['cwt_z0_kmax'], width=5).pack(side=tk.LEFT)

        cwt_ztrow = ttk.Frame(cwt_frame)
        cwt_ztrow.pack(anchor='w')
        ttk.Label(cwt_ztrow, text='Zt min:').pack(side=tk.LEFT)
        ttk.Entry(cwt_ztrow, textvariable=p['cwt_zt_kmin'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(cwt_ztrow, text='max:').pack(side=tk.LEFT, padx=(4, 0))
        ttk.Entry(cwt_ztrow, textvariable=p['cwt_zt_kmax'], width=5).pack(side=tk.LEFT)

        self.btn_run_cwt = ttk.Button(cwt_frame, text='Run CWT',
                                       command=lambda: self._run_pipeline('CWT'))
        self.btn_run_cwt.pack(anchor='w', pady=(4, 0))

        # --- Vertical separator ---
        ttk.Separator(f, orient='vertical').grid(row=0, column=1, sticky='ns', padx=2)
        ttk.Separator(f, orient='vertical').grid(row=0, column=1, sticky='ns', padx=2)

        # --- WFT side ---
        wft_frame = ttk.Frame(f)
        wft_frame.grid(row=0, column=2, sticky='nsew')

        ttk.Label(wft_frame, text='WFT', font=('', 9, 'bold')).pack(anchor='w')

        wft_wsrow = ttk.Frame(wft_frame)
        wft_wsrow.pack(anchor='w')
        ttk.Label(wft_wsrow, text='Window Size:').pack(side=tk.LEFT)
        ttk.Entry(wft_wsrow, textvariable=p['wft_winsize'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(wft_wsrow, text='Step:').pack(side=tk.LEFT, padx=(6, 0))
        ttk.Entry(wft_wsrow, textvariable=p['wft_step'], width=5).pack(side=tk.LEFT)

        dwrow = ttk.Frame(wft_frame)
        dwrow.pack(anchor='w')
        ttk.Label(dwrow, text='dw (1/km):').pack(side=tk.LEFT)
        ttk.Entry(dwrow, textvariable=p['wft_dw'], width=5).pack(side=tk.LEFT, padx=(2, 0))

        wft_wmaxrow = ttk.Frame(wft_frame)
        wft_wmaxrow.pack(anchor='w')
        ttk.Label(wft_wmaxrow, text='wmax (1/km):').pack(side=tk.LEFT)
        ttk.Entry(wft_wmaxrow, textvariable=p['wft_wmax'], width=5).pack(side=tk.LEFT, padx=(2, 0))

        z0row = ttk.Frame(wft_frame)
        z0row.pack(anchor='w')
        ttk.Label(z0row, text='Z0:').pack(side=tk.LEFT)
        ttk.Entry(z0row, textvariable=p['wft_z0_kmin'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(z0row, text='\u2013').pack(side=tk.LEFT)
        ttk.Entry(z0row, textvariable=p['wft_z0_kmax'], width=5).pack(side=tk.LEFT)
        ttk.Label(z0row, text='\u03b2:').pack(side=tk.LEFT, padx=(6, 0))
        self.cpd_est_b_entry = ttk.Entry(z0row, textvariable=p['B'], width=5)
        self.cpd_est_b_entry.pack(side=tk.LEFT)

        ztrow = ttk.Frame(wft_frame)
        ztrow.pack(anchor='w')
        ttk.Label(ztrow, text='Zt:').pack(side=tk.LEFT)
        ttk.Entry(ztrow, textvariable=p['wft_zt_kmin'], width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(ztrow, text='\u2013').pack(side=tk.LEFT)
        ttk.Entry(ztrow, textvariable=p['wft_zt_kmax'], width=5).pack(side=tk.LEFT)
        self.cpd_est_auto_b_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(ztrow, text='Auto-\u03b2 (WFT only)', variable=self.cpd_est_auto_b_var,
                        command=self._cpd_est_toggle_auto_b).pack(side=tk.LEFT, padx=(6, 0))
        self._cpd_est_toggle_auto_b()

        same_wins_row = ttk.Frame(wft_frame)
        same_wins_row.pack(anchor='w')
        self.cpd_est_auto_b_same_wins_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(same_wins_row, text='Auto-\u03b2: reuse last windows',
                        variable=self.cpd_est_auto_b_same_wins_var).pack(side=tk.LEFT)

        self.btn_run_wft = ttk.Button(wft_frame, text='Run WFT',
                                       command=lambda: self._run_pipeline('WFT'))
        self.btn_run_wft.pack(anchor='w', pady=(4, 0))

        # --- Shared row: Run Both + Export ---
        shared = ttk.Frame(f)
        shared.grid(row=1, column=0, columnspan=3, sticky='ew')
        self.btn_export_csv = ttk.Button(f, text='Export CSV (all CWT + WFT files)',
                                         command=self._export_all_csv)
        self.btn_export_csv.grid(row=2, column=0, columnspan=3, sticky='ew', pady=(2, 0))
        self.btn_run_both = ttk.Button(shared, text='Run Both',
                                        command=lambda: self._run_pipeline('BOTH'))
        self.btn_run_both.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        ttk.Button(shared, text='Export CWT',
                   command=lambda: self._export_single('CWT')).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        ttk.Button(shared, text='Export WFT',
                   command=lambda: self._export_single('WFT')).pack(side=tk.LEFT, fill=tk.X, expand=True)

# -----------------------------------------------------------------------------
# FUNCTION: _cpd_est_toggle_auto_b(self)
# PURPOSE: Toggle the B entry field between enabled (manual) and disabled (auto) states.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _cpd_est_toggle_auto_b(self):
        """Toggle the B entry field between enabled (manual) and disabled (auto) states."""
        if self.cpd_est_auto_b_var.get():
            self.cpd_est_b_entry.configure(state=tk.DISABLED)
        else:
            self.cpd_est_b_entry.configure(state=tk.NORMAL)

# -----------------------------------------------------------------------------
# FUNCTION: _build_run_panel(self, parent)
# PURPOSE: Build the 'Run' sidebar panel with execution buttons.
# PARAMETERS: self, parent
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_run_panel(self, parent):
        """Build the 'Run' sidebar panel with execution buttons.

        Provides:
        - Run CWT / Run WFT / Run Both buttons
        - Auto-Optimise Parameters button
        - Export CWT / Export WFT buttons
        """
        f = tk.LabelFrame(parent, text='Run', padx=5, pady=5,
                          bg=RUN_BG, fg=RUN_FG)
        f.pack(fill=tk.X, **PAD)
        self._queue_theme_widget(f, 'BAR_BG', 'PANEL_TITLE')
        bf = ttk.Frame(f)
        bf.pack(fill=tk.X)
        self.btn_run_cwt = ttk.Button(bf, text='Run CWT',
                                       command=lambda: self._run_pipeline('CWT'))
        self.btn_run_cwt.pack(side=tk.LEFT, fill=tk.X, expand=True, **PAD)
        self.btn_run_wft = ttk.Button(bf, text='Run WFT',
                                       command=lambda: self._run_pipeline('WFT'))
        self.btn_run_wft.pack(side=tk.LEFT, fill=tk.X, expand=True, **PAD)
        self.btn_run_both = ttk.Button(bf, text='Run Both',
                                        command=lambda: self._run_pipeline('BOTH'))
        self.btn_run_both.pack(side=tk.LEFT, fill=tk.X, expand=True, **PAD)
        ttk.Separator(f, orient='horizontal').pack(fill=tk.X, **PAD)
        bf3 = ttk.Frame(f)
        bf3.pack(fill=tk.X)
        ttk.Button(bf3, text='Export CWT', command=lambda: self._export_single('CWT')).pack(side=tk.LEFT, fill=tk.X, expand=True, **PAD)
        ttk.Button(bf3, text='Export WFT', command=lambda: self._export_single('WFT')).pack(side=tk.LEFT, fill=tk.X, expand=True, **PAD)
        ttk.Separator(f, orient='horizontal').pack(fill=tk.X, **PAD)

# -----------------------------------------------------------------------------
# FUNCTION: _build_log_panel(self, parent)
# PURPOSE: Build the 'Log' sidebar panel - a dark-themed text widget for status messages.
# PARAMETERS: self, parent
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_log_panel(self, parent):
        """Build the 'Log' sidebar panel - a dark-themed text widget for status messages."""
        f = tk.LabelFrame(parent, text='Log', padx=6, pady=6,
                        bg=PANEL_BG, fg=PANEL_FG)
        f.pack(fill=tk.BOTH, expand=True, **PAD)
        self._queue_theme_widget(f, 'BAR_BG', 'PANEL_TITLE')
        self.log_text = tk.Text(f, height=8, width=50, wrap='word',
                                 bg=BG_LOG, fg=TEXT_LOG,
                                 font=('Consolas', 9), relief='flat', borderwidth=1)
        self._queue_theme_widget(self.log_text, 'BG_LOG', 'TEXT_LOG')
        sl = ttk.Scrollbar(f, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sl.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sl.pack(side=tk.RIGHT, fill=tk.Y)

# -----------------------------------------------------------------------------
# FUNCTION: _pop_out_fig(self, title, fig)
# PURPOSE: Pop a matplotlib figure into a separate top-level window with toolbar.
# PARAMETERS: self, title, fig
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _pop_out_fig(self, title, fig):
        """Pop a matplotlib figure into a separate top-level window with toolbar.

        The figure is shared with the tab; when the pop-out window is closed the
        figure is handed back to its original canvas so the tab keeps redrawing
        and exporting normally.
        """
        win = tk.Toplevel(self.root)
        win.title(title)
        win.geometry('800x600')
        if getattr(fig, '_cpd_home_canvas', None) is None:
            fig._cpd_home_canvas = fig.canvas
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(canvas, win).update()

# -----------------------------------------------------------------------------
# FUNCTION: _on_close()
# PURPOSE: Internal implementation function: _on_close.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _on_close():
            try:
                win.destroy()
            finally:
                try:
                    fig.set_canvas(fig._cpd_home_canvas)
                    fig._cpd_home_canvas.draw_idle()
                except Exception:
                    pass
        win.protocol('WM_DELETE_WINDOW', _on_close)


# -----------------------------------------------------------------------------
# FUNCTION: _export_tab_png(self, title, fig)
# PURPOSE: Export a matplotlib figure to PNG or PDF via file dialog.
# PARAMETERS: self, title, fig
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_tab_png(self, title, fig):
        """Export a matplotlib figure to PNG or PDF via file dialog."""
        path = filedialog.asksaveasfilename(
            title=f'Export {title}',
            initialfile=f'{title.lower().replace(" ", "_")}.png',
            defaultextension='.png',
            filetypes=[('PNG', '*.png'), ('PDF', '*.pdf'), ('All', '*.*')])
        if not path:
            return
        try:
            fig.savefig(path, dpi=150, bbox_inches='tight')
            self.log(f'Exported {title} to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

    # ------------------------------------------------------------------
    # Pop-out / PNG-export helpers shared by the Histogram and Sensitivities tabs
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _fit_canvas_request(self, canvas, width=320, height=240)
# PURPOSE: Shrink the Tk canvas's *requested* size (it still expands to fill the tab).
# PARAMETERS: self, canvas, width, height
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _fit_canvas_request(self, canvas, width=320, height=240):
        """Shrink the Tk canvas's *requested* size (it still expands to fill the tab).

        A Figure(figsize=(8, 8)) asks Tk for 800 px of height; on a laptop screen
        the widgets packed after it (toolbar, statistics table, Pop Out / Export
        buttons) were squeezed out of view.
        """
        try:
            canvas.get_tk_widget().configure(width=width, height=height)
        except Exception:
            pass

# -----------------------------------------------------------------------------
# FUNCTION: _pin_footer(self, tab, canvas)
# PURPOSE: Give the widgets packed after a figure canvas (toolbar, statistics table,         buttons) their space *first*, so the canvas can never push them out of view.
# PARAMETERS: self, tab, canvas
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _pin_footer(self, tab, canvas):
        """Give the widgets packed after a figure canvas (toolbar, statistics table,
        buttons) their space *first*, so the canvas can never push them out of view.

        Matplotlib resets the Tk canvas's requested size to the figure size whenever
        a tab is first shown, so shrinking the request once is not enough.  The
        footer widgets are re-packed (same visual order) ahead of the canvas.
        """
        try:
            cw = canvas.get_tk_widget()
            slaves = tab.pack_slaves()
            if cw not in slaves:
                return
            after = slaves[slaves.index(cw) + 1:]
            bottom_side = [s for s in after if str(s.pack_info().get('side')) == 'bottom']
            top_side = [s for s in after if str(s.pack_info().get('side')) != 'bottom']
            # lowest widget first: BOTTOM-side ones in packing order, then the
            # TOP-side ones (which sit directly under the canvas) in reverse order
            for s in bottom_side + top_side[::-1]:
                s.pack_configure(side=tk.BOTTOM, before=cw)
            # inside each footer row, give the right-hand buttons priority over the
            # wide statistics table so a narrow window cannot clip them
            for s in after:
                if s.winfo_class() != 'TFrame':
                    continue
                kids = s.pack_slaves()
                if not kids:
                    continue
                first = kids[0]
                for c in kids:
                    if c is not first and str(c.pack_info().get('side')) == 'right':
                        c.pack_configure(before=first)
        except Exception:
            pass


# -----------------------------------------------------------------------------
# FUNCTION: _add_fig_action_bar(self, parent, pop_cmd, export_items, before=None)
# PURPOSE: Top-right [Export PNG v] [Pop Out] bar, packed first so it is always visible.
# PARAMETERS: self, parent, pop_cmd, export_items, before
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _add_fig_action_bar(self, parent, pop_cmd, export_items, before=None):
        """Top-right [Export PNG v] [Pop Out] bar, packed first so it is always visible."""
        bar = ttk.Frame(parent)
        if before is not None:
            bar.pack(side=tk.TOP, fill=tk.X, before=before)
        else:
            bar.pack(side=tk.TOP, fill=tk.X)
        ttk.Button(bar, text='Pop Out', command=pop_cmd).pack(side=tk.RIGHT, padx=4, pady=2)
        mb = ttk.Menubutton(bar, text='Export PNG \u25be')
        menu = tk.Menu(mb, tearoff=0)
        for label, cmd in export_items:
            if label is None:
                menu.add_separator()
            else:
                menu.add_command(label=label, command=cmd)
        mb['menu'] = menu
        mb.pack(side=tk.RIGHT, padx=4, pady=2)
        return bar

# -----------------------------------------------------------------------------
# FUNCTION: _axes_bbox_inches(self, fig, axes_list, pad=0.08)
# PURPOSE: Tight bounding box (inches, figure coordinates) around the given axes.
# PARAMETERS: self, fig, axes_list, pad
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _axes_bbox_inches(self, fig, axes_list, pad=0.08):
        """Tight bounding box (inches, figure coordinates) around the given axes."""
        from matplotlib.transforms import Bbox
        try:
            fig.draw_without_rendering()
            renderer = fig._get_renderer()
        except Exception:
            fig.canvas.draw()
            renderer = fig.canvas.get_renderer()
        boxes = [a.get_tightbbox(renderer) for a in axes_list]
        boxes = [b for b in boxes if b is not None]
        u = Bbox.union(boxes).transformed(fig.dpi_scale_trans.inverted())
        return Bbox.from_extents(u.x0 - pad, u.y0 - pad, u.x1 + pad, u.y1 + pad)

# -----------------------------------------------------------------------------
# FUNCTION: _fig_panels(self, fig)
# PURPOSE: Split a figure into panels -> [(name, bbox_inches)].
# PARAMETERS: self, fig
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _fig_panels(self, fig):
        """Split a figure into panels -> [(name, bbox_inches)].

        Empty axes are skipped; a colorbar axes is grouped with the nearest panel
        so it is exported with the map it belongs to.
        """
        import re as _re
        axes = [a for a in fig.axes if a.get_visible()]
        cbars = [a for a in axes if a.get_label() == '<colorbar>']
        main = [a for a in axes if a not in cbars and a.has_data()]
        groups = {id(a): [a] for a in main}

# -----------------------------------------------------------------------------
# FUNCTION: centre(a)
# PURPOSE: Internal implementation function: centre.
# PARAMETERS: a
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def centre(a):
            x, y, w, h = a.get_position().bounds
            return x + w / 2.0, y + h / 2.0
        for cb in cbars:
            if not main:
                break
            cx, cy = centre(cb)
            best = min(main, key=lambda a: (centre(a)[0] - cx) ** 2 + (centre(a)[1] - cy) ** 2)
            groups[id(best)].append(cb)
        panels, used = [], set()
        for k, a in enumerate(main, 1):
            first_line = (a.get_title() or '').split('\n')[0]
            name = _re.sub(r'[^A-Za-z0-9]+', '_', first_line).strip('_').lower()
            if len(name) > 28:                      # keep file names short, cut at a word boundary
                name = name[:28].rsplit('_', 1)[0]
            name = name or f'panel{k}'
            if name in used:
                name = f'{name}_{k}'
            used.add(name)
            panels.append((name, self._axes_bbox_inches(fig, groups[id(a)])))
        return panels

# -----------------------------------------------------------------------------
# FUNCTION: _save_panels(self, fig, base_path)
# PURPOSE: Save each panel of `fig` as <base>_<panel>.png; return the list of files.
# PARAMETERS: self, fig, base_path
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _save_panels(self, fig, base_path):
        """Save each panel of `fig` as <base>_<panel>.png; return the list of files."""
        base = base_path[:-4] if base_path.lower().endswith('.png') else base_path
        files = []
        for name, bb in self._fig_panels(fig):
            p = f'{base}_{name}.png'
            fig.savefig(p, dpi=PNG_EXPORT_DPI, bbox_inches=bb)
            files.append(p)
        return files

    # --- Histogram tab ------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _hist_export_png(self, which)
# PURPOSE: Export the Histogram tab as PNG: 'hist', 'qq' or 'separate' (two files).
# PARAMETERS: self, which
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _hist_export_png(self, which):
        """Export the Histogram tab as PNG: 'hist', 'qq' or 'separate' (two files)."""
        fig = self.hist_canvas.figure
        method = self.hist_method_var.get()
        if method not in self.results or not self.hist_ax.has_data():
            messagebox.showinfo('Export', 'Nothing to export yet - run WFT/CWT first.')
            return
        panels = {'histogram': self.hist_ax, 'qq': self.qq_ax}
        try:
            if which == 'separate':
                folder = filedialog.askdirectory(title='Folder for histogram and Q-Q PNGs')
                if not folder:
                    return
                done = []
                for name, ax in panels.items():
                    if ax.has_data():
                        p = os.path.join(folder, f'{self._export_stem(method)}_{name}.png')
                        fig.savefig(p, dpi=PNG_EXPORT_DPI, bbox_inches=self._axes_bbox_inches(fig, [ax]))
                        done.append(p)
                self.log('Exported: ' + ', '.join(done))
            else:
                name = 'histogram' if which == 'hist' else 'qq'
                path = filedialog.asksaveasfilename(
                    title='Export histogram' if which == 'hist' else 'Export Q-Q plot',
                    initialfile=f'{self._export_stem(method)}_{name}.png', defaultextension='.png',
                    filetypes=[('PNG', '*.png')])
                if not path:
                    return
                fig.savefig(path, dpi=PNG_EXPORT_DPI,
                            bbox_inches=self._axes_bbox_inches(fig, [panels[name]]))
                self.log(f'Exported {name} plot to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

    # --- Sensitivities container --------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _sens_tabs(self)
# PURPOSE: (title, file stem, tab frame, canvas) for every Sensitivities sub-tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _sens_tabs(self):
        """(title, file stem, tab frame, canvas) for every Sensitivities sub-tab."""
        return [('Qs Sensitivity Analysis', 'qs_sensitivity', self.tab_sensitivity, self.sens_canvas),
                ('Beta Sensitivity', 'beta_sensitivity', self.tab_beta_sens, self.beta_sens_canvas),
                ('Taper Sensitivity', 'taper_sensitivity', self.tab_taper, self.taper_canvas),
                ('Beta Stability', 'beta_stability', self.tab_beta_stability, self.beta_stab_canvas),
                ('Validation', 'validation', self.tab_validation, self.val_canvas)]

# -----------------------------------------------------------------------------
# FUNCTION: _sens_current(self)
# PURPOSE: Internal implementation function: _sens_current.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _sens_current(self):
        sel = str(self.sens_notebook.select())
        for item in self._sens_tabs():
            if str(item[2]) == sel:
                return item
        return self._sens_tabs()[0]

# -----------------------------------------------------------------------------
# FUNCTION: _sens_pop_out(self)
# PURPOSE: Internal implementation function: _sens_pop_out.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _sens_pop_out(self):
        title, stem, tab, canvas = self._sens_current()
        self._pop_out_fig(title, canvas.figure)

# -----------------------------------------------------------------------------
# FUNCTION: _sens_export_current(self, split=False)
# PURPOSE: Internal implementation function: _sens_export_current.
# PARAMETERS: self, split
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _sens_export_current(self, split=False):
        title, stem, tab, canvas = self._sens_current()
        fig = canvas.figure
        if not self._fig_panels(fig):
            messagebox.showinfo('Export', f'{title}: nothing to export yet - run the analysis first.')
            return
        path = filedialog.asksaveasfilename(
            title=f'Export {title}' + (' (base name; one PNG per panel)' if split else ''),
            initialfile=f'{stem}.png', defaultextension='.png', filetypes=[('PNG', '*.png')])
        if not path:
            return
        try:
            if split:
                files = self._save_panels(fig, path)
                self.log(f'Exported {len(files)} panel(s): ' + ', '.join(files))
            else:
                fig.savefig(path, dpi=PNG_EXPORT_DPI, bbox_inches='tight')
                self.log(f'Exported {title} to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _sens_export_all(self, split=False)
# PURPOSE: Internal implementation function: _sens_export_all.
# PARAMETERS: self, split
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _sens_export_all(self, split=False):
        folder = filedialog.askdirectory(title='Folder for all Sensitivities images')
        if not folder:
            return
        done, skipped = [], []
        try:
            for title, stem, tab, canvas in self._sens_tabs():
                fig = canvas.figure
                if not self._fig_panels(fig):
                    skipped.append(title)
                    continue
                p = os.path.join(folder, f'{stem}.png')
                fig.savefig(p, dpi=PNG_EXPORT_DPI, bbox_inches='tight')
                done.append(p)
                if split:
                    done += self._save_panels(fig, os.path.join(folder, stem))
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')
            return
        self.log(f'Exported {len(done)} Sensitivities image(s) to {folder}')
        msg = f'Saved {len(done)} PNG file(s) to:\n{folder}'
        if skipped:
            msg += '\n\nSkipped (nothing computed yet):\n  ' + '\n  '.join(skipped)
        messagebox.showinfo('Export', msg)


# -----------------------------------------------------------------------------
# FUNCTION: _build_preview_tab(self)
# PURPOSE: Internal implementation function: _build_preview_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_preview_tab(self):
        ttk.Button(self.tab_preview, text='Pop Out',
                   command=lambda: self._pop_out_fig('Data Preview', self.preview_canvas.figure)
                   ).pack(anchor=tk.NE, padx=4, pady=2)
        fig = Figure(figsize=(6, 5), dpi=100)
        self.preview_ax = fig.add_subplot(111)
        self.preview_canvas = FigureCanvasTkAgg(fig, master=self.tab_preview)
        self.preview_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.preview_canvas, self.tab_preview).update()
        self.preview_ax.set_xlabel('Lon')
        self.preview_ax.set_ylabel('Lat')
        self.preview_ax.set_title('Magnetic Anomaly (nT)')
        fig.tight_layout()

# -----------------------------------------------------------------------------
# FUNCTION: _build_grid_tab(self)
# PURPOSE: Internal implementation function: _build_grid_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_grid_tab(self):
        ttk.Button(self.tab_grid, text='Pop Out',
                   command=lambda: self._pop_out_fig('Grid', self.grid_canvas.figure)
                   ).pack(anchor=tk.NE, padx=4, pady=2)
        fig = Figure(figsize=(6, 5), dpi=100)
        self.grid_ax = fig.add_subplot(111)
        self.grid_canvas = FigureCanvasTkAgg(fig, master=self.tab_grid)
        self.grid_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.grid_canvas, self.tab_grid).update()
        self.grid_ax.set_xlabel('Lon')
        self.grid_ax.set_ylabel('Lat')
        self.grid_ax.set_title('Gridded Magnetic Anomaly')
        fig.tight_layout()

# -----------------------------------------------------------------------------
# FUNCTION: _plot_grid(self)
# PURPOSE: Internal implementation function: _plot_grid.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _plot_grid(self):
        if self.grid is None:
            return
        lon0 = self.params['lon0'].get()
        lat0 = self.params['lat0'].get()
        tm = TransverseMercator(lon0, lat0)
        self.grid_canvas.figure.clf()
        ax = self.grid_canvas.figure.add_subplot(111)
        gny, gnx = self.grid.shape
        # Convert grid corners to geographic coordinates
        lon_min, lat_min = tm.inverse(self.gxmin, self.gymin)
        lon_max, lat_max = tm.inverse(self.gxmax, self.gymax)
        extent = [lon_min, lon_max, lat_min, lat_max]
        im = ax.imshow(self.grid, cmap='RdBu_r', aspect='equal', origin='lower', extent=extent)
        ax.set_xlabel('Lon')
        ax.set_ylabel('Lat')
        ax.set_title('Gridded Magnetic Anomaly (nT)')
        self.grid_canvas.figure.colorbar(im, ax=ax, shrink=0.56).set_label('nT')
        self._plot_shapes(ax)
        self.grid_canvas.draw()
        self.log(f'  Grid extent: x={lon_min:.3f}..{lon_max:.3f}, y={lat_min:.3f}..{lat_max:.3f}')
        self.log(f'  Grid shape: {gnx}x{gny}  gx={self.gxmin:.2f}..{self.gxmax:.2f}  gy={self.gymin:.2f}..{self.gymax:.2f}')

# -----------------------------------------------------------------------------
# FUNCTION: _build_spectrum_tab(self)
# PURPOSE: Internal implementation function: _build_spectrum_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_spectrum_tab(self):
        top = ttk.Frame(self.tab_spectrum)
        top.pack(fill=tk.X, **PAD)
        # Row 0 - controls
        r0 = ttk.Frame(top)
        r0.pack(fill=tk.X)
        ttk.Label(r0, text='Method:').pack(side=tk.LEFT, **PAD)
        self.spec_method_var = tk.StringVar(value='CWT')
        ttk.Combobox(r0, textvariable=self.spec_method_var,
                      values=['CWT', 'WFT'],
                      state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        self.spec_method_var.trace_add('write', lambda *a: self._update_spectrum_plot())
        ttk.Label(r0, text='Window #:').pack(side=tk.LEFT, **PAD)
        self.spec_win_var = tk.IntVar(value=0)
        self.spec_win_spin = ttk.Spinbox(r0, from_=0, to=0, textvariable=self.spec_win_var,
                                          width=8, state='readonly')
        self.spec_win_spin.pack(side=tk.LEFT, **PAD)
        self.spec_win_spin.bind('<<Increment>>', lambda e: self._update_spectrum_plot())
        ttk.Button(r0, text='Apply Ranges', command=self._apply_lsfit_ranges).pack(side=tk.LEFT, **PAD)
        self.lbl_spec_info = ttk.Label(r0, text='', foreground=TEXT_MUTED)
        self.lbl_spec_info.pack(side=tk.LEFT, **PAD)
        self._queue_theme_widget(self.lbl_spec_info, None, 'TEXT_MUTED')
        # Row 1 - action buttons
        r1 = ttk.Frame(top)
        r1.pack(fill=tk.X, pady=(0, 2))
        ttk.Button(r1, text='Export All Spectra',
                   command=self._export_all_spectra).pack(side=tk.LEFT, padx=4)
        ttk.Button(r1, text='Pop Out',
                   command=lambda: self._pop_out_fig('Spectrum', self.spec_canvas.figure)
                   ).pack(side=tk.LEFT, padx=4)
        # Row 2 - export progress
        r2 = ttk.Frame(top)
        r2.pack(fill=tk.X, pady=(0, 2))
        self.spec_export_prog = ttk.Progressbar(r2, mode='determinate', length=200)
        self.spec_export_prog.pack(side=tk.LEFT, padx=4, fill=tk.X, expand=True)
        self.lbl_export_prog = ttk.Label(r2, text='', foreground=TEXT_MUTED, width=12)
        self.lbl_export_prog.pack(side=tk.RIGHT, padx=4)
        self._queue_theme_widget(self.lbl_export_prog, None, 'TEXT_MUTED')

        fig = Figure(figsize=(14, 6), dpi=100)
        self.spec_ax = fig.add_axes([0.06, 0.1, 0.53, 0.83])
        self.geotherm_ax = fig.add_axes([0.65, 0.1, 0.30, 0.83])
        self.spec_canvas = FigureCanvasTkAgg(fig, master=self.tab_spectrum)
        self.spec_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.spec_canvas, self.tab_spectrum).update()
        self.spec_ax.set_xlabel('Wavenumber k (1/km)')
        self.spec_ax.set_ylabel('ln(A(k))')
        self.spec_ax.set_title('Radial Power Spectrum')
        self.geotherm_ax.set_xlabel('Temperature (°C)')
        self.geotherm_ax.set_ylabel('Depth (km)')
        self.geotherm_ax.set_title('Steady-State 1D Geotherm')
        self.geotherm_ax.invert_yaxis()
        fig.subplots_adjust(left=0.06, right=0.97, top=0.93, bottom=0.1)
        self.spec_canvas.mpl_connect('button_press_event', self._on_spec_click)
        self.spec_canvas.mpl_connect('motion_notify_event', self._on_spec_drag)
        self.spec_canvas.mpl_connect('button_release_event', self._on_spec_release)

# -----------------------------------------------------------------------------
# FUNCTION: _build_depth_tab(self)
# PURPOSE: Internal implementation function: _build_depth_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_depth_tab(self):
        top = ttk.Frame(self.tab_depth)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.depth_method_var = tk.StringVar(value='CWT')
        ttk.Combobox(top, textvariable=self.depth_method_var,
                      values=['CWT', 'WFT'],
                      state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        self.depth_method_var.trace_add('write', lambda *a: self._update_depth_plot())
        self.lbl_depth_stats = ttk.Label(top, text='', foreground=TEXT_MUTED)
        self.lbl_depth_stats.pack(side=tk.LEFT, **PAD)
        self._queue_theme_widget(self.lbl_depth_stats, None, 'TEXT_MUTED')
        ttk.Button(top, text='Pop Out',
                   command=lambda: self._pop_out_fig('Points', self.depth_canvas.figure)
                   ).pack(side=tk.RIGHT, padx=4, pady=2)

        fig = Figure(figsize=(7, 5), dpi=100)
        self.depth_ax = fig.add_subplot(111)
        self.depth_canvas = FigureCanvasTkAgg(fig, master=self.tab_depth)
        self.depth_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.depth_canvas, self.tab_depth).update()
        self.depth_ax.set_xlabel('Lon')
        self.depth_ax.set_ylabel('Lat')
        self.depth_ax.set_title('Curie-Point Depth Cpd (km)')
        fig.tight_layout()
        self.depth_canvas.mpl_connect('button_press_event', self._on_depth_click)

# -----------------------------------------------------------------------------
# FUNCTION: _build_gridded_tab(self, tab, name_prefix, title)
# PURPOSE: Build a generic gridded-map tab with method selector and pop-out button.
# PARAMETERS: self, tab, name_prefix, title
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_gridded_tab(self, tab, name_prefix, title):
        """Build a generic gridded-map tab with method selector and pop-out button.

        Parameters
        ----------
        tab : ttk.Frame
            Parent notebook tab.
        name_prefix : str
            Prefix for dynamically created attributes (e.g., 'cpd').
        title : str
            Plot title.
        """
        top = ttk.Frame(tab); top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        var = tk.StringVar(value='CWT')
        cb = ttk.Combobox(top, textvariable=var,
                          values=['CWT', 'WFT'],
                          state='readonly', width=18)
        cb.pack(side=tk.LEFT, **PAD)
        lbl = ttk.Label(top, text='', foreground=TEXT_MUTED); lbl.pack(side=tk.LEFT, **PAD)
        self._queue_theme_widget(lbl, None, 'TEXT_MUTED')
        fig = Figure(figsize=(7, 5), dpi=100)
        ax = fig.add_subplot(111); canvas = FigureCanvasTkAgg(fig, master=tab)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(canvas, tab).update()
        ax.set_xlabel('Lon'); ax.set_ylabel('Lat')
        ax.set_title(title)
        fig.tight_layout()
        setattr(self, name_prefix + '_method_var', var)
        setattr(self, name_prefix + '_lbl', lbl)
        setattr(self, name_prefix + '_ax', ax)
        setattr(self, name_prefix + '_canvas', canvas)
# -----------------------------------------------------------------------------
# FUNCTION: _cb(*a)
# PURPOSE: Internal implementation function: _cb.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _cb(*a):
            getattr(self, '_update_' + name_prefix + '_plot')()
        var.trace_add('write', _cb)
        ttk.Button(top, text='Pop Out',
                   command=lambda: self._pop_out_fig(title, canvas.figure)
                   ).pack(side=tk.RIGHT, padx=4, pady=2)

# -----------------------------------------------------------------------------
# FUNCTION: _build_cpd_tab(self)
# PURPOSE: Internal implementation function: _build_cpd_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_cpd_tab(self):
        self._build_gridded_tab(self.tab_cpd, 'cpd', 'Curie-Point Depth (km)')

# -----------------------------------------------------------------------------
# FUNCTION: _build_histogram_tab(self)
# PURPOSE: Internal implementation function: _build_histogram_tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_histogram_tab(self):
        self._add_fig_action_bar(
            self.tab_histogram,
            pop_cmd=lambda: self._pop_out_fig('Histogram', self.hist_canvas.figure),
            export_items=[('Histogram and Q-Q as two PNGs...', lambda: self._hist_export_png('separate')),
                          (None, None),
                          ('Histogram + Q-Q (one image, PNG/PDF)...', self._export_histogram),
                          ('Histogram only (PNG)...', lambda: self._hist_export_png('hist')),
                          ('Q-Q plot only (PNG)...', lambda: self._hist_export_png('qq'))])
        top = ttk.Frame(self.tab_histogram)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.hist_method_var = tk.StringVar(value='CWT')
        ttk.Combobox(top, textvariable=self.hist_method_var,
                     values=['CWT', 'WFT'],
                     state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        self.hist_method_var.trace_add('write', lambda *a: self._update_histogram())
        self.hist_filter_shape_var = tk.BooleanVar(value=False)
        self.chk_inside = ttk.Checkbutton(top, text='Only windows in shapefile (all tabs)',
                                          variable=self.hist_filter_shape_var,
                                          command=self._redraw_maps, state=tk.DISABLED)
        self.chk_inside.pack(side=tk.LEFT, **PAD)
        self.lbl_hist_note = tk.Label(top, text='', bg=BG_PANEL,
                                      font=('Segoe UI', 8))
        self._queue_theme_widget(self.lbl_hist_note, 'BG_PANEL', None)
        self.lbl_hist_note.pack(side=tk.LEFT, padx=2)
        fig = Figure(figsize=(8, 8), dpi=100)
        self.hist_ax = fig.add_subplot(211)
        self.qq_ax = fig.add_subplot(212)
        self.hist_canvas = FigureCanvasTkAgg(fig, master=self.tab_histogram)
        self._fit_canvas_request(self.hist_canvas)
        self.hist_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.hist_canvas, self.tab_histogram).update()
        self.hist_ax.set_xlabel('Curie-Point Depth (km)')
        self.hist_ax.set_ylabel('Frequency')
        self.hist_ax.set_title('CPD Distribution Histogram')
        fig.subplots_adjust(left=0.12, right=0.95, top=0.94, bottom=0.10, hspace=0.50)
        bottom = ttk.Frame(self.tab_histogram)
        bottom.pack(fill=tk.X, **PAD)
        ttk.Label(bottom, text='Statistics:').pack(side=tk.LEFT, **PAD)
        cols = [('stat', 'Scope', 140), ('n', 'n', 50), ('mean', 'Mean', 60),
                ('median', 'Median', 60), ('std', 'Std', 60), ('iqr', 'IQR', 60),
                ('p10', 'P10', 55), ('p90', 'P90', 55), ('qs', 'Qs mean', 70)]
        self.hist_stats_tree = ttk.Treeview(bottom, columns=[c[0] for c in cols],
                                            height=4, show='headings')
        for key, txt, w in cols:
            self.hist_stats_tree.heading(key, text=txt)
            self.hist_stats_tree.column(key, width=w, anchor='center')
        self.hist_stats_tree.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), pady=3)
        ttk.Button(bottom, text='Stats CSV',
                   command=self._export_hist_stats_csv).pack(side=tk.RIGHT, padx=4, pady=3)

# -----------------------------------------------------------------------------
# FUNCTION: _update_histogram(self)
# PURPOSE: Update the Histogram tab with a frequency distribution of CPD values.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_histogram(self):
        """Update the Histogram tab with a frequency distribution of CPD values.

        Plots a histogram of Zb values with a Gaussian fit overlay
        and mean/median lines, plus a Q-Q plot and a statistics panel
        (overall row, and one row per loaded shapefile feature).
        """
        method = self.hist_method_var.get()
        if method not in self.results:
            self._populate_hist_stats(method, None, None, None, '')
            return
        r = self.results[method]
        zb = r['zb']
        ok = np.isfinite(zb) & (zb > 0)
        if not ok.any():
            self.hist_ax.clear()
            self.qq_ax.clear()
            self.lbl_hist_note.configure(text='No positive CPD windows')
            self.hist_canvas.draw()
            self._populate_hist_stats(method, zb, r.get('lonlat'), None, '')
            return
        # Optional shapefile filter: keep only windows whose centres lie
        # inside any feature of the loaded shapefile (e.g. NG_adm0.gmt).
        note = ''
        if self.hist_filter_shape_var.get():
            inside_mask = self._window_mask(r['lonlat'])
            if inside_mask is not None:
                inside_n = int(inside_mask.sum())
                note = f'{inside_n}/{len(r["lonlat"])} windows in shapefile'
                ok = ok & inside_mask
        if not ok.any():
            self.hist_ax.clear()
            self.qq_ax.clear()
            self.lbl_hist_note.configure(text=f'{note} ─ empty')
            self.hist_canvas.draw()
            self._populate_hist_stats(method, zb, r.get('lonlat'), ok, note)
            return
        zb_valid = zb[ok]
        self.lbl_hist_note.configure(text=note)
        mu, sigma = zb_valid.mean(), zb_valid.std()
        lo = max(0, mu - 4 * sigma)
        hi = mu + 4 * sigma
        bins = np.linspace(lo, hi, 25)
        color = '#2c7bb6'
        self.hist_ax.clear()
        self.hist_ax.hist(zb_valid, bins=bins, color=color, edgecolor='white',
                          alpha=0.85, linewidth=0.5)
        x = np.linspace(lo, hi, 200)
        bin_width = (hi - lo) / 25
        norm_scale = len(zb_valid) * bin_width
        self.hist_ax.plot(x, stats.norm.pdf(x, mu, sigma) * norm_scale, 'k-', linewidth=1.5, label='Normal fit')
        self.hist_ax.axvline(mu, color='black', linestyle='--', linewidth=1, alpha=0.7,
                             label=f'mean={mu:.1f} km')
        self.hist_ax.axvline(np.median(zb_valid), color='gray', linestyle=':', linewidth=1, alpha=0.7,
                             label=f'median={np.median(zb_valid):.1f} km')
        self.hist_ax.set_xlabel('CPD (km)')
        self.hist_ax.set_ylabel('Frequency')
        skew_val = stats.skew(zb_valid)
        sample = zb_valid if len(zb_valid) <= 5000 else np.random.choice(zb_valid, 5000, replace=False)
        sw_p = stats.shapiro(sample)[1]
        self.hist_ax.set_title(f'{method} CPD Distribution\n'
                               f'n={len(zb_valid)}, mean={mu:.1f} +/- {sigma:.1f} km, '
                               f'skew={skew_val:.3f}, SW p={sw_p:.4f}')
        self.hist_ax.legend(fontsize=8, loc='upper right')
        self.hist_ax.grid(True, alpha=0.3)
        # Q-Q plot
        self.qq_ax.clear()
        stats.probplot(zb_valid, dist="norm", plot=self.qq_ax)
        self.qq_ax.set_title(f'{method} Q-Q Plot', fontsize=11)
        self.qq_ax.grid(True, alpha=0.3)
        self.qq_ax.get_lines()[0].set_markerfacecolor(color)
        self.qq_ax.get_lines()[0].set_markeredgecolor(color)
        self.qq_ax.get_lines()[0].set_markersize(4)
        fig = self.hist_ax.get_figure()
        fig.subplots_adjust(left=0.12, right=0.95, top=0.94, bottom=0.08,
                            hspace=0.50)
        self.hist_canvas.draw()
        self._populate_hist_stats(method, zb, r.get('lonlat'), ok, note)

# -----------------------------------------------------------------------------
# FUNCTION: _qs_for(self, zb_arr)
# PURPOSE: Per-window surface heat flow Qs (mW/m^2) at the given CPD values.
# PARAMETERS: self, zb_arr
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _qs_for(self, zb_arr):
        """Per-window surface heat flow Qs (mW/m^2) at the given CPD values.

        Evaluates the manuscript geotherm (Eq. 12) at each Zb using the
        current heat-flow model parameters (Table 3). Returns None if Zb
        is empty/given as None.
        """
        if zb_arr is None or not len(zb_arr):
            return None
        Ts = self.params['mg_Ts'].get()
        Tc = self.params['mg_Tc'].get()
        A = self.params['mg_A'].get()
        D = self.params['mg_D'].get()
        k = self.params['mg_k'].get()
        out = []
        for z in zb_arr:
            try:
                out.append(sensitivity_heatflow(z, Ts, Tc, A, D, k, Zc=0.0)['reference'])
            except Exception:
                out.append(np.nan)
        return np.asarray(out, float)

# -----------------------------------------------------------------------------
# FUNCTION: _populate_hist_stats(self, method, zb, lonlat, ok, note)
# PURPOSE: Fill the Histogram statistics panel.
# PARAMETERS: self, method, zb, lonlat, ok, note
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _populate_hist_stats(self, method, zb, lonlat, ok, note):
        """Fill the Histogram statistics panel.

        Always writes an 'Overall' row for the set used in the histogram.
        When a shapefile is loaded, an extra row per feature (windows whose
        centre lies inside that feature) is added, so statistics can be read
        for individual areas of a multi-polygon shapefile.
        """
        tree = self.hist_stats_tree
        tree.delete(*tree.get_children())
        details = {'method': method, 'filter': note, 'rows': []}

# -----------------------------------------------------------------------------
# FUNCTION: _add_row(scope, vals)
# PURPOSE: Internal implementation function: _add_row.
# PARAMETERS: scope, vals
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _add_row(scope, vals):
            s = summarise_values(vals)
            qs = self._qs_for(vals)
            qs_mean = f'{np.nanmean(qs):.3f}' if (qs is not None and np.isfinite(qs).any()) else '─'
            details['rows'].append({'scope': scope, **s, 'qs_mean': qs_mean})
            tree.insert('', 'end', values=(scope, s['n'], fmt_num(s['mean']),
                                           fmt_num(s['median']), fmt_num(s['std']),
                                           fmt_num(s['iqr']), fmt_num(s['p10']),
                                           fmt_num(s['p90']), qs_mean))

        if zb is not None and ok is not None and np.asarray(ok).any():
            _add_row('Overall' + (' (shapefile)' if note else ''), zb[ok])
            base = np.isfinite(zb) & (zb > 0)
            if self.shapes and lonlat is not None and len(lonlat) == len(zb):
                try:
                    from matplotlib.path import Path
                    for fi, shp in enumerate(self.shapes):
                        pts = getattr(shp, 'points', None)
                        if not pts or len(pts) < 3:
                            continue
                        pth = Path(np.asarray(pts, float))
                        m = pth.contains_points(np.asarray(lonlat, float))
                        mm = base & m
                        if not mm.any():
                            continue
                        _add_row(f'Feature {fi + 1}', zb[mm])
                except Exception:
                    pass
        self._hist_stats = details

# -----------------------------------------------------------------------------
# FUNCTION: _export_hist_stats_csv(self)
# PURPOSE: Export the Histogram statistics panel to CSV.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_hist_stats_csv(self):
        """Export the Histogram statistics panel to CSV."""
        if getattr(self, '_hist_stats', None) is None:
            self._update_histogram()
        d = getattr(self, '_hist_stats', None)
        if not d or not d['rows']:
            messagebox.showwarning('Stats CSV', 'No statistics to export yet.')
            return
        path = filedialog.asksaveasfilename(
            title='Export Histogram Statistics',
            initialfile=f'hist_stats_{d["method"]}.csv',
            defaultextension='.csv',
            filetypes=[('CSV', '*.csv'), ('All', '*.*')])
        if not path:
            return
        cols = ['scope', 'n', 'mean', 'median', 'std', 'iqr', 'p10', 'p90', 'qs_mean']
        try:
            with open(path, 'w', newline='') as fh:
                w = csv.DictWriter(fh, fieldnames=cols)
                w.writeheader()
                for row in d['rows']:
                    w.writerow(row)
            self.log(f'Exported histogram statistics to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _export_histogram(self)
# PURPOSE: Export the histogram plot to PNG or PDF.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_histogram(self):
        """Export the histogram plot to PNG or PDF."""
        method = self.hist_method_var.get()
        path = filedialog.asksaveasfilename(
            title='Export Histogram',
            initialfile=f'{self._export_stem(method)}_histogram_qq.png',
            defaultextension='.png',
            filetypes=[('PNG', '*.png'), ('PDF', '*.pdf'), ('All', '*.*')])
        if not path:
            return
        try:
            self.hist_canvas.figure.savefig(path, dpi=150, bbox_inches='tight')
            self.log(f'Exported histogram to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _build_sensitivity_tab(self)
# PURPOSE: Build the 'Qs Sensitivity Analysis' tab (heat-flow parameter sensitivity).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_sensitivity_tab(self):
        """Build the 'Qs Sensitivity Analysis' tab (heat-flow parameter sensitivity).

        Shows the one-at-a-time sensitivity of the surface heat flow Qs
        (Eq. 12 / geotherm) to the model parameters of Table 3 of the
        manuscript, evaluated at a representative CPD (default: the mean
        Zb of the selected method's results, or 35 km if none exist).
        """
        top = ttk.Frame(self.tab_sensitivity)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.sens_method_var = tk.StringVar(value='CWT')
        ttk.Combobox(top, textvariable=self.sens_method_var,
                     values=['CWT', 'WFT'],
                     state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        self.sens_method_var.trace_add('write', lambda *a: self._update_sensitivity())
        ttk.Label(top, text='Zb (km, 0 = median):').pack(side=tk.LEFT, **PAD)
        self.sens_zb_var = tk.DoubleVar(value=0.0)
        ttk.Entry(top, textvariable=self.sens_zb_var, width=7).pack(side=tk.LEFT, **PAD)
        self.sens_zb_var.trace_add('write', lambda *a: self._update_sensitivity())
        self.lbl_sens_note = ttk.Label(top, text='', foreground=TEXT_MUTED)
        self.lbl_sens_note.pack(side=tk.LEFT, padx=2)
        self._queue_theme_widget(self.lbl_sens_note, None, 'TEXT_MUTED')
        fig = Figure(figsize=(8, 8), dpi=100)
        self.sens_ax = fig.add_subplot(111)
        self.sens_canvas = FigureCanvasTkAgg(fig, master=self.tab_sensitivity)
        self._fit_canvas_request(self.sens_canvas)
        self.sens_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.sens_canvas, self.tab_sensitivity).update()
        self.sens_ax.set_xlabel('Change in Qs (%)')
        self.sens_ax.set_title('Heat-Flow Parameter Sensitivity (one-at-a-time)')
        fig.subplots_adjust(left=0.30, right=0.95, top=0.92, bottom=0.10)
        bottom = ttk.Frame(self.tab_sensitivity)
        bottom.pack(fill=tk.X, **PAD)
        ttk.Button(bottom, text='Export CSV + PNG',
                   command=self._export_sensitivity).pack(side=tk.RIGHT, padx=4, pady=2)

# -----------------------------------------------------------------------------
# FUNCTION: _update_sensitivity(self)
# PURPOSE: Draw the sensitivity bar chart for the current method/Zb selection.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_sensitivity(self):
        """Draw the sensitivity bar chart for the current method/Zb selection."""
        zb = self.sens_zb_var.get()
        if not np.isfinite(zb) or zb <= 0:
            # Zb <= 0 sentinel -> use the selected method's median CPD (or 35 km)
            zb = self._median_zb(self.sens_method_var.get()) or 35.0
        Ts = self.params['mg_Ts'].get()
        Tc = self.params['mg_Tc'].get()
        A = self.params['mg_A'].get()
        D = self.params['mg_D'].get()
        k = self.params['mg_k'].get()
        # Evaluate at ground level (Zc=0): the Zb in the results is already
        # altitude-corrected, and the manuscript evaluates Eq. 12 at Zb
        # ground-level (~=57 mW/m^2 at Zb = 35 km).
        res = sensitivity_heatflow(zb, Ts, Tc, A, D, k, Zc=0.0)
        ref = res['reference']
        order = res['sensitivity_order']

        # --- Horizontal bar chart: relative change (+/-) per parameter ---
        names = []
        labels = []
        width = []
        colors = []
        ranked = sorted(res['results'], key=lambda d: order.index(d['param']))
        for d in ranked:
            names.append(d['param'])
            labels.append(f"{d['minus']:g} \u2192 {d['plus']:g}")
            width.append(d['rel_plus'])
            colors.append('#d62728' if d['rel_plus'] > 0 else '#1f77b4')
        ax = self.sens_ax
        ax.clear()
        y = np.arange(len(names))
        ax.barh(y, width, color=colors, alpha=0.85, height=0.55)
        ax.set_yticks(y)
        ax.set_yticklabels([f"{n} ({l})" for n, l in zip(names, labels)], fontsize=9)
        ax.axvline(0, color='black', linewidth=0.8)
        ax.set_xlabel('Change in Qs (%)')
        ax.set_title(f'Heat-Flow Parameter Sensitivity (one-at-a-time)\n'
                     f'Zb = {zb:.1f} km, Qs(ref) = {ref:.1f} mW m\u207b\u00b2')
        ax.grid(True, axis='x', alpha=0.3)
        # Summary text box
        lines = [f'{n+1}. {d["param"]}: {max(abs(d["rel_minus"]), abs(d["rel_plus"])):.1f}% '
                 f'({d["minus"]:g}\u2192{d["plus"]:g})'
                 for n, d in enumerate(ranked)]
        ax.text(0.98, 0.98, '\n'.join(lines), transform=ax.transAxes, fontsize=8,
                va='top', ha='right',
                bbox=dict(boxstyle='round,pad=0.4', facecolor='wheat', alpha=0.6))
        fig = self.sens_ax.get_figure()
        fig.subplots_adjust(left=0.30, right=0.95, top=0.86, bottom=0.10)
        self.sens_canvas.draw()
        self.lbl_sens_note.configure(text=f'Qs(ref)={ref:.1f} mW m\u207b\u00b2 '
                                          f'@ Zb={zb:.1f} km; order: ' + ', '.join(order))

# -----------------------------------------------------------------------------
# FUNCTION: _export_sensitivity(self)
# PURPOSE: Export the sensitivity chart and a CSV of the sensitivity values.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_sensitivity(self):
        """Export the sensitivity chart and a CSV of the sensitivity values."""
        path = filedialog.asksaveasfilename(
            title='Export Sensitivity', initialfile=f'{self._export_stem(self.sens_method_var.get())}_Sen_Qs.csv',
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        zb = self.sens_zb_var.get()
        method = self.sens_method_var.get()
        if not zb > 0:
            zb = self._median_zb(method) or 35.0
        try:
            Ts = self.params['mg_Ts'].get(); Tc = self.params['mg_Tc'].get()
            A = self.params['mg_A'].get(); D = self.params['mg_D'].get()
            k = self.params['mg_k'].get()
            res = sensitivity_heatflow(zb, Ts, Tc, A, D, k, Zc=0.0)
            csv_path = path
            png_path = path.rsplit('.', 1)[0] + '.png'
            self.sens_canvas.figure.savefig(png_path, dpi=150, bbox_inches='tight')
            with open(csv_path, 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['param', 'base', 'minus', 'plus',
                            'dqs_minus_mW_per_m2', 'dqs_plus_mW_per_m2',
                            'rel_minus_pct', 'rel_plus_pct'])
                for d in res['results']:
                    w.writerow([d['param'], d['base'], d['minus'], d['plus'],
                                f"{d['dqs_minus']:.4f}", f"{d['dqs_plus']:.4f}",
                                f"{d['rel_minus']:.4f}", f"{d['rel_plus']:.4f}"])
            self.log(f'Exported sensitivity chart and CSV to {path}')
            messagebox.showinfo('Done', f'Sensitivity results saved to:\n{png_path}\n{csv_path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _select_sensitivity(self, tab)
# PURPOSE: Open the 'Sensitivities' container tab and switch to the given sub-tab.
# PARAMETERS: self, tab
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _select_sensitivity(self, tab):
        """Open the 'Sensitivities' container tab and switch to the given sub-tab."""
        self.notebook.select(self.tab_sensitivities)
        self.sens_notebook.select(tab)

# -----------------------------------------------------------------------------
# FUNCTION: _run_sensitivity(self)
# PURPOSE: Run the heat-flow sensitivity analysis and display the Qs Sensitivity Analysis tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R4]-[R6], [R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_sensitivity(self):
        """Run the heat-flow sensitivity analysis and display the Qs Sensitivity Analysis tab."""
        self._update_sensitivity()
        self._select_sensitivity(self.tab_sensitivity)

# -----------------------------------------------------------------------------
# FUNCTION: _build_beta_sensitivity_tab(self)
# PURPOSE: Build the 'β Sensitivity' tab (depth field vs fractal exponent).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_beta_sensitivity_tab(self):
        """Build the 'β Sensitivity' tab (depth field vs fractal exponent).

        Recomputes the window-by-window CPD for a range of fractal exponents
        β on the spectra stored by the last WFT/CWT run (no re-transform),
        and plots the mean/median CPD together with their change relative to
        a reference β, mirroring Fig. 13 of the manuscript.
        """
        top = ttk.Frame(self.tab_beta_sens)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.beta_sens_method_var = tk.StringVar(value='BOTH')
        ttk.Combobox(top, textvariable=self.beta_sens_method_var,
                     values=['BOTH', 'WFT', 'CWT'],
                     state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        self.beta_sens_method_var.trace_add('write',
                                            lambda *a: self._update_beta_sensitivity())
        ttk.Label(top, text='\u03b2 min:').pack(side=tk.LEFT, **PAD)
        self.beta_sens_min_var = tk.DoubleVar(value=1.5)
        ttk.Entry(top, textvariable=self.beta_sens_min_var, width=5).pack(side=tk.LEFT, **PAD)
        ttk.Label(top, text='max:').pack(side=tk.LEFT, **PAD)
        self.beta_sens_max_var = tk.DoubleVar(value=4.5)
        ttk.Entry(top, textvariable=self.beta_sens_max_var, width=5).pack(side=tk.LEFT, **PAD)
        ttk.Label(top, text='step:').pack(side=tk.LEFT, **PAD)
        self.beta_sens_step_var = tk.DoubleVar(value=0.25)
        ttk.Entry(top, textvariable=self.beta_sens_step_var, width=5).pack(side=tk.LEFT, **PAD)
        ttk.Label(top, text='ref \u03b2:').pack(side=tk.LEFT, **PAD)
        self.beta_sens_ref_var = tk.DoubleVar(value=3.0)
        ttk.Entry(top, textvariable=self.beta_sens_ref_var, width=5).pack(side=tk.LEFT, **PAD)

        self.btn_beta_run = ttk.Button(top, text='Run \u03b2 Sweep',
                                       command=self._run_beta_sensitivity)
        self.btn_beta_run.pack(side=tk.LEFT, padx=4)

        fig = Figure(figsize=(8, 9), dpi=100)
        self.beta_sens_ax_abs = fig.add_subplot(211)
        self.beta_sens_ax_rel = fig.add_subplot(212)
        self.beta_sens_canvas = FigureCanvasTkAgg(fig, master=self.tab_beta_sens)
        self._fit_canvas_request(self.beta_sens_canvas)
        self.beta_sens_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.beta_sens_canvas, self.tab_beta_sens).update()
        fig.subplots_adjust(hspace=0.45, left=0.16, right=0.96, top=0.93, bottom=0.08)

        actb = ttk.Frame(self.tab_beta_sens)
        actb.pack(fill=tk.X, **PAD)
        ttk.Button(actb, text='Export CSV + PNG',
                   command=self._export_beta_sensitivity).pack(side=tk.RIGHT, padx=4, pady=2)

        bottom = ttk.Frame(self.tab_beta_sens)
        bottom.pack(fill=tk.X, **PAD)
        cols = ('beta', 'w_mean', 'w_med', 'c_mean', 'c_med')
        self.beta_sens_tree = ttk.Treeview(bottom, columns=cols, height=5, show='headings')
        headers = ('\u03b2', 'WFT mean', 'WFT median', 'CWT mean', 'CWT median')
        for col, txt, w in zip(cols, headers, (50, 85, 85, 85, 85)):
            self.beta_sens_tree.heading(col, text=txt)
            self.beta_sens_tree.column(col, width=w, anchor='center')
        self.beta_sens_tree.pack(fill=tk.X, padx=4, pady=2)

        self.lbl_beta_sens_note = ttk.Label(self.tab_beta_sens, text='',
                                            foreground=TEXT_MUTED)
        self.lbl_beta_sens_note.pack(anchor=tk.W, padx=6, pady=2)
        self._queue_theme_widget(self.lbl_beta_sens_note, None, 'TEXT_MUTED')
        self._update_beta_sensitivity()

# -----------------------------------------------------------------------------
# FUNCTION: _placeholder_ax(self, ax, msg)
# PURPOSE: Internal implementation function: _placeholder_ax.
# PARAMETERS: self, ax, msg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _placeholder_ax(self, ax, msg):
        ax.text(0.5, 0.5, msg, transform=ax.transAxes, ha='center', va='center',
                fontsize=11)
        ax.set_xticks([])
        ax.set_yticks([])

# -----------------------------------------------------------------------------
# FUNCTION: _beta_sweep_worker(self, betas, ref_beta, methods)
# PURPOSE: Compute per-beta mean/median window CPD (background thread).
# PARAMETERS: self, betas, ref_beta, methods
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _beta_sweep_worker(self, betas, ref_beta, methods, inside_only=False):
        """Compute per-beta mean/median window CPD (background thread)."""
        idx_ref = int(np.argmin(np.abs(np.asarray(betas, dtype=float) - ref_beta)))
        out = {'betas': [float(b) for b in betas], 'ref_beta': float(ref_beta)}
        for meth in methods:
            r = self.results.get(meth)
            if r is None:
                out[meth] = None
                continue
            spec, coords = r['spectra'], r['coords']
            lines = r['lines']
            altitude = self.params['altitude'].get()
            zt_km, zt_kx = r['zt_kmin'], r['zt_kmax']
            z0_km, z0_kx = r['z0_kmin'], r['z0_kmax']
            means, meds = [], []
            n_ref = 0
            for i, bv in enumerate(betas):
                try:
                    _, _, _, _, zb_arr, *_ = calc_depth_from_spectra(
                        spec, coords, bv, lines, zt_km, zt_kx, z0_km, z0_kx, altitude)
                    if inside_only:
                        zb_arr = zb_arr[self._windows_inside_shapefile(r['lonlat'])]
                    zb_ok = zb_arr[zb_arr > 0]
                    means.append(float(zb_ok.mean()) if len(zb_ok) else float('nan'))
                    meds.append(float(np.median(zb_ok)) if len(zb_ok) else float('nan'))
                    if i == idx_ref:
                        n_ref = int(len(zb_ok))
                except Exception:
                    means.append(float('nan'))
                    meds.append(float('nan'))
            out[meth] = {'mean': means, 'median': meds, 'n': n_ref}
        return out

# -----------------------------------------------------------------------------
# FUNCTION: _run_beta_sensitivity(self)
# PURPOSE: Run the fractal-exponent sweep and show the β Sensitivity tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_beta_sensitivity(self):
        """Run the fractal-exponent sweep and show the β Sensitivity tab."""
        bmin = self.beta_sens_min_var.get()
        bmax = self.beta_sens_max_var.get()
        bst = self.beta_sens_step_var.get()
        refb = self.beta_sens_ref_var.get()
        if not (np.isfinite(bmin) and np.isfinite(bmax)
                and np.isfinite(bst) and bst > 0):
            messagebox.showerror('Error', 'Enter valid \u03b2 min/max/step values.')
            return
        if bmax <= bmin:
            messagebox.showerror('Error', '\u03b2 max must be greater than \u03b2 min.')
            return
        betas = np.arange(bmin, bmax + bst / 2.0, bst)
        if len(betas) < 2:
            messagebox.showerror('Error', '\u03b2 range yields fewer than 2 values.')
            return
        meth_s = self.beta_sens_method_var.get()
        methods = ['WFT', 'CWT'] if meth_s == 'BOTH' else [meth_s]
        if not any(self.results.get(m) is not None for m in methods):
            messagebox.showinfo('Beta Sensitivity',
                                'Run the WFT/CWT pipeline first to generate window spectra.')
            self._select_sensitivity(self.tab_beta_sens)
            return
        self.btn_beta_run.configure(state='disabled')
        self.lbl_beta_sens_note.configure(text='Computing \u03b2 sweep...')
        self._select_sensitivity(self.tab_beta_sens)

# -----------------------------------------------------------------------------
# FUNCTION: _work()
# PURPOSE: Internal implementation function: _work.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _work():
            out = self._beta_sweep_worker(betas, refb, methods)
            self.root.after(0, self._on_beta_sweep_done, out)

        threading.Thread(target=_work, daemon=True).start()

# -----------------------------------------------------------------------------
# FUNCTION: _on_beta_sweep_done(self, data)
# PURPOSE: Internal implementation function: _on_beta_sweep_done.
# PARAMETERS: self, data
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_beta_sweep_done(self, data):
        self.btn_beta_run.configure(state='normal')
        self._beta_sweep_data = data
        parts = []
        for meth in ('WFT', 'CWT'):
            d = data.get(meth)
            if d is not None:
                parts.append(f'{meth}: {d["n"]} windows')
        self.lbl_beta_sens_note.configure(
            text=' | '.join(parts) + f' | ref \u03b2 = {data["ref_beta"]:.2f}')
        self._update_beta_sensitivity()

# -----------------------------------------------------------------------------
# FUNCTION: _update_beta_sensitivity(self)
# PURPOSE: Redraw the beta-sensitivity plots and results table.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_beta_sensitivity(self):
        """Redraw the beta-sensitivity plots and results table."""
        data = getattr(self, '_beta_sweep_data', None)
        refb = self.beta_sens_ref_var.get()
        for ax in (self.beta_sens_ax_abs, self.beta_sens_ax_rel):
            ax.clear()
            ax.axis('on')
        if data is None:
            self._placeholder_ax(
                self.beta_sens_ax_abs,
                'Run \u03b2 sweep\n(requires WFT/CWT results \u2014 run the pipeline first)')
            self._placeholder_ax(self.beta_sens_ax_rel, '')
            self.beta_sens_canvas.draw()
            return
        betas = np.array(data['betas'], dtype=float)
        idx_ref = int(np.argmin(np.abs(betas - refb)))
        ref_b = float(betas[idx_ref])
        for meth, color, mk in (('WFT', '#1f77b4', 'o'), ('CWT', '#d62728', 's')):
            d = data.get(meth)
            if d is None:
                continue
            mean = np.array(d['mean'], dtype=float)
            med = np.array(d['median'], dtype=float)
            self.beta_sens_ax_abs.plot(betas, mean, f'{mk}-', color=color,
                                       label=f'{meth} mean')
            self.beta_sens_ax_abs.plot(betas, med, f'{mk}--', color=color,
                                       label=f'{meth} median', alpha=0.6)
            self.beta_sens_ax_rel.plot(betas, mean - mean[idx_ref], f'{mk}-',
                                       color=color, label=f'{meth} mean')
            self.beta_sens_ax_rel.plot(betas, med - med[idx_ref], f'{mk}--',
                                       color=color, label=f'{meth} median', alpha=0.6)
        self.beta_sens_ax_abs.set_title(
            'Mean and median CPD vs fractal exponent \u03b2', fontsize=9)
        self.beta_sens_ax_abs.set_ylabel('CPD (km)')
        self.beta_sens_ax_abs.set_xlabel('Fractal exponent \u03b2')
        self.beta_sens_ax_abs.axvline(ref_b, color='k', ls=':', lw=1.2)
        self.beta_sens_ax_abs.grid(alpha=0.3)
        self.beta_sens_ax_abs.legend(framealpha=0.9, fontsize=8)
        self.beta_sens_ax_rel.set_title(
            'Change in mean and median CPD with fractal exponent \u03b2', fontsize=9)
        self.beta_sens_ax_rel.set_ylabel(f'\u0394CPD relative to \u03b2 = {ref_b:.2f} (km)')
        self.beta_sens_ax_rel.set_xlabel('Fractal exponent \u03b2')
        self.beta_sens_ax_rel.axhline(0, color='k', ls='-', lw=1.0)
        self.beta_sens_ax_rel.axvline(ref_b, color='k', ls=':', lw=1.2)
        self.beta_sens_ax_rel.grid(alpha=0.3)
        self.beta_sens_ax_rel.legend(framealpha=0.9, fontsize=8)
        self.beta_sens_canvas.figure.subplots_adjust(hspace=0.45, left=0.16,
                                                     right=0.96, top=0.93, bottom=0.08)
        self.beta_sens_canvas.draw()

        self.beta_sens_tree.delete(*self.beta_sens_tree.get_children())
        for i, bv in enumerate(betas):
            vals = [f'{bv:.2f}']
            for meth in ('WFT', 'CWT'):
                d = data.get(meth)
                if d is None:
                    vals += ['-', '-']
                else:
                    vals += [f'{d["mean"][i]:.1f}', f'{d["median"][i]:.1f}']
            tags = ('ref',) if i == idx_ref else ()
            self.beta_sens_tree.insert('', 'end', values=tuple(vals), tags=tags)
        self.beta_sens_tree.tag_configure('ref', background='#fff3b0')

# -----------------------------------------------------------------------------
# FUNCTION: _export_beta_sensitivity(self)
# PURPOSE: Export the beta-sensitivity chart (PNG) and the sweep table (CSV).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_beta_sensitivity(self):
        """Export the beta-sweep chart (PNG) and table (CSV), one pair per method."""
        data = getattr(self, '_beta_sweep_data', None)
        if data is None:
            messagebox.showinfo('Export', 'Run the \u03b2 sweep first.')
            return
        folder = filedialog.askdirectory(title='Folder for \u03b2 sensitivity files')
        if not folder:
            return
        try:
            saved = []
            for meth in ('CWT', 'WFT'):
                if data.get(meth) is None:
                    continue
                base = os.path.join(folder, f'{self._export_stem(meth)}_Sen_B')
                self._write_beta_csv(meth, data, base + '.csv')
                self.beta_sens_canvas.figure.savefig(base + '.png', dpi=150, bbox_inches='tight')
                saved += [base + '.csv', base + '.png']
            self.log('Exported: ' + ', '.join(saved))
            messagebox.showinfo('Done', 'Saved:\n' + '\n'.join(saved))
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

    # ----------------------------------------------------------------
    # β Stability: per-window CPD difference between two β values
    # ----------------------------------------------------------------

# -----------------------------------------------------------------------------
# FUNCTION: _build_beta_stability_tab(self)
# PURPOSE: Build the 'β Stability' sub-tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_beta_stability_tab(self):
        """Build the 'β Stability' sub-tab.

        Compares window-by-window CPD at two β values and shows which
        spatial anomalies persist under the exponent change.
        Mirrors the manuscript's Fig. 7/8 β-comparison discussion.
        """
        top = ttk.Frame(self.tab_beta_stability)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.beta_stab_method_var = tk.StringVar(value='BOTH')
        ttk.Combobox(top, textvariable=self.beta_stab_method_var,
                     values=['BOTH', 'WFT', 'CWT'],
                     state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        ttk.Label(top, text='\u03b2A:').pack(side=tk.LEFT, padx=(10, 0))
        self.beta_stab_bA_var = tk.DoubleVar(value=3.0)
        ttk.Entry(top, textvariable=self.beta_stab_bA_var, width=5).pack(side=tk.LEFT, padx=(2, 0))
        ttk.Label(top, text='\u03b2B:').pack(side=tk.LEFT, padx=(10, 0))
        self.beta_stab_bB_var = tk.DoubleVar(value=4.0)
        ttk.Entry(top, textvariable=self.beta_stab_bB_var, width=5).pack(side=tk.LEFT, padx=(2, 0))
        self.btn_beta_stab_run = ttk.Button(top, text='Run Stability Test',
                                            command=self._run_beta_stability)
        self.btn_beta_stab_run.pack(side=tk.LEFT, padx=6)
        self.lbl_beta_stab_note = ttk.Label(top, text='', foreground=TEXT_MUTED)
        self.lbl_beta_stab_note.pack(side=tk.LEFT, padx=2)
        self._queue_theme_widget(self.lbl_beta_stab_note, None, 'TEXT_MUTED')

        fig = Figure(figsize=(10.6, 6.0), dpi=100)
        self.beta_stab_map_ax = fig.add_subplot(221)
        self.beta_stab_hist_ax = fig.add_subplot(222)
        self.beta_stab_scatter_ax = fig.add_subplot(212)
        self.beta_stab_canvas = FigureCanvasTkAgg(fig, master=self.tab_beta_stability)
        self._fit_canvas_request(self.beta_stab_canvas)
        self.beta_stab_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.beta_stab_canvas, self.tab_beta_stability).update()
        fig.subplots_adjust(left=0.08, right=0.95, top=0.93, bottom=0.08,
                            hspace=0.42, wspace=0.35)

        bottom = ttk.Frame(self.tab_beta_stability)
        bottom.pack(fill=tk.X, **PAD)
        cols = [('stat', 'Metric', 140), ('n', 'n', 55), ('w_mean', 'WFT mean', 80),
                ('w_med', 'WFT median', 80), ('c_mean', 'CWT mean', 80),
                ('c_med', 'CWT median', 80)]
        self.beta_stab_tree = ttk.Treeview(bottom, columns=[c[0] for c in cols],
                                           height=4, show='headings')
        for key, txt, w in cols:
            self.beta_stab_tree.heading(key, text=txt)
            self.beta_stab_tree.column(key, width=w, anchor='center')
        self.beta_stab_tree.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), pady=3)
        ttk.Button(bottom, text='Export CSV + PNG',
                   command=self._export_beta_stability).pack(side=tk.RIGHT, padx=4, pady=3)
        self._update_beta_stability()

# -----------------------------------------------------------------------------
# FUNCTION: _run_beta_stability(self)
# PURPOSE: Start the β-stability comparison in a background thread.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_beta_stability(self):
        """Start the β-stability comparison in a background thread."""
        meth_s = self.beta_stab_method_var.get()
        methods = ['WFT', 'CWT'] if meth_s == 'BOTH' else [meth_s]
        if not any(self.results.get(m) is not None for m in methods):
            messagebox.showinfo('Beta Stability',
                                'Run the WFT/CWT pipeline first to generate spectra.')
            self._select_sensitivity(self.tab_beta_stability)
            return
        self.btn_beta_stab_run.configure(state='disabled')
        self.lbl_beta_stab_note.configure(text='Computing β-stability...')
        self._select_sensitivity(self.tab_beta_stability)
        bA = self.beta_stab_bA_var.get()
        bB = self.beta_stab_bB_var.get()
        if not (np.isfinite(bA) and np.isfinite(bB)):
            messagebox.showerror('Error', 'Enter valid \u03b2A and \u03b2B values.')
            self.btn_beta_stab_run.configure(state='normal')
            return
        threading.Thread(target=lambda: self._beta_stability_worker(bA, bB, methods),
                         daemon=True).start()

# -----------------------------------------------------------------------------
# FUNCTION: _beta_stability_worker(self, bA, bB, methods)
# PURPOSE: Compute per-window CPD at two β values (background thread).
# PARAMETERS: self, bA, bB, methods
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _beta_stability_worker(self, bA, bB, methods):
        """Compute per-window CPD at two β values (background thread)."""
        altitude = self.params['altitude'].get()
        out = {'bA': bA, 'bB': bB, 'methods': methods}
        for meth in methods:
            r = self.results.get(meth)
            if r is None:
                out[meth] = None
                continue
            spec, coords, lines = r['spectra'], r['coords'], r['lines']
            zt_km, zt_kx = r['zt_kmin'], r['zt_kmax']
            z0_km, z0_kx = r['z0_kmin'], r['z0_kmax']
            try:
                _, _, _, _, zbA, *_ = calc_depth_from_spectra(
                    spec, coords, bA, lines, zt_km, zt_kx, z0_km, z0_kx, altitude)
                _, _, _, _, zbB, *_ = calc_depth_from_spectra(
                    spec, coords, bB, lines, zt_km, zt_kx, z0_km, z0_kx, altitude)
                out[meth] = {'zbA': zbA, 'zbB': zbB, 'lonlat': r['lonlat'],
                             'n_total': len(zbA)}
            except Exception as e:
                out[meth] = None
        self.root.after(0, self._on_beta_stability_done, out)

# -----------------------------------------------------------------------------
# FUNCTION: _on_beta_stability_done(self, data)
# PURPOSE: Internal implementation function: _on_beta_stability_done.
# PARAMETERS: self, data
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_beta_stability_done(self, data):
        self.btn_beta_stab_run.configure(state='normal')
        self._beta_stab_data = data
        parts = []
        for meth in ('WFT', 'CWT'):
            d = data.get(meth)
            if d is not None:
                parts.append(f'{meth}: {d["n_total"]} windows')
        self.lbl_beta_stab_note.configure(
            text=f'{data["bA"]:.2f}\u2192{data["bB"]:.2f}  |  ' + ' | '.join(parts))
        self._update_beta_stability()

# -----------------------------------------------------------------------------
# FUNCTION: _update_beta_stability(self)
# PURPOSE: Draw the β-stability map, histogram and scatter plot.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_beta_stability(self):
        """Draw the β-stability map, histogram and scatter plot."""
        data = getattr(self, '_beta_stab_data', None)
        bA = getattr(self, 'beta_stab_bA_var', tk.DoubleVar(value=3.0)).get()
        bB = getattr(self, 'beta_stab_bB_var', tk.DoubleVar(value=4.0)).get()
        fig = self.beta_stab_canvas.figure
        fig.clf()
        self.beta_stab_map_ax = fig.add_subplot(221)
        self.beta_stab_hist_ax = fig.add_subplot(222)
        self.beta_stab_scatter_ax = fig.add_subplot(212)
        fig.subplots_adjust(left=0.08, right=0.95, top=0.93, bottom=0.08,
                            hspace=0.42, wspace=0.35)

        self.beta_stab_tree.delete(*self.beta_stab_tree.get_children())

        if data is None:
            for ax in (self.beta_stab_map_ax, self.beta_stab_hist_ax,
                       self.beta_stab_scatter_ax):
                ax.text(0.5, 0.5,
                        f'Run \u03b2 stability test\n(\u03b2A={bA:.2f}, \u03b2B={bB:.2f})',
                        ha='center', va='center', transform=ax.transAxes, fontsize=10)
                ax.set_xticks([])
                ax.set_yticks([])
            self.beta_stab_canvas.draw()
            return

        # --- Per-method results ---
        for meth, color in [('WFT', '#1f77b4'), ('CWT', '#d62728')]:
            d = data.get(meth)
            if d is None:
                continue
            zbA, zbB = d['zbA'], d['zbB']
            lonlat = d['lonlat']
            ok = (zbA > 0) & (zbB > 0)
            delta = zbB[ok] - zbA[ok]
            n_ok = int(ok.sum())

            # Map: ΔCPD coloured scatter
            mx = max(float(np.max(np.abs(delta))), 1.0)
            sc = self.beta_stab_map_ax.scatter(
                lonlat[ok, 0], lonlat[ok, 1], c=delta, s=12,
                cmap='RdBu_r', vmin=-mx, vmax=mx, edgecolors='none',
                alpha=0.8, label=meth)
            self._plot_shapes(self.beta_stab_map_ax)
            self.beta_stab_map_ax.set_xlabel('Lon')
            self.beta_stab_map_ax.set_ylabel('Lat')
            self.beta_stab_map_ax.set_aspect('equal')
            self.beta_stab_map_ax.set_title(
                f'\u0394CPD (\u03b2B\u2212\u03b2A) {meth}, n={n_ok}')

            # Histogram
            nb = max(8, int(np.sqrt(len(delta))))
            self.beta_stab_hist_ax.hist(delta, bins=nb, color=color,
                                        edgecolor='white', alpha=0.6,
                                        label=f'{meth} ({n_ok})')
            self.beta_stab_hist_ax.axvline(0, color='k', lw=1.2)
            self.beta_stab_hist_ax.axvline(delta.mean(), color=color, ls='--', lw=1.2,
                                           label=f'{meth} mean={delta.mean():+.2f}')
            self.beta_stab_hist_ax.set_xlabel('\u0394CPD (km)')
            self.beta_stab_hist_ax.set_ylabel('Frequency')
            self.beta_stab_hist_ax.legend(fontsize=7, framealpha=0.9)

            # Scatter: Zb at βA vs Zb at βB
            self.beta_stab_scatter_ax.scatter(zbA[ok], zbB[ok], s=8,
                                              color=color, alpha=0.5, label=meth)
            lim = [0, max(zbA[ok].max(), zbB[ok].max()) * 1.05]
            self.beta_stab_scatter_ax.plot(lim, lim, 'k--', lw=1, alpha=0.5,
                                          label='1:1 line')
            self.beta_stab_scatter_ax.set_xlim(lim)
            self.beta_stab_scatter_ax.set_ylim(lim)
            self.beta_stab_scatter_ax.set_xlabel(f'CPD at \u03b2A={bA:.2f} (km)')
            self.beta_stab_scatter_ax.set_ylabel(f'CPD at \u03b2B={bB:.2f} (km)')
            self.beta_stab_scatter_ax.set_aspect('equal')
            self.beta_stab_scatter_ax.legend(fontsize=7, framealpha=0.9)

            # Stats tree row
            rmse = float(np.sqrt(np.mean(delta ** 2)))
            self.beta_stab_tree.insert('', 'end', values=(
                f'{meth} \u0394CPD', n_ok,
                f'{delta.mean():.3f}', f'{np.median(delta):.3f}', '', ''))
            self.beta_stab_tree.insert('', 'end', values=(
                f'{meth} RMSE', '', '', '', '', f'{rmse:.3f}'))

        self.beta_stab_map_ax.set_title(
            f'\u0394CPD map (\u03b2B={bB:.2f} \u2212 \u03b2A={bA:.2f})')
        self.beta_stab_hist_ax.set_title(f'\u0394CPD distributions')
        self.beta_stab_scatter_ax.set_title('Zb(\u03b2A) vs Zb(\u03b2B)')
        self.beta_stab_canvas.draw()

# -----------------------------------------------------------------------------
# FUNCTION: _export_beta_stability(self)
# PURPOSE: Export the β-stability chart (PNG) and per-window table (CSV).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_beta_stability(self):
        """Export the beta-stability chart (PNG) and per-window table (CSV)."""
        data = getattr(self, '_beta_stab_data', None)
        if data is None:
            messagebox.showinfo('Export', 'Run the \u03b2 stability test first.')
            return
        path = filedialog.asksaveasfilename(
            title='Export Beta Stability',
            initialfile='beta_stability.csv',
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        try:
            png_path = path.rsplit('.', 1)[0] + '.png'
            self.beta_stab_canvas.figure.savefig(png_path, dpi=150, bbox_inches='tight')
            bA, bB = data['bA'], data['bB']
            with open(path, 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['method', 'lon', 'lat', f'Zb_b{bA:.1f}_km',
                            f'Zb_b{bB:.1f}_km', 'Δ_km'])
                for meth in ('WFT', 'CWT'):
                    d = data.get(meth)
                    if d is None:
                        continue
                    for i in range(len(d['zbA'])):
                        w.writerow([meth,
                                    f'{d["lonlat"][i, 0]:.6f}',
                                    f'{d["lonlat"][i, 1]:.6f}',
                                    f'{d["zbA"][i]:.3f}',
                                    f'{d["zbB"][i]:.3f}',
                                    f'{d["zbB"][i] - d["zbA"][i]:.3f}'])
            self.log(f'Exported \u03b2 stability chart and CSV to {path}')
            messagebox.showinfo('Done',
                                f'Beta stability saved to:\n{png_path}\n{path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

    # ----------------------------------------------------------------
    # Validation: compare computed CPD against a reference model
    # ----------------------------------------------------------------

# -----------------------------------------------------------------------------
# FUNCTION: _build_validation_tab(self)
# PURPOSE: Build the 'Validation' sub-tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_validation_tab(self):
        """Build the 'Validation' sub-tab.

        Loads a reference CPD model (CSV with lon/lat/cpd columns),
        interpolates it to the window centres of the active method,
        and shows residuals with summary statistics.
        """
        top = ttk.Frame(self.tab_validation)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='Method:').pack(side=tk.LEFT, **PAD)
        self.val_method_var = tk.StringVar(value='CWT')
        ttk.Combobox(top, textvariable=self.val_method_var,
                     values=['CWT', 'WFT'],
                     state='readonly', width=18).pack(side=tk.LEFT, **PAD)
        ttk.Button(top, text='Load Reference Model...',
                   command=self._load_reference_model).pack(side=tk.LEFT, padx=6)
        self.lbl_val_ref = ttk.Label(top, text='No reference loaded',
                                     foreground=TEXT_MUTED)
        self.lbl_val_ref.pack(side=tk.LEFT, padx=2)
        self._queue_theme_widget(self.lbl_val_ref, None, 'TEXT_MUTED')
        ttk.Label(top, text='\u00b1 threshold (km):').pack(side=tk.LEFT, padx=(10, 0))
        self.val_thresh_var = tk.DoubleVar(value=4.0)
        ttk.Entry(top, textvariable=self.val_thresh_var, width=5).pack(side=tk.LEFT, padx=(2, 0))
        self.btn_val_run = ttk.Button(top, text='Run Validation',
                                      command=self._run_validation)
        self.btn_val_run.pack(side=tk.LEFT, padx=6)
        self.lbl_val_note = ttk.Label(top, text='', foreground=TEXT_MUTED)
        self.lbl_val_note.pack(side=tk.LEFT, padx=2)
        self._queue_theme_widget(self.lbl_val_note, None, 'TEXT_MUTED')

        fig = Figure(figsize=(10.6, 5.5), dpi=100)
        self.val_map_ax = fig.add_subplot(121)
        self.val_scatter_ax = fig.add_subplot(122)
        self.val_canvas = FigureCanvasTkAgg(fig, master=self.tab_validation)
        self._fit_canvas_request(self.val_canvas)
        self.val_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.val_canvas, self.tab_validation).update()
        fig.subplots_adjust(left=0.08, right=0.95, top=0.90, bottom=0.12, wspace=0.35)

        bottom = ttk.Frame(self.tab_validation)
        bottom.pack(fill=tk.X, **PAD)
        cols = [('stat', 'Metric', 130), ('val', 'Value', 80),
                ('n', 'n', 55), ('note', 'Note', 120)]
        self.val_stats_tree = ttk.Treeview(bottom, columns=[c[0] for c in cols],
                                           height=3, show='headings')
        for key, txt, w in cols:
            self.val_stats_tree.heading(key, text=txt)
            self.val_stats_tree.column(key, width=w, anchor='center')
        self.val_stats_tree.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), pady=3)
        ttk.Button(bottom, text='Export CSV + PNG',
                   command=self._export_validation).pack(side=tk.RIGHT, padx=4, pady=3)
        self._ref_model = None
        self._ref_name = None
        self._update_validation()

# -----------------------------------------------------------------------------
# FUNCTION: _load_reference_model(self)
# PURPOSE: Open file dialog to load a reference CPD model (CSV).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _load_reference_model(self):
        """Open file dialog to load a reference CPD model (CSV)."""
        path = filedialog.askopenfilename(
            title='Load Reference CPD Model',
            filetypes=[('CSV files', '*.csv'), ('Text files', '*.txt'),
                       ('All files', '*.*')])
        if not path:
            return
        try:
            data, col_names = read_input(path)
            if data.shape[1] < 3:
                messagebox.showerror('Error', 'Reference file needs at least 3 '
                                     'columns (lon, lat, cpd).')
                return
            lon, lat, cpd = data[:, 0], data[:, 1], data[:, 2]
            ok = np.isfinite(lon) & np.isfinite(lat) & np.isfinite(cpd) & (cpd > 0)
            self._ref_model = {'lon': lon[ok], 'lat': lat[ok], 'cpd': cpd[ok]}
            self._ref_name = os.path.basename(path)
            n = len(self._ref_model['lon'])
            self.lbl_val_ref.configure(text=f'{self._ref_name} ({n} pts)')
            self.log(f'Loaded reference model: {self._ref_name} ({n} points)')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to load reference:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _run_validation(self)
# PURPOSE: Run validation: interpolate reference to window locations, compute residuals.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_validation(self):
        """Run validation: interpolate reference to window locations, compute residuals."""
        if self._ref_model is None:
            messagebox.showinfo('Validation', 'Load a reference model first.')
            self._select_sensitivity(self.tab_validation)
            return
        method = self.val_method_var.get()
        if method not in self.results:
            messagebox.showinfo('Validation', f'Run {method} first.')
            self._select_sensitivity(self.tab_validation)
            return
        self.btn_val_run.configure(state='disabled')
        self.lbl_val_note.configure(text='Interpolating reference model...')
        self._select_sensitivity(self.tab_validation)
        threading.Thread(target=self._validation_worker, daemon=True).start()

# -----------------------------------------------------------------------------
# FUNCTION: _validation_worker(self)
# PURPOSE: Interpolate reference model to window centres and compute residuals.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _validation_worker(self):
        """Interpolate reference model to window centres and compute residuals."""
        try:
            from scipy.interpolate import griddata as _griddata
            method = self.val_method_var.get()
            r = self.results[method]
            lonlat = r['lonlat']
            zb = r['zb']
            ref = self._ref_model

            # Interpolate reference CPD to window locations
            ref_pts = np.column_stack([ref['lon'], ref['lat']])
            ref_vals = ref['cpd']
            zb_interp = _griddata(ref_pts, ref_vals,
                                  np.column_stack([lonlat[:, 0], lonlat[:, 1]]),
                                  method='linear')

            # Fill NaN with nearest for points outside convex hull
            nan_mask = np.isnan(zb_interp)
            if nan_mask.any():
                zb_nn = _griddata(ref_pts, ref_vals,
                                  np.column_stack([lonlat[:, 0], lonlat[:, 1]]),
                                  method='nearest')
                zb_interp[nan_mask] = zb_nn[nan_mask]

            # Filter to valid windows
            ok = (zb > 0) & np.isfinite(zb) & np.isfinite(zb_interp)
            delta = zb_interp[ok] - zb[ok]
            data = {
                'zb': zb[ok], 'zb_ref': zb_interp[ok], 'Δ': delta,
                'lonlat': lonlat[ok], 'n_total': int(len(zb)),
                'ok_sum': int(ok.sum()),
            }
            self.root.after(0, self._on_validation_done, data)
        except Exception as e:
            self.root.after(0, self._on_validation_done, {'error': str(e)})

# -----------------------------------------------------------------------------
# FUNCTION: _on_validation_done(self, data)
# PURPOSE: Internal implementation function: _on_validation_done.
# PARAMETERS: self, data
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_validation_done(self, data):
        self.btn_val_run.configure(state='normal')
        if 'error' in data:
            self.lbl_val_note.configure(text=f'Error: {data["error"]}')
            return
        self._val_data = data
        thresh = self.val_thresh_var.get()
        n_ok = data['ok_sum']
        pct = float((np.abs(data['Δ']) < thresh).mean() * 100) if len(data['Δ']) else 0
        self.lbl_val_note.configure(
            text=f'{n_ok}/{data["n_total"]} windows with valid ref | '
                 f'|diff|<{thresh:.0f} km: {pct:.1f}%')
        self._update_validation()

# -----------------------------------------------------------------------------
# FUNCTION: _update_validation(self)
# PURPOSE: Draw residual map, scatter plot, and fill the stats tree.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_validation(self):
        """Draw residual map, scatter plot, and fill the stats tree."""
        data = getattr(self, '_val_data', None)
        fig = self.val_canvas.figure
        fig.clf()
        self.val_map_ax = fig.add_subplot(121)
        self.val_scatter_ax = fig.add_subplot(122)
        fig.subplots_adjust(left=0.08, right=0.95, top=0.90, bottom=0.12, wspace=0.35)

        self.val_stats_tree.delete(*self.val_stats_tree.get_children())

        if data is None:
            self.val_map_ax.text(0.5, 0.5,
                                 'Load a reference model and run validation.',
                                 ha='center', va='center',
                                 transform=self.val_map_ax.transAxes, fontsize=10)
            self.val_map_ax.set_xticks([])
            self.val_map_ax.set_yticks([])
            self.val_scatter_ax.text(0.5, 0.5, '',
                                     ha='center', va='center',
                                     transform=self.val_scatter_ax.transAxes)
            self.val_scatter_ax.set_xticks([])
            self.val_scatter_ax.set_yticks([])
            self.val_canvas.draw()
            return

        delta = data['Δ']
        zb = data['zb']
        zb_ref = data['zb_ref']
        lonlat = data['lonlat']
        thresh = self.val_thresh_var.get()

        # --- Residual map ---
        mx = max(float(np.max(np.abs(delta))), 1.0)
        sc = self.val_map_ax.scatter(lonlat[:, 0], lonlat[:, 1], c=delta, s=14,
                                     cmap='RdBu_r', vmin=-mx, vmax=mx,
                                     edgecolors='none')
        self._plot_shapes(self.val_map_ax)
        self.val_map_ax.set_xlabel('Lon')
        self.val_map_ax.set_ylabel('Lat')
        self.val_map_ax.set_aspect('equal')
        fig.colorbar(sc, ax=self.val_map_ax, shrink=0.7).set_label(
            'CPD \u2212 Reference (km)')
        self.val_map_ax.set_title(
            f'Residuals (n={len(delta)}, mean={delta.mean():+.2f})')

        # --- Scatter: computed vs reference ---
        self.val_scatter_ax.scatter(zb_ref, zb, s=10, color='#4c72b0',
                                    alpha=0.5, edgecolors='none')
        lim = [0, max(zb_ref.max(), zb.max()) * 1.05]
        self.val_scatter_ax.plot(lim, lim, 'k--', lw=1, alpha=0.5, label='1:1')
        self.val_scatter_ax.set_xlim(lim)
        self.val_scatter_ax.set_ylim(lim)
        self.val_scatter_ax.set_xlabel('Reference CPD (km)')
        self.val_scatter_ax.set_ylabel('Computed CPD (km)')
        self.val_scatter_ax.set_aspect('equal')
        r = np.corrcoef(zb, zb_ref)[0, 1] if len(zb) > 1 else float('nan')
        self.val_scatter_ax.set_title(f'Computed vs Reference (r={r:.3f})')
        self.val_scatter_ax.legend(fontsize=8)

        self.val_canvas.draw()

        # --- Stats tree ---
        rmse = float(np.sqrt(np.mean(delta ** 2)))
        resid_std = float(delta.std()) if len(delta) > 1 else float('nan')
        within = float((np.abs(delta) < thresh).mean() * 100) if len(delta) else 0
        for label, val in [('Mean diff', f'{delta.mean():.3f} km'),
                           ('Median diff', f'{np.median(delta):.3f} km'),
                           ('RMSE', f'{rmse:.3f} km'),
                           ('Residual std', f'{resid_std:.3f} km'),
                           ('Pearson r', f'{r:.4f}'),
                           (f'|diff| < {thresh:.0f} km', f'{within:.1f} %')]:
            self.val_stats_tree.insert('', 'end', values=(label, val, '', ''))

# -----------------------------------------------------------------------------
# FUNCTION: _export_validation(self)
# PURPOSE: Export validation figure (PNG) and per-window residuals (CSV).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_validation(self):
        """Export validation figure (PNG) and per-window residuals (CSV)."""
        data = getattr(self, '_val_data', None)
        if data is None:
            messagebox.showinfo('Export', 'Run the validation first.')
            return
        path = filedialog.asksaveasfilename(
            title='Export Validation',
            initialfile='validation_residuals.csv',
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        try:
            png_path = path.rsplit('.', 1)[0] + '.png'
            self.val_canvas.figure.savefig(png_path, dpi=150, bbox_inches='tight')
            with open(path, 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['lon', 'lat', 'zb_computed_km', 'zb_reference_km',
                            'residual_km'])
                for i in range(len(data['Δ'])):
                    w.writerow([f'{data["lonlat"][i, 0]:.6f}',
                                f'{data["lonlat"][i, 1]:.6f}',
                                f'{data["zb"][i]:.3f}',
                                f'{data["zb_ref"][i]:.3f}',
                                f'{data["\u0394"][i]:.3f}'])
            self.log(f'Exported validation figure and CSV to {path}')
            messagebox.showinfo('Done',
                                f'Validation saved to:\n{png_path}\n{path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _build_taper_tab(self)
# PURPOSE: Build the 'Taper Sensitivity' tab (2-D Hann window comparison).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_taper_tab(self):
        """Build the 'Taper Sensitivity' tab (2-D Hann window comparison).

        Compares WFT-derived CPD with and without a 2-D Hann taper applied
        before the 2-D FFT, window-for-window, using the manuscript's
        fixed-β workflow (Section 4.2, Fig. 9).  When the Histogram tab's
        shapefile filter is enabled, only windows whose centres lie inside
        the loaded shapefile are compared.
        """
        top = ttk.Frame(self.tab_taper)
        top.pack(fill=tk.X, **PAD)
        ttk.Label(top, text='2-D Hann vs untappered (WFT, fixed B)').pack(side=tk.LEFT, **PAD)
        self.lbl_taper_note = ttk.Label(top, text='', foreground=TEXT_MUTED)
        self.lbl_taper_note.pack(side=tk.LEFT, padx=2)
        self._queue_theme_widget(self.lbl_taper_note, None, 'TEXT_MUTED')
        fig = Figure(figsize=(10.6, 4.8), dpi=100)
        self.taper_map_ax = fig.add_subplot(121)
        self.taper_hist_ax = fig.add_subplot(122)
        self.taper_canvas = FigureCanvasTkAgg(fig, master=self.tab_taper)
        self._fit_canvas_request(self.taper_canvas)
        self.taper_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        NavigationToolbar2Tk(self.taper_canvas, self.tab_taper).update()
        fig.subplots_adjust(left=0.06, right=0.94, top=0.88, bottom=0.12, wspace=0.45)
        bottom = ttk.Frame(self.tab_taper)
        bottom.pack(fill=tk.X, **PAD)
        cols = [('stat', 'Scope', 90), ('n', 'n', 55), ('mean', 'Mean', 65),
                ('median', 'Median', 65), ('std', 'Std', 65), ('rmse', 'RMSE', 65),
                ('lt5', '% |d|<5km', 80)]
        self.taper_stats_tree = ttk.Treeview(bottom,
                                             columns=[c[0] for c in cols], height=2, show='headings')
        for key, txt, w in cols:
            self.taper_stats_tree.heading(key, text=txt)
            self.taper_stats_tree.column(key, width=w, anchor='center')
        self.taper_stats_tree.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0), pady=3)
        self.btn_taper_run = ttk.Button(bottom, text='Run Taper Test',
                                        command=self._run_taper_sensitivity)
        self.btn_taper_run.pack(side=tk.RIGHT, padx=4, pady=3)
        ttk.Button(bottom, text='Export CSV + PNG',
                   command=self._export_taper_sensitivity).pack(side=tk.RIGHT, padx=4, pady=3)
        self._update_taper()

# -----------------------------------------------------------------------------
# FUNCTION: _run_taper_sensitivity(self)
# PURPOSE: Start the taper comparison in a background thread (WFT, fixed B).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_taper_sensitivity(self):
        """Start the taper comparison in a background thread (WFT, fixed B)."""
        if self.grid is None:
            messagebox.showwarning('Taper Test', 'No grid. Click "Grid Data" first.')
            return
        if 'WFT' not in self.results:
            messagebox.showwarning('Taper Test', 'Run the WFT (or BOTH) pipeline first.')
            return
        self._select_sensitivity(self.tab_taper)
        self.btn_taper_run.config(state='disabled')
        self.lbl_taper_note.configure(text='Computing taper comparison...')
        threading.Thread(target=self._taper_worker, daemon=True).start()

# -----------------------------------------------------------------------------
# FUNCTION: _taper_worker(self)
# PURPOSE: Recompute WFT CPD with and without a 2-D Hann taper and diff them.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _taper_worker(self):
        """Recompute WFT CPD with and without a 2-D Hann taper and diff them."""
        try:
            dx, dy = self.params['grid_dx'].get(), self.params['grid_dy'].get()
            lon0, lat0 = self.params['lon0'].get(), self.params['lat0'].get()
            altitude = self.params['altitude'].get()
            B = self.results['WFT']['B_used']
            beta_tag = self._beta_tag('WFT')
            grid = self.grid
            gxmin, gxmax, gymin, gymax = self.gxmin, self.gxmax, self.gymin, self.gymax
            zt_km, zt_kx = self.params['wft_zt_kmin'].get(), self.params['wft_zt_kmax'].get()
            z0_km, z0_kx = self.params['wft_z0_kmin'].get(), self.params['wft_z0_kmax'].get()
            ws, st, dw, wm = (self.params[k].get() for k in
                              ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax'])
            lines = int(wm / dw) + 1
            u_spec, coords, _, _ = wft_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, st, dw, wm)
            t_spec, _, _, _ = wft_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, st, dw, wm,
                                           taper=True)
            # Same edge filter as the main pipeline (reject windows outside data)
            xmin_d, xmax_d = self.proj[:, 0].min(), self.proj[:, 0].max()
            ymin_d, ymax_d = self.proj[:, 1].min(), self.proj[:, 1].max()
            buf = max(dx, dy)
            valid = ((coords[:, 0] >= xmin_d - buf) & (coords[:, 0] <= xmax_d + buf) &
                     (coords[:, 1] >= ymin_d - buf) & (coords[:, 1] <= ymax_d + buf))
            if valid.any():
                valid[valid] = self._allowed_windows(
                    inverse_project(coords[valid], lon0, lat0), ws * dx / 2.0)
            u_flat = [s for row in u_spec for s in row]
            t_flat = [s for row in t_spec for s in row]
            u_spec = [[s] for s in [u_flat[i] for i in range(len(valid)) if valid[i]]]
            t_spec = [[s] for s in [t_flat[i] for i in range(len(valid)) if valid[i]]]
            coords = coords[valid]
            u = calc_depth_from_spectra(u_spec, coords, B, lines, zt_km, zt_kx,
                                        z0_km, z0_kx, altitude=altitude)
            t = calc_depth_from_spectra(t_spec, coords, B, lines, zt_km, zt_kx,
                                        z0_km, z0_kx, altitude=altitude)
            zb_u, zb_t = u[4], t[4]
            tm = TransverseMercator(lon0, lat0)
            lonlat = np.array([tm.inverse(x, y) for x, y in coords])
            ok_match = (zb_u > 0) & (zb_t > 0)
            # Full matched-set metadata for the exported CSV (kept even when
            # the shapefile filter hides some windows from the plots/stats):
            # global moving-window grid index, void fraction, shapefile membership.
            si_all = np.arange(1, len(coords) + 1)
            inside_all = self._windows_inside_shapefile(lonlat)
            vf_all = None
            if ok_match.any():
                try:
                    vf_all = void_fraction_series(lonlat, (ws / 2.0) * dx, lon0=lon0)
                except Exception:
                    vf_all = None
            ok = ok_match
            filter_note = ''
            if self.hist_filter_shape_var.get() and inside_all is not None:
                ok = ok & inside_all
                filter_note = f', {int(inside_all.sum())} in shapefile'
            if not ok.any():
                self.root.after(0, self._on_taper_done,
                                {'error': 'No matched positive-CPD windows '
                                          '(tapered and untappered).'})
                return
            delta = zb_t[ok] - zb_u[ok]
            # Keep the FULL matched set (pre-filter) so the CSV export can always
            # write all matched windows with void_fraction, Spectrum_Index and
            # InShapefile, even when the shapefile filter restricts the on-screen
            # subset (plots/stats).
            f_delta = zb_t[ok_match] - zb_u[ok_match]
            data = {'zb_u': zb_u[ok], 'zb_t': zb_t[ok], 'Δ': delta,
                    'lonlat': lonlat[ok], 'n_total': int(len(zb_u)),
                    'filter': filter_note, 'beta_tag': beta_tag,
                    'full_lonlat': lonlat[ok_match],
                    'full_zb_u': zb_u[ok_match], 'full_zb_t': zb_t[ok_match],
                    'full_delta': f_delta, 'full_si': si_all[ok_match],
                    'full_inside': (None if inside_all is None
                                    else inside_all[ok_match]),
                    'full_vf': (None if vf_all is None else vf_all[ok_match])}
            self.root.after(0, self._on_taper_done, data)
        except Exception as e:
            self.log(f'ERROR taper test: {e}')
            self.root.after(0, self._on_taper_done, {'error': str(e)})

# -----------------------------------------------------------------------------
# FUNCTION: _on_taper_done(self, data)
# PURPOSE: Internal implementation function: _on_taper_done.
# PARAMETERS: self, data
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_taper_done(self, data):
        self.btn_taper_run.config(state='normal')
        if 'error' in data:
            self._taper_data = None
            self.lbl_taper_note.configure(text=f'Error: {data["error"]}')
            self._update_taper()
            return
        self._taper_data = data
        n = len(data['Δ'])
        self.lbl_taper_note.configure(
            text=f'{n}/{data["n_total"]} matched windows (Zb>0 both){data["filter"]}')
        self._update_taper()

# -----------------------------------------------------------------------------
# FUNCTION: _update_taper(self)
# PURPOSE: Draw the ΔCPD map + histogram and fill the stats tree.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_taper(self):
        """Draw the ΔCPD map + histogram and fill the stats tree."""
        data = getattr(self, '_taper_data', None)
        self.taper_stats_tree.delete(*self.taper_stats_tree.get_children())
        fig = self.taper_canvas.figure
        fig.clf()
        self.taper_map_ax = fig.add_subplot(121)
        self.taper_hist_ax = fig.add_subplot(122)
        fig.subplots_adjust(left=0.06, right=0.94, top=0.88, bottom=0.12, wspace=0.45)
        if data is None:
            self.taper_map_ax.text(0.5, 0.5,
                                   'Run the taper test to compare tapered vs untappered CPD.',
                                   ha='center', va='center', transform=self.taper_map_ax.transAxes,
                                   fontsize=9)
            self.taper_canvas.draw()
            return
        delta = data['Δ']
        lonlat = data['lonlat']
        mx = float(np.max(np.abs(delta))) or 1.0
        m = self.taper_map_ax
        sc = m.scatter(lonlat[:, 0], lonlat[:, 1], c=delta, s=14, cmap='RdBu_r',
                       vmin=-mx, vmax=mx, edgecolors='none')
        m.set_xlabel('Lon')
        m.set_ylabel('Lat')
        m.set_aspect('equal')
        m.set_title(f'\u0394CPD (tapered \u2212 untappered), n={len(delta)}')
        self.taper_canvas.figure.colorbar(sc, ax=m, shrink=0.7).set_label('\u0394CPD (km)')
        self._plot_shapes(m)
        h = self.taper_hist_ax
        nb = max(8, int(np.sqrt(len(delta))))
        h.hist(delta, bins=nb, color='#2c7bb6', edgecolor='white', alpha=0.85, linewidth=0.5)
        h.axvline(0, color='k', lw=1.2)
        h.axvline(delta.mean(), color='#d62728', ls='--', lw=1.2,
                  label=f'mean={delta.mean():+.2f} km')
        h.axvline(np.median(delta), color='#1f77b4', ls=':', lw=1.4,
                  label=f'median={np.median(delta):+.2f} km')
        h.set_xlabel('\u0394CPD (km)')
        h.set_ylabel('Frequency')
        h.set_title(f'Mean {delta.mean():+.2f}, median {np.median(delta):+.2f}, '
                    f'RMSE {float(np.sqrt(np.mean(delta ** 2))):.2f} km')
        h.legend(fontsize=8)
        h.grid(True, alpha=0.3)
        self.taper_canvas.draw()
        rmse = float(np.sqrt(np.mean(delta ** 2)))
        lt5 = float((np.abs(delta) < 5.0).mean() * 100.0)
        s = summarise_values(delta)
        self.taper_stats_tree.insert('', 'end', values=(
            'Matched', len(delta), fmt_num(s['mean']), fmt_num(s['median']),
            fmt_num(s['std']), f'{rmse:.3f}', f'{lt5:.1f} %'))

# -----------------------------------------------------------------------------
# FUNCTION: _export_taper_sensitivity(self)
# PURPOSE: Export the taper comparison figure (PNG) and DeltaCPD table (CSV).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_taper_sensitivity(self):
        """Export the taper comparison figure (PNG) and DeltaCPD table (CSV)."""
        data = getattr(self, '_taper_data', None)
        if data is None:
            messagebox.showinfo('Export', 'Run the taper test first.')
            return
        path = filedialog.asksaveasfilename(
            title='Export Taper Sensitivity', initialfile=f'wft_B{data["beta_tag"]}_Sen_Taper.csv',
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        try:
            png_path = path.rsplit('.', 1)[0] + '.png'
            self.taper_canvas.figure.savefig(png_path, dpi=150, bbox_inches='tight')
            inside = self._ask_inside_only()
            if inside is None:
                return
            self._write_taper_csv(data, path, inside)
            self.log(f'Exported taper sensitivity figure and CSV to {path}')
            messagebox.showinfo('Done', f'Taper sensitivity saved to:\n{png_path}\n{path}')
        except Exception as e:
            messagebox.showerror('Error', f'Export failed:\n{e}')

    def _write_taper_csv(self, data, path, inside_only=False):
            # Full matched set (all windows, not just the shapefile-filtered
            # subset shown on the plots), so void/spectrum/membership info is
            # preserved in the CSV even when the filter is active.
            if data.get('full_si') is not None:
                lonlat = data['full_lonlat']
                zb_u = data['full_zb_u']
                zb_t = data['full_zb_t']
                delta = data['full_delta']
                si = data['full_si']
                inside = data.get('full_inside')
                vf = data.get('full_vf')
            else:
                lonlat, zb_u, zb_t, delta = data['lonlat'], data['zb_u'], data['zb_t'], data['Δ']
                si = np.arange(1, len(delta) + 1)
                inside = None
                vf = None
            inside = self._windows_inside_shapefile(lonlat)  # shape loaded now
            with open(path, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f)
                w.writerow(['lon', 'lat', 'zb_untappered_km', 'zb_tapered_km', 'delta_km',
                            'void_fraction', 'Spectrum_Index', 'InShapefile'])
                for i in range(len(delta)):
                    if inside_only and not inside[i]:
                        continue
                    if inside is not None and inside[i]:
                        in_flag = '1'
                    elif inside is not None:
                        in_flag = '0'
                    else:
                        in_flag = ''
                    if vf is not None:
                        vfi = vf[i]
                        vf_s = f'{vfi:.4f}' if np.isfinite(vfi) else 'nan'
                    else:
                        vf_s = 'nan'
                    w.writerow([f'{lonlat[i, 0]:.6f}', f'{lonlat[i, 1]:.6f}',
                                f'{zb_u[i]:.3f}', f'{zb_t[i]:.3f}',
                                f'{delta[i]:.3f}', vf_s, int(si[i]), in_flag])

# -----------------------------------------------------------------------------
# FUNCTION: _build_menubar(self)
# PURPOSE: Internal implementation function: _build_menubar.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _build_menubar(self):
        mb = tk.Menu(self.root, font=('Segoe UI', 10), bg=BG_PANEL)
        self.root.config(menu=mb)
        self._queue_theme_widget(mb, 'BG_PANEL', None)
        fm = tk.Menu(mb, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        mb.add_cascade(label='File', menu=fm, font=('Segoe UI', 11))
        fm.add_command(label='Open...', command=self._open_file, accelerator='Ctrl+O')
        fm.add_separator()
        fm.add_command(label='Exit', command=self.root.quit)

        rm = tk.Menu(mb, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        mb.add_cascade(label='Run', menu=rm, font=('Segoe UI', 11))
        rm.add_command(label='Run CWT', command=lambda: self._run_pipeline('CWT'))
        rm.add_command(label='Run WFT', command=lambda: self._run_pipeline('WFT'))
        rm.add_command(label='Run Both', command=lambda: self._run_pipeline('BOTH'))

        pm = tk.Menu(mb, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        mb.add_cascade(label='Presets', menu=pm, font=('Segoe UI', 11))
        pm.add_command(label='Load Preset...', command=self._load_preset)
        pm.add_command(label='Save Current...', command=self._save_preset)
        pm.add_separator()
        for name in DEFAULT_PRESETS:
            pm.add_command(label=name, command=lambda n=name: self._apply_preset(DEFAULT_PRESETS[n]))

        vm = tk.Menu(mb, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        mb.add_cascade(label='View', menu=vm, font=('Segoe UI', 11))
        vm.add_command(label='Data Preview', command=lambda: self.notebook.select(self.tab_preview))
        vm.add_command(label='Grid', command=lambda: self.notebook.select(self.tab_grid))
        vm.add_command(label='Spectra', command=lambda: self.notebook.select(self.tab_spectrum))
        vm.add_command(label='Points', command=lambda: self.notebook.select(self.tab_depth))
        vm.add_separator()
        vm.add_command(label='CPD', command=lambda: self.notebook.select(self.tab_cpd))
        vm.add_separator()
        vm.add_command(label='Histogram', command=lambda: self.notebook.select(self.tab_histogram))
        vm.add_command(label='Sensitivities',
                       command=lambda: self._select_sensitivity(self.tab_sensitivity))

        tm = tk.Menu(mb, tearoff=0, bg=MENU_BG, fg=MENU_FG,
                     activebackground=MENU_ACTIVE_BG, activeforeground=MENU_ACTIVE_FG)
        mb.add_cascade(label='Tools', menu=tm, font=('Segoe UI', 11))
        tm.add_command(label='Export Void Mask Shapefile...',
                       command=self._export_void_shapefile)
        tm.add_command(label='Void Assessment on CSV...',
                       command=self._run_void_assessment)

# -----------------------------------------------------------------------------
# FUNCTION: _export_void_shapefile(self)
# PURPOSE: Export the void polygons (void_polygons.gmt) as an ESRI shapefile.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_void_shapefile(self):
        """Export the void polygons (void_polygons.gmt) as an ESRI shapefile."""
        pass
        here = os.path.dirname(os.path.abspath(__file__))
        path = filedialog.asksaveasfilename(
            title='Export void mask shapefile',
            initialdir=here, initialfile='void_polygons.shp',
            defaultextension='.shp',
            filetypes=[('Shapefile', '*.shp'), ('All files', '*.*')])
        if not path:
            return
        try:
            shp = export_shapefile(path)
        except Exception as e:
            self._logt(f'Shapefile export error: {e}')
            messagebox.showerror('Export shapefile', str(e))
            return
        self._logt(f'Void mask shapefile written: {shp}')
        messagebox.showinfo('Export shapefile',
                            f'Void mask written to {os.path.basename(shp)} '
                            f'in {os.path.dirname(shp)}')

# -----------------------------------------------------------------------------
# FUNCTION: _run_void_assessment(self)
# PURPOSE: Run the void assessment (classification, sites, exclusion stats).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_void_assessment(self):
        """Run the void assessment (classification, sites, exclusion stats)."""
        pass
        here = os.path.dirname(os.path.abspath(__file__))
        path = filedialog.askopenfilename(
            title='Select an exported *_3.csv for void assessment',
            initialdir=here,
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        try:
            res = assess_voids_from_csv(path)
        except Exception as e:
            self._logt(f'Void assessment error: {e}')
            messagebox.showerror('Void assessment', str(e))
            return
        if res is None:
            messagebox.showinfo('Void assessment',
                                'No void_fraction column found in the file.')
            return
        text = format_void_report(res)
        self._logt('\n' + text)
        save = filedialog.asksaveasfilename(
            title='Save void assessment report', initialdir=here,
            initialfile=os.path.splitext(os.path.basename(path))[0]
                        + '_void_report.txt',
            defaultextension='.txt',
            filetypes=[('Text', '*.txt'), ('All files', '*.*')])
        if save:
            with open(save, 'w', encoding='utf-8') as f:
                f.write(text + '\n')
            self._logt(f'Void report saved: {save}')

# -----------------------------------------------------------------------------
# FUNCTION: _on_scroll_zoom(self, event)
# PURPOSE: Zoom in/out on a matplotlib canvas using the scroll wheel.
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_scroll_zoom(self, event):
        """Zoom in/out on a matplotlib canvas using the scroll wheel.

        Zooms centered on the mouse cursor position. Bound to all plot
        canvases via mpl_connect('scroll_event').
        """
        """Zoom in/out on a matplotlib canvas using the scroll wheel."""
        fig = event.canvas.figure
        for ax in fig.get_axes():
            # Get current limits
            xlim = ax.get_xlim()
            ylim = ax.get_ylim()
            xdata = event.xdata
            ydata = event.ydata
            if xdata is None or ydata is None:
                continue
            # Zoom factor: 'up' = scroll up = zoom in, 'down' = scroll down = zoom out
            scale = 0.8 if event.button == 'up' else 1.25
            # New limits centered on mouse position
            new_xlim = [xdata - (xdata - xlim[0]) * scale,
                        xdata + (xlim[1] - xdata) * scale]
            new_ylim = [ydata - (ydata - ylim[0]) * scale,
                        ydata + (ylim[1] - ydata) * scale]
            ax.set_xlim(new_xlim)
            ax.set_ylim(new_ylim)
        event.canvas.draw()

# -----------------------------------------------------------------------------
# FUNCTION: _bind_events(self)
# PURPOSE: Bind keyboard shortcuts and scroll-to-zoom on all plot canvases.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _bind_events(self):
        """Bind keyboard shortcuts and scroll-to-zoom on all plot canvases."""
        self.root.bind('<Control-o>', lambda e: self._open_file())
        self.root.protocol('WM_DELETE_WINDOW', self._on_close)
        # Bind scroll-to-zoom on all plot canvases
        for canvas in [self.preview_canvas, self.grid_canvas, self.spec_canvas,
                       self.depth_canvas]:
            canvas.mpl_connect('scroll_event', self._on_scroll_zoom)

    # ================================================================
    # File / Preset / Export handlers
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _on_close(self)
# PURPOSE: Clean up matplotlib figures and destroy the window on application close.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_close(self):
        """Clean up matplotlib figures and destroy the window on application close."""
        plt.close('all')
        self.root.destroy()

# -----------------------------------------------------------------------------
# FUNCTION: _open_file(self, event=None)
# PURPOSE: Open a data file (xyz/csv/grd/tif) and load it into memory.
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _open_file(self, event=None):
        """Open a data file (xyz/csv/grd/tif) and load it into memory.

        Reads the file, auto-detects columns, sets projection parameters
        to the data centre, runs auto-optimise, and plots a preview.
        """
        path = filedialog.askopenfilename(
            title='Open magnetic anomaly data',
            filetypes=[('Data files', '*.xyz *.csv *.dat *.txt *.grd *.tif *.tiff'), ('All files', '*.*')])
        if not path:
            return
        self.log(f'Loading: {path}')
        try:
            data, col_names = read_input(path)
            full, region = data, None
            region_choice = ask_region(self.root, data, os.path.basename(path),
                                       self.pending_shape)
            if region_choice is None:
                self.log('Open cancelled; nothing changed.')
                return
            if region_choice != 'full':
                region, margin_km = region_choice
                total = len(data)
                data = region.clip(full, margin_km)
                width, height, _ = region.size_km()
                self.log(f'Enclosing rectangle {width:.1f} x {height:.1f} km, '
                         f'buffer {margin_km:.1f} km on each side')
            self._reset(internal=True)  # discard the previous grid and results
            self.data, self.col_names, self.data_full = data, col_names, full
            self.pending_shape = ''
            if region:
                self.area, self.area_buffer_km = region, margin_km
                self._check_buffer_data(region, full, margin_km)
                if region.name != 'lon/lat box':
                    self.shapes = list(region.shapes)
                    self.shape_visible.set(True)
                self.lbl_shape.configure(text=f'Rectangle of: {region.name}', foreground=TEXT_PRIMARY)
                self.log(f'{region.name}: loaded {len(data)} of {total} points '
                         'in the rectangle including the buffer')
            n = len(self.data)
            lon0 = (self.data[:, 0].min() + self.data[:, 0].max()) / 2.0
            lat0 = (self.data[:, 1].min() + self.data[:, 1].max()) / 2.0
            self.params['lon0'].set(round(lon0, 4))
            self.params['lat0'].set(round(lat0, 4))
            dx_est, dy_est = estimate_grid_spacing(self.data, lon0, lat0)
            self.params['grid_dx'].set(dx_est)
            self.params['grid_dy'].set(dy_est)
            self._auto_params()
            self._update_grid_est()
            self._plot_preview()
            fname = os.path.basename(path)
            self.status_var.set(f'Loaded {fname} ─ {n} points')
            self.log(f'Loaded {n} points. '
                     f'Lon {self.data[:,0].min():.4f}..{self.data[:,0].max():.4f}, '
                     f'Lat {self.data[:,1].min():.4f}..{self.data[:,1].max():.4f}')
            cols = self.data.shape[1]
            messagebox.showinfo('Success', f'Loaded {fname}\n{n} rows\n{cols} columns\n{n} data points')
        except Exception as e:
            self.status_var.set(f'Failed: {os.path.basename(path)}')
            self.log(f'ERROR: {e}')
            messagebox.showerror('Error', f'Failed to load file:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _export_single(self, method)
# PURPOSE: Export CWT or WFT results to a CSV file.
# PARAMETERS: self, method
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _check_buffer_data(self, area, full, buf):
        """Log a note when the dataset ends before the full buffer is reached."""
        x0, y0, x1, y1 = area.bounds
        dlat = buf / KM_PER_DEG
        dlon = dlat / np.cos(np.radians(min(max(abs(y0), abs(y1)) + dlat, 89.0)))
        lon, lat = full[:, 0], full[:, 1]
        if (lon.min() > x0 - dlon or lon.max() < x1 + dlon or
                lat.min() > y0 - dlat or lat.max() < y1 + dlat):
            self.log('NOTE: the dataset ends inside the buffer on at least one side, '
                     'so the buffer is cut short there.')

    def _sync_inside_option(self):
        ok = bool(self.results) and bool(self.shapes)
        if not ok:
            self.hist_filter_shape_var.set(False)
        self.chk_inside.configure(state=tk.NORMAL if ok else tk.DISABLED)

    def _ask_inside_only(self):
        """True/False = export only windows inside the shapefile; None = cancel."""
        if not self.shapes or not self.results:
            return False
        return messagebox.askyesnocancel(
            'Shapefile', 'Export only points inside the shapefile?\n\n'
                         'Yes = inside only\nNo = all points in the rectangle')

    def _beta_tag(self, method):
        r = self.results[method]
        return 'auto' if r.get('auto_b') else beta_label(r['B_used'])

    def _export_stem(self, method):
        """File-name stem such as cwt_B3 or wft_B3-5, from the beta used in the run."""
        if method not in self.results:
            return method.lower()
        return f'{method.lower()}_B{self._beta_tag(method)}'

    def _median_zb(self, method, inside_only=False):
        r = self.results.get(method)
        if r is None:
            return None
        ok = np.isfinite(r['zb']) & (r['zb'] > 0)
        if inside_only:
            ok &= self._windows_inside_shapefile(r['lonlat'])
        return float(np.median(r['zb'][ok])) if ok.any() else None

    def _sweep_betas(self):
        """Sweep grid from the beta-sensitivity tab, always including the run's beta."""
        bmin, bmax = self.beta_sens_min_var.get(), self.beta_sens_max_var.get()
        step = self.beta_sens_step_var.get()
        used = [r['B_used'] for r in self.results.values()]
        return np.unique(np.round(np.concatenate(
            [np.arange(bmin, bmax + step / 2.0, step), used]), 4))

    def _run_all_sensitivities(self):
        """Beta sweep and WFT taper test (called from the pipeline thread).
        The Qs sensitivity is drawn in _on_done."""
        try:
            self._logt('--- Sensitivity tests ---')
            ref = self.results['CWT']['B_used']
            self.root.after(0, self.beta_sens_ref_var.set, ref)
            sweep = self._beta_sweep_worker(self._sweep_betas(), ref, ['WFT', 'CWT'])
            self.root.after(0, self._on_beta_sweep_done, sweep)
            self._taper_worker()
        except Exception as e:
            self._logt(f'ERROR in sensitivity tests: {e}')

    def _write_qs_csv(self, method, path, inside_only=False):
        zb = self._median_zb(method, inside_only)
        if zb is None:
            raise ValueError(f'{method}: no positive Zb values')
        Ts, Tc, A, D, k = (self.params[key].get() for key in
                           ('mg_Ts', 'mg_Tc', 'mg_A', 'mg_D', 'mg_k'))
        res = sensitivity_heatflow(zb, Ts, Tc, A, D, k, Zc=0.0)
        with open(path, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['param', 'base', 'minus', 'plus', 'dqs_minus_mW_per_m2',
                        'dqs_plus_mW_per_m2', 'rel_minus_pct', 'rel_plus_pct',
                        'zb_median_km', 'qs_ref_mW_per_m2'])
            for d in res['results']:
                w.writerow([d['param'], d['base'], d['minus'], d['plus'],
                            f"{d['dqs_minus']:.4f}", f"{d['dqs_plus']:.4f}",
                            f"{d['rel_minus']:.4f}", f"{d['rel_plus']:.4f}",
                            f'{zb:.3f}', f"{res['reference']:.4f}"])

    def _write_beta_csv(self, method, data, path):
        m = method.lower()
        with open(path, 'w', newline='') as f:
            w = csv.writer(f)
            w.writerow(['beta', f'{m}_mean_km', f'{m}_median_km'])
            for i, bv in enumerate(data['betas']):
                w.writerow([f'{bv:g}', f"{data[method]['mean'][i]:.3f}",
                            f"{data[method]['median'][i]:.3f}"])

    def _export_all_csv(self):
        """Save results and sensitivity CSVs for CWT and WFT into one folder."""
        methods = [m for m in ('CWT', 'WFT') if m in self.results]
        if not methods:
            messagebox.showinfo('No Results', 'Run CWT/WFT first.')
            return
        folder = filedialog.askdirectory(title='Folder for all CSV files')
        if not folder:
            return
        inside = self._ask_inside_only()
        if inside is None:
            return
        taper = getattr(self, '_taper_data', None)
        jobs, skipped = [], []
        for m in methods:
            stem = self._export_stem(m)
            jobs.append((f'{stem}.csv', lambda p, m=m: self._write_results_csv(m, p, inside)))
            jobs.append((f'{stem}_Sen_Qs.csv', lambda p, m=m: self._write_qs_csv(m, p, inside)))
            jobs.append((f'{stem}_Sen_B.csv', lambda p, m=m: self._write_beta_csv(
                m, self._beta_sweep_worker(
                    self._sweep_betas(), self.results[m]['B_used'], [m], inside), p)))
            if m == 'WFT':
                if taper is not None:
                    jobs.append((f'{stem}_Sen_Taper.csv',
                                 lambda p: self._write_taper_csv(taper, p, inside)))
                else:
                    skipped.append(f'{stem}_Sen_Taper.csv (use Run Both or the taper test first)')
        existing = [n for n, _ in jobs if os.path.exists(os.path.join(folder, n))]
        if existing and not messagebox.askyesno(
                'Overwrite?', 'These files exist:\n' + '\n'.join(existing) + '\n\nOverwrite?'):
            return
        saved = []
        for name, write in jobs:
            try:
                write(os.path.join(folder, name))
                saved.append(name)
            except Exception as e:
                skipped.append(f'{name} ({e})')
        msg = f'Saved {len(saved)} files to {folder}:\n' + '\n'.join(saved)
        if skipped:
            msg += '\n\nNot saved:\n' + '\n'.join(skipped)
        self.log(msg)
        messagebox.showinfo('Export CSV', msg)

    def _export_single(self, method):
        """Export CWT or WFT results to a CSV file.

        Includes Lat, Lon, Zt, Z0, Zb, uncertainties, geothermal gradient,
        surface heat flow (Qs), β, and R^2 per window.
        """
        if method not in self.results:
            messagebox.showinfo('No Results', f'Run {method} first.')
            return
        # default_name: suggested filename for the CSV export
        default_name = f'{self._export_stem(method)}.csv'
        path = filedialog.asksaveasfilename(
            title=f'Export {method} results',
            initialfile=default_name,
            defaultextension='.csv',
            filetypes=[('CSV files', '*.csv'), ('All files', '*.*')])
        if not path:
            return
        inside = self._ask_inside_only()
        if inside is not None:
            self._write_results_csv(method, path, inside)

    def _write_results_csv(self, method, path, inside_only=False):
        # altitude: sensor height in km (subtracted from CPD to get ground-level depth)
        altitude = self.params['altitude'].get()
        # Ts: surface temperature (°C)'
        Ts = self.params['mg_Ts'].get()
        # Tc: Curie temperature (°C)' - default 580 for magnetite
        Tc = self.params['mg_Tc'].get()
        # A: surface radiogenic heat production (muW/m^3)
        A = self.params['mg_A'].get()
        # D: heat production e-folding depth (km)
        D = self.params['mg_D'].get()
        # k: thermal conductivity (W/m*K)
        k = self.params['mg_k'].get()
        r = self.results[method]
        # B_arr: per-window β values (fixed or auto-optimised)
        B_arr = r.get('B_array')
        # Per-window fit quality metrics from lsfit_spectrum
        zt_mf = r.get('zt_misfit')
        zt_r2 = r.get('zt_r2')
        z0_mf = r.get('z0_misfit')
        z0_r2 = r.get('z0_r2')
        # Per-window void fraction (computed during the pipeline, or on demand)
        void_frac = r.get('void_fraction')
        if void_frac is None and len(r['zb']):
            hw = r.get('void_halfwidth_km')
            if hw is not None and np.isfinite(hw):
                try:
                    void_frac = void_fraction_series(r['lonlat'], hw)
                except Exception:
                    void_frac = None
        # Shapefile membership: which window centres lie inside the loaded shapefile
        inside_mask = self._windows_inside_shapefile(r['lonlat'])
        rows = []
        for i in range(len(r['zb'])):
            zbi = r['zb'][i]
            zbu_i = r['zbu'][i] if i < len(r['zbu']) else float('nan')
            if zbi > 0:
                # grad/qs and their uncertainties: propagate sigmaZb analytically
                # through the linear gradient and Eq. (12) (cf. 3.1/iii).
                grad, grad_unc, qs_mW, qs_unc = gradient_qs_uncertainties(
                    zbi, zbu_i, Ts, Tc, A, D, k, altitude=altitude)
            else:
                grad = 0.0
                grad_unc = float('nan')
                qs_mW = np.nan
                qs_unc = float('nan')
            win_B = B_arr[i] if B_arr is not None and i < len(B_arr) else r.get('B_used', 3.0)
            vf = void_frac[i] if void_frac is not None else float('nan')
            row = {
                'Lon': f'{r["lonlat"][i, 0]:.6f}', 'Lat': f'{r["lonlat"][i, 1]:.6f}',
                'Zt': f'{r["zt"][i]:.2f}', 'Zt_unc': f'{r["ztu"][i]:.4f}',
                'Z0': f'{r["z0"][i]:.2f}', 'Z0_unc': f'{r["z0u"][i]:.4f}',
                'Zb': f'{r["zb"][i]:.2f}', 'Zb_unc': f'{r["zbu"][i]:.4f}',
                'Gradient_degC_per_km': f'{grad:.4g}',
                'Gradient_unc_degC_per_km': f'{grad_unc:.4g}'
                if np.isfinite(grad_unc) else 'nan',
                'Qs_mW_per_m2': f'{qs_mW:.2f}' if np.isfinite(qs_mW) else 'nan',
                'Qs_unc_mW_per_m2': f'{qs_unc:.4g}'
                if np.isfinite(qs_unc) else 'nan',
                'B': f'{win_B:.1f}',
                'Zt_misfit': f'{zt_mf[i]:.4f}' if zt_mf is not None and np.isfinite(zt_mf[i]) else 'nan',
                'Zt_R2': f'{zt_r2[i]:.4f}' if zt_r2 is not None and np.isfinite(zt_r2[i]) else 'nan',
                'Z0_misfit': f'{z0_mf[i]:.4f}' if z0_mf is not None and np.isfinite(z0_mf[i]) else 'nan',
                'Z0_R2': f'{z0_r2[i]:.4f}' if z0_r2 is not None and np.isfinite(z0_r2[i]) else 'nan',
                'void_fraction': f'{vf:.4f}' if np.isfinite(vf) else 'nan',
                'Spectrum_Index': i + 1,
                'InShapefile': '1' if inside_mask is not None and inside_mask[i] else '0',
            }
            if not inside_only or row['InShapefile'] == '1':
                rows.append(row)
        base_fields = ['Lon', 'Lat', 'Zt', 'Zt_unc',
                        'Z0', 'Z0_unc', 'Zb', 'Zb_unc',
                        'Gradient_degC_per_km', 'Gradient_unc_degC_per_km',
                        'Qs_mW_per_m2', 'Qs_unc_mW_per_m2',
                        'B', 'Zt_misfit', 'Zt_R2', 'Z0_misfit', 'Z0_R2',
                        'void_fraction', 'Spectrum_Index', 'InShapefile']
        with open(path, 'w', newline='', encoding='utf-8') as f:
            f.write('# Cpd = Curie-point depth estimate (km). Gradient in Â°C/km. '
                    'Qs = surface heat flow (mW/mÂ²). '
                    'Gradient_unc/Qs_unc = propagated standard errors from σZb. '
                    'void_fraction = fraction of window footprint inside the data-void polygons. '
                    'Spectrum_Index = window number (1-based, matches spectrum PNG names). '
                    'InShapefile = 1 if the window centre lies inside the loaded shapefile, else 0. '
                    'misfit = residual std error of linear fit. '
                    'R2 = coefficient of determination.\n')
            w = csv.DictWriter(f, fieldnames=base_fields)
            w.writeheader()
            w.writerows(rows)
        self.log(f'Exported {len(rows)} {method} rows to {path}')

# -----------------------------------------------------------------------------
# FUNCTION: _reset(self)
# PURPOSE: Reset all application state: clear data, results, plots, and logs.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _reset(self, internal=False):
        """Reset all application state: clear data, results, plots, and logs.

        Restores the GUI to its initial state as if freshly launched.
        Clears all loaded data, computed grids, analysis results, and
        resets every plot tab to its default empty state.
        """
        # cpd_est state
        global USER_VOID
        if not internal:
            USER_VOID = None
            self.void = None
            self.lbl_void.configure(text='No void shape', foreground=TEXT_MUTED)
        self.data = None
        self.data_full = None
        self.context = None
        self.area = None
        self.col_names = None
        self.proj = None
        self.grid = None
        self.results.clear()
        self.gridded.clear()
        self.selected_win_idx = 0
        self.dragging = None
        self.spec_lines = {}
        self.spec_fit_line = None
        self.depth_scatter = None
        self.lbl_grid_result.configure(text='Not gridded')

        # Shapefile
        self.hist_filter_shape_var.set(False)
        self.chk_inside.configure(state=tk.DISABLED)
        if not internal:
            self.pending_shape = ''
        self.shapes.clear()
        self._shape_loaded = False
        self.lbl_shape.configure(text='No shapefile loaded', foreground=TEXT_MUTED)

        # Clear logs
        if not internal:
            self.log_text.delete('1.0', tk.END)

        # Reset all plots
        for fig in [self.preview_canvas.figure, self.grid_canvas.figure,
                    self.spec_canvas.figure, self.depth_canvas.figure]:
            fig.clf()

        # Data Preview
        self.preview_ax = self.preview_canvas.figure.add_subplot(111)
        self.preview_ax.set_xlabel('Lon')
        self.preview_ax.set_ylabel('Lat')
        self.preview_ax.set_title('Magnetic Anomaly (nT)')
        self.preview_canvas.draw()

        # Grid
        self.grid_ax = self.grid_canvas.figure.add_subplot(111)
        self.grid_ax.set_xlabel('Lon')
        self.grid_ax.set_ylabel('Lat')
        self.grid_ax.set_title('Gridded Magnetic Anomaly')
        self.grid_canvas.draw()

        # Spectrum
        self.spec_ax = self.spec_canvas.figure.add_subplot(111)
        self.spec_ax.set_xlabel('Wavenumber k (1/km)')
        self.spec_ax.set_ylabel('ln(A(k))')
        self.spec_ax.set_title('Radial Power Spectrum')
        self.spec_ax.grid(True, alpha=0.3)
        self.spec_canvas.draw()

        # Points
        self.depth_ax = self.depth_canvas.figure.add_subplot(111)
        self.depth_ax.set_xlabel('Lon')
        self.depth_ax.set_ylabel('Lat')
        self.depth_ax.set_title('Curie-Point Depth (km)')
        self.depth_canvas.draw()

        # CPD
        self.cpd_ax = self.cpd_canvas.figure.add_subplot(111)
        self.cpd_ax.set_title('Curie-Point Depth (km)')
        self.cpd_canvas.draw()

        # Sensitivity
        self.sens_canvas.figure.clf()
        self.sens_ax = self.sens_canvas.figure.add_subplot(111)
        self.sens_ax.set_xlabel('Change in Qs (%)')
        self.sens_ax.set_title('Heat-Flow Parameter Sensitivity (one-at-a-time)')
        self.sens_canvas.draw()

        # Reset status
        self.status_var.set('Ready \u2014 use File \u2192 Open to load data')
        self.lbl_grid_result.configure(text='Not gridded')

        self.log('Reset \u2014 all results cleared.')

# -----------------------------------------------------------------------------
# FUNCTION: _plot_preview(self)
# PURPOSE: Plot the raw data points in the Data Preview tab.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _plot_preview(self):
        """Plot the raw data points in the Data Preview tab.

        Downsamples to 20k points if the dataset is larger, using
        random selection for consistent display.
        """
        if self.data is None:
            return
        self.preview_canvas.figure.clf()
        self.preview_ax = self.preview_canvas.figure.add_subplot(111)
        ax = self.preview_ax
        pts = self.data
        MAX_SCATTER = 20000
        if len(pts) > MAX_SCATTER:
            rng = np.random.default_rng(0)
            idx = rng.choice(len(pts), MAX_SCATTER, replace=False)
            pts = pts[idx]
        sc = ax.scatter(pts[:, 0], pts[:, 1], c=pts[:, 2],
                        s=1, cmap='RdBu_r', alpha=0.7)
        ax.set_xlabel('Lon')
        ax.set_ylabel('Lat')
        ax.set_aspect('equal')
        if len(pts) < len(self.data):
            ax.set_title(f'Magnetic Anomaly (showing {MAX_SCATTER} of {len(self.data)} points)')
        else:
            ax.set_title('Magnetic Anomaly (nT)')
        cbar = self.preview_canvas.figure.colorbar(sc, ax=ax, shrink=0.56)
        cbar.set_label('nT')
        self._plot_shapes(ax)
        self.preview_canvas.draw()

# -----------------------------------------------------------------------------
# FUNCTION: _auto_params(self)
# PURPOSE: Auto-optimise spectral parameters from data extent and grid spacing.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _auto_params(self):
        """Auto-optimise spectral parameters from data extent and grid spacing.

        Calls auto_params() with estimated grid dimensions and updates
        all WFT/CWT parameter fields in the sidebar.
        """
        if self.data is None:
            self.log('No data loaded.')
            return
        src = self._grid_source()
        dx = self.params['grid_dx'].get()
        dy = self.params['grid_dy'].get()
        if dx <= 0 or dy <= 0:
            self.log('Set grid spacing (dx, dy) first.')
            return
        # Use projected km coordinates for accurate grid estimation
        lon0 = float(np.median(src[:, 0]))
        lat0 = float(np.median(src[:, 1]))
        proj = project_data(src, lon0, lat0)
        km_x = proj[:, 0].max() - proj[:, 0].min()
        km_y = proj[:, 1].max() - proj[:, 1].min()
        est_nx = int(km_x / dx) + 1
        est_ny = int(km_y / dy) + 1
        ap = auto_params(est_nx, est_ny, dx, dy)
        for k in ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax',
                   'wft_zt_kmin', 'wft_zt_kmax', 'wft_z0_kmin', 'wft_z0_kmax',
                   'cwt_wvn0', 'cwt_voice', 'cwt_dist',
                   'cwt_zt_kmin', 'cwt_zt_kmax', 'cwt_z0_kmin', 'cwt_z0_kmax']:
            self.params[k].set(ap[k])
        self.lbl_grid_result.configure(text=f'Est. grid size: {est_nx}x{est_ny}')
        self.log(f'Auto-optimised: WFT win={ap["wft_winsize"]} step={ap["wft_step"]}  '
                 f'CWT dist={ap["cwt_dist"]}')

# -----------------------------------------------------------------------------
# FUNCTION: _update_grid_est(self)
# PURPOSE: Update the estimated grid size label from data extent and spacing.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_grid_est(self):
        """Update the estimated grid size label from data extent and spacing."""
        if self.data is None:
            return
        src = self._grid_source()
        dx, dy = self.params['grid_dx'].get(), self.params['grid_dy'].get()
        if dx <= 0 or dy <= 0:
            self.lbl_grid_result.configure(text='Est. grid size: --')
            return
        ls = src[:, 0].max() - src[:, 0].min()
        bs = src[:, 1].max() - src[:, 1].min()
        lon0 = float(np.median(src[:, 0]))
        lat0 = float(np.median(src[:, 1]))
        proj = project_data(src, lon0, lat0)
        km_x = proj[:, 0].max() - proj[:, 0].min()
        km_y = proj[:, 1].max() - proj[:, 1].min()
        nx = int(km_x / dx) + 1
        ny = int(km_y / dy) + 1
        self.lbl_grid_result.configure(text=f'Est. grid size: {nx}x{ny}')

# -----------------------------------------------------------------------------
# FUNCTION: _apply_preset(self, preset)
# PURPOSE: Apply a preset parameter dictionary to the GUI fields.
# PARAMETERS: self, preset
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _apply_preset(self, preset):
        """Apply a preset parameter dictionary to the GUI fields."""
        for k, v in preset.items():
            if k in self.params:
                self.params[k].set(v)
        self.log('Preset loaded.')
        if self.data is not None:
            self._update_grid_est()

# -----------------------------------------------------------------------------
# FUNCTION: _load_preset(self)
# PURPOSE: Load a preset parameter set from a JSON file.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _load_preset(self):
        """Load a preset parameter set from a JSON file."""
        path = filedialog.askopenfilename(title='Load preset',
                                           filetypes=[('JSON', '*.json'), ('All', '*.*')])
        if not path:
            return
        try:
            with open(path) as f:
                self._apply_preset(json.load(f))
        except Exception as e:
            messagebox.showerror('Error', f'Failed to load preset:\n{e}')

# -----------------------------------------------------------------------------
# FUNCTION: _save_preset(self)
# PURPOSE: Save the current parameter set to a JSON file.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _save_preset(self):
        """Save the current parameter set to a JSON file."""
        path = filedialog.asksaveasfilename(title='Save preset',
                                             defaultextension='.json',
                                             filetypes=[('JSON', '*.json')])
        if not path:
            return
        preset = {k: v.get() for k, v in self.params.items()}
        try:
            with open(path, 'w') as f:
                json.dump(preset, f, indent=2)
            self.log(f'Preset saved to {path}')
        except Exception as e:
            messagebox.showerror('Error', f'Failed to save preset:\n{e}')

    # ================================================================
    # Gridding
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _toggle_gmt_opts(self, *args)
# PURPOSE: Show/hide GMT-specific gridding options based on method selection.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _toggle_gmt_opts(self, *args):
        """Show/hide GMT-specific gridding options based on method selection."""
        if self.grid_method.get() == 'gmt':
            self.gmt_frame.grid()
        else:
            self.gmt_frame.grid_remove()

# -----------------------------------------------------------------------------
# FUNCTION: _grid_now(self)
# PURPOSE: Grid the loaded data using the selected method (MinCurv or RBF).
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _grid_now(self):
        """Grid the loaded data using the selected method (MinCurv or RBF).

        Projects geographic coordinates to Transverse Mercator (flat km),
        then interpolates scattered points onto a regular grid.
        Stores the result in self.grid and displays in the Grid tab.
        """
        if self.data is None:
            messagebox.showwarning('No Data', 'Load a data file first.')
            return
        try:
            dx, dy = self.params['grid_dx'].get(), self.params['grid_dy'].get()
            lon0, lat0 = self.params['lon0'].get(), self.params['lat0'].get()
            if dx <= 0 or dy <= 0:
                messagebox.showwarning('Invalid Spacing',
                                       'Set grid spacing (dx, dy) to a positive value first.')
                return
            self.log(f'Projecting...')
            proj = project_data(self._grid_source(), lon0, lat0)
            self.proj = proj
            method = self.grid_method.get()
            self.log(f'Gridding ({method})...')
            kw = {}
            if method == 'gmt':
                kw['tension'] = self.params['gmt_tension'].get()
                kw['interp'] = self.params['gmt_interp'].get()
            grid, gxmin, gxmax, gymin, gymax = grid_data(proj[:, :2], proj[:, 2], dx, dy, method=method, **kw)
            self.grid, self.gxmin, self.gxmax, self.gymin, self.gymax = grid, gxmin, gxmax, gymin, gymax
            ny, nx = grid.shape
            self.lbl_grid_result.configure(text=f'Gridded: {nx}x{ny}')
            self.log(f'  Grid: {nx}x{ny}  ({gxmin:.1f}..{gxmax:.1f}, {gymin:.1f}..{gymax:.1f})')
            self._plot_grid()
            messagebox.showinfo('Gridding Complete', f'{nx}x{ny} grid created\nView in "Grid" tab')
        except Exception as e:
            self.log(f'Gridding failed: {e}')
            messagebox.showerror('Error', f'Gridding failed:\n{e}')

    # ================================================================
    # Pipeline - Main analysis workflow
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _run_pipeline(self, method, force_fixed_beta=False)
# PURPOSE: Run the CPD estimation pipeline in a background thread.
# PARAMETERS: self, method, force_fixed_beta
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_pipeline(self, method, force_fixed_beta=False):
        """Run the CPD estimation pipeline in a background thread.

        Steps in the pipeline:
        1. Validate data and grid exist
        2. Compute spectral transform (WFT or CWT)
        3. Filter windows outside the data extent (edge correction)
        4. Optionally auto-optimize fractal exponent B per window
        5. Fit Zt and Z0 via linear regression on the corrected spectra
        6. Compute CPD: Zb = 2*Z0 - Zt - altitude
        7. Inverse-project results back to geographic coordinates
        8. Update all plot tabs with results

        Parameters
        ----------
        method : str
            'CWT', 'WFT', or 'BOTH' (runs CWT then WFT).
        force_fixed_β : bool
            If True, bypass the Auto-B checkbox and always use fixed β.
            Used by the "Auto-optimise" workflow.
        """
        if self.data is None:
            messagebox.showwarning('No Data', 'Load a data file first.')
            return
        # Auto-β is a WFT-only option: CWT is not run while it is selected.
        if self.cpd_est_auto_b_var.get() and not force_fixed_beta and method != 'WFT':
            method = 'WFT'
            self.log('Auto-\u03b2 is selected: running WFT only (CWT not run).')
        needed = {'WFT': ['B'], 'CWT': ['cwt_B'], 'BOTH': ['B', 'cwt_B']}[method]
        if any(not 1.0 <= self.params[key].get() <= 6.0 for key in needed):
            messagebox.showwarning('Select \u03b2',
                                   'Enter a \u03b2 value between 1.0 and 6.0 for each method you run.')
            return
        # Sensitivity results from an earlier run no longer apply
        self._beta_sweep_data = self._taper_data = self._beta_stab_data = None
        self.hist_filter_shape_var.set(False)  # analysis always covers the whole rectangle
        self.chk_inside.configure(state=tk.DISABLED)
        self._set_buttons(tk.DISABLED)
        self.log(f'Starting {method}...')
        threading.Thread(target=self._run_thread, args=(method, force_fixed_beta), daemon=True).start()

# -----------------------------------------------------------------------------
# FUNCTION: _set_buttons(self, state)
# PURPOSE: Enable or disable the Run CWT/WFT/Both buttons.
# PARAMETERS: self, state
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _set_buttons(self, state):
        """Enable or disable the Run CWT/WFT/Both buttons."""
        for b in [self.btn_run_wft, self.btn_run_cwt, self.btn_run_both, self.btn_export_csv]:
            b.configure(state=state)

# -----------------------------------------------------------------------------
# FUNCTION: _run_thread(self, method, force_fixed_beta=False)
# PURPOSE: Background thread that executes the spectral analysis pipeline.
# PARAMETERS: self, method, force_fixed_β
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _run_thread(self, method, force_fixed_beta=False):
        """Background thread that executes the spectral analysis pipeline.

        Runs spectral transform (WFT or CWT), filters edge windows,
        optionally optimizes B per window, fits depth estimates, and
        stores results in self.results. Communicates progress to the
        main thread via _logt() and schedules _on_done() on completion.
        """
        try:
            if self.grid is None:
                self._logt('ERROR: No grid. Click "Grid Data" first.')
                self.root.after(0, self._on_error, 'No grid. Click "Grid Data" first.')
                return
            dx, dy = self.params['grid_dx'].get(), self.params['grid_dy'].get()
            lon0, lat0 = self.params['lon0'].get(), self.params['lat0'].get()
            B = self.params['B'].get()
            grid = self.grid
            gxmin, gxmax, gymin, gymax = self.gxmin, self.gxmax, self.gymin, self.gymax
            methods = ['WFT', 'CWT'] if method == 'BOTH' else [method]

            for meth in methods:
                self._logt(f'--- {meth} ---')
                # Extract method-specific parameters
                if meth == 'WFT':
                    zt_km, zt_kx = self.params['wft_zt_kmin'].get(), self.params['wft_zt_kmax'].get()
                    z0_km, z0_kx = self.params['wft_z0_kmin'].get(), self.params['wft_z0_kmax'].get()
                    ws, st, dw, wm = (self.params[k].get() for k in
                                      ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax'])
                else:
                    zt_km, zt_kx = self.params['cwt_zt_kmin'].get(), self.params['cwt_zt_kmax'].get()
                    z0_km, z0_kx = self.params['cwt_z0_kmin'].get(), self.params['cwt_z0_kmax'].get()
                    ws = self.params['cwt_wvn0'].get()
                    st = 0
                    dw = wm = 0
                    B = self.params['cwt_B'].get()

                # --- Auto-β same-windows reuse: skip transform if spectra
                # are already stored from a previous fixed-β run.  This
                # closes the methodological gap noted in Reviewer 3
                # Comment 7 point 2 (different window configs for fixed-β
                # vs auto-β).
                reuse_stored = (not force_fixed_beta
                                and self.cpd_est_auto_b_var.get()
                                and self.cpd_est_auto_b_same_wins_var.get()
                                and meth in self.results
                                and 'spectra' in self.results[meth])

                if reuse_stored:
                    self._logt(f'  Reusing stored {meth} spectra for auto-\u03b2...')
                    stored_r = self.results[meth]
                    spec = stored_r['spectra']
                    coords = stored_r['coords']
                    lines = stored_r['lines']
                    zt_km, zt_kx = stored_r['zt_kmin'], stored_r['zt_kmax']
                    z0_km, z0_kx = stored_r['z0_kmin'], stored_r['z0_kmax']
                    nr = stored_r['nr']
                else:
                    self._logt(f'[3/5] {meth} spectrum...')
                    if meth == 'WFT':
                        if ws > min(grid.shape):
                            raise ValueError(
                                f'The WFT window ({ws * dx:.0f} km) is wider than the loaded area '
                                f'({min(grid.shape) * dx:.0f} km). Press "Run CWT" instead, or reload '
                                'with a larger buffer in the Open Data window.')
                        spec, coords, nr, nc = wft_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, st, dw, wm, taper=WFT_TAPER)
                        if WFT_TAPER:
                            self._logt('  WFT: Hann taper ON (WFT_TAPER=True)')
                        lines = int(wm / dw) + 1
                    else:
                        vo, di = self.params['cwt_voice'].get(), self.params['cwt_dist'].get()
                        spec, coords, nr, nc = cwt_spectrum(grid, gxmin, gxmax, gymin, gymax, ws, vo, di)
                        lm2 = 2.0 * min(dx, dy)
                        lmX = max((grid.shape[1] - 1) * dx, (grid.shape[0] - 1) * dy)
                        lines = int(1 + math.log(lmX / lm2) / ((1.0 / vo) * math.log(2.0)))
                        actual_ns = len(spec[0][0]['wavenumber']) if spec and spec[0] else lines
                        lines = actual_ns
                        # --- CWT fit ranges ---
                        # BUGFIX: previous versions recomputed the ranges here from fixed
                        # percentages of the scale count and silently discarded the values in
                        # the GUI / preset.  They are now honoured (clamped to the available
                        # scales); defaults are used only if they are unusable.
                        try:
                            w_dw = self.params['wft_dw'].get()
                            w_z0 = self.params['wft_z0_kmin'].get(), self.params['wft_z0_kmax'].get()
                            w_zt = self.params['wft_zt_kmin'].get(), self.params['wft_zt_kmax'].get()
                            wft_bands = (
                                (2.0 * math.pi * (w_z0[0] - 0.5) * w_dw, 2.0 * math.pi * (w_z0[1] - 0.5) * w_dw),
                                (2.0 * math.pi * (w_zt[0] - 0.5) * w_dw, 2.0 * math.pi * (w_zt[1] - 0.5) * w_dw))
                        except Exception:
                            wft_bands = None
                        zt_km, zt_kx, z0_km, z0_kx, rng_note = cwt_resolve_ranges(
                            zt_km, zt_kx, z0_km, z0_kx, actual_ns,
                            grid.shape[1], grid.shape[0], dx, dy, vo, wft_bands)
                        self._logt(f'  CWT ns={actual_ns}: Z0=[{z0_km},{z0_kx}] Zt=[{zt_km},{zt_kx}] {rng_note}')
                        self._logt(cwt_band_report(spec[0][0]['wavenumber'], zt_km, zt_kx, z0_km, z0_kx))

                    self._logt(f'  {nr}x{nc} windows ({len(coords)})')

                    xmin_d, xmax_d = self.proj[:, 0].min(), self.proj[:, 0].max()
                    ymin_d, ymax_d = self.proj[:, 1].min(), self.proj[:, 1].max()
                    buf = max(dx, dy)
                    valid = ((coords[:, 0] >= xmin_d - buf) & (coords[:, 0] <= xmax_d + buf) &
                             (coords[:, 1] >= ymin_d - buf) & (coords[:, 1] <= ymax_d + buf))
                    if meth == 'WFT':
                        half_km = ws * dx / 2.0
                        if self.area is not None and self.area_buffer_km < half_km - dx:
                            self._logt(f'  WARNING: buffer {self.area_buffer_km:.1f} km is less than half '
                                       f'the WFT window ({half_km:.1f} km); WFT may not reach the '
                                       'edges of the shape.')
                    else:
                        k_lo = 2.0 * math.pi * float(
                            spec[0][0]['wavenumber'][max(0, min(z0_km, zt_km) - 1)])
                        half_km = cwt_footprint_halfwidth_km(k_lo, ws)
                    if self.void is not None and valid.any():
                        before = int(valid.sum())
                        valid[valid] = self._allowed_windows(
                            inverse_project(coords[valid], lon0, lat0), half_km)
                        self._logt(f'  area/void filter skipped {before - int(valid.sum())} windows')
                    if not valid.any():
                        raise ValueError(
                            f'{meth}: no usable window (grid {grid.shape[1]}x{grid.shape[0]}). '
                            'Check the area, void shape and void limit, increase the buffer, '
                            'or reduce the window size.')
                    spec_flat = [s for row in spec for s in row]
                    spec = [[s] for s in [spec_flat[i] for i in range(len(valid)) if valid[i]]]
                    coords = coords[valid]
                    nr, nc = len(spec), 1
                    self._logt(f'  after edge filter: {len(coords)} windows')

                self._logt('[4/5] Fitting...')
                altitude = self.params['altitude'].get()

                # --- Per-window fractal exponent (B) optimization ---
                # When Auto-B is enabled, each window gets its own optimal B
                # value via Newton-Raphson iteration, improving accuracy for
                # heterogeneous crustal geology.
                use_auto_b = self.cpd_est_auto_b_var.get() and not force_fixed_beta
                B_array = None
                B_values = []
                B_r2s = []
                if use_auto_b:
                    self._logt('  Auto-optimizing B per window...')
                    for row in spec:
                        for s in row:
                            w_arr, lp_arr = s['wavenumber'], s['log_power']
                            nw = len(w_arr)
                            # Convert absolute indices to fractions of spectrum length
                            zt_frac = (zt_km / max(nw, 1), zt_kx / max(nw, 1))
                            z0_frac = (z0_km / max(nw, 1), z0_kx / max(nw, 1))
                            # Guard against inverted ranges
                            if zt_frac[0] > zt_frac[1]:
                                zt_frac = (zt_frac[1], zt_frac[0])
                            if z0_frac[0] > z0_frac[1]:
                                z0_frac = (z0_frac[1], z0_frac[0])
                            # Auto-expand if range too narrow (< 5 bins or < 15% of spectrum)
                            zt_bins = round(nw * (zt_frac[1] - zt_frac[0]))
                            z0_bins = round(nw * (z0_frac[1] - z0_frac[0]))
                            if zt_bins < 5 or zt_frac[1] - zt_frac[0] < 0.15:
                                center = (zt_frac[0] + zt_frac[1]) / 2.0
                                zt_frac = (max(0.05, center - 0.20), min(0.95, center + 0.20))
                            if z0_bins < 5 or z0_frac[1] - z0_frac[0] < 0.15:
                                center = (z0_frac[0] + z0_frac[1]) / 2.0
                                z0_frac = (max(0.02, center - 0.15), min(0.50, center + 0.15))
                            # Ensure ranges are not inverted after auto-expand
                            if zt_frac[0] >= zt_frac[1]:
                                zt_frac = (max(0.05, zt_frac[0] - 0.10), min(0.95, zt_frac[0] + 0.10))
                            if z0_frac[0] >= z0_frac[1]:
                                z0_frac = (max(0.02, z0_frac[0] - 0.10), min(0.50, z0_frac[0] + 0.10))
                            bb, br2, _ = optimize_beta_cpd_est(
                                w_arr, lp_arr,
                                zt_range=zt_frac, z0_range=z0_frac)
                            B_values.append(bb)
                            B_r2s.append(br2)
                    B_array = np.array(B_values)
                    self._logt(f'  B range: {B_array.min():.1f}..{B_array.max():.1f}')

                # CWT: Z0 uses fixed B (Auto-B over-corrects low-k CWT spectrum).
                # WFT: Z0 uses Auto-B (works well for Fourier spectra).
                B_array_z0 = np.full_like(B_array, B) if (use_auto_b and meth == 'CWT') else B_array
                zt, ztu, z0, z0u, zb, zbu, zt_mf, zt_r2, z0_mf, z0_r2 = calc_depth_from_spectra(
                    spec, coords, B, lines, zt_km, zt_kx, z0_km, z0_kx, altitude,
                    B_array=B_array, B_array_z0=B_array_z0)

                # --- Plausibility check: Zt / Z0 are measured from the OBSERVATION LEVEL ---
                # (e.g. EMAG2v3 is a 4 km-altitude compilation), so a spectral Zt far
                # below the altitude means the source top would lie above the ground.
                try:
                    _zt_ok = np.asarray(zt, float)
                    _zt_ok = _zt_ok[np.isfinite(_zt_ok) & (_zt_ok > 0)]
                    _z0_ok = np.asarray(z0, float)
                    _z0_ok = _z0_ok[np.isfinite(_z0_ok) & (_z0_ok > 0)]
                    if _zt_ok.size and _z0_ok.size:
                        self._logt(f'  {meth} medians (from observation level): '
                                   f'Zt={np.median(_zt_ok):.2f} km, Z0={np.median(_z0_ok):.2f} km '
                                   f'(altitude subtracted from Zb: {altitude:.2f} km)')
                        if altitude > 1.0 and np.median(_zt_ok) < 0.5 * altitude:
                            self._logt(f'  WARNING: median Zt is < half the observation altitude '
                                       f'({altitude:.1f} km): physically implausible. Check B '
                                       f'(too high lowers Zt), the Zt band, and (WFT) spectral '
                                       f'leakage from untapered windows.')
                        _zb_ok = np.asarray(zb, float)
                        _zb_ok = _zb_ok[np.isfinite(_zb_ok) & (_zb_ok > 0)]
                        if ZB_WARN_KM is not None and _zb_ok.size:
                            _n_deep = int(np.sum(_zb_ok > ZB_WARN_KM))
                            if _n_deep:
                                self._logt(f'  NOTE: {_n_deep} of {_zb_ok.size} windows '
                                           f'({100.0 * _n_deep / _zb_ok.size:.0f}%) have Zb > {ZB_WARN_KM:.0f} km, '
                                           f'deeper than typical crustal thickness; Z0 is poorly '
                                           f'resolved there (sensitive to B and the Z0 band).')
                except Exception:
                    pass

                self._logt('[5/5] Inverse project...')
                lonlat = inverse_project(coords, lon0, lat0)

                # --- Data-void fraction per window (reviewer request) ---
                void_fraction = None
                void_halfwidth_km = float('nan')
                if meth == 'WFT' and ws > 0:
                    # WFT uses a square window of `ws` cells, dx km per cell
                    void_halfwidth_km = (ws / 2.0) * dx
                elif meth == 'CWT':
                    # The Morlet wavelet is not local: its power-weighted RMS radius is
                    # wvn0 / (sqrt(2) * k) km.  Use the footprint at the LOWEST wavenumber
                    # entering the Z0 / Zt fits (the previous value, the output step
                    # `di`, under-estimated it by an order of magnitude and was also
                    # undefined when stored spectra were re-used).
                    _kax = spec[0][0]['wavenumber']
                    _k_lo = 2.0 * math.pi * float(_kax[max(0, min(z0_km, zt_km) - 1)])
                    void_halfwidth_km = cwt_footprint_halfwidth_km(_k_lo, ws)
                if np.isfinite(void_halfwidth_km) and void_halfwidth_km > 0:
                    try:
                        void_fraction = void_fraction_series(
                            lonlat, void_halfwidth_km, lon0=lon0)
                    except Exception:
                        void_fraction = None
                    if void_fraction is not None:
                        cc = void_classify_counts(void_fraction)
                        self._logt(
                            f'  Void fraction: {void_fraction.min():.3f}..'
                            f'{void_fraction.max():.3f}  classes: '
                            f'clear={cc["clear"]}, overlap={cc["overlap"]}, '
                            f'dominated(>=0.5)={cc["dominated"]}')

                self.results[meth] = {
                    'spectra': spec, 'coords': coords, 'lonlat': lonlat,
                    'nr': nr, 'nc': nc,
                    'zt': zt, 'ztu': ztu, 'z0': z0, 'z0u': z0u, 'zb': zb, 'zbu': zbu,
                    'zt_misfit': zt_mf, 'zt_r2': zt_r2,
                    'z0_misfit': z0_mf, 'z0_r2': z0_r2,
                    'lines': lines,
                    'zt_kmin': zt_km, 'zt_kmax': zt_kx,
                    'z0_kmin': z0_km, 'z0_kmax': z0_kx,
                    'B_used': B, 'auto_b': use_auto_b,
                    'B_array': B_array, 'B_array_z0': B_array_z0,
                    'B_r2s': np.array(B_r2s) if B_r2s else None,
                    'void_fraction': void_fraction,
                    'void_halfwidth_km': void_halfwidth_km,
                }
                self._logt(f'  Cpd: {zb.min():.2f}..{zb.max():.2f} km (mean={zb.mean():.2f})')

            if method == 'BOTH':
                self._run_all_sensitivities()
            self.root.after(0, self._on_done, method)
        except Exception as e:
            self._logt(f'ERROR: {e}')
            self._logt(traceback.format_exc())
            self.root.after(0, self._on_error, str(e))

# -----------------------------------------------------------------------------
# FUNCTION: _logt(self, msg)
# PURPOSE: Thread-safe log: schedules a log() call on the main thread.
# PARAMETERS: self, msg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _logt(self, msg):
        """Thread-safe log: schedules a log() call on the main thread."""
        self.root.after(0, self.log, msg)

# -----------------------------------------------------------------------------
# FUNCTION: _on_done(self, method)
# PURPOSE: Callback when the pipeline thread completes.
# PARAMETERS: self, method
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_done(self, method):
        """Callback when the pipeline thread completes.

        Re-enables buttons, updates all plot tabs (depth, spectrum, CPD,
        histogram), and shows a summary message box.  When a β scan was
        performed (via _optimise_from_cpd_range), shows a detailed summary
        dialog with depth statistics.
        """
        self._set_buttons(tk.NORMAL)
        self._sync_inside_option()
        self.log('Pipeline complete.')
        meths = ['WFT', 'CWT'] if method == 'BOTH' else [method]
        for m in meths:
            self._grid_derived_quantities(m)
        self._update_depth_plot()
        self._update_spectrum_plot()
        self._update_cpd_plot()
        self._update_histogram()
        self._update_sensitivity()
        self.notebook.select(2)

        # --- Summary dialog (from β scan) ---
        if hasattr(self, '_beta_scan_results') and self._beta_scan_results is not None:
            self._show_optimise_summary(meths)
            self._beta_scan_results = None
            self._beta_scan_best = None
            return

        label = ' + '.join(meths)
        if len(meths) == 1:
            r = self.results[meths[0]]
            msg = f'{label} complete\nCpd: {r["zb"].min():.2f}..{r["zb"].max():.2f} km\nView in "Points" tab'
        else:
            r1, r2 = self.results['WFT'], self.results['CWT']
            msg = (f'{label} complete\n'
                   f'WFT Cpd: {r1["zb"].min():.2f}..{r1["zb"].max():.2f} km\n'
                   f'CWT Cpd: {r2["zb"].min():.2f}..{r2["zb"].max():.2f} km\n'
                   f'View "Points" tab')
        messagebox.showinfo('Pipeline Complete', msg)

# -----------------------------------------------------------------------------
# FUNCTION: _show_optimise_summary(self, meths)
# PURPOSE: Show a summary dialog after β scan + pipeline completes.
# PARAMETERS: self, meths
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _show_optimise_summary(self, meths):
        """Show a summary dialog after β scan + pipeline completes.

        Displays the full β scan results table and the final depth statistics
        for the best β chosen by the optimiser.
        """
        best_beta = self._beta_scan_best
        table = self._beta_scan_results

        # Build beta scan results text
        lines = []
        lines.append('β SCAN RESULTS')
        lines.append(f'{"β":>5}  {"WFT Zb":>8}  {"CWT Zb":>8}  {"ΔZb":>6}  {"WFT σ":>7}  {"CWT σ":>7}')
        lines.append(f'{"─"*5}  {"─"*8}  {"─"*8}  {"─"*6}  {"─"*7}  {"─"*7}')
        for row in table:
            flag = ' ←' if row['beta'] == best_beta else ''
            lines.append(f'{row["beta"]:5.1f}  {row["wft_median"]:8.1f}  {row["cwt_median"]:8.1f}  '
                         f'{row["discrepancy"]:6.1f}  {row["wft_std"]:7.1f}  {row["cwt_std"]:7.1f}{flag}')
        lines.append('')
        lines.append(f'Selected β = {best_beta:.1f} (smallest WFT-CVT discrepancy)')

        # Final depth statistics for the best β
        lines.append('')
        lines.append('FINAL DEPTH STATISTICS (best β)')
        ts_lit = 32.0  # mean annual surface temperature, Nigeria (°C) - satellite-derived Nigerian mean (MODIS MOD11A2; Menegbo, 2024)
        for m in meths:
            if m in self.results:
                r = self.results[m]
                zb = r['zb']
                zb_valid = zb[zb > 0]
                zt = r['zt']
                z0 = r['z0']
                lines.append(f'')
                lines.append(f'{m}:')
                lines.append(f'  Zb: median={np.median(zb_valid):.2f} km, '
                             f'mean={np.mean(zb_valid):.2f} km, '
                             f'std={np.std(zb_valid):.2f} km')
                lines.append(f'  Zb range: {zb_valid.min():.2f} â€“ {zb_valid.max():.2f} km')
                lines.append(f'  Zt: median={np.median(zt[zt > 0]):.2f} km')
                lines.append(f'  Z0: median={np.median(z0[z0 > 0]):.2f} km')
                lines.append(f'  Valid windows: {len(zb_valid)}')

                # Void-excluded statistics (reviewer request)
                vf = r.get('void_fraction')
                if vf is not None:
                    keep = (vf[zb > 0] <= 0.5)
                    zb_k = zb_valid[keep]
                    altitude = self.params['altitude'].get()
                    qs_k = np.array([
                        geotherm(altitude, ts_lit, 580.0, 2.5, 10.0, 2.5,
                                 zb_valid[i] + altitude)[2]
                        if zb_valid[i] > 0 else np.nan
                        for i in range(len(zb_valid))])
                    qs_k = qs_k[keep]
                    if len(zb_k) > 0:
                        lines.append(f'  Void-excluded (f>0.5 dropped, '
                                     f'{len(zb_valid) - len(zb_k)} of {len(zb_valid)}):')
                        lines.append(f'    Zb: mean={np.mean(zb_k):.2f} km, '
                                     f'median={np.median(zb_k):.2f} km, '
                                     f'std={np.std(zb_k):.2f} km')
                        lines.append(f'    Qs (Ts={ts_lit:.0f}Â°C): mean={np.mean(qs_k):.2f} '
                                     f'mW/m2, median={np.median(qs_k):.2f} mW/m2, '
                                     f'std={np.std(qs_k):.2f} mW/m2')

        # Create top-level window
        dlg = tk.Toplevel(self.root)
        dlg.title('Auto-optimise ─ Summary')
        dlg.geometry('560x580')
        dlg.transient(self.root)
        dlg.grab_set()

        # Title
        ttk.Label(dlg, text='Optimisation Summary',
                  font=('', 12, 'bold')).pack(pady=(10, 5))

        # Text widget
        text = tk.Text(dlg, wrap=tk.NONE, font=('Consolas', 9),
                       bg=BG_LOG, fg=TEXT_LOG, relief=tk.SUNKEN, padx=8, pady=8)
        scrollbar_v = ttk.Scrollbar(dlg, orient=tk.VERTICAL, command=text.yview)
        scrollbar_h = ttk.Scrollbar(dlg, orient=tk.HORIZONTAL, command=text.xview)
        text.configure(yscrollcommand=scrollbar_v.set, xscrollcommand=scrollbar_h.set)

        scrollbar_v.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_h.pack(side=tk.BOTTOM, fill=tk.X)
        text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        text.insert(tk.END, '\n'.join(lines))
        text.configure(state=tk.DISABLED)

        # Close button
        ttk.Button(dlg, text='Close', command=dlg.destroy).pack(pady=8)

# -----------------------------------------------------------------------------
# FUNCTION: _on_error(self, msg)
# PURPOSE: Internal implementation function: _on_error.
# PARAMETERS: self, msg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_error(self, msg):
        self._set_buttons(tk.NORMAL)
        messagebox.showerror('Pipeline Error', msg)

    # ================================================================
    # Spectrum plot with draggable range markers
    # ================================================================

    # ------------------------------------------------------------------
    # _update_spectrum_plot: Refresh the Spectra tab with the currently
    # selected window's spectrum, including shaded fitting ranges,
    # linear fit lines, depth/B/R^2 annotations, and geotherm panel.
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _update_spectrum_plot(self)
# PURPOSE: Update the Spectra tab with the selected method's results.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_spectrum_plot(self):
        """Update the Spectra tab with the selected method's results.

        Plots log(power) vs wavenumber for the selected window, with:
        - Shaded Zt and Z0 fitting ranges
        - Linear fit lines (blue for Zt, magenta for Z0)
        - Legend with depth estimates, B, misfit, and R^2
        - Draggable range markers for interactive adjustment
        """
        """Update the Spectra tab with the selected method's results.

        For CPD-INV (CWT/WFT): plots log(power) vs wavenumber with
        draggable range markers for Zt and Z0 fitting.
        """
        method = self.spec_method_var.get()

        # CPD-EST methods (CWT, WFT)
        if method not in self.results:
            self.spec_ax.clear()
            self.spec_ax.set_title(f'No {method} results.')
            self.spec_canvas.draw()
            return
        r = self.results[method]
        n_total = len(r['zb'])
        wi = min(self.spec_win_var.get(), n_total - 1)
        if wi < 0:
            wi = 0
        # Respect the shapefile-area filter: snap navigation onto the
        # nearest window whose centre lies inside the loaded shapefile.
        if self.hist_filter_shape_var.get():
            inside = self._window_mask(r['lonlat'])
            if inside is not None and inside.any() and not inside[wi]:
                ids = np.where(inside)[0]
                wi = int(ids[np.argmin(np.abs(ids - wi))])
        self.spec_win_var.set(wi)
        self.spec_win_spin.configure(to=n_total - 1)
        self.selected_win_idx = wi

        sr = r['spectra']
        ri = wi // r['nc']
        ci = wi % r['nc']
        if ri >= len(sr):
            ri = len(sr) - 1
        if ci >= len(sr[ri]):
            ci = len(sr[ri]) - 1
        spec = sr[ri][ci]
        w, lp = spec['wavenumber'], spec['log_power']
        valid = lp > -9990
        B = r['B_used']

        self.spec_ax.clear()
        self.geotherm_ax.set_visible(False)
        self.spec_ax.set_position([0.07, 0.1, 0.88, 0.83])
        self._draw_cpd_est_spectrum(self.spec_ax, method, r, w, lp, wi, valid, B)
        self.spec_canvas.draw()
        self.lbl_spec_info.configure(
            text=f'Win {wi+1}/{n_total}  Cpd={r["zb"][wi]:.2f} km')

    # ------------------------------------------------------------------
    # _draw_cpd_est_spectrum: Core drawing routine for a single spectrum.
    # Plots the observed log-power spectrum, shaded Zt/Z0 fitting ranges,
    # linear fit lines (blue=Zt, magenta=Z0), and computes legend info
    # (depths, B, misfit, R^2). Used by both the interactive display and
    # the PNG export function.
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _draw_cpd_est_spectrum(self, ax, method, r, w, lp, wi, valid, B, eps=1e-30)
# PURPOSE: Draw a single CPD-EST spectrum on a matplotlib axes.
# PARAMETERS: self, ax, method, r, w, lp, wi, valid, B, eps
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _draw_cpd_est_spectrum(self, ax, method, r, w, lp, wi, valid, B, eps=1e-30):
        """Draw a single CPD-EST spectrum on a matplotlib axes.

        Used by both the Spectra tab display and the Export PNG function.
        Plots the observed spectrum, shaded fitting ranges, fit lines,
        legend with depth/B/misfit/R^2, and text annotations.
        """
        # nb: total number of wavenumber bins in this spectrum
        nb = len(w)

# -----------------------------------------------------------------------------
# FUNCTION: _ci(v)
# PURPOSE: Clamp an index to the valid range [0, nb-1].
# PARAMETERS: v
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _ci(v):
            """Clamp an index to the valid range [0, nb-1]."""
            return max(0, min(v, nb - 1))

        # z0_i0, z0_i1: 0-based start/end indices for the Z0 fitting range
        z0_i0, z0_i1 = _ci(r['z0_kmin'] - 1), _ci(r['z0_kmax'])
        # zt_i0, zt_i1: 0-based start/end indices for the Zt fitting range
        zt_i0, zt_i1 = _ci(r['zt_kmin'] - 1), _ci(r['zt_kmax'])

        # --- Plot the observed spectrum ---
        ax.plot(w[valid], lp[valid], 'o-', color='#333', ms=3.68, lw=1.104, zorder=3)
        ax.set_xlabel('Wavenumber k (1/km)')
        ax.set_ylabel('ln(A(k))')
        ax.set_title(f'{method} Window {wi + 1} ({r["lonlat"][wi,0]:.3f},{r["lonlat"][wi,1]:.3f})  Zb={r["zb"][wi]:.2f} km')
        ax.grid(True, alpha=0.3)

        # --- Shade Zt and Z0 fitting ranges ---
        # Z0 range shaded in orange
        if z0_i1 > z0_i0:
            ax.axvspan(w[max(0, z0_i0)], w[min(nb-1, z0_i1)], alpha=0.08, color='#fdae61')
        # Zt range shaded in light blue
        if zt_i1 > zt_i0:
            ax.axvspan(w[max(0, zt_i0)], w[min(nb-1, zt_i1)], alpha=0.08, color='#abd9e9')
        # Vertical dashed lines at Z0 and Zt range boundaries
        for kx, clr in [(r['z0_kmin'], '#fdae61'), (r['z0_kmax'], '#fdae61'),
                        (r['zt_kmin'], '#abd9e9'), (r['zt_kmax'], '#abd9e9')]:
            i = _ci(kx - 1)
            ax.axvline(w[i] if i < nb else w[-1], color=clr, lw=2, ls='--')

        # --- Per-window β values for Zt and Z0 fit lines ---
        B_used = r.get('B_used', B)
        win_B_arr = r.get('B_array')
        B_zt = win_B_arr[wi] if win_B_arr is not None and wi < len(win_B_arr) else B_used
        B_array_z0_arr = r.get('B_array_z0')
        B_z0 = B_array_z0_arr[wi] if B_array_z0_arr is not None and wi < len(B_array_z0_arr) else B_used

        # --- Draw Zt fit line (blue) ---
        if zt_i1 > zt_i0:
            # kz: wavenumber in 1/km for the Zt fitting range
            kz = w[zt_i0:zt_i1] + eps
            # yz: fractal-corrected ln(amplitude) for Zt fit
            yz_full = lp[zt_i0:zt_i1] + (B_zt - 1) / 2.0 * np.log(kz)
            # Detect inflection point and trim to the linear regime
            adj = _detect_zt_linear_start(kz, yz_full, min_start=0)
            kz_trim = kz[adj:]
            yz = yz_full[adj:]
            v = np.isfinite(kz_trim) & np.isfinite(yz) & (yz > -9990)
            if v.sum() >= 2:
                # Theil-Sen robust fit - resistant to outliers
                ts_slope, ts_intercept, _ = _theil_sen_fit(kz_trim[v], yz[v])
                fv_defrac = ts_intercept + ts_slope * kz_trim[v]
                # fv: fitted curve back-transformed to log(amplitude) space
                fv = fv_defrac - (B_zt - 1) / 2.0 * np.log(kz_trim[v])
                ax.plot(w[zt_i0:zt_i1][adj:][v], fv, '-', color='#2965cc', lw=2.42, alpha=0.8)

        # --- Draw Z0 fit line (magenta) ---
        if z0_i1 > z0_i0:
            # kz: wavenumber in 1/km for the Z0 fitting range
            kz = w[z0_i0:z0_i1] + eps
            # yz: defractured spectrum with -ln(k) term for centroid depth
            yz = lp[z0_i0:z0_i1] + (B_z0 - 1) / 2.0 * np.log(kz) - np.log(kz)
            # Intersect with valid mask so the fit line is only drawn where
            # observed data exists. Without this, the -ln(k) boost in yz
            # can push sentinel bins above -9990, extending the fit line
            # into regions with no observed data points.
            v = np.isfinite(kz) & np.isfinite(yz) & (yz > -9990) & valid[z0_i0:z0_i1]
            if v.sum() >= 2:
                # Theil-Sen robust fit - resistant to noisy CWT scales
                ts_slope, ts_intercept, _ = _theil_sen_fit(kz[v], yz[v])
                fv = ts_intercept + ts_slope * kz[v]
                # Back-transform to log(amplitude) space for plotting
                fv_plot = fv - (B_z0 - 1) / 2.0 * np.log(kz[v]) + np.log(kz[v])
                ax.plot(w[z0_i0:z0_i1][v], fv_plot, '-', color='#c90076', lw=2.42, alpha=0.8)

        # --- Compute Qs (surface heat flow), Misfit, and R^2 for the legend ---
        # zb_val: CPD at this window (km)
        zb_val = r['zb'][wi]
        altitude = self.params['altitude'].get()
        # qs_mW: surface heat flow (mW/m^2) from the 1D geotherm
        qs_mW = np.nan
        if np.isfinite(zb_val) and zb_val > 0:
            try:
                Ts = self.params['mg_Ts'].get()
                Tc = self.params['mg_Tc'].get()
                A_val = self.params['mg_A'].get()
                D_val = self.params['mg_D'].get()
                k_val = self.params['mg_k'].get()
                _, _, qs_mW, _ = geotherm(altitude, Ts, Tc, A_val, D_val, k_val, zb_val + altitude)
            except Exception:
                pass
        # misfit_str: Zt residual std error (text for legend)
        misfit_str = 'N/A'
        # r2_str: Zt R^2 (text for legend)
        r2_str = 'N/A'
        if zt_i1 > zt_i0:
            kz_full = w[zt_i0:zt_i1] + eps
            yz_full = lp[zt_i0:zt_i1] + (B_zt - 1) / 2.0 * np.log(kz_full)
            adj = _detect_zt_linear_start(kz_full, yz_full, min_start=0)
            kz = kz_full[adj:]
            yz = yz_full[adj:]
            v = np.isfinite(kz) & np.isfinite(yz) & (yz > -9990)
            if v.sum() >= 2:
                # Theil-Sen fit residuals for R^2 and misfit
                ts_slope, ts_intercept, _ = _theil_sen_fit(kz[v], yz[v])
                fitted = ts_intercept + ts_slope * kz[v]
                # ss_res: sum of squared residuals
                ss_res = np.sum((yz[v] - fitted) ** 2)
                # ss_tot: total sum of squares
                ss_tot = np.sum((yz[v] - yz[v].mean()) ** 2)
                misfit_str = f'{np.sqrt(ss_res / len(kz[v])):.4f}'
                r2_str = f'{1 - ss_res / ss_tot:.4f}' if ss_tot > 0 else 'N/A'

        # --- Legend ---
        zt_val = r['zt'][wi]
        z0_val = r['z0'][wi]
        # B_zt, B_z0 already computed above (per-window β values)
        if win_B_arr is not None and abs(B_zt - B_z0) > 0.05:
            b_str = f'\u03b2(Zt)={B_zt:.1f}  \u03b2(Z0)={B_z0:.1f}'
        else:
            b_str = f'\u03b2 = {B_z0:.2f}'
        legend_items = [
            'Observed',
            f'Zt = {zt_val:.2f} km',
            f'Z0 = {z0_val:.2f} km',
            b_str,
            f'Misfit = {misfit_str}',
            f'R\u00b2 = {r2_str}',
        ]
        handles = [
            plt.Line2D([0], [0], color='#333', marker='o', markersize=3.68, lw=1.104),
            plt.Line2D([0], [0], color='#2965cc', lw=2.42),
            plt.Line2D([0], [0], color='#c90076', lw=2.42),
        ] + [plt.Line2D([0], [0], color='none', lw=0)] * 3
        ax.legend(handles, legend_items, fontsize=7, loc='upper right',
                  framealpha=0.9, edgecolor='gray')

        # --- Text annotations on the plot ---
        # Zt annotation (blue) at the right end of the Zt fit line
        if zt_i1 > zt_i0:
            kz_full = w[zt_i0:zt_i1] + eps
            yz_full = lp[zt_i0:zt_i1] + (B_zt - 1) / 2.0 * np.log(kz_full)
            adj = _detect_zt_linear_start(kz_full, yz_full, min_start=0)
            kz = kz_full[adj:]
            yz = yz_full[adj:]
            v = np.isfinite(kz) & np.isfinite(yz) & (yz > -9990)
            if v.sum() >= 2:
                ts_slope, ts_intercept, _ = _theil_sen_fit(kz[v], yz[v])
                fv = ts_intercept + ts_slope * kz[v]
                fv_plot = fv - (B_zt - 1) / 2.0 * np.log(kz[v])
                ax.text(w[zt_i0:zt_i1][adj:][v][-1], fv_plot[-1], f'  Zt={zt_val:.2f}',
                        fontsize=8, color='#2965cc', va='bottom')
        # Z0 annotation (magenta) at the left end of the Z0 fit line
        if z0_i1 > z0_i0:
            kz = w[z0_i0:z0_i1] + eps
            yz = lp[z0_i0:z0_i1] + (B_z0 - 1) / 2.0 * np.log(kz) - np.log(kz)
            v = np.isfinite(kz) & np.isfinite(yz) & (yz > -9990) & valid[z0_i0:z0_i1]
            if v.sum() >= 2:
                ts_slope, ts_intercept, _ = _theil_sen_fit(kz[v], yz[v])
                fv = ts_intercept + ts_slope * kz[v]
                fv_plot = fv - (B_z0 - 1) / 2.0 * np.log(kz[v]) + np.log(kz[v])
                ax.text(w[z0_i0:z0_i1][v][0], fv_plot[0], f'Z0={z0_val:.2f}  ',
                        fontsize=8, color='#c90076', va='bottom', ha='right')

    # ------------------------------------------------------------------
    # Interactive range marker handlers for the spectrum plot.
    # Users can click and drag vertical dashed lines on the spectrum
    # to adjust the Zt and Z0 fitting ranges in real time.
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _on_spec_click(self, event)
# PURPOSE: Handle mouse click on the spectrum plot (start dragging a range marker).
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_spec_click(self, event):
        """Handle mouse click on the spectrum plot (start dragging a range marker)."""
        if event.inaxes != self.spec_ax:
            self.dragging = None
            return
        for key, info in self.spec_lines.items():
            if info['line'].contains(event)[0]:
                self.dragging = key
                break

# -----------------------------------------------------------------------------
# FUNCTION: _on_spec_drag(self, event)
# PURPOSE: Handle mouse drag on the spectrum plot (move a range marker).
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_spec_drag(self, event):
        """Handle mouse drag on the spectrum plot (move a range marker)."""
        if self.dragging is None or event.inaxes != self.spec_ax:
            return
        method = self.spec_method_var.get()
        if method not in self.results:
            return
        r = self.results[method]
        sr = r['spectra']
        wi = self.selected_win_idx
        ri, ci = wi // r['nc'], wi % r['nc']
        if ri >= len(sr) or ci >= len(sr[ri]):
            return
        w = sr[ri][ci]['wavenumber']
        bi = max(0, min(np.argmin(np.abs(w - event.xdata)), len(w) - 1))
        self.spec_lines[self.dragging]['line'].set_xdata([w[bi]])
        self.spec_lines[self.dragging]['bin_idx'] = bi
        self.spec_canvas.draw()

# -----------------------------------------------------------------------------
# FUNCTION: _on_spec_release(self, event)
# PURPOSE: Handle mouse release on the spectrum plot (apply new range marker position).
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_spec_release(self, event):
        """Handle mouse release on the spectrum plot (apply new range marker position).
        
        Validates that Z0 and Zt ranges don't overlap and maintains
        recommended separation per Ndeg+/-ez Demarco et al. (2020).
        """
        if self.dragging is None:
            return
        bi = self.spec_lines[self.dragging]['bin_idx']
        zmap = {'z0_min': 'z0_kmin', 'z0_max': 'z0_kmax',
                'zt_min': 'zt_kmin', 'zt_max': 'zt_kmax'}
        pk = f'{self.spec_method_var.get().lower()}_{zmap[self.dragging]}'
        if pk in self.params:
            # Ndeg+/-ez Demarco et al. (2020): Validate that Z0 and Zt ranges don't overlap
            # and maintain recommended separation
            method = self.spec_method_var.get().lower()
            z0_kmin = self.params[f'{method}_z0_kmin'].get()
            z0_kmax = self.params[f'{method}_z0_kmax'].get()
            zt_kmin = self.params[f'{method}_zt_kmin'].get()
            zt_kmax = self.params[f'{method}_zt_kmax'].get()
            
            # Update the new value
            self.params[pk].set(bi + 1)
            
            # Re-read values after update
            if 'z0' in pk:
                if 'min' in pk:
                    z0_kmin = bi + 1
                else:
                    z0_kmax = bi + 1
            else:
                if 'min' in pk:
                    zt_kmin = bi + 1
                else:
                    zt_kmax = bi + 1
            
            # Validate no overlap: Z0 max must be < Zt min
            if z0_kmax >= zt_kmin:
                # Shift Zt min to maintain separation
                self.params[f'{method}_zt_kmin'].set(z0_kmax + 2)
                self.log(f'  Warning: Adjusted Zt min to {z0_kmax + 2} to avoid overlap')
            
            # Validate Z0 uses low wavenumbers (below 0.1/km)
            if method in self.results:
                spectra = self.results[method]['spectra']
                if spectra and len(spectra) > 0 and len(spectra[0]) > 0:
                    wavenumber = spectra[0][0]['wavenumber']
                    if z0_kmax <= len(wavenumber) and wavenumber[z0_kmax - 1] > 0.1:
                        # Find index where wavenumber <= 0.1
                        for i in range(len(wavenumber) - 1, -1, -1):
                            if wavenumber[i] <= 0.1:
                                self.params[f'{method}_z0_kmax'].set(i + 1)
                                self.log(f'  Warning: Adjusted Z0 max to {i + 1} (wavenumber <= 0.1/km)')
                                break
            
            self.log(f'  {pk} = {bi + 1}')
        self.dragging = None

# -----------------------------------------------------------------------------
# FUNCTION: _apply_lsfit_ranges(self)
# PURPOSE: Re-fit Zt and Z0 using the current wavenumber range parameters.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _apply_lsfit_ranges(self):
        """Re-fit Zt and Z0 using the current wavenumber range parameters.

        Triggered by the "Apply Ranges" button on the Spectra tab.
        Re-runs calc_depth_from_spectra with the current range settings
        and refreshes all result plots.
        """
        method = self.spec_method_var.get()
        if method not in self.results:
            return
        r = self.results[method]
        B = r['B_used']
        zt_km = self.params[f'{method.lower()}_zt_kmin'].get()
        zt_kx = self.params[f'{method.lower()}_zt_kmax'].get()
        z0_km = self.params[f'{method.lower()}_z0_kmin'].get()
        z0_kx = self.params[f'{method.lower()}_z0_kmax'].get()
        self.log(f'Re-fitting {method} with Z0[{z0_km}-{z0_kx}], Zt[{zt_km}-{zt_kx}]...')
        altitude = self.params['altitude'].get()
        zt, ztu, z0, z0u, zb, zbu, zt_mf, zt_r2, z0_mf, z0_r2 = calc_depth_from_spectra(
            r['spectra'], r['coords'], B, r['lines'],
            zt_km, zt_kx, z0_km, z0_kx, altitude)
        r.update(auto_b=False, B_array=np.full(len(zb), B), B_array_z0=np.full(len(zb), B))
        self._beta_sweep_data = self._beta_stab_data = None
        if method == 'WFT':
            self._taper_data = None
        r.update(zt=zt, ztu=ztu, z0=z0, z0u=z0u, zb=zb, zbu=zbu,
                 zt_misfit=zt_mf, zt_r2=zt_r2, z0_misfit=z0_mf, z0_r2=z0_r2,
                 zt_kmin=zt_km, zt_kmax=zt_kx, z0_kmin=z0_km, z0_kmax=z0_kx)
        self._grid_derived_quantities(method)
        self._update_spectrum_plot()
        self._update_depth_plot()
        self._update_cpd_plot()
        self._update_histogram()
        self.log(f'  Cpd: {zb.min():.2f}..{zb.max():.2f} km (mean={zb.mean():.2f})')

    # ------------------------------------------------------------------
    # _export_all_spectra: Batch export of spectrum images.
    # Uses the Agg (non-interactive) backend to avoid tkinter resource
    # exhaustion on large datasets. Optionally filters by shapefile.
    # ------------------------------------------------------------------
# -----------------------------------------------------------------------------
# FUNCTION: _export_all_spectra(self)
# PURPOSE: Export spectrum plots for all windows as PNG images.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_all_spectra(self):
        """Export spectrum plots for all windows as PNG images.

        Optionally filters windows inside a loaded shapefile polygon.
        Uses the Agg backend to avoid tkinter resource exhaustion.
        """
        method = self.spec_method_var.get()
        # Check if results exist
        if method not in self.results:
            messagebox.showinfo('No Results', f'Run {method} first.')
            return

        parent = filedialog.askdirectory(title='Select where to create the spectra folder')
        if not parent:
            return
        folder = os.path.join(parent, f'{self._export_stem(method)}_spectra')
        if os.path.isdir(folder) and os.listdir(folder):
            if not messagebox.askyesno('Folder exists',
                                       f'{folder} is not empty. Overwrite images with the same names?'):
                return
        os.makedirs(folder, exist_ok=True)

        # Ask if user wants to filter by shapefile
        filter_by_shape = self._ask_inside_only()
        if filter_by_shape is None:
            return

        # Switch to Agg backend for export
        import matplotlib
        old_backend = matplotlib.get_backend()
        matplotlib.use('Agg')

        try:
            self._export_cpd_est_spectra(method, folder, filter_by_shape)
        finally:
            matplotlib.use(old_backend)

# -----------------------------------------------------------------------------
# FUNCTION: _export_cpd_est_spectra(self, method, folder, filter_by_shape, tm)
# PURPOSE: Internal implementation function: _export_cpd_est_spectra.
# PARAMETERS: self, method, folder, filter_by_shape, tm
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _export_cpd_est_spectra(self, method, folder, filter_by_shape):
        r = self.results[method]
        sr = r['spectra']
        nc = r['nc']
        coords = r['coords']
        n_total = len(r['zb'])
        B = r['B_used']
        digits = max(3, len(str(n_total)))
        B_arr = r.get('B_array')
        altitude = self.params['altitude'].get()
        Ts = self.params['mg_Ts'].get()
        Tc = self.params['mg_Tc'].get()
        A_val = self.params['mg_A'].get()
        D_val = self.params['mg_D'].get()
        k_val = self.params['mg_k'].get()
        self.spec_export_prog['maximum'] = max(1, n_total)
        self.spec_export_prog['value'] = 0
        eps = 1e-30
        export_count = 0
        inside_mask = self._windows_inside_shapefile(r['lonlat']) if filter_by_shape else None
        failed_count = 0
        skipped_count = 0

        self.log(f'Exporting {n_total} CPD_EST spectra...')

        for wi in range(n_total):
            if inside_mask is not None and not inside_mask[wi]:
                skipped_count += 1
                self.spec_export_prog['value'] = wi + 1
                continue

            ri = wi // nc
            ci = wi % nc
            spec = sr[ri][ci]
            w, lp = spec['wavenumber'], spec['log_power']
            valid = lp > -9990
            fig = None
            try:
                fig = Figure(figsize=(7, 5), dpi=100)
                ax = fig.add_subplot(111)
                self._draw_cpd_est_spectrum(ax, method, r, w, lp, wi, valid, B)
                fig.tight_layout()
                outfile = os.path.join(folder, f'{method.lower()}_window_{wi + 1:0{digits}d}.png')
                fig.savefig(outfile, dpi=100, bbox_inches='tight')
                export_count += 1
            except Exception as e:
                failed_count += 1
                self.log(f'  Win {wi}: export error ─ {e}')
            finally:
                if fig is not None:
                    try: fig.clear()
                    except: pass
                if (wi + 1) % 20 == 0:
                    gc.collect()
            try:
                self.spec_export_prog['value'] = min(wi + 1, n_total)
                self.lbl_export_prog.configure(text=f'{wi+1}/{n_total}')
                self.root.update_idletasks()
            except: pass

        self.spec_export_prog['value'] = 0
        self.lbl_export_prog.configure(text='')
        msg = f'Export complete: {export_count} exported'
        if skipped_count: msg += f', {skipped_count} skipped'
        if failed_count: msg += f', {failed_count} failed'
        self.log(msg)
        messagebox.showinfo('Done', msg + f'\n{folder}')

# -----------------------------------------------------------------------------
# FUNCTION: _point_in_polygon(self, x, y, polygon_points)
# PURPOSE: Test whether a point lies inside a polygon using ray casting.
# PARAMETERS: self, x, y, polygon_points
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _point_in_polygon(self, x, y, polygon_points):
        """Test whether a point lies inside a polygon using ray casting.

        Used to filter spectrum windows that fall inside a loaded shapefile.
        """
        """Ray casting algorithm for point-in-polygon test"""
        n = len(polygon_points)
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon_points[i]
            xj, yj = polygon_points[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                inside = not inside
            j = i
        return inside

# -----------------------------------------------------------------------------
# FUNCTION: _windows_inside_shapefile(self, lonlat)
# PURPOSE: Boolean mask of windows whose centres lie inside any loaded shape.
# PARAMETERS: self, lonlat
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _windows_inside_shapefile(self, lonlat):
        """Boolean mask of windows whose centres lie inside any loaded shape.

        Returns None when no shapefile is loaded. Uses matplotlib Path
        testing per feature (same semantics as the ray-cast exporter:
        each feature's flat point list is treated as one polygon).
        """
        shapes = [s for s in self.shapes if getattr(s, 'shapeType', 5) in (5, 15, 25)]
        if not shapes:
            return None
        return Region(shapes, 'shape').contains(lonlat)

# -----------------------------------------------------------------------------
# FUNCTION: _window_mask(self, lonlat)
# PURPOSE: Mask of windows inside the shapefile when the shared filter is ON.
# PARAMETERS: self, lonlat
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _window_mask(self, lonlat):
        """Mask of windows inside the shapefile when the shared filter is ON.

        Returns None when the filter is unchecked or no shapefile is loaded.
        All plot tabs (Spectra, Points/CPD, CPD map, Histogram, Taper) apply
        this mask so analysis respects the shapefile area by default.
        """
        if not self.hist_filter_shape_var.get():
            return None
        return self._windows_inside_shapefile(lonlat)

    # ================================================================
    # Depth map - scatter plot of CPD values at window locations
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _update_depth_plot(self)
# PURPOSE: Update the Points tab with a scatter plot of CPD values.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_depth_plot(self):
        """Update the Points tab with a scatter plot of CPD values.

        Plots Zb (Curie-Point Depth) at each window location,
        coloured by depth, with shapefile overlays.
        """
        method = self.depth_method_var.get()

        # CPD_EST methods (CWT, WFT)
        if method not in self.results:
            self.depth_canvas.figure.clf()
            self.depth_ax = self.depth_canvas.figure.add_subplot(111)
            self.depth_ax.set_title(f'No {method} results.')
            self.depth_canvas.draw()
            return
        self.depth_canvas.figure.clf()
        self.depth_ax = self.depth_canvas.figure.add_subplot(111)
        r = self.results[method]
        ax = self.depth_ax
        inside = self._window_mask(r['lonlat'])
        sel = slice(None) if inside is None else inside
        n_disp = int(inside.sum()) if inside is not None else len(r['lonlat'])
        sc = ax.scatter(r['lonlat'][sel, 0], r['lonlat'][sel, 1],
                        c=r['zb'][sel], s=15, cmap='RdBu_r', edgecolors='none', vmin=0)
        ax.set_xlabel('Lon')
        ax.set_ylabel('Lat')
        ax.set_aspect('equal')
        ax.set_title(f'Curie-Point Depth Cpd (km)  [{n_disp}/{len(r["lonlat"])} windows]'
                     if inside is not None else 'Curie-Point Depth Cpd (km)')
        self.depth_canvas.figure.colorbar(sc, ax=ax, shrink=0.56).set_label('Cpd (km)')
        self._plot_shapes(ax)
        self.depth_canvas.draw()
        zb = r['zb']
        ok = zb > 0
        if inside is not None:
            ok = ok & inside
        g = np.full_like(zb, np.nan)
        g[ok] = 580.0 / zb[ok]
        hf2 = g * 2.0
        hf3 = g * 3.0
# -----------------------------------------------------------------------------
# FUNCTION: _s(arr)
# PURPOSE: Internal implementation function: _s.
# PARAMETERS: arr
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
        def _s(arr):
            return f'{arr[ok].min():.1f}â€“{arr[ok].max():.1f} (mean={arr[ok].mean():.1f})' if ok.any() else 'N/A'
        self.lbl_depth_stats.configure(
            text=f'n={int(ok.sum())}  Cpd: {zb[ok].min():.2f}..{zb[ok].max():.2f} '
                 f'mean={zb[ok].mean():.2f} std={zb[ok].std():.2f} km  |  '
                 f'Grad: {_s(g)} Â°C/km  |  '
                 f'HF: {_s(hf2)}â€“{_s(hf3)} mW/mÂ²')

# -----------------------------------------------------------------------------
# FUNCTION: _on_depth_click(self, event)
# PURPOSE: Handle click on the depth scatter plot (jump to that window's spectrum).
# PARAMETERS: self, event
# LITERATURE / IMPLEMENTATION BASIS: [R1]-[R5], [R7]-[R11].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _on_depth_click(self, event):
        """Handle click on the depth scatter plot (jump to that window's spectrum)."""
        if event.inaxes != self.depth_ax:
            return
        method = self.depth_method_var.get()
        if method not in self.results:
            return
        r = self.results[method]
        d2 = (r['lonlat'][:, 0] - event.xdata) ** 2 + (r['lonlat'][:, 1] - event.ydata) ** 2
        inside = self._window_mask(r['lonlat'])
        if inside is not None:
            d2 = np.where(inside, d2, np.inf)
        idx = int(np.argmin(d2))
        self.spec_method_var.set(method)
        self.spec_win_var.set(idx)
        self.notebook.select(2)
        self._update_spectrum_plot()

    # ================================================================
    # Gridding - Interpolate scattered CPD results onto regular grids
    # for the gridded-map tabs (CPD tab). Uses the same gridding
    # method selected for the input data (MinCurv or RBF).
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: _grid_derived_quantities(self, meth)
# PURPOSE: Grid the Zb (CPD) values for a given method.
# PARAMETERS: self, meth
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _grid_derived_quantities(self, meth):
        """Grid the Zb (CPD) values for a given method.

        Takes the scatter-plot Zb results and interpolates them onto a
        regular grid for the CPD tab display.
        """
        """Grid zb for a given method."""
        if meth not in self.results:
            return
        r = self.results[meth]
        coords = r['coords']
        zb = r['zb']
        dx = self.params['grid_dx'].get()
        dy = self.params['grid_dy'].get()
        method = self.grid_method.get()
        ok = zb > 0
        if self.hist_filter_shape_var.get():
            inside = self._window_mask(r['lonlat'])
            if inside is not None:
                ok = ok & inside
        if not ok.any():
            self.gridded[meth] = {'cpd': None}
            return
        try:
            kw = {}
            if method == 'gmt':
                kw['tension'] = self.params['gmt_tension'].get()
                kw['interp'] = self.params['gmt_interp'].get()
            grid, gxmin, gxmax, gymin, gymax = grid_data(
                coords[ok], zb[ok], dx, dy, method=method, **kw)
            if self.void is not None:
                XI, YI = np.meshgrid(np.linspace(gxmin, gxmax, grid.shape[1]),
                                     np.linspace(gymin, gymax, grid.shape[0]))
                cells = inverse_project(np.c_[XI.ravel(), YI.ravel()],
                                        self.params['lon0'].get(), self.params['lat0'].get())
                keep = self._allowed_windows(cells, 0.0).reshape(grid.shape)
                grid = np.where(keep, grid, np.nan)
            self.gridded[meth] = {'cpd': (grid, gxmin, gxmax, gymin, gymax)}
        except Exception as e:
            self.log(f'Warning: could not grid cpd: {e}')
            self.gridded[meth] = {'cpd': None}

# -----------------------------------------------------------------------------
# FUNCTION: _update_gridded_tab(self, method, canvas, ax_attr, lbl, grid_key, title, unit)
# PURPOSE: Update a gridded-map tab with interpolated data.
# PARAMETERS: self, method, canvas, ax_attr, lbl, grid_key, title, unit
# LITERATURE / IMPLEMENTATION BASIS: [R13]-[R18].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_gridded_tab(self, method, canvas, ax_attr, lbl, grid_key, title, unit):
        """Update a gridded-map tab with interpolated data.

        Parameters
        ----------
        method : str
            'CWT' or 'WFT'.
        canvas : FigureCanvasTkAgg
            The matplotlib canvas to draw on.
        ax_attr : str
            Attribute name for the axes object.
        lbl : ttk.Label
            Label to update with grid statistics.
        grid_key : str
            Key in self.gridded[method] (e.g., 'cpd').
        title : str
            Plot title.
        unit : str
            Colourbar unit label.
        """
        ax = getattr(self, ax_attr)
        canvas.figure.clf()
        ax = canvas.figure.add_subplot(111)
        ax.set_xlabel('Lon'); ax.set_ylabel('Lat')
        ax.set_aspect('equal')
        if method not in self.gridded or self.gridded[method].get(grid_key) is None:
            ax.set_title(f'No {method} results.')
            canvas.draw()
            setattr(self, ax_attr, ax)
            return
        grid, gxmin, gxmax, gymin, gymax = self.gridded[method][grid_key]
        lon0 = self.params['lon0'].get()
        lat0 = self.params['lat0'].get()
        tm = TransverseMercator(lon0, lat0)
        lon_min, lat_min = tm.inverse(gxmin, gymin)
        lon_max, lat_max = tm.inverse(gxmax, gymax)
        extent = [lon_min, lon_max, lat_min, lat_max]
        im = ax.imshow(grid, cmap='RdBu_r', aspect='equal', origin='lower', extent=extent)
        ax.set_title(title)
        canvas.figure.colorbar(im, ax=ax, shrink=0.56).set_label(unit)
        self._plot_shapes(ax)
        canvas.draw()
        txt = f'grid {grid.shape[1]}x{grid.shape[0]}  {np.nanmin(grid):.2f}â€“{np.nanmax(grid):.2f} mean={np.nanmean(grid):.2f} std={np.nanstd(grid):.2f}'
        lbl.configure(text=txt)
        setattr(self, ax_attr, ax)

# -----------------------------------------------------------------------------
# FUNCTION: _update_cpd_plot(self)
# PURPOSE: Update the CPD tab with a gridded map of interpolated CPD values.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def _update_cpd_plot(self):
        """Update the CPD tab with a gridded map of interpolated CPD values.

        Grids the Zb scatter points onto a regular grid using the same
        method as the main gridding step, then displays as a colour map.
        """
        self._update_gridded_tab(self.cpd_method_var.get(), self.cpd_canvas, 'cpd_ax',
                                 self.cpd_lbl, 'cpd', 'Curie-Point Depth (km)', 'km')

    # ================================================================
    # UI Builders
    # ================================================================

    # Logging
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: log(self, msg)
# PURPOSE: Append a message to the log text widget and scroll to bottom.
# PARAMETERS: self, msg
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def log(self, msg):
        """Append a message to the log text widget and scroll to bottom."""
        self.log_text.insert(tk.END, msg + '\n')
        self.log_text.see(tk.END)
        self.root.update_idletasks()

    # ================================================================
    # Launch - start the application
    # ================================================================

# -----------------------------------------------------------------------------
# FUNCTION: run(self)
# PURPOSE: Start the tkinter main event loop - blocks until window is closed.
# PARAMETERS: self
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
    def run(self):
        """Start the tkinter main event loop - blocks until window is closed."""
        self.root.mainloop()

# -----------------------------------------------------------------------------
# FUNCTION: main()
# PURPOSE: Entry point: create the CPDINGUI application and start the event loop.
# PARAMETERS: none
# LITERATURE / IMPLEMENTATION BASIS: [R14]-[R17].
# VARIABLE NOTE: meanings, units and important intermediate variables
# are documented before their first substantive use in this function.
# -----------------------------------------------------------------------------
def main():
    """Entry point: create the CPDINGUI application and start the event loop."""
    app = CPDINGUI()
    app.run()



# ===========================================================================
# WEB FRONT END (Streamlit). Everything above is cpd_est.py; the buttons below
# call the same CPDINGUI methods that the desktop buttons call.
# ===========================================================================
import re, shutil, tempfile, zipfile
import streamlit as st


def ask_region(root, data, filename, shape_path=''):
    """Web replacement for the desktop dialog: return the choice made on the page."""
    return SHIM.region_choice


def load_theme_setting():
    return 'light'


def save_theme_setting(name):
    pass          # the server's disk is shared by all visitors


def save_uploads(files):
    """Save uploads (shapefile companions together); return the main file's path."""
    folder = tempfile.mkdtemp(dir=st.session_state.workdir)
    paths = []
    for f in files:
        stem, ext = os.path.splitext(os.path.basename(f.name))
        paths.append(os.path.join(folder, re.sub(r'[^\w\-]+', '_', stem) + ext.lower()))
        with open(paths[-1], 'wb') as out:
            out.write(f.getbuffer())
    return next((p for p in paths if p.endswith(('.shp', '.gmt'))), paths[0])


def act(fn, *args, upload=None):
    """Button callback: run a desktop action and collect whatever it saves."""
    io_ = app.shim
    io_.outdir = tempfile.mkdtemp(dir=st.session_state.workdir)
    io_.notices.clear()
    st.session_state.pop('download', None)
    try:
        if upload is not None:
            files = st.session_state.get(upload)
            if not files:
                io_.notices.append(('warning', 'Choose a file first.'))
                return
            io_.open_path = save_uploads(files if isinstance(files, list) else [files])
        with st.spinner('Working...'):
            fn(*args)
    except Exception as ex:
        io_.notices.append(('error', str(ex)))
    made = [os.path.join(d, f) for d, _, fs in os.walk(io_.outdir) for f in fs]
    if len(made) == 1:
        with open(made[0], 'rb') as fh:
            st.session_state.download = (os.path.basename(made[0]), fh.read())
    elif made:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in made:
                z.write(p, os.path.relpath(p, io_.outdir))
        st.session_state.download = ('cpd_results.zip', buf.getvalue())
    shutil.rmtree(io_.outdir, ignore_errors=True)


def button(label, fn, *args, where=st, key=None, upload=None, **kw):
    where.button(label, key=key or label, on_click=act, args=(fn, *args),
                 kwargs={'upload': upload}, **kw)


def field(label, var, key, where=st, options=None, after=None, **kw):
    """A widget kept in step with one of the desktop's Tk-style variables."""
    def push():
        var.set(st.session_state[key])
        if after:
            act(after)
    try:
        value = var.get()
    except ValueError:
        value = var._v
    if isinstance(var, BooleanVar):
        st.session_state[key] = bool(value)
        where.checkbox(label, key=key, on_change=push, **kw)
    elif options:
        st.session_state[key] = value
        where.radio(label, options, key=key, on_change=push, horizontal=True, **kw)
    else:
        blank = isinstance(var, BetaVar) and not value
        st.session_state[key] = '' if blank else str(value)
        where.text_input(label, key=key, on_change=push, **kw)


def param(name, label, where=st, **kw):
    field(label, app.params[name], f'p_{name}', where, **kw)


def note(widget):
    text = widget.kw.get('text')
    if text:
        st.caption(text)


def table(tree):
    if tree.rows:
        heads = list(tree.heads.values())
        st.dataframe([dict(zip(heads, map(str, row))) for row in tree.rows], hide_index=True)


def show(canvas, name):
    buf = io.BytesIO()
    canvas.figure.savefig(buf, format='png', dpi=PNG_EXPORT_DPI, bbox_inches='tight')
    st.image(buf.getvalue(), width='stretch')
    st.download_button('Save this figure (PNG)', buf.getvalue(), f'{name}.png',
                       'image/png', key=f'png_{name}', on_click='ignore')


def clear_data():
    app._reset()


def full_reset():
    shutil.rmtree(st.session_state.workdir, ignore_errors=True)
    st.session_state.clear()


def load_area(data, box):
    """Same rules as the desktop 'What should be loaded?' dialog."""
    shp = st.session_state.get('open_shape')
    path = save_uploads(shp) if shp else app.pending_shape
    region = Region.from_file(path) if path else Region.from_box(*(float(v) for v in box))
    text = st.session_state.open_buffer.strip()
    margin = float(text) if text else (region.auto_buffer_km() if path else 0.0)
    if margin < 0:
        raise ValueError('Buffer cannot be negative.')
    region.clip(data, margin)
    app.shim.region_choice = (region, margin)
    app._open_file()


def load_full():
    app.shim.region_choice = 'full'
    app._open_file()


def pick_window(lon_key, lat_key):
    app._on_depth_click(types.SimpleNamespace(
        inaxes=app.depth_ax, xdata=float(st.session_state[lon_key]),
        ydata=float(st.session_state[lat_key])))
    st.session_state.view = 'Spectra'


def step_window(by):
    n = len(app.results[app.spec_method_var.get()]['zb'])
    app.spec_win_var.set(max(0, min(n - 1, app.spec_win_var.get() + by)))


def validate():
    app._run_validation()


def download_all():
    """Every CSV, plus histograms and all window spectra."""
    app._export_all_csv()
    for m in list(app.results):
        app.hist_method_var.set(m)
        app._update_histogram()
        app.hist_canvas.figure.savefig(
            os.path.join(app.shim.outdir, f'{app._export_stem(m)}_histogram_qq.png'), dpi=150)
        app.spec_method_var.set(m)
        app._export_all_spectra()


st.set_page_config(page_title='CPD-EST - Curie-Point Depth Estimator', layout='wide')
if 'app' not in st.session_state:
    st.session_state.workdir = tempfile.mkdtemp(prefix='cpd_web_')
    st.session_state.app = CPDINGUI()
    st.session_state.app.shim = SHIM
app = st.session_state.app
SPECS = ['CWT', 'WFT']

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    with st.expander('Gridding & Projection', expanded=True):
        a, b = st.columns(2)
        param('grid_dx', 'dx', a)
        param('grid_dy', 'dy', b)
        param('lon0', 'lon0', a)
        param('lat0', 'lat0', b)
        param('altitude', 'Altitude', a)
        field('Gridding', app.grid_method, 'grid_method', options=['mincurv', 'gmt'],
              format_func={'mincurv': 'MinCurv', 'gmt': 'RBF'}.get)
        if app.grid_method.get() == 'gmt':
            param('gmt_tension', 'Tension (-T)')
            param('gmt_interp', 'Grid spacing (-I)')
        button('Grid Data', app._grid_now)
        note(app.lbl_grid_result)
    with st.expander('Survey Info & Optimisation', expanded=True):
        param('opt_beta', 'β value (1-6)')
        button('Auto-Optimise Parameters', app._optimise_from_cpd_range, type='primary')
    with st.expander('Spectral Methods & Lsfit', expanded=True):
        cwt, wft = st.columns(2)
        cwt.markdown('**CWT**')
        for name, label in [('cwt_wvn0', 'Centre wavenumber'), ('cwt_voice', 'Voice'),
                            ('cwt_dist', 'Step'), ('cwt_B', 'β'),
                            ('cwt_z0_kmin', 'Z0 min'), ('cwt_z0_kmax', 'Z0 max'),
                            ('cwt_zt_kmin', 'Zt min'), ('cwt_zt_kmax', 'Zt max')]:
            param(name, label, cwt)
        wft.markdown('**WFT**')
        for name, label in [('wft_winsize', 'Window size'), ('wft_step', 'Step'),
                            ('wft_dw', 'dw (1/km)'), ('wft_wmax', 'wmax (1/km)'),
                            ('wft_z0_kmin', 'Z0 min'), ('wft_z0_kmax', 'Z0 max'),
                            ('wft_zt_kmin', 'Zt min'), ('wft_zt_kmax', 'Zt max')]:
            param(name, label, wft)
        param('B', 'β (WFT)', wft, disabled=app.cpd_est_auto_b_var.get())
        field('Auto-β (WFT only)', app.cpd_est_auto_b_var, 'auto_b')
        field('Auto-β: reuse last windows', app.cpd_est_auto_b_same_wins_var, 'same_wins')
        for col, m, label in zip(st.columns(3), ['CWT', 'WFT', 'BOTH'],
                                 ['Run CWT', 'Run WFT', 'Run Both']):
            button(label, app._run_pipeline, m, where=col)
        button('Export CSV (all CWT + WFT files)', app._export_all_csv)
        button('Export CWT', app._export_single, 'CWT')
        button('Export WFT', app._export_single, 'WFT')
        button('Download All Results', download_all)
        if app.results and app.shapes:
            st.session_state.setdefault('inside_export', False)
            st.checkbox('Export only points inside the shapefile', key='inside_export')
        app.shim.inside = st.session_state.get('inside_export', False)
    with st.expander('Geotherm Parameters'):
        for name, label in [('mg_Ts', 'Ts'), ('mg_Tc', 'Tc'), ('mg_A', 'A'),
                            ('mg_D', 'D'), ('mg_k', 'k')]:
            param(name, label)
    with st.expander('Presets'):
        for name in DEFAULT_PRESETS:
            button(name, app._apply_preset, DEFAULT_PRESETS[name])
        st.file_uploader('Preset file', type=['json'], key='preset_file')
        button('Load Preset', app._load_preset, upload='preset_file')
        button('Save Current', app._save_preset)
    with st.expander('Tools'):
        button('Export Void Mask Shapefile', app._export_void_shapefile)
        st.file_uploader('Exported CSV', type=['csv'], key='void_csv')
        button('Void Assessment on CSV', app._run_void_assessment, upload='void_csv')

# ---------------------------------------------------------------- top bar
st.markdown('#### CPD-EST - Curie-Point Depth Estimator')
for kind, message in app.shim.notices:
    getattr(st, kind)(message)
if st.session_state.get('download'):
    name, blob = st.session_state.download
    st.download_button(f'⬇ Save {name}', blob, name, on_click='ignore', type='primary')

with st.expander('Open data, shapefiles', expanded=app.data is None):
    up = st.file_uploader('Magnetic anomaly data', key='data_file',
                          type=['xyz', 'csv', 'dat', 'txt', 'grd', 'tif', 'tiff'])
    if up:
        try:
            if st.session_state.get('parsed_id') != up.file_id:
                st.session_state.data_path = save_uploads([up])
                st.session_state.parsed = read_input(st.session_state.data_path)[0]
                st.session_state.parsed_id = up.file_id
            data = st.session_state.parsed
            app.shim.open_path = st.session_state.data_path
            extent = [data[:, 0].min(), data[:, 0].max(), data[:, 1].min(), data[:, 1].max()]
            st.write(f'{len(data)} points. Choose what to load:')
            box = [c.text_input(t, f'{v:.4f}', key=f'box{t}{up.file_id}') for c, t, v in zip(
                st.columns(4), ['Min longitude', 'Max longitude', 'Min latitude',
                                'Max latitude'], extent)]
            st.file_uploader('Area shapefile (optional; replaces the four values)',
                             type=['shp', 'shx', 'dbf', 'prj', 'gmt'],
                             accept_multiple_files=True, key='open_shape')
            st.text_input('Buffer (km, blank = auto for shapefile)', key='open_buffer')
            a, b = st.columns(2)
            button('Load selected area', load_area, data, box, where=a)
            button('Load full dataset', load_full, where=b)
        except Exception as ex:
            st.error(f'Could not read the file: {ex}')
    left, right = st.columns(2)
    with left:
        st.file_uploader('Shapefile (.shp + .shx + .dbf, or .gmt)', key='shape_files',
                         type=['shp', 'shx', 'dbf', 'prj', 'gmt'], accept_multiple_files=True)
        button('Upload Shapefile', app._load_shapefile, upload='shape_files')
        note(app.lbl_shape)
        field('Show', app.shape_visible, 'show_shape', after=app._redraw_maps)
        button('Remove', app._remove_shapefile)
    with right:
        st.file_uploader('Void shape', key='void_files',
                         type=['shp', 'shx', 'dbf', 'prj', 'gmt'], accept_multiple_files=True)
        st.session_state.setdefault('void_limit', 0.5)
        app.shim.limit = st.number_input('Skip windows with void_fraction above',
                                         0.0, 1.0, key='void_limit')
        button('Upload Void Shape', app._load_void, upload='void_files')
        note(app.lbl_void)
        button('Remove Void', app._remove_void)

a, b, _ = st.columns([1, 1, 6])
a.button('Reset', on_click=full_reset)
dark = b.toggle('Dark Mode', key='dark')
if dark:
    st.markdown('<style>.stApp,[data-testid="stSidebar"],header{background:#0a0e17!important}'
                '.stApp :is(p,label,h4,summary,span){color:#f1f5f9!important}'
                '.stApp :is(input,button,[data-testid="stFileUploaderDropzone"])'
                '{background:#1e293b!important;color:#f1f5f9!important}</style>',
                unsafe_allow_html=True)

# ---------------------------------------------------------------- views
view = st.radio('View', ['Data Preview', 'Grid', 'Spectra', 'Points', 'CPD', 'Histogram',
                         'Sensitivities'], horizontal=True, key='view')
if view == 'Data Preview':
    show(app.preview_canvas, 'data_preview')
elif view == 'Grid':
    show(app.grid_canvas, 'grid')
elif view == 'Spectra':
    field('Method', app.spec_method_var, 'spec_method', options=SPECS)
    res = app.results.get(app.spec_method_var.get())
    if res:
        a, b, c = st.columns(3)
        a.button('◀ Prev', on_click=step_window, args=(-1,))
        field(f'Window index (0 to {len(res["zb"]) - 1})', app.spec_win_var, 'spec_win', b)
        c.button('Next ▶', on_click=step_window, args=(1,))
    app._update_spectrum_plot()
    note(app.lbl_spec_info)
    show(app.spec_canvas, 'spectrum')
    button('Apply Ranges', app._apply_lsfit_ranges)
    button('Export All Spectra', app._export_all_spectra)
elif view == 'Points':
    field('Method', app.depth_method_var, 'depth_method', options=SPECS)
    app._update_depth_plot()
    note(app.lbl_depth_stats)
    show(app.depth_canvas, 'points')
    if app.depth_method_var.get() in app.results:
        a, b = st.columns(2)
        a.text_input('Longitude', key='pick_lon')
        b.text_input('Latitude', key='pick_lat')
        button('Show spectrum of nearest window', pick_window, 'pick_lon', 'pick_lat')
elif view == 'CPD':
    field('Method', app.cpd_method_var, 'cpd_method', options=SPECS)
    app._update_cpd_plot()
    note(app.cpd_lbl)
    show(app.cpd_canvas, 'cpd_map')
elif view == 'Histogram':
    field('Method', app.hist_method_var, 'hist_method', options=SPECS)
    field('Only windows in shapefile (all tabs)', app.hist_filter_shape_var, 'inside_only',
          after=app._redraw_maps, disabled=not (app.results and app.shapes))
    app._update_histogram()
    note(app.lbl_hist_note)
    show(app.hist_canvas, 'histogram_qq')
    table(app.hist_stats_tree)
    button('Stats CSV', app._export_hist_stats_csv)
    button('Histogram and Q-Q as two PNGs', app._hist_export_png, 'separate')
else:
    sub = st.radio('Test', [t[0] for t in app._sens_tabs()], horizontal=True, key='sub')
    title, stem, tab, canvas = next(t for t in app._sens_tabs() if t[0] == sub)
    app.shim.sens_tab = tab
    if stem == 'qs_sensitivity':
        field('Method', app.sens_method_var, 'sens_method', options=SPECS)
        field('Zb (km, 0 = median)', app.sens_zb_var, 'sens_zb')
        try:
            app._update_sensitivity()
        except Exception as ex:
            st.error(str(ex))
        note(app.lbl_sens_note)
        export = app._export_sensitivity
    elif stem == 'beta_sensitivity':
        field('Method', app.beta_sens_method_var, 'bs_method', options=['BOTH', 'WFT', 'CWT'])
        for col, label, var in zip(st.columns(4), ['β min', 'β max', 'step', 'ref β'], [
                app.beta_sens_min_var, app.beta_sens_max_var,
                app.beta_sens_step_var, app.beta_sens_ref_var]):
            field(label, var, f'bs_{label}', col)
        button('Run β Sweep', app._run_beta_sensitivity)
        app._update_beta_sensitivity()
        note(app.lbl_beta_sens_note)
        export = app._export_beta_sensitivity
    elif stem == 'taper_sensitivity':
        button('Run Taper Test', app._run_taper_sensitivity)
        note(app.lbl_taper_note)
        export = app._export_taper_sensitivity
    elif stem == 'beta_stability':
        field('Method', app.beta_stab_method_var, 'st_method', options=['BOTH', 'WFT', 'CWT'])
        a, b = st.columns(2)
        field('βA', app.beta_stab_bA_var, 'st_a', a)
        field('βB', app.beta_stab_bB_var, 'st_b', b)
        button('Run Stability Test', app._run_beta_stability)
        note(app.lbl_beta_stab_note)
        export = app._export_beta_stability
    else:
        field('Method', app.val_method_var, 'val_method', options=SPECS)
        st.file_uploader('Reference CPD model (lon, lat, cpd)', type=['csv', 'txt'], key='ref_file')
        button('Load Reference Model', app._load_reference_model, upload='ref_file')
        note(app.lbl_val_ref)
        field('± threshold (km)', app.val_thresh_var, 'val_thresh')
        button('Run Validation', validate)
        note(app.lbl_val_note)
        export = app._export_validation
    show(canvas, stem)
    tree = {'beta_sensitivity': app.beta_sens_tree, 'taper_sensitivity': app.taper_stats_tree,
            'beta_stability': app.beta_stab_tree, 'validation': app.val_stats_tree}.get(stem)
    if tree:
        table(tree)
    button('Export CSV + PNG', export, key=f'export_{stem}')
    button('Current tab - each panel separately', app._sens_export_current, True)
    button('All tabs - one image per tab', app._sens_export_all, False)
    button('All tabs - every panel separately', app._sens_export_all, True)

st.text_area('Log', app.log_text.text, height=200, disabled=True)
st.caption('© 2026 Capacity Building and Support (CBS). All rights reserved.')
