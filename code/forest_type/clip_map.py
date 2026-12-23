"""Cut the study window out of the global Copernicus LC100 2019 forest type layer (read by range request from Zenodo).

Usage: python clip_map.py <west> <south> <east> <north> <out.tif>
"""
import sys

import rasterio
from rasterio.windows import from_bounds

URL = 'https://zenodo.org/api/records/3939050/files/PROBAV_LC100_global_v3.0.1_2019-nrt_Forest-Type-layer_EPSG-4326.tif/content'


def main(w, s, e, n, out):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_MAX_RETRY='4', GDAL_HTTP_RETRY_DELAY='2', CPL_VSIL_CURL_USE_HEAD='NO'):
        with rasterio.open(URL) as src:
            win = from_bounds(float(w), float(s), float(e), float(n), src.transform).round_offsets().round_lengths()
            a = src.read(1, window=win)
            prof = src.profile
            prof.update(width=a.shape[1], height=a.shape[0], transform=src.window_transform(win), compress='deflate', tiled=True)
            with rasterio.open(out, 'w', **prof) as dst:
                dst.write(a, 1)
    print(a.shape)


if __name__ == '__main__':
    main(*sys.argv[1:6])
