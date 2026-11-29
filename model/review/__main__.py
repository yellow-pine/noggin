"""python -m model.review [production|coarse] [before] (just review): the review file (model/review) at OUT."""

import argparse

from model.review import OUT, QUALITY, build

a = argparse.ArgumentParser(description="the review file (model/review)")
a.add_argument("quality", nargs="?", default="production", choices=QUALITY)
a.add_argument("before", nargs="?", default="", choices=["", "before"])
args = a.parse_args()
build(OUT, args.quality, bool(args.before))
