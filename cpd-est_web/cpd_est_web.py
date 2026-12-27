# CPD-EST - Curie-Point Depth Estimator: merged Streamlit web application.
# Combines the calculation engine, headless pipeline, and web interface in one file.
import sys
e = r = sys.modules[__name__]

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

import matplotlib
matplotlib.use('Agg')
from matplotlib.figure import Figure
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
BUFFER_FRACTION = 0.25   # of the region's characteristic length
BUFFER_MAX_KM = 50.0     # ceiling for large regions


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
        """Buffer = BUFFER_FRACTION * L, never more than BUFFER_MAX_KM.

        L is the smaller of sqrt(area) and the shorter lon/lat extent, so
        thin or irregular shapes are not given an oversized buffer.
        """
        width, height, area = self.size_km()
        length = min(np.sqrt(area), width, height)
        return float(min(BUFFER_FRACTION * length, BUFFER_MAX_KM))

    def clip(self, data, buffer_km=None, strict=False):
        """Return the rows of (lon, lat, z) data needed to analyse this region.

        Default: bounding box grown by buffer_km (None = automatic), so windows near the edge
        still see real data. strict=True keeps only points inside the shape.
        """
        if buffer_km is None:
            buffer_km = self.auto_buffer_km()
        self.buffer_km = 0.0 if strict else buffer_km
        lon, lat = data[:, 0], data[:, 1]
        if np.abs(lon).max() > 180 or np.abs(lat).max() > 90:
            raise ValueError('Data coordinates are not lon/lat degrees.')
        if strict:
            keep = self.contains(data)
        else:
            x0, y0, x1, y1 = self.bounds
            dlat = buffer_km / KM_PER_DEG
            top = min(max(abs(y0), abs(y1)) + dlat, 89.0)
            dlon = dlat / np.cos(np.radians(top))
            keep = ((lon >= x0 - dlon) & (lon <= x1 + dlon) &
                    (lat >= y0 - dlat) & (lat <= y1 + dlat))
        if not self.contains(data).any():
            raise ValueError(
                f'No data inside the region. Data covers lon {lon.min():.3f}..{lon.max():.3f}, '
                f'lat {lat.min():.3f}..{lat.max():.3f}.')
        return data[keep]


