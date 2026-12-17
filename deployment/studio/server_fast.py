"""Local Studio with exact partial selection. The original server stays runnable."""

import argparse
import os

from deployment.studio.model import Studio
from deployment.studio.selection import Balanced
from deployment.studio.server import Server


def editor():
    studio = Studio()
    studio.base.warm = Balanced(studio.base.warm)
    return studio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8506)
    args = parser.parse_args()
    os.umask(0o077)
    with Server(editor(), args.port) as server:
        print("Studio · exact selection · http://" + server.host + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
