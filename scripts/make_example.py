"""The last three days of January 2013, without player names."""
import csv, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from study import R, month  # noqa: E402
from fairmatch.log import FIELDS  # noqa: E402
out = R / "src/fairmatch/example"; out.mkdir(exist_ok=True)
with open(out / "matches.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(FIELDS)
    for t, pool, a, b, p in month("2013-01"):
        if 1359417600 <= t < 1359676800 and pool != "correspondence": w.writerow([int(t), pool, int(a), int(b), f"{p:g}"])
