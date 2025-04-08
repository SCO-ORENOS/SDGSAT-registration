import subprocess
import warnings
from pathlib import Path

from arosics import COREG_LOCAL

warnings.filterwarnings(
    "ignore",
    message="Column names longer than 10 characters will be truncated when saved to ESRI Shapefile.",
)


def run_command(command: str):
    """Executes a shell command"""
    try:
        subprocess.run(
            command,
            check=True,
            shell=True,
            stderr=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")
        exit()


def shifts_to_shp(coregister: COREG_LOCAL, out_dir: str):
    """Save shifts GeoDataFrame to shapefile"""
    out_dir = Path(out_dir)
    shifts = coregister.CoRegPoints_table

    # remove unused tie points
    all_shifts = shifts[shifts["OUTLIER"] != -9999]
    all_shifts.to_file(out_dir / "all_shifts.shp")

    # remove outliers detected by validation check
    true_shifts = all_shifts[~all_shifts["OUTLIER"] == True]
    true_shifts.to_file(out_dir / "true_shifts.shp")
