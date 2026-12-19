"""r3 (P0): run the test suite with the network guard and without bytecode files.

usage: python run_tests.py [unittest arguments]     (default: discover -q)

The guard (netguard/sitecustomize.py) makes every network call raise "network disabled", the
proxy variables point at a closed local port, and no __pycache__ folder is written, so a release
built afterwards from the same folder holds no .pyc file."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLOSED = "http://127.0.0.1:9"


def environment(base=None):
    env = dict(os.environ if base is None else base)
    env["PYTHONPATH"] = str(ROOT/"netguard")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy", "ALL_PROXY", "all_proxy"):
        env[name] = CLOSED
    env["NO_PROXY"] = env["no_proxy"] = ""
    return env


def main(argv):
    args = argv or ["discover", "-q"]
    return subprocess.call([sys.executable, "-B", "-m", "unittest", *args], cwd=ROOT, env=environment())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
