"""Plot archived and twin closure at the same stages of each Hook Open."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


RUNS = (105, 118, 122, 123, 126, 127, 129)


def closure_trace(run):
    record = json.loads((run / "run.json").read_text())
    commands = [event for event in record["events"] if event["kind"] == "gripper"]
    pinch = commands[0]["t"]
    end = record["events"][-1]["t"]
    with np.load(run / "arm.npz") as archive:
        time = archive["t"]
        closure = archive["gripper"]
        release = next((command["t"] for command in commands if command["cmd"] == 0), None)
        if release is not None:
            # The jaw event is recorded after the command returns. Find the
            # opening motion near that event and retain the preceding samples.
            near_release = (time > max(pinch, release - 1.5)) & (time <= release)
            drop = np.flatnonzero(near_release & (closure < commands[-2]["measured"] - .075))
            end = time[drop[0]] if drop.size else release
        selected = (time >= pinch - .55) & (time <= end)
        return time[selected] - pinch, closure[selected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chair_cases", type=Path, help="Numbered chair input folders containing run.json and arm.npz")
    parser.add_argument("collected", type=Path, help="Trial directories named RUN-MODEL")
    parser.add_argument("trial", help="Model suffix used in the trial directories")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fig, axes = plt.subplots(2, 4, figsize=(12.5, 6.4), sharey=True)
    palette = (("Chair", "#242634"), ("Original twin", "#a75429"), ("Updated trial", "#116c85"))
    for run, ax in zip(RUNS, axes.flat):
        ax.set_title(f"Run {run}", loc="left", fontsize=11, fontweight="bold")
        samples = [args.chair_cases / str(run)]
        samples += [next((args.collected / f"{run}-{model}").glob("data/runs/*_open"))
                    for model in ("stock", args.trial)]
        for path, (label, color) in zip(samples, palette, strict=True):
            t, closure = closure_trace(path)
            ax.plot(t, closure, label=label, color=color, linewidth=1.65)
        ax.axvline(0., color="#9da1a8", linewidth=.8)
        ax.set_ylim(.61, 1.02)
        ax.grid(axis="y", color="#dfe2e6", linewidth=.65)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=9)
    legend = axes[-1, -1]
    legend.axis("off")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    legend.legend(handles, labels, loc="upper left", frameon=False, fontsize=11)
    fig.suptitle("Hook Open jaw closure", x=.075, ha="left", fontsize=17, fontweight="bold")
    fig.supxlabel("Seconds from first pinch confirmation", fontsize=10)
    fig.supylabel("Reported closure fraction", fontsize=10)
    fig.subplots_adjust(left=.075, right=.975, top=.87, bottom=.12, hspace=.35, wspace=.27)
    fig.savefig(args.output, dpi=175, facecolor="white")


if __name__ == "__main__":
    main()
