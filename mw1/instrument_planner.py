"""Name the limiting box on rejected blend states in a scratch planner core."""

import argparse
from pathlib import Path
import shutil


CHECK = """        feasible = self._feasible(p)
        if not feasible.all():
            problems.append("""
TRACE = """        feasible = self._feasible(p)
        if not feasible.all():
            # Report diagnostics without changing acceptance or the returned action.
            try:
                bad = np.flatnonzero(~feasible)
                limits = self.joint_limits()["position"]
                reports = []
                for index in bad:
                    q = p[index]
                    margin = np.degrees(np.minimum(q - limits[0], limits[1] - q))
                    reports.append({
                        "state": int(index), "states": len(p),
                        "joint": int(np.argmin(margin)) + 1,
                        "margin_deg": round(float(min(margin)), 3),
                        "joint_rad": q.tolist(),
                        "boxes": [(str(name), str(layer), round(float(depth) * 1000, 3))
                                  for name, layer, depth in self._colliding_boxes(q)],
                    })
                print("MW1 blend infeasible", reports, flush=True)
            except Exception as exc:
                print("MW1 blend attribution unavailable", repr(exc), flush=True)
            problems.append("""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_core", type=Path)
    parser.add_argument("scratch_core", type=Path)
    args = parser.parse_args()
    original = args.source_core / "rammp_curobo/planner.py"
    text = original.read_text()
    if text.count(CHECK) != 1:
        raise SystemExit("unsupported planner version")
    shutil.copytree(args.source_core, args.scratch_core, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    (args.scratch_core / original.relative_to(args.source_core)).write_text(text.replace(CHECK, TRACE))
