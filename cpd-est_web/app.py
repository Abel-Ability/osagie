import io, os, tempfile, zipfile
import numpy as np
import streamlit as st
from matplotlib.figure import Figure
import cpd_engine as e
from cpd_run import run, HEADER


def save(files, folder, stem):
    """Save uploads under a fixed name; never trust the user's file name."""
    paths = {}
    for f in files:
        ext = os.path.splitext(f.name)[1].lower()
        paths[ext] = os.path.join(folder, stem + ext)
        with open(paths[ext], 'wb') as out:
            out.write(f.getbuffer())
    return paths


st.title('Curie-Point Depth Estimator')
data_file = st.file_uploader('Magnetic data (lon, lat, value)', type=['xyz', 'csv', 'dat', 'txt', 'grd'])
mode = st.radio('Analysis area', ['Full dataset', 'Lon/lat range', 'Shapefile'], horizontal=True)
box, area_files = None, []
if mode == 'Lon/lat range':
    cols = st.columns(4)
    box = [c.number_input(n, value=None, format='%.4f')
           for c, n in zip(cols, ['Min lon', 'Max lon', 'Min lat', 'Max lat'])]
shp_types = ['shp', 'shx', 'dbf', 'prj', 'gmt']
if mode == 'Shapefile':
    area_files = st.file_uploader('Select .shp, .shx, .dbf and .prj together',
                                  type=shp_types, accept_multiple_files=True, key='area')
void_files = st.file_uploader('Void shape (optional)', type=shp_types,
                              accept_multiple_files=True, key='void')
max_void = st.slider('Skip windows with void fraction above', 0.0, 1.0, 0.5)
auto_beta = st.checkbox('Auto-beta per window', True)
beta = st.number_input('Beta (fixed value)', 1.0, 6.0, 3.0)
altitude = st.number_input('Observation altitude (km)', 0.0, 20.0, 4.0)

if st.button('Run analysis', disabled=data_file is None):
    try:
        with tempfile.TemporaryDirectory() as tmp, st.spinner('Running...'):
            data_path = list(save([data_file], tmp, 'data').values())[0]

            def shape(files, stem):
                p = save(files, tmp, stem)
                return p.get('.shp') or p.get('.gmt')

            region = void = None
            if mode == 'Lon/lat range':
                if None in box:
                    raise ValueError('Enter all four values.')
                region = e.Region.from_box(*box)
            elif mode == 'Shapefile':
                path = shape(area_files, 'area')
                if not path:
                    raise ValueError('Upload a .shp (with its companions) or .gmt file.')
                region = e.Region.from_file(path)
            if void_files:
                void = e.load_void(shape(void_files, 'void'))
            results = run(data_path, region, void, max_void, beta=beta, altitude=altitude,
                          auto_beta=auto_beta)

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as z:
            for method, table in results.items():
                csv = io.StringIO()
                np.savetxt(csv, table, delimiter=',', header=HEADER, comments='', fmt='%.6f')
                z.writestr(f'cpd_{method}.csv', csv.getvalue())
                fig = Figure(figsize=(7, 5))
                ax = fig.subplots()
                sc = ax.scatter(table[:, 0], table[:, 1], c=table[:, 6], cmap='RdBu_r', s=30)
                fig.colorbar(sc, ax=ax, label='Curie-point depth (km)')
                ax.set(title=method, xlabel='Longitude', ylabel='Latitude', aspect='equal')
                png = io.BytesIO()
                fig.savefig(png, format='png', dpi=200)
                z.writestr(f'cpd_{method}.png', png.getvalue())
                st.image(png.getvalue())
        st.session_state['zip'] = archive.getvalue()
    except Exception as ex:
        st.session_state.pop('zip', None)
        st.error(str(ex))

if 'zip' in st.session_state:
    st.download_button('Download results (CSV + maps)', st.session_state['zip'], 'cpd_results.zip')
