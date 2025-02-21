from argparse import ArgumentParser

from launch import launch

ARGS = {
    "--config": {
        "help": "path to config file",
    },
}


def main():
    """Main process function, with argument parsing."""
    parser = ArgumentParser(prog="sdgsat-registration")
    for key, kwargs in ARGS.items():
        parser.add_argument(key, **kwargs)
    args = parser.parse_args()
    launch(**vars(args))


if __name__ == "__main__":
    main()
