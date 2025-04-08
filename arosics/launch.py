import time
from pathlib import Path

import yaml
from register import register


def display_infos(config):
    """Display infos about registration process"""

    print(
        f'Perform AROSICS registration with reference {Path(config['pan_ref']).name} for:'
    )
    for img in config["pan_targets"]:
        print(Path(img).name)


def launch(config: dict):
    """Launch process"""
    t0 = time.time()

    with open(config, "r") as f:
        config = yaml.safe_load(f)

    display_infos(config)

    out_dir = Path(config["out_dir"])

    for i, pan_target in enumerate(config["pan_targets"]):
        print(f"\nRegister {Path(pan_target).name}...")

        config["pan_target"] = pan_target

        # handle case were there is no rgb targets
        if config['rgb_targets']:
            config['rgb_target'] = config['rgb_targets'][i]
        else:
            config['rgb_target'] = None

        config["out_dir"] = out_dir / Path(config["pan_target"]).parent.parent.name

        config["pan_registered"] = (
            Path(config["out_dir"])
            / f"{Path(config['pan_target']).stem}_REGISTERED.tif"
        )

        if config["rgb_target"]:
            config["rgb_registered"] = (
                Path(config["out_dir"])
                / f"{Path(config['rgb_target']).stem}_REGISTERED.tif"
            )

        # perform registration
        register(config)

        if config["metrics"]:
            # re-do registration to get shift metrics after image has been registered
            config["pan_target"] = config["pan_registered"]
            config["pan_registered"], config["rgb_target"] = None, None

            register(config, metric_mode=True, verbose=False)

    print(f"Finish in {time.time() - t0}s")
