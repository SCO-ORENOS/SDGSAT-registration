from pathlib import Path

from geoarray import GeoArray
from osgeo import gdal
from plot import histogram_plot, plots
from raster import read, reproject
from utils import shifts_to_shp

from arosics import COREG_LOCAL, DESHIFTER

# SDGSAT options
PAN_BANDNAMES = ["HDR CALIBRATED"]
RGB_BANDNAMES = ["R", "G", "B"]

# warp options
RESAMPLING_ALG = "nearest"

# GDAL creation options
COMPRESS = ["COMPRESS=LZW", "PREDICTOR=2"]
FMT_OUT = "GTIFF"


def register(config: dict, metric_mode: bool = False, verbose: bool = True):
    """Co-registration function"""

    # register also pansharpened RGB if needed
    register_rgb = False
    if config["rgb_target"]:
        register_rgb = True

    # images need to be in same crs for registration
    if config["reprojection"]:
        if verbose:
            print(f"Perform reprojection to EPSG:{config['crs']}")
        config["pan_ref"] = reproject(config["pan_ref"], config)
        config["pan_target"] = reproject(config["pan_target"], config)
        if register_rgb:
            config["rgb_target"] = reproject(config["rgb_target"], config)

    if verbose:
        print("Read data")
    pan_ref, ref_mask, pan_ref_transform, pan_ref_crs = read(
        config["pan_ref"], config["band"], config["zone"]
    )
    pan_target, target_mask, pan_target_transform, pan_target_crs = read(
        config["pan_target"], config["band"], config["zone"]
    )
    if register_rgb:
        rgb_target, _, rgb_target_transform, rgb_target_crs = read(
            config["rgb_target"], [1, 2, 3], config["zone"]
        )

    # GeoArrays type are needed for COREG_LOCAL()
    pan_ref_geoarray = GeoArray(
        pan_ref,
        geotransform=pan_ref_transform,
        projection=pan_ref_crs,
        nodata=config["nodata"],
        bandnames=PAN_BANDNAMES,
    )
    pan_target_geoarray = GeoArray(
        pan_target,
        geotransform=pan_target_transform,
        projection=pan_target_crs,
        nodata=config["nodata"],
        bandnames=PAN_BANDNAMES,
    )
    if register_rgb:
        rgb_target_geoarray = GeoArray(
            rgb_target,
            geotransform=rgb_target_transform,
            projection=rgb_target_crs,
            nodata=config["nodata"],
            bandnames=RGB_BANDNAMES,
        )

    # Use local coregistration method
    coregister = COREG_LOCAL(
        pan_ref_geoarray,
        pan_target_geoarray,
        mask_baddata_ref=ref_mask,
        mask_baddata_tgt=target_mask,
        grid_res=config["grid_res"],
        window_size=(config["window_size"], config["window_size"]),
        path_out=str(config["pan_registered"]),
        r_b4match=config["band"],
        s_b4match=config["band"],
        tieP_filter_level=config["tieP_filter_level"],
        resamp_alg_deshift=RESAMPLING_ALG,
        resamp_alg_calc=RESAMPLING_ALG,
        fmt_out=FMT_OUT,
        CPUs=config["cpus"],
        progress=config["progress"],
        nodata=(config["nodata"], config["nodata"]),
        out_crea_options=COMPRESS,
        q=config["quiet"],
    )

    # warp
    if verbose:
        print("Warping...")
    coregister.correct_shifts()

    if register_rgb:
        if config["pan_res"] != config["rgb_res"]:
            # Update GCPs according to resolution ratio between PAN and RGB
            res_ratio = config["pan_res"] / config["rgb_res"]
            coregister.coreg_info["GCPList"] = [
                gdal.GCP(
                    gcp.GCPX,
                    gcp.GCPY,
                    0,
                    gcp.GCPPixel * res_ratio,
                    gcp.GCPLine * res_ratio,
                )
                for gcp in coregister.coreg_info["GCPList"]
            ]

        # register pansharped rgb with same transformation computed with COREG_LOCAL()
        deshifter = DESHIFTER(
            im2shift=rgb_target_geoarray,
            coreg_results=coregister.coreg_info,
            align_grids=True,
            match_gsd=False,
            fmt_out=FMT_OUT,
            resamp_alg=RESAMPLING_ALG,
            out_crea_options=COMPRESS,
            path_out=str(config["rgb_registered"]),
            CPUs=config["cpus"],
            progress=config["progress"],
            q=config["quiet"],
        )
        deshifter.correct_shifts()

    # plot some metrics about registration
    plots(coregister, config["out_dir"], metric_mode)

    # plot target and registered to evaluate radiance differences caused by registration
    if not metric_mode:
        pan_registered, _, _, _ = read(
            config["pan_registered"], config["band"], config["zone"]
        )
        histogram_plot(
            pan_target,
            pan_registered,
            Path(config["out_dir"]) / "pan_radiance_histogram.png",
        )

        if register_rgb:
            rgb_registered, _, _, _ = read(
                config["rgb_registered"],
                [1, 2, 3],
                config["zone"],
            )
            histogram_plot(
                rgb_target,
                rgb_registered,
                Path(config["out_dir"]) / "rgb_radiance_histogram.png",
            )

    if not metric_mode:
        # save shift points in shapefile
        shifts_to_shp(coregister, config["out_dir"])

    if metric_mode:
        # BUG ?
        Path("None").unlink()
