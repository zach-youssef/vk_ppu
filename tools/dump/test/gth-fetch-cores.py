"""Fetches some of the game harness's pinned cores into DATA_DIR/cores, for harness-check.sh.

    <harness>/.venv/bin/python -I gth-fetch-cores.py DATA_DIR CORE...

`gth cores fetch` fetches and loads every core in the harness's cores.lock, and fails if any
one doesn't load on this machine: on an older Linux than the one a core was built on (say, a
glibc it needs), a core this check never runs. This does the same for the cores named only:
it downloads this platform's build from the lock's release unless DATA_DIR/cores already holds
it with the pinned SHA-256, and checks the hash before putting it in place. `gth dump` checks
the hash again (info.txt's pin) and loads the core.
"""

import os
import sys
import urllib.request
from pathlib import Path

from gtharness import _native, cores


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    lock = _native.CoresLock.load(cores.LOCK)
    directory = Path(sys.argv[1]) / "cores"
    directory.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[2:]:
        if name not in lock.names:
            sys.exit(f"gth-fetch-cores.py: {name} isn't in {cores.LOCK}")
        path = directory / _native.library_file(name, cores.TARGET)
        if lock.pins(name, cores.TARGET, path):
            print(f"{name}: {path} has the pinned hash")
            continue
        asset = _native.asset_name(name, cores.TARGET)
        url = f"{cores.RELEASES}/{lock.release_tag}/{asset}"
        partial = path.with_name(path.name + ".part")
        try:
            with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as out:
                while chunk := response.read(1 << 20):
                    out.write(chunk)
            lock.check_artifact(name, cores.TARGET, partial)
            os.replace(partial, path)
        finally:
            partial.unlink(missing_ok=True)
        print(f"{name}: fetched {asset} into {path}")


if __name__ == "__main__":
    main()
