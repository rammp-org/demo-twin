"""Align the node's relative-time arm log to bag TF in the same tool frame."""
import numpy as np
from scipy.optimize import minimize_scalar

from read_bag import frame_pose, stamp, transform


def align_arm_log(bag, time_s, xyz):
    """Return the arm log start in epoch seconds after matching its tool path."""
    start = bag.start_time / 1e9
    if len(time_s) < 5 or np.max(np.ptp(xyz, axis=0)) < .01:
        return start
    edges = {}
    connections = [c for c in bag.connections if c.topic in ("/tf", "/tf_static")]
    if not connections:
        return start
    for conn, _, raw in bag.messages(connections=connections):
        for edge in bag.deserialize(raw, conn.msgtype).transforms:
            child = edge.child_frame_id
            if child.startswith("arm_"):
                visits = edges.setdefault(child, {})
                visits[stamp(edge.header)] = edge.header.frame_id, conn.topic == "/tf_static", transform(edge.transform)
    graph = {}
    for child, transforms in edges.items():
        stamps = sorted(transforms)
        parent, static, _ = transforms[stamps[0]]
        graph[child] = parent, static, stamps, [transforms[t][2] for t in stamps]
    if "arm_bracelet_link" not in graph:
        return start
    sample_times = graph["arm_bracelet_link"][2]
    samples = []
    for ns in sample_times[::max(1, len(sample_times) // 250)]:
        if start + time_s[0] + 1 > ns or ns > start + time_s[-1] - 1:
            continue
        try:
            pose = frame_pose(graph, "arm_tool_frame", "arm_mount", ns)
        except (KeyError, ValueError):
            continue
        samples.append((ns - start, *pose[:3, 3]))
    if len(samples) < 10:
        return start
    matched = np.asarray(samples)
    time_tf, xyz_tf = matched[:, 0], matched[:, 1:].T
    if np.max(np.ptp(xyz_tf, axis=1)) < .01:
        return start

    def error(shift):
        xyz_log = np.array([np.interp(time_tf - shift, time_s, coordinate) for coordinate in xyz.T])
        return np.mean(np.sum((xyz_log - xyz_tf) ** 2, axis=0))

    fit = minimize_scalar(error, bounds=(-1., 1.), method="bounded", options={"xatol": .001})
    if not fit.success or abs(fit.x) > .95 or fit.fun >= error(0.):
        return start
    print(f"Node arm log alignment: {1000*fit.x:+.0f} ms (tool RMS {1000*np.sqrt(fit.fun):.1f} mm)")
    return start + fit.x