def ask_region(root, data, filename):
    """Ask what to load from an opened file.

    Returns 'full', (Region, buffer_km or None, strict), or None if cancelled.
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
    shp, strict, result = tk.StringVar(), tk.BooleanVar(), []

    def browse():
        p = filedialog.askopenfilename(parent=win, filetypes=[('Polygons', '*.shp *.gmt')])
        if p:
            shp.set(p)

    ttk.Button(win, text='Choose shapefile...', command=browse).grid(row=5, column=0, padx=10, pady=6)
    ttk.Button(win, text='Clear shapefile', command=lambda: shp.set('')).grid(row=5, column=1)
    ttk.Label(win, textvariable=shp, wraplength=360).grid(row=6, column=0, columnspan=2, padx=10)
    ttk.Label(win, text='A chosen shapefile replaces the four values above.').grid(
        row=7, column=0, columnspan=2)
    ttk.Label(win, text='Gridding buffer (km, blank = auto)').grid(row=8, column=0, sticky='w', padx=10)
    buffer_entry = ttk.Entry(win, width=16)
    buffer_entry.grid(row=8, column=1, padx=10, pady=4)
    ttk.Checkbutton(win, text='No surrounding data: grid only the points inside',
                    variable=strict).grid(row=9, column=0, columnspan=2, padx=10)

    # Crops s.full (the file as read) to s.data using the box or shapefile rectangle
    # plus buffer. Analysis always runs on s.data.
    def load_area():
        try:
            region = (Region.from_file(shp.get()) if shp.get() else
                      Region.from_box(*(float(e.get()) for e in entries)))
            text = buffer_entry.get().strip()
            buf = float(text) if text else None
            if buf is not None and buf < 0:
                raise ValueError('Buffer cannot be negative.')
            region.clip(data, buf, strict.get())  # fails early if no data inside
        except Exception as ex:
            messagebox.showerror('Region', str(ex), parent=win)
            return
        result.append((region, buf, strict.get()))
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
       b. A coarse grid search over β in [1.0, 3.0] in steps of 0.1 tests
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
        Candidate β values for the coarse grid search.  Default 1.0-3.0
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
                                   0.0, 4.0))
        else:
            b_init = 2.0  # Default if slope is non-negative or degenerate
    else:
        b_init = 2.0  # Default if insufficient valid points

    # ==================================================================
    # Phase 2: Coarse grid search over β in [1.0, 3.0] in 0.1 steps
    #   Tests each candidate, selecting the β that minimises the Zt
    #   misfit (residual standard error), using average R^2 of Zt and Z0
    #   as a tiebreaker.
    # ==================================================================
    if beta_range is None:
        beta_range = np.arange(1.0, 3.05, 0.1)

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
        # b_new: candidate β, clipped to valid range [0, 4]
        b_new = float(np.clip(b + step, 0.0, 4.0))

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
USER_VOID = None     # Region loaded with 'Upload Void Shape'; overrides void_polygons.gmt
VOID_SAMPLES = 41    # sample points per window side for the user void fraction


def load_void(path):
    """Read a void polygon file. Open grdcontour (.gmt) rings are closed along the frame."""
    void = Region.from_file(path)
    if path.lower().endswith('.gmt'):
        x0, y0, x1, y1 = void.bounds
        void.shapes = [_Shape(_close_ring(np.array(s.points, float)[:, :2], x0, x1, y0, y1))
                       for s in void.shapes]
    return void


def user_void_fraction(lonlat, halfwidth_km, void=None):
    void = void or USER_VOID
    """Fraction of each square window footprint that lies inside USER_VOID."""
    step = np.linspace(-1.0, 1.0, VOID_SAMPLES)
    ox, oy = (a.ravel() for a in np.meshgrid(step, step))
    dlat = halfwidth_km / KM_PER_DEG
    out = np.zeros(len(lonlat))
    for i, (lon, lat) in enumerate(np.asarray(lonlat, float)[:, :2]):
        dlon = dlat / max(np.cos(np.radians(lat)), 0.01)
        out[i] = void.contains(np.c_[lon + ox * dlon, lat + oy * dlat]).mean()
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
    if USER_VOID is not None:
        return user_void_fraction(lonlat, halfwidth_km)
    mask, lon_edges, lat_edges = _get_void_mask()
    if lon0 is None:
        lon0 = float(np.median(lonlat[:, 0]))
    out = np.zeros(len(lonlat))
    for i in range(len(lonlat)):
        hw_lon, hw_lat = window_angular_halfwidth(
            lon0, min(max(lonlat[i, 1], -90), 90), halfwidth_km)
        out[i] = window_mask_fraction(
            mask, lon_edges, lat_edges,
            lonlat[i, 0], lonlat[i, 1],
            max(hw_lon, 1e-6), max(hw_lat, 1e-6))
    return out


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


import math
import os
import numpy as np


# Void fraction per window.
def void_values(lonlat, half_km, void):
    """Zeros without a void shape, as on the desktop."""
    return e.user_void_fraction(lonlat, half_km, void) if void is not None else np.zeros(len(lonlat))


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
    return read_input(path)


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
        pass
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
            vf = void_values(lonlat, half_km, ctx['void'])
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

# =============================================================================
# STREAMLIT WEB INTERFACE (port of the Tkinter desktop GUI cpd_est.py)
# =============================================================================
# Layout mirrors the desktop application precisely, but rendered with
# Streamlit primitives and styled to the desktop LIGHT theme:
#
#   Top action bar        -> data/shapefile/void uploaders, Sensitivities
#                            dropdown, Reset, theme note
#   Left column (sidebar) -> Gridding & Projection, Analysis Area,
#                            Survey Info & Optimisation, Spectral Methods
#                            & Lsfit (CWT | WFT side-by-side), Run & Export,
#                            Geotherm Parameters, Log
#   Right column (tabs)   -> Data Preview, Grid, Spectra, Points, CPD,
#                            Histogram, Sensitivities (sub-tabs:
#                            Qs Sensitivity, Beta Sensitivity, Beta
#                            Stability, Taper Sensitivity, Validation)
#   Bottom                -> status line + CBS footer
#
# All calculations are delegated to the calculation engine merged above
# (functions run_method, grid_derived_quantities, beta_sweep,
# beta_stability, taper_sensitivity, gradient_and_heatflow, run, ...).

st.set_page_config(page_title='CPD-EST - Curie-Point Depth Estimator',
                   layout='wide', initial_sidebar_state='expanded')

# ---------------------------------------------------------------
# LIGHT THEME - exact mirror of cpd_est.py LIGHT_THEME palette.
# ---------------------------------------------------------------
LIGHT = {
    # Surfaces
    'BG_MAIN': '#f0f0f0',      # page background
    'BG_PANEL': '#F0F5EB',     # sidebar / panels (creme)
    'BG_CARD': '#ffffff',      # white cards / plot faces
    'BG_INPUT': '#ffffff',     # input backgrounds
    'BG_LOG': '#1e1e1e',       # log pane (kept dark like desktop)
    # Text
    'TEXT_PRIMARY': '#222222',
    'TEXT_SECONDARY': '#4a4a4a',
    'TEXT_MUTED': '#888888',
    'TEXT_DISABLED': '#bbbbbb',
    'TEXT_LOG': '#e2e8f0',
    # Accents
    'ACCENT': '#2c7bb6',
    'ACCENT_HOVER': '#3a8ec7',
    'ACCENT_BG': '#cfe3f2',
    'ACCENT_DIM': '#2c7bb6',
    'BORDER': '#c8c8c8',
    'BORDER_LIGHT': '#dcdcdc',
    'BAR_BG': '#FFFDD0',       # top action bar (pale yellow)
    'PANEL_TITLE': '#2c7bb6',  # sidebar panel titles
    'FOOTER_BG': '#EBF5F0',
    'FOOTER_FG': '#2c5f2d',
    'CHECK_SEL': '#d8ed79',
    'TAB_FG': '#2c7bb6',
    'BUTTON_FG': '#14532d',
    'SPINE': 'black',
}

# Active palette (desktop hard-codes to light here; kept as a dict so the
# UI never drifts from the LIGHT theme even if a theme switch is added later).
C = LIGHT
APP_URL = 'https://osagie-3t88jkkpasrnafmaqf6hr9.streamlit.app/'

SHAPE_TYPES = ['shp', 'shx', 'dbf', 'prj', 'gmt']

DEFAULTS = {
    'grid_dx': 2.8, 'grid_dy': 2.8, 'lon0': 0.0, 'lat0': 0.0, 'altitude': 4.0,
    'grid_method': 'mincurv', 'gmt_tension': 0.35, 'gmt_interp': '2.8/2.8',
    'opt_beta': 3.0,
    'cwt_wvn0': 5.336, 'cwt_voice': 4.0, 'cwt_dist': 0, 'cwt_B': 3.0,
    'cwt_z0_kmin': 0, 'cwt_z0_kmax': 0, 'cwt_zt_kmin': 0, 'cwt_zt_kmax': 0,
    'wft_winsize': 0, 'wft_step': 0, 'wft_dw': 0.0, 'wft_wmax': 0.0,
    'wft_z0_kmin': 0, 'wft_z0_kmax': 0, 'wft_zt_kmin': 0, 'wft_zt_kmax': 0,
    'B': 3.0, 'auto_beta': False,
    'mg_Ts': 32.0, 'mg_Tc': 580.0, 'mg_A': 2.5, 'mg_D': 10.0, 'mg_k': 2.5,
    'max_void': 0.5,
}

AUTO_KEYS = ['wft_winsize', 'wft_step', 'wft_dw', 'wft_wmax',
             'wft_zt_kmin', 'wft_zt_kmax', 'wft_z0_kmin', 'wft_z0_kmax',
             'cwt_wvn0', 'cwt_voice', 'cwt_dist',
             'cwt_zt_kmin', 'cwt_zt_kmax', 'cwt_z0_kmin', 'cwt_z0_kmax']


def inject_css():
    """Inject desktop light-theme CSS so Streamlit widgets match cpd_est.py."""
    st.markdown(f"""
    <style>
      .stApp {{ background: {C['BG_MAIN']} !important; color: {C['TEXT_PRIMARY']} !important; }}
      [data-testid="stSidebar"] {{ background: {C['BG_PANEL']} !important;
        border-right: 1px solid {C['BORDER']} !important; }}
      [data-testid="stSidebar"] * {{ color: {C['TEXT_PRIMARY']} !important; }}
      .cpd-top {{ background: {C['BAR_BG']}; border: 1px solid {C['BORDER']};
        border-radius: 6px; padding: 8px 14px; display: flex;
        align-items: center; justify-content: space-between; gap: 10px;
        margin-bottom: 10px; }}
      .cpd-top-left {{ display: flex; align-items: center; gap: 12px; }}
      .cpd-top-right {{ display: flex; align-items: center; gap: 8px; }}
      .cpd-top span {{ color: {C['TEXT_MUTED']}; font-size: 12px; }}
      .cpd-top .divider {{ width: 1px; height: 20px; background: {C['BORDER']};
        margin: 0 6px; }}
      .cpd-panel-label {{ color: {C['PANEL_TITLE']} !important;
        font-weight: 700 !important; font-size: 13px !important;
        letter-spacing: 0.02em; margin-bottom: 4px; }}
      .cpd-log {{ background: {C['BG_LOG']}; color: {C['TEXT_LOG']};
        font-family: Consolas, monospace; font-size: 11px; padding: 10px;
        border-radius: 6px; border: 1px solid {C['BORDER']};
        max-height: 190px; overflow-y: auto; white-space: pre-wrap; }}
      .cpd-footer {{ background: {C['FOOTER_BG']}; color: {C['FOOTER_FG']};
        padding: 8px 14px; border-radius: 6px; font-size: 12px; margin-top: 16px;
        border: 1px solid {C['BORDER_LIGHT']}; }}
      .stTabs [data-baseweb="tab-list"] {{ gap: 2px; background: {C['BG_PANEL']};
        border-bottom: 1px solid {C['BORDER']}; }}
      .stTabs [data-baseweb="tab"] {{ color: {C['TEXT_MUTED']} !important;
        font-size: 13px; }}
      .stTabs [aria-selected="true"] {{ color: {C['TAB_FG']} !important;
        border-bottom: 2px solid {C['ACCENT']} !important; }}
      div.stButton > button {{ color: {C['BUTTON_FG']} !important;
        border-color: {C['BORDER']} !important; }}
      div.stButton > button:hover {{ border-color: {C['ACCENT']} !important; }}
      .stTextInput input, .stNumberInput input, .stSelectbox div, .stMultiSelect div {{
        background: {C['BG_INPUT']} !important; }}
    </style>
    """, unsafe_allow_html=True)


def style_fig(fig, title=None, xlabel=None, ylabel=None):
    """Style a matplotlib figure to the desktop light theme."""
    fig.patch.set_facecolor(C['BG_CARD'])
    for ax in fig.axes:
        ax.set_facecolor(C['BG_CARD'])
        ax.tick_params(colors=C['TEXT_MUTED'], labelsize=9)
        for spine in ax.spines.values():
            spine.set_color(C['SPINE'])
        ax.title.set_color(C['TEXT_PRIMARY'])
        ax.xaxis.label.set_color(C['TEXT_MUTED'])
        ax.yaxis.label.set_color(C['TEXT_MUTED'])
    return fig


def init_state():
    """Seed session state with desktop-default parameters and empty state."""
    if 'theme' not in st.session_state:
        st.session_state.theme = 'light'   # fixed to light, matching cpd_est.py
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
    if 'area_files' not in st.session_state:
        st.session_state.area_files = ()
    if 'void_files' not in st.session_state:
        st.session_state.void_files = ()


def log(msg):
    st.session_state.log.append(str(msg))
    if len(st.session_state.log) > 300:
        st.session_state.log = st.session_state.log[-300:]


def params():
    return {k: st.session_state[f'p_{k}'] for k in DEFAULTS}


def queue_auto_params(silent=False):
    """Queue WFT/CWT auto parameters to apply before widgets are instantiated."""
    if st.session_state.ctx is None:
        if not silent:
            st.warning('Load data and click "Grid Data" first.')
        return
    ctx = st.session_state.ctx
    ap = auto_params(ctx['grid'].shape[1], ctx['grid'].shape[0], ctx['dx'], ctx['dy'])
    st.session_state.pending_auto = ap
    log(f'Auto-optimised: WFT win={ap["wft_winsize"]} step={ap["wft_step"]} '
        f'CWT dist={ap["cwt_dist"]}')
    if not silent:
        st.rerun()


def do_grid(apply_auto=True):
    """Project and grid the loaded data (mirrors _grid_now)."""
    if st.session_state.data is None:
        st.warning('No data. Load a data file first.')
        return
    p = params()
    mode = st.session_state.analysis_mode
    box = st.session_state.box if mode == 'Lon/lat range' else None
    area_files = st.session_state.area_files if mode == 'Shapefile' else None
    void_files = st.session_state.void_files
    try:
        with tempfile.TemporaryDirectory(dir=st.session_state.workdir) as tmp:
            region = None  # as on the desktop, the area is cropped when loaded
            void = load_void(shape_path(void_files, tmp, 'void')) if void_files else None
            ctx = prepare_grid(
                st.session_state.data, region=region,
                grid_method=p['grid_method'], dx=p['grid_dx'], dy=p['grid_dy'],
                lon0=p['lon0'], lat0=p['lat0'], tension=p['gmt_tension'],
                interp=p['gmt_interp'] if p['grid_method'] == 'gmt' else None,
                max_void=p['max_void'], void=void,
                buffer_km=float(st.session_state.x['buffer']) if st.session_state.x['buffer'].strip() else None)
        st.session_state.ctx = ctx
        ny, nx = ctx['grid'].shape
        log(f'Grid ({p["grid_method"]}): {nx}x{ny}')
        if apply_auto:
            queue_auto_params(silent=True)
    except Exception as ex:
        log(f'Gridding failed: {ex}')
        st.error(str(ex))


def do_run(methods, beta_override=None):
    """Run one or both spectral methods (mirrors _run_pipeline)."""
    if st.session_state.ctx is None:
        st.warning('No grid. Click "Grid Data" first.')
        return
    p = params()
    if beta_override is not None:
        p['B'] = p['cwt_B'] = beta_override
    use_auto = p['auto_beta']
    try:
        for meth in methods:
            res = run_method(st.session_state.ctx, meth, p,
                             use_auto_b=use_auto, log=st.session_state.log)
            st.session_state.results[meth] = res
            st.session_state.gridded[meth] = grid_derived_quantities(
                st.session_state.ctx, res, log=st.session_state.log)
        log('Pipeline complete.')
    except Exception as ex:
        log(f'Run failed: {ex}')
        st.error(str(ex))


def do_optimise():
    """Auto-optimise parameters then run both methods (mirrors _optimise_from_cpd_range)."""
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
    """Reset every widget/session value (mirrors Reset button)."""
    for k in list(st.session_state.keys()):
        if (k.startswith('p_') or k in ('data', 'col_names', 'loaded_name', 'ctx',
                                       'results', 'gridded', 'sens', 'log',
                                       'analysis_mode', 'box', 'area_files', 'void_files',
                                       'pending_auto', 'pending_optimise')):
            del st.session_state[k]
    init_state()
    st.rerun()


# "Export All CSV" (csv_files.zip): CSV files only, no images.
def results_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        for meth in st.session_state.results:
            z.writestr(f'{stem(meth)}.csv', results_csv(meth))
            sensitivity_csvs(z, meth)
    return buf.getvalue()


def as_png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=160, facecolor=fig.get_facecolor())
    return buf.getvalue()


def map_figure(grid_tuple, title, unit='km'):
    """Render a gridded map with geographic extent (desktop map style)."""
    grid, gxmin, gxmax, gymin, gymax = grid_tuple
    ctx = st.session_state.ctx
    lon0, lon1, lat0, lat1 = extended_extent(ctx, (gxmin, gxmax, gymin, gymax))
    fig = Figure(figsize=(6, 5))
    ax = fig.subplots()
    im = ax.imshow(grid, cmap='RdBu_r', aspect='equal', origin='lower',
                   extent=[lon0, lon1, lat0, lat1])
    fig.colorbar(im, ax=ax, label=unit)
    ax.set(title=title, xlabel='Lon', ylabel='Lat')
    return style_fig(fig)


# =============================================================================
# APP SHELL: desktop-style interface (single custom component)
# =============================================================================
import base64, json, types

HTML = '<div id="root"></div>'
CSS = """
#root{--bg:#f0f0f0;--panel:#F0F5EB;--card:#fff;--fg:#222;--bar:#FFFDD0;--line:#c8c8c8;--accent:#2c7bb6;--btn:#14532d;
 font:12px 'Segoe UI',sans-serif;background:var(--bg);color:var(--fg);height:92vh;display:flex;flex-direction:column;position:relative}
