from pathlib import Path

from geoarray import GeoArray
from plot import histogram_plot, plots
from raster import read, reproject
from utils import shifts_to_shp

from arosics import COREG_LOCAL, DESHIFTER


def register(config: dict, metric_mode: bool = False, verbose: bool = True):
    """Co-registration function"""

    # register also pansharpened RGB if needed
    register_rgb = False
    if config["rgb_p_target"]:
        register_rgb = True

    # images need to be in same crs for registration
    if config["reprojection"]:
        if verbose:
            print(f"Perform reprojection to EPSG:{config['crs']}")
        config["pan_ref"] = reproject(config["pan_ref"], config)
        config["pan_target"] = reproject(config["pan_target"], config)
        if register_rgb:
            config["rgb_p_target"] = reproject(config["rgb_p_target"], config)

    if verbose:
        print("Read data")
    pan_ref, ref_mask, pan_ref_transform, pan_ref_crs = read(
        config["pan_ref"], config["band"], config["zone"]
    )
    pan_target, target_mask, pan_target_transform, pan_target_crs = read(
        config["pan_target"], config["band"], config["zone"]
    )
    if register_rgb:
        rgb_p_target, _, rgb_p_target_transform, rgb_p_target_crs = read(
            config["rgb_p_target"], config["band"], config["zone"]
        )

    # GeoArrays type are needed for COREG_LOCAL()
    pan_ref_geoarray = GeoArray(
        pan_ref,
        geotransform=pan_ref_transform,
        projection=pan_ref_crs,
        nodata=config["nodata"],
    )
    pan_target_geoarray = GeoArray(
        pan_target,
        geotransform=pan_target_transform,
        projection=pan_target_crs,
        nodata=config["nodata"],
    )
    if register_rgb:
        rgb_p_target_geoarray = GeoArray(
            rgb_p_target,
            geotransform=rgb_p_target_transform,
            projection=rgb_p_target_crs,
            nodata=config["nodata"],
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
        resamp_alg_deshift="nearest",
        resamp_alg_calc="nearest",
        fmt_out="GTIFF",
        CPUs=config["cpus"],
        progress=config["progress"],
        nodata=(config["nodata"], config["nodata"]),
        q=config["quiet"],
    )

    # register
    if verbose:
        print("Register...")
    coregister.correct_shifts()

    if register_rgb:
        # register pansharped rgb with same transformation computed with COREG_LOCAL()
        deshifter = DESHIFTER(
            im2shift=rgb_p_target_geoarray,
            coreg_results=coregister.coreg_info,
            align_grids=True,
            match_gsd=True,
            fmt_out="GTIFF",
            resamp_alg="nearest",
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
        registered, _, _, _ = read(
            config["pan_registered"], config["band"], config["zone"]
        )
        histogram_plot(
            pan_target[:, :, config["band"] - 1],
            registered[:, :, config["band"] - 1],
            config["out_dir"],
        )

    if not metric_mode:
        # save shift points in shapefile
        shifts_to_shp(coregister, config["out_dir"])

    if metric_mode:
        # BUG ?
        Path("None").unlink()
