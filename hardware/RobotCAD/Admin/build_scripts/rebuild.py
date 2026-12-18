"""Bring every RoamView output up to date after a design change, doing only what the change affects.

    python rebuild.py                 run everything stale, in parallel
    python rebuild.py --dry-run       list what would run and why
    python rebuild.py --only dock     a target and what it needs: dock, robot, fea, media, docs, checks,
                                      a part number (RV-306) or a step id (part:RV-306)
    python rebuild.py --skip media    leave a target out
    python rebuild.py --all           ignore what is up to date, rebuild everything
    python rebuild.py --force         overwrite CAD files that were edited by hand
    python rebuild.py --sw-jobs 3 --jobs 12

The runner starts its own hidden SolidWorks sessions and never touches one you have open; close any part
it needs to rewrite. What was built from which inputs is kept in Admin/build_state.json, logs in Admin/logs.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rvbuild.runner import Options, run  # noqa: E402

CORES = 20              # i7-14700F: 8 P + 12 E cores


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", nargs="+", metavar="TARGET")
    ap.add_argument("--skip", nargs="+", default=[], metavar="TARGET")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--sw-jobs", type=int, default=4)
    ap.add_argument("--jobs", type=int, default=None)
    a = ap.parse_args(argv)
    jobs = a.jobs if a.jobs is not None else max(1, (os.cpu_count() and min(os.cpu_count(), CORES) or CORES) - a.sw_jobs)
    return run(Options(dry_run=a.dry_run, only=a.only, skip=a.skip, all=a.all, force=a.force,
                       sw_jobs=a.sw_jobs, jobs=jobs))


if __name__ == "__main__":
    sys.exit(main())