#root.dark{--bg:#1e1e1e;--panel:#252526;--card:#2d2d30;--fg:#e2e8f0;--bar:#333337;--line:#555;--accent:#6cb6ff;--btn:#d8ed79}
.row{display:flex;gap:5px;align-items:center;flex-wrap:wrap;margin:2px 0}.bar{background:var(--bar);padding:5px}
button,select,summary{font:inherit;color:var(--btn);background:var(--card);border:1px solid var(--line);padding:3px 9px;cursor:pointer}
input{width:52px;font:inherit;background:var(--card);color:var(--fg);border:1px solid var(--line)}
details{position:relative}summary{list-style:none}details div{position:absolute;z-index:9;background:var(--card);border:1px solid var(--line);min-width:170px}
details div button{display:block;width:100%;text-align:left;border:0}
.main{flex:1;display:flex;min-height:0}.side{width:420px;overflow:auto;background:var(--panel);padding:4px}
fieldset{border:1px solid var(--line);margin:3px 0}legend{color:var(--accent)}.two{display:grid;grid-template-columns:1fr 1fr;gap:6px}
pre{background:#1e1e1e;color:#e2e8f0;height:130px;overflow:auto;white-space:pre-wrap;margin:0;font:11px Consolas,monospace}
.book{flex:1;display:flex;flex-direction:column;min-width:0;padding:4px}.tabs button.on{background:var(--accent);color:#fff}
.page{flex:1;overflow:auto;background:var(--card);border:1px solid var(--line);padding:5px}.page img{max-width:100%}
.foot{background:#EBF5F0;color:#2c5f2d;text-align:center;padding:6px}
.pop{position:absolute;inset:4%;background:var(--card);border:2px solid var(--accent);overflow:auto;z-index:20}
"""
JS = r"""
export default function({data:d, parentElement:p, setTriggerValue:send}){
 const root=p.querySelector('#root'), S=p._s||(p._s={tab:'Data Preview',sub:'Qs Sensitivity',seen:0});
 const F={...d.fields};
 const act=(a,x={})=>send('event',{action:a,fields:F,...x});
 const B=(t,a,x='')=>`<button data-a="${a}" data-x="${x}">${t}</button>`;
 const I=(l,k)=>`<label>${l} <input data-k="${k}" value="${F[k]??''}"></label>`;
 const M=(t,h)=>`<details><summary>${t}</summary><div>${h}</div></details>`;
 const box=(t,h)=>`<fieldset><legend>${t}</legend>${h}</fieldset>`, row=(...h)=>`<div class="row">${h.join('')}</div>`;
 const pick=(k,o)=>`<select data-k="${k}">${o.map(v=>`<option value="${v[0]}" ${F[k]==v[0]?'selected':''}>${v[1]}</option>`).join('')}</select>`;
 const tabs=['Data Preview','Grid','Spectra','Points','CPD','Histogram','Sensitivities'];
 const subs=['Qs Sensitivity','Beta Sensitivity','Beta Stability','Taper Sensitivity','Validation'];
 const open=B('Open Data...','pick','data');
 function draw(){
  root.className=F.dark?'dark':'';
  const key=S.tab=='Sensitivities'?S.sub:S.tab, img=d.plots[key];
  let tools='';
  if(['Spectra','Points','CPD','Histogram'].includes(S.tab)) tools+='Method: '+pick('method',[['CWT','CWT'],['WFT','WFT']]);
  if(S.tab=='Histogram') tools+=B('Stats CSV','stats')+`<label><input type="checkbox" data-k="inside" ${F.inside?'checked':''} style="width:auto">Only windows in shapefile (Points and CPD)</label>`;
  if(S.tab=='Spectra') tools+=B('◀ Prev','step',-1)+I('Window #:','win')+`<span>of 0–${d.last}</span>`+B('Next ▶','step',1)+B('Apply','refresh');
  if(S.tab=='Sensitivities') tools+=subs.map(s=>B(s,'sub',s)).join('')+(S.sub=='Qs Sensitivity'?'':S.sub=='Validation'?B('Load reference CSV...','pick','ref'):B('Run','sens',S.sub));
  root.innerHTML=`<div class="row bar">${M('File',open)}${M('Run',B('Run CWT','run','CWT')+B('Run WFT','run','WFT')+B('Run Both','run','BOTH'))}${M('Presets',B('Load Preset...','pick','preset')+B('Save Current...','preset_save')+B('Nigeria (dmag)','preset','Nigeria (dmag)'))}${M('Tools',B('Export Void Mask Shapefile...','void_shp')+B('Void Assessment on CSV...','pick','assess'))}${M('View',tabs.map(t=>B(t,'tab',t)).join(''))}</div>
  <div class="row bar">${open}${B('Upload Shapefile','pick','area')}<span>${d.shape}</span><label><input type="checkbox" data-k="show_shape" ${F.show_shape?'checked':''} style="width:auto">Show</label>${B('Remove','remove','area')}${B('Upload Void Shape','pick','void')}<span>${d.void}</span>${B('Remove Void','remove','void')}
  ${M('Sensitivities ▾',subs.map(s=>B(s,'goto',s)).join(''))}${B('Reset','reset')}<span style="flex:1"></span>${B(F.dark?'Light Mode':'Dark Mode','theme')}</div>
  <div class="main"><div class="side">
  ${box('Gridding &amp; Projection',row(I('dx:','grid_dx'),I('dy:','grid_dy'),I('lon0:','lon0'),I('lat0:','lat0'))+row(I('Alt:','altitude'),pick('grid_method',[['mincurv','MinCurv'],['gmt','RBF']]),B('Grid Data','grid'),d.grid)+(F.grid_method=='gmt'?row(I('Tension (-T):','gmt_tension'),I('Grid spacing (-I):','gmt_interp')):''))}
  ${box('Analysis Area',row(pick('mode',['Full dataset','Lon/lat range','Shapefile'].map(v=>[v,v])),I('Max void','max_void'),I('Buffer km (blank=auto)','buffer'),B('Load Area','load'))+(F.mode=='Lon/lat range'?row(I('Min lon','x0'),I('Max lon','x1'),I('Min lat','y0'),I('Max lat','y1')):''))}
  ${box('Survey Info &amp; Optimisation',row(I('β value (1-6):','opt_beta'),B('Auto-Optimise Parameters','optimise'),B('⬇ Download All Images','export','ALL')))}
  ${box('Spectral Methods &amp; Lsfit',`<div class="two"><div><b>CWT</b>${row(I('Centre Wavenumber:','cwt_wvn0'))}${row(I('Voice:','cwt_voice'))}${row(I('Step:','cwt_dist'),I('β:','cwt_B'))}${row(I('Z0 min:','cwt_z0_kmin'),I('max:','cwt_z0_kmax'))}${row(I('Zt min:','cwt_zt_kmin'),I('max:','cwt_zt_kmax'))}${B('Run CWT','run','CWT')}</div>
  <div><b>WFT</b>${row(I('Window Size:','wft_winsize'),I('Step:','wft_step'))}${row(I('dw (1/km):','wft_dw'))}${row(I('wmax (1/km):','wft_wmax'))}${row(I('Z0:','wft_z0_kmin'),I('–','wft_z0_kmax'),I('β:','B'))}${row(I('Zt:','wft_zt_kmin'),I('–','wft_zt_kmax'))}${row(`<label><input type="checkbox" data-k="auto_beta" ${F.auto_beta?'checked':''} style="width:auto">Auto-β</label>`)}${B('Run WFT','run','WFT')}</div></div>`+row(B('Run Both','run','BOTH'),B('Export CWT','export','CWT'),B('Export WFT','export','WFT'),B('Export All CSV','export','ZIP'),`<a href="${d.url}" target="_blank">Full app</a>`))}
  ${box('Geotherm Parameters',row(I('Ts','mg_Ts'),I('Tc','mg_Tc'),I('A','mg_A'),I('D','mg_D'),I('k','mg_k')))}
  ${box('Log','<pre></pre>')}</div>
  <div class="book"><div class="row tabs">${tabs.map(t=>`<button class="${t==S.tab?'on':''}" data-a="tab" data-x="${t}">${t}</button>`).join('')}</div>
  <div class="row">${tools}${img?B('Pop Out','pop')+`<a download="${key}.png" href="data:image/png;base64,${img}">Save PNG</a>`:''}</div>
  <div class="page">${img?`<img src="data:image/png;base64,${img}">`:'Nothing to show yet.'}</div></div></div>
  <div>${d.status}</div><div class="foot">© 2026 Capacity Building and Support (CBS). All rights reserved.</div>
  <input type="file" hidden multiple>`;
  root.querySelector('pre').textContent=d.log; root.querySelector('pre').scrollTop=1e6;
 }
 root.onchange=e=>{const t=e.target,k=t.dataset.k;
  if(t.type=='file'){Promise.all([...t.files].map(f=>new Promise(ok=>{const r=new FileReader();r.onload=()=>ok([f.name,r.result.split(',')[1]]);r.readAsDataURL(f)}))).then(files=>act('file',{kind:S.kind,files,restrict:false}));return}
  if(k){F[k]=t.type=='checkbox'?t.checked:t.value; if(k=='method'||k=='show_shape'||k=='inside')act('refresh'); else if(t.tagName=='SELECT')draw()}};
 root.onclick=e=>{const t=e.target.closest('[data-a]'); if(!t){if(e.target.closest('.pop'))e.target.closest('.pop').remove();return}
  const a=t.dataset.a,x=t.dataset.x;
  if(a=='tab'){S.tab=x;draw()} else if(a=='sub'){S.sub=x;draw()} else if(a=='goto'){S.tab='Sensitivities';S.sub=x;draw()}
  else if(a=='theme'){F.dark=!F.dark;act('refresh')}
  else if(a=='pick'){S.kind=x;root.querySelector('input[type=file]').click()}
  else if(a=='pop'){const o=document.createElement('div');o.className='pop';o.innerHTML=root.querySelector('.page').innerHTML+'<p>Click to close</p>';root.appendChild(o)}
  else if(a=='step'){F.win=Math.max(0,Math.min(d.last,(+F.win||0)+ +x));act('refresh')}
  else {if(a=='export') F.inside_export=d.has_shape&&confirm('Export only points inside the shapefile?\n\nOK = inside only\nCancel = all points');act(a,{arg:x})}};
 draw();
}
"""

EXTRA = {'dark': False, 'method': 'CWT', 'win': 0, 'mode': 'Full dataset',
         'show_shape': True, 'buffer': '', 'inside': False, 'inside_export': False, 'x0': '', 'x1': '', 'y0': '', 'y1': ''}


# ---- spectrum drawing copied from cpd_est.py ----
import matplotlib.pyplot as plt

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
    ax.set_title(f'{method} Window {wi} ({r["lonlat"][wi,0]:.3f},{r["lonlat"][wi,1]:.3f})  Zb={r["zb"][wi]:.2f} km')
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

def draw_spectrum(ax, method, wi, res=None):
    """Draw window wi (any row and column) exactly as the desktop does."""
    r, p = res or st.session_state.results[method], params()
    spec = r['spectra'][wi // r['nc']][wi % r['nc']]
    w, lp = spec['wavenumber'], spec['log_power']
    app = types.SimpleNamespace(params={k: types.SimpleNamespace(get=lambda v=v: v) for k, v in p.items()})
    _draw_cpd_est_spectrum(app, ax, method, r, w, lp, wi, lp > -9990, p['B'])


# Run whenever the active data changes: sets projection centre, grid spacing and
# spectral window defaults, and discards old results. The median-based projection
# used for the estimate matches the desktop; changing it changes window counts.
def prepare_data():
    """Projection, spacing and spectral defaults for s.data; drops old grid and results."""
    s = st.session_state
    s.ctx, s.results, s.gridded, s.sens = None, {}, {}, {}
    s.x['inside'] = False
    lon0, lat0 = (s.data[:, :2].min(0) + s.data[:, :2].max(0)) / 2
    s.p_lon0, s.p_lat0 = round(float(lon0), 4), round(float(lat0), 4)
    dx, dy = estimate_grid_spacing(s.data, lon0, lat0)
    s.p_grid_dx, s.p_grid_dy = float(dx), float(dy)
    proj = project_data(s.data, float(np.median(s.data[:, 0])), float(np.median(s.data[:, 1])))
    ap = auto_params(int(np.ptp(proj[:, 0]) / dx) + 1, int(np.ptp(proj[:, 1]) / dy) + 1, dx, dy)
    for k in AUTO_KEYS:
        if k in ap:
            s[f'p_{k}'] = ap[k]

def load_area():
    """Crop to the rectangle enclosing the box or shape (plus buffer), or restore all."""
    s = st.session_state
    mode = s.x['mode']
    if mode == 'Full dataset':
        s.data = s.full
    else:
        with tempfile.TemporaryDirectory(dir=s.workdir) as tmp:
            region = make_region(mode, s.box, s.area_files, tmp)
        text = s.x['buffer'].strip()
        margin = float(text) if text else (region.auto_buffer_km() if mode == 'Shapefile' else 0.0)
        if margin < 0:
            raise ValueError('Buffer cannot be negative.')
        s.data = region.clip(s.full, margin)
        log(f'Loaded {len(s.data)} of {len(s.full)} points, buffer {margin:.1f} km')
    prepare_data()

# Copy of a results dict limited to a mask. "idx" keeps the original window numbers
# (Spectrum_Index) and "full" keeps the unfiltered results for drawing spectra.
def subset(res, mask):
    n = len(res['zb'])
    out = {k: (v[mask] if isinstance(v, np.ndarray) and len(v) == n else v) for k, v in res.items()}
    out['spectra'] = [row for row, m in zip(res['spectra'], mask) if m]
    out['idx'] = np.arange(1, n + 1)[mask]
    out['nr'] = int(mask.sum())
    out['full'] = res.get('full', res)
    return out

# Applies the user's "inside only" choice (screen checkbox or export prompt).
def shown(res, flag='inside'):
    """Apply the 'only inside shapefile' choice."""
    if st.session_state.x[flag] and st.session_state.get('shapes'):
        return subset(res, in_shapes(res['lonlat']))
    return res

# File name stem per method, e.g. wft_B3 or cwt_Bauto (same scheme as desktop).
def stem(meth):
    r=st.session_state.results[meth]
    return f"{meth.lower()}_B{'auto' if r.get('B_array') is not None else format(float(r['B_used']),'g').replace('.','-')}"

# Single test for "is this window inside the shapefile?". Used by the CSV flag,
# histograms and "inside only" exports. Must stay consistent with the desktop
# _windows_inside_shapefile().
def in_shapes(lonlat, shapes=None):
    """Same rule as the desktop: parts and holes of each polygon are respected."""
    shapes = shapes or st.session_state.get('shapes', [])
    shapes = [x for x in shapes if getattr(x, 'shapeType', 5) in (5, 15, 25) and len(x.points) >= 3]
    return e.Region(shapes, 'shape').contains(lonlat) if shapes else np.zeros(len(lonlat), bool)

# Small helper: header plus rows to CSV text.
def to_csv(header,rows):
    import csv
    f=io.StringIO()
    w=csv.writer(f)
    w.writerow(header)
    w.writerows(rows)
    return f.getvalue()

# Results table for one method. Column names, order and number formats copy the
# desktop CSV; change both apps together.
def results_csv(meth):
    """Same columns and number formats as the desktop CSV."""
    r,p=shown(st.session_state.results[meth],'inside_export'),params()
    zb=np.nan_to_num(r['zb'])
    g,gu,q,qu=gradient_and_heatflow(r['zb'],r['zbu'],p)
    inside=in_shapes(r['lonlat'])
    head='Lon Lat Zt Zt_unc Z0 Z0_unc Zb Zb_unc Gradient_degC_per_km Gradient_unc_degC_per_km Qs_mW_per_m2 Qs_unc_mW_per_m2 B Zt_misfit Zt_R2 Z0_misfit Z0_R2 void_fraction Spectrum_Index InShapefile'.split()
    rows=[]
    for i,z in enumerate(zb):
        ok=z>0
        B=r['B_array'][i] if r.get('B_array') is not None else r['B_used']
        vf=r['void_fraction'][i] if r.get('void_fraction') is not None else np.nan
        rows.append([f"{r['lonlat'][i,0]:.6f}",f"{r['lonlat'][i,1]:.6f}",
            f"{r['zt'][i]:.2f}",f"{r['ztu'][i]:.4f}",f"{r['z0'][i]:.2f}",f"{r['z0u'][i]:.4f}",
            f"{z:.2f}",f"{r['zbu'][i]:.4f}",
            f"{g[i]:.4g}" if ok else '0',f"{gu[i]:.4g}" if ok else 'nan',
            f"{q[i]:.2f}" if ok else 'nan',f"{qu[i]:.4g}" if ok else 'nan',f"{B:.1f}",
            *[f"{r[k][i]:.4f}" for k in ('zt_misfit','zt_r2','z0_misfit','z0_r2')],
            f"{vf:.4f}",r['idx'][i] if 'idx' in r else i+1,int(inside[i])])
    return to_csv(head,rows)

# Adds the Qs, beta and taper (WFT only) CSVs to an open ZIP.
def sensitivity_csvs(z,meth):
    s,p=st.session_state,params()
    r,name,m=shown(s.results[meth],'inside_export'),stem(meth),meth.lower()
    good=r['zb'][r['zb']>0]
    if len(good):
        zm=float(np.median(good))
        q=sensitivity_heatflow(zm,p['mg_Ts'],p['mg_Tc'],p['mg_A'],p['mg_D'],p['mg_k'])
        keys=['param','base','minus','plus','dqs_minus','dqs_plus','rel_minus','rel_plus']
        z.writestr(f'{name}_Sen_Qs.csv',to_csv(
            ['param','base','minus','plus','dqs_minus_mW_per_m2','dqs_plus_mW_per_m2','rel_minus_pct','rel_plus_pct','zb_median_km','qs_ref_mW_per_m2'],
            [[d[k] for k in keys[:4]]+[f'{d[k]:.4f}' for k in keys[4:]]+[f'{zm:.3f}',f"{q['reference']:.4f}"] for d in q['results']]))
    betas=np.unique(np.round(np.append(np.arange(1.5,4.51,0.25),r['B_used']),4))
    b=beta_sweep({meth:r},betas,p['altitude'])
    z.writestr(f'{name}_Sen_B.csv',to_csv(['beta',f'{m}_mean_km',f'{m}_median_km'],
        [[f'{v:g}',f"{b[meth]['mean'][i]:.3f}",f"{b[meth]['median'][i]:.3f}"] for i,v in enumerate(betas)]))
    t=s.sens.get('Taper Sensitivity')
    if meth=='WFT' and t:
        inside=in_shapes(t['lonlat'])
        number=np.arange(1,len(inside)+1)
        if s.x['inside_export'] and s.get('shapes'):
            t={k:t[k][inside] for k in ('lonlat','zb_u','zb_t','delta')}
            number,inside=number[inside],inside[inside]
        vf=void_values(t['lonlat'],p['wft_winsize']*s.ctx['dx']/2,s.ctx['void'])
        z.writestr(f'{name}_Sen_Taper.csv',to_csv(
            ['lon','lat','zb_untappered_km','zb_tapered_km','delta_km','void_fraction','Spectrum_Index','InShapefile'],
            [[f'{a:.6f}',f'{c:.6f}',f"{t['zb_u'][i]:.3f}",f"{t['zb_t'][i]:.3f}",f"{t['delta'][i]:.3f}",f'{vf[i]:.4f}',number[i],int(inside[i])]
             for i,(a,c) in enumerate(t['lonlat'])]))

# Rule requested for this project: with a shapefile loaded, histograms and their
# statistics ALWAYS use only inside windows, whatever the checkbox or prompt says.
def hist_data(res):
    """Histograms and their statistics use only windows inside an uploaded shapefile."""
    if st.session_state.get('shapes'):
        return subset(res, in_shapes(res['lonlat']))
    return res

# Statistics rows: overall, then one per shapefile feature.
def hist_rows(res):
    res=hist_data(res)
    p=params()
    zb,ll=res['zb'],res['lonlat']
    base=np.isfinite(zb)&(zb>0)
    groups=[('Overall',base)]
    for i,shp in enumerate(st.session_state.get('shapes',[])):
        if len(shp.points)>=3:
            from matplotlib.path import Path
            groups.append((f'Feature {i+1}',base&in_shapes(ll,[shp])))
    rows=[]
    for name,mask in groups:
        if mask.any():
            d=summarise_values(zb[mask])
            qs=[sensitivity_heatflow(v,p['mg_Ts'],p['mg_Tc'],p['mg_A'],p['mg_D'],p['mg_k'])['reference'] for v in zb[mask]]
            rows.append([name,d['n']]+[fmt_num(d[k]) for k in ('mean','median','std','iqr','p10','p90')]+[f'{np.nanmean(qs):.3f}'])
    return rows

HIST_COLS=['scope','n','mean','median','std','iqr','p10','p90','qs_mean']

# Histogram with normal fit, Q-Q plot and statistics table for one method.
def hist_figure(res,meth):
    res=hist_data(res)
    zb=res['zb'][np.isfinite(res['zb'])&(res['zb']>0)]
    mu,sd=zb.mean(),zb.std()
    lo,hi=max(0,mu-4*sd),mu+4*sd
    fig=Figure(figsize=(8,10))
    a1,a2,a3=fig.subplots(3,1,gridspec_kw={'height_ratios':[3,3,1]})
    a1.hist(zb,bins=np.linspace(lo,hi,25),color='#2c7bb6',edgecolor='white')
    x=np.linspace(lo,hi,200)
    a1.plot(x,stats.norm.pdf(x,mu,sd)*len(zb)*(hi-lo)/25,'k-',label='Normal fit')
    a1.axvline(mu,color='black',ls='--',label=f'mean={mu:.1f} km')
    a1.axvline(np.median(zb),color='gray',ls=':',label=f'median={np.median(zb):.1f} km')
    test=f', skew={stats.skew(zb):.3f}, SW p={stats.shapiro(zb[:5000])[1]:.4f}' if len(zb)>2 else ''
    a1.set(title=f"{meth} CPD Distribution{' (inside shapefile)' if st.session_state.get('shapes') else ''}\n"
           f'n={len(zb)}, mean={mu:.1f} +/- {sd:.1f} km{test}',xlabel='CPD (km)',ylabel='Frequency')
    a1.legend(fontsize=8)
    stats.probplot(zb,plot=a2)
    a2.set_title(f'{meth} Q-Q Plot')
    a3.axis('off')
    a3.table(cellText=hist_rows(res)[:8],colLabels=HIST_COLS,loc='center')
    fig.tight_layout()
    return fig


def overlay(fig):
    """Draw the uploaded area (black) and void (red) outlines on a lon/lat map."""
    s, ax = st.session_state, fig.axes[0]
    if not s.x['show_shape']:
        return fig
    limits = ax.get_xlim(), ax.get_ylim()
    for key, colour in (('shapes', '#000000'), ('void_shapes', '#d00000')):
        for shp in s.get(key, []):
            ends = list(shp.parts) + [len(shp.points)]
            for a, b in zip(ends[:-1], ends[1:]):
                pts = np.asarray(shp.points[a:b], float)
                if len(pts) > 1:
                    ax.plot(pts[:, 0], pts[:, 1], color=colour, lw=1, zorder=5)
    ax.set_xlim(limits[0])
    ax.set_ylim(limits[1])
    return fig


def read_shapes(files):
    with tempfile.TemporaryDirectory() as tmp:
        path = shape_path(files, tmp, 'overlay')
        if not path:
            raise ValueError('Select the .shp file (with .shx/.dbf) or a .gmt file.')
        if path.lower().endswith('.gmt'):
            return read_gmt(path)
        with shapefile.Reader(path) as reader:
            return reader.shapes()


# "Download All Images": if "inside only" was chosen, temporarily swaps in filtered
# results and sensitivities, and always restores them (finally block).
def full_export():
    """Images ZIP; limited to the shapefile if 'inside only' was chosen."""
    s = st.session_state
    if not (s.x['inside_export'] and s.get('shapes')):
        return image_zip()
    keep = s.results, s.sens, s.x['inside']
    p = params()
    try:
        masks = {m: in_shapes(r['lonlat']) for m, r in s.results.items()}
        if not any(m.any() for m in masks.values()):
            raise ValueError('No windows inside the shapefile.')
        s.results = {m: subset(r, masks[m]) for m, r in keep[0].items() if masks[m].any()}
        s.x['inside'] = True
        sens = {}
        for name, data in keep[1].items():
            if name == 'Beta Sensitivity':
                sens[name] = beta_sweep(s.results, data['betas'], p['altitude'])
            elif name == 'Beta Stability':
                sens[name] = beta_stability(s.results, 3.0, 4.0, p['altitude'])
            else:
                m = in_shapes(data['lonlat'])
                sens[name] = {k: v[m] for k, v in data.items()}
        s.sens = sens
        return image_zip()
    finally:
        s.results, s.sens, s.x['inside'] = keep


# Writes images.zip (PNG only): sensitivity plots, CPD maps, histograms, spectra.
def image_zip():
    """PNG only: CPD maps, histograms, sensitivity plots and every spectrum."""
    buf = io.BytesIO()
    results = st.session_state.results
    full = {m: r.get('full', r) for m, r in results.items()}
    total, done = sum(len(r['zb']) for r in results.values()), 0
    bar = st.progress(0.0, 'Preparing download...')
    with zipfile.ZipFile(buf, 'w') as z:
        for name, img in plots().items():
            if any(word in name for word in ('Sensitivity', 'Stability', 'Validation')):
                z.writestr(name.lower().replace(' ', '_') + '.png', base64.b64decode(img))
        for meth, res in results.items():
            if st.session_state.gridded.get(meth):
                grid, *ext = st.session_state.gridded[meth]
                if st.session_state.x['inside_export'] and st.session_state.get('shapes'):
                    ctx = st.session_state.ctx
                    XX, YY = np.meshgrid(np.linspace(*ext[:2], grid.shape[1]), np.linspace(*ext[2:], grid.shape[0]))
                    ll = inverse_project(np.column_stack([XX.ravel(), YY.ravel()]), ctx['lon0'], ctx['lat0'])
                    grid = np.where(in_shapes(ll).reshape(grid.shape), grid, np.nan)
                z.writestr(f'{meth}_cpd_map.png', as_png(overlay(map_figure(
                    (grid, *ext), f'{meth} CPD (km)', 'km'))))
            hz = hist_data(res)['zb']
            if (hz > 0).sum() > 1:
                z.writestr(f'{meth}_histogram.png', as_png(hist_figure(res, meth)))
            for wi in res.get('idx', np.arange(1, len(res['zb']) + 1)) - 1:
                fig = Figure(figsize=(7, 5), dpi=100)
                draw_spectrum(fig.add_subplot(111), meth, wi, full[meth])
                fig.tight_layout()
                img = io.BytesIO()
                fig.savefig(img, format='png', dpi=100, bbox_inches='tight')
                z.writestr(f'spectra_{meth}/{meth}_window_{wi:04d}.png', img.getvalue())
                done += 1
                if done % 20 == 0 or done == total:
                    bar.progress(done / total, f'Spectrum {done} of {total}')
    bar.empty()
    return buf.getvalue()


def cast(value, default):
    if isinstance(default, bool):
        return bool(value)
    if isinstance(default, int):
        return int(float(value))
    if isinstance(default, float):
        return float(value)
    return str(value)


def handle(ev):
    s = st.session_state
    try:
        for k, v in ev['fields'].items():
            if k in DEFAULTS:
                s[f'p_{k}'] = cast(v, DEFAULTS[k])
            elif k in EXTRA:
                s.x[k] = cast(v, EXTRA[k])
        s.analysis_mode = s.x['mode']
        if s.analysis_mode == 'Lon/lat range':
            s.box = [float(s.x[k]) for k in ('x0', 'x1', 'y0', 'y1')]
        a, arg = ev['action'], ev.get('arg')
        if a in ('file', 'run', 'optimise', 'grid', 'remove'):
            s.pop('bundle', None)
        if a == 'file':
            files = [io.BytesIO(base64.b64decode(b)) for _, b in ev['files']]
            for f, (name, _) in zip(files, ev['files']):
                f.name = name
            kind = ev['kind']
            if kind == 'data':
                with tempfile.TemporaryDirectory(dir=s.workdir) as tmp:
                    ext = os.path.splitext(files[0].name)[1].lower()
                    s.data, s.col_names = load_data(save_uploads(files[:1], tmp, 'data')[ext])
                s.full, s.loaded_name = s.data, files[0].name
                log(f'Loaded {files[0].name}: {len(s.data)} points')
                lo, hi = s.full[:, :2].min(0), s.full[:, :2].max(0)
                s.x.update(x0=f'{lo[0]:.4f}', x1=f'{hi[0]:.4f}', y0=f'{lo[1]:.4f}', y1=f'{hi[1]:.4f}')
                if s.area_files:
                    s.x['mode'] = 'Shapefile'
                else:
                    s.x['mode'] = 'Full dataset'
                s.analysis_mode = s.x['mode']
                load_area()
            elif kind == 'area':
                s.shapes = read_shapes(files)
                s.area_files = files
                s.x['inside'] = False
                if s.data is not None and not s.results:
                    s.x['mode'] = s.analysis_mode = 'Shapefile'
                    load_area()
                elif s.results:
                    log('Shapefile attached; results unchanged. You can show or export only the points inside it.')
                else:
                    log('Shapefile ready; open the data to load its rectangle.')
            elif kind == 'void':
                s.void_shapes = read_shapes(files)
                s.void_files = files
                s.results, s.gridded, s.sens = {}, {}, {}
            elif kind == 'preset':
                apply_preset(json.load(files[0]))
            elif kind == 'assess':
                with tempfile.TemporaryDirectory(dir=s.workdir) as tmp:
                    res = assess_voids_from_csv(save_uploads(files[:1], tmp, 'assess')['.csv'])
                if res is None:
                    raise ValueError('No void_fraction column found in the file.')
                text = format_void_report(res)
                log(text)
                send_file('void_report.txt', text.encode())
            else:
                s.ref = np.loadtxt(files[0], delimiter=',', skiprows=1)
                log('Reference model loaded')
        elif a == 'remove':
            s[f'{arg}_files'] = ()
            s['shapes' if arg == 'area' else 'void_shapes'] = []
            if arg == 'void':
                s.results, s.gridded, s.sens = {}, {}, {}
            else:
                s.x['inside'] = False
                if s.x['mode'] == 'Shapefile' and s.data is not None:
                    s.x['mode'] = s.analysis_mode = 'Full dataset'
                    load_area()
        # Area, shapefile and tool actions sent by the buttons in the web interface.
        elif a == 'load':
            if s.get('full') is None:
                raise ValueError('Open a data file first.')
            load_area()
        elif a == 'grid':
            do_grid(apply_auto=False)  # desktop keeps the parameters on screen
        elif a == 'optimise':
            if not 1 <= s.p_opt_beta <= 6:
                raise ValueError('Beta must be between 1.0 and 6.0')
            do_grid()
        elif a == 'reset':
            for k in list(s.keys()):
                if k != 'ui':
                    del s[k]
            setup()
        pending = s.pop('pending_auto', None)
        for k in AUTO_KEYS:
            if pending and k in pending:
                s[f'p_{k}'] = pending[k]
        if a == 'optimise' and s.ctx is not None:
            s.p_B = s.p_cwt_B = s.p_opt_beta
            keep, s.p_auto_beta = s.p_auto_beta, False
            do_run(['WFT', 'CWT'])
            s.p_auto_beta = keep
        elif a == 'run':
            do_run(['WFT', 'CWT'] if arg == 'BOTH' else [arg])
        elif a == 'sens':
            p = params()
            if arg == 'Taper Sensitivity':
                s.sens[arg] = taper_sensitivity(s.ctx, p, s.log)
            elif arg == 'Beta Sensitivity':
                s.sens[arg] = beta_sweep(s.results, np.arange(1.5, 4.51, 0.25), p['altitude'])
            else:
                s.sens[arg] = beta_stability(s.results, 3.0, 4.0, p['altitude'])
        elif a == 'preset':
            apply_preset(DEFAULT_PRESETS[arg])
        elif a == 'preset_save':
            send_file('cpd_preset.json', json.dumps(params(), indent=2).encode())
        elif a == 'stats':
            res = shown(s.results[s.x['method']])
            send_file(f"hist_stats_{s.x['method']}.csv", to_csv(HIST_COLS, hist_rows(res)).encode())
        elif a == 'void_shp':
            with tempfile.TemporaryDirectory(dir=s.workdir) as tmp:
                gmt = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'void_polygons.gmt')
                if not os.path.exists(gmt):
                    gmt = shape_path(s.void_files, tmp, 'void')
                if not gmt or not gmt.lower().endswith('.gmt'):
                    raise ValueError('Upload a .gmt void file first (Upload Void Shape).')
                export_shapefile(os.path.join(tmp, 'void_polygons.shp'), gmt)
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, 'w') as z:
                    for ext in ('shp', 'shx', 'dbf'):
                        z.write(os.path.join(tmp, f'void_polygons.{ext}'), f'void_polygons.{ext}')
            send_file('void_polygons.zip', buf.getvalue())
        elif a == 'export':
            if not s.results:
                raise ValueError('Run Auto-Optimise first.')
            if arg == 'ALL':
                send_file('images.zip', full_export())
                return
            if arg == 'ZIP':
                send_file('csv_files.zip', results_zip())
            else:
                send_file(f'{stem(arg)}.csv', results_csv(arg).encode())
        # As on the desktop, running both methods also runs the sensitivity tests
        if s.results.keys() >= {'WFT', 'CWT'} and (a == 'optimise' or (a == 'run' and arg == 'BOTH')):
            p = params()
            s.sens['Beta Sensitivity'] = beta_sweep(s.results, np.arange(1.5, 4.51, 0.25), p['altitude'])
            s.sens['Taper Sensitivity'] = taper_sensitivity(s.ctx, p, s.log)
    except Exception as ex:
        log(f'Error: {ex}')


# All downloads go through st.download_button (a real click). Script-triggered
# downloads did not reliably reach the user.
def send_file(name, blob):
    """Offer a file through Streamlit's own download button (a real click)."""
    st.session_state.bundle = (name, blob)
    log(f'{name} is ready: click the Save button at the top of the page.')


# Loads preset values (same JSON keys as desktop) into the p_ session fields.
def apply_preset(preset):
    for k, v in preset.items():
        if k in DEFAULTS:
            st.session_state[f'p_{k}'] = cast(v, DEFAULTS[k])
    log('Preset loaded.')


def png(fig):
    style_fig(fig)
    return base64.b64encode(as_png(fig)).decode()


def new_fig():
    fig = Figure(figsize=(8, 5.5))
    return fig, fig.subplots()


def plots():
    s, out = st.session_state, {}
    p, meth = params(), s.x['method']
    res = s.results.get(meth)
    view = shown(res) if res else None
    if s.data is not None:
        fig, ax = new_fig()
        d = s.data[::max(1, len(s.data) // 50000)]
        fig.colorbar(ax.scatter(d[:, 0], d[:, 1], c=d[:, 2], s=4, cmap='RdBu_r'), ax=ax, label='nT')
        ax.set(title='Magnetic Anomaly (nT)', xlabel='Lon', ylabel='Lat')
        out['Data Preview'] = png(overlay(fig))
    if s.ctx is not None:
        out['Grid'] = png(overlay(map_figure((s.ctx['grid'], *s.ctx['extents']), 'Gridded Magnetic Anomaly (nT)', 'nT')))
    if s.gridded.get(meth):
        grid, *ext = s.gridded[meth]
        if s.x['inside'] and s.get('shapes'):
            XX, YY = np.meshgrid(np.linspace(*ext[:2], grid.shape[1]), np.linspace(*ext[2:], grid.shape[0]))
            ll_grid = inverse_project(np.column_stack([XX.ravel(), YY.ravel()]), s.ctx['lon0'], s.ctx['lat0'])
            grid = np.where(in_shapes(ll_grid).reshape(grid.shape), grid, np.nan)
        out['CPD'] = png(overlay(map_figure((grid, *ext), 'Curie-Point Depth (km)')))
    if res:
        i = max(0, min(s.x['win'], len(res['zb']) - 1))
        s.x['win'] = i
        fig = Figure(figsize=(11, 5))
        ax, gx = fig.subplots(1, 2, gridspec_kw={'width_ratios': [2, 1]})
        draw_spectrum(ax, meth, i)
        zb = res['zb'][i]
        if np.isfinite(zb) and zb > 0:
            z, T, _, _ = geotherm(p['altitude'], p['mg_Ts'], p['mg_Tc'], p['mg_A'], p['mg_D'], p['mg_k'], zb + p['altitude'])
            gx.plot(T, z)
            gx.invert_yaxis()
        gx.set(title='Steady-State 1D Geotherm', xlabel='Temperature (°C)', ylabel='Depth (km)')
        out['Spectra'] = png(fig)
        ok = np.isfinite(view['zb']) & (view['zb'] > 0)
        ll, zb = view['lonlat'][ok], view['zb'][ok]
        if len(zb):
            fig, ax = new_fig()
            fig.colorbar(ax.scatter(ll[:, 0], ll[:, 1], c=zb, cmap='RdBu_r', s=15), ax=ax, label='km')
            ax.set(title=f'Curie-Point Depth Cpd (km) - {meth}', xlabel='Lon', ylabel='Lat')
            out['Points'] = png(overlay(fig))
        if (hist_data(res)['zb'] > 0).sum() > 1:
            fig = hist_figure(res, meth)
            out['Histogram'] = png(fig)
        if s.ref is not None and len(zb):
            from scipy.interpolate import griddata
            r = griddata(s.ref[:, :2], s.ref[:, 2], ll, method='nearest')
            fig, ax = new_fig()
            fig.colorbar(ax.scatter(ll[:, 0], ll[:, 1], c=zb - r, cmap='RdBu_r'), ax=ax, label='km')
            ax.set(title=f'CPD - Reference, RMS {np.sqrt(np.mean((zb - r) ** 2)):.2f} km')
            out['Validation'] = png(fig)
    q = sensitivity_heatflow(20.0 if not res or not (res['zb'] > 0).any() else float(np.median(res['zb'][res['zb'] > 0])),
                             Ts=p['mg_Ts'], Tc=p['mg_Tc'], A_microW=p['mg_A'], b_km=p['mg_D'], k=p['mg_k'])
    fig, ax = new_fig()
    names = [d['param'] for d in q['results']]
    ax.barh(names, [d['dqs_minus'] for d in q['results']], label='minus')
    ax.barh(names, [d['dqs_plus'] for d in q['results']], label='plus')
    ax.set(title='Qs Sensitivity Analysis', xlabel='Change in Qs (mW/m²)')
    ax.legend()
    out['Qs Sensitivity'] = png(fig)
    for key, data in s.sens.items():
        fig, ax = new_fig()
        if key == 'Beta Sensitivity':
            for m, v in data.items():
                if m != 'betas':
                    ax.plot(data['betas'], v['median'], '-o', label=f'{m} median')
            ax.set(xlabel='Beta', ylabel='CPD (km)')
        elif key == 'Beta Stability':
            for m, v in data.items():
                ax.hist((v['zbB'] - v['zbA'])[(v['zbA'] > 0) & (v['zbB'] > 0)], alpha=0.5, label=m)
            ax.set(xlabel='Zb(4) - Zb(3) (km)')
        else:
            ax.hist(data['delta'][(data['zb_u'] > 0) & (data['zb_t'] > 0)], label='WFT')
            ax.set(xlabel='Zb tapered - untapered (km)')
        ax.set_title(key)
        ax.legend()
        out[key] = png(fig)
    return out


def setup():
    init_state()
    st.session_state.setdefault('x', dict(EXTRA))
    st.session_state.setdefault('ref', None)


setup()
st.markdown('<style>header{display:none!important}.block-container{padding:0.4rem!important;max-width:100%!important}</style>',
            unsafe_allow_html=True)
component = st.components.v2.component('cpd_desktop', html=HTML, css=CSS, js=JS)
s = st.session_state
try:
    images = plots()
except Exception as ex:
    images = {}
    log(f'Plot error: {ex}')
ctx = s.ctx
if s.get('bundle'):
    name, blob = s.bundle
    st.download_button(f'⬇ Save {name}', blob, name, on_click='ignore', type='primary')
component(key='ui', on_event_change=lambda: handle(st.session_state.ui.event), data={
    'fields': {**params(), **s.x}, 'plots': images, 'log': '\n'.join(s.log[-80:]), 'url': APP_URL,
    'has_shape': bool(s.get('shapes')) and bool(s.results),
    'last': max(0, len(s.results.get(s.x['method'], {}).get('zb', [])) - 1),
    'shape': ', '.join(f.name for f in s.area_files) or 'No shapefile loaded',
    'void': ', '.join(f.name for f in s.void_files) or 'No void shape',
    'grid': 'x'.join(map(str, ctx['grid'].shape[::-1])) if ctx else '--',
    'status': f'Data: {s.loaded_name}' if s.loaded_name else 'Ready — use File → Open to load data'})
