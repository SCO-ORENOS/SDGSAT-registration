from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features
from utils import run_command


def reproject(img_path: str, config: dict):
    """Cut and reproject image to chosen crs"""

    img_path, out_dir = Path(img_path), Path(config["out_dir"])
    img_src = rasterio.open(img_path)
    # images need to be in same crs to perform reprojection
    if img_src.crs != f"EPSG:{config['crs']}":
        reprojected_img_path = out_dir / f"{img_path.stem}_REPROJECTED.tif"
        if not reprojected_img_path.exists():
            print(f"Reprojection is needed for file {img_path.name}")
            run_command(
                f"gdalwarp -q -dstnodata {config['nodata']} -cutline {config['zone']} -tr 10 10 -tap -co COMPRESS=DEFLATE -co PREDICTOR=2 -co TILED=YES -r near -t_srs EPSG:2154 {img_path} {reprojected_img_path}"
            )
        img_path = reprojected_img_path

    return img_path


def convert_to_gdal_transform(transform):
    "Convert rasterio transform object to gdal-like transform"
    transform = [
        transform.c,  # top left x
        transform.a,  # w-e pixel resolution
        transform.b,  # rotation, 0 if image is "north up"
        transform.f,  # top left y
        transform.d,  # rotation, 0 if image is "north up"
        transform.e,  # n-s pixel resolution (negative value if north up)
    ]

    return transform


def get_img_bbox(zone: str, zone_buffer: int, crs: int, transform: list):
    """Get image bounding box inside zone"""
    zone = gpd.read_file(zone).to_crs(crs)
    if zone_buffer:
        zone["geometry"] = zone["geometry"].buffer(zone_buffer)

    bbox = rasterio.windows.from_bounds(*zone.total_bounds, transform=transform)

    return bbox, zone["geometry"]


def read(
    path: str,
    bands: list,
    zone: str = None,
    zone_buffer: int = None,
    crs: int = 2154,
):
    """Read image in zone bounding box"""

    with rasterio.open(path, "r") as reader:
        profile = reader.profile
        img_crs = profile["crs"]
        if img_crs != crs:
            raise ValueError(
                f"{Path(path).name} crs: {img_crs} is different than project crs {crs}. Please reproject image in {crs} crs"
            )

        # use zone to clip arrays to the same shape
        if zone:
            bbox, zone_geom = get_img_bbox(zone, zone_buffer, crs, reader.transform)
            img = reader.read(window=bbox)
            profile.update(
                {
                    "height": img.shape[1],
                    "width": img.shape[2],
                    "transform": reader.window_transform(bbox),
                }
            )

            # create binary zone mask for cv2.SIFT.detectAndCompute
            zone_mask = features.rasterize(
                [(geom, 1) for geom in zone_geom],
                out_shape=img.shape[1:],
                transform=profile["transform"],
                fill=0,
                dtype=np.uint8,
            )
            zone_mask = zone_mask.astype(bool)
            zone_mask = ~zone_mask

        else:
            zone_mask = None
            img = reader.read(bands)

        # W x H x C
        if len(img.shape) > 2:
            img = np.transpose(img, [1, 2, 0])

        transform = convert_to_gdal_transform(profile["transform"])

        wkt_crs = profile["crs"].to_wkt()

    return img, zone_mask, transform, wkt_crs
