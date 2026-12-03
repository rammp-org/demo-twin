"""muk: write a twin case whose door, in the arm_mount frame, matches a chair look (prepush JSON 'door').
usage: make_case.py SRC_CASE OUT_CASE PREPUSH_JSON LINE_JSON [BACK_M [YAW_DEG]]  (BACK_M: the chair further back along mount -x; YAW_DEG: then turned left about the mount)"""
import sys, json, math, re, shutil, os, numpy as np, mujoco as mj
src, out, pre, line = sys.argv[1:5]; back = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0; yaw = math.radians(float(sys.argv[6])) if len(sys.argv) > 6 else 0.0
D = json.load(open(pre))["door"]; L = json.load(open(line))
th = D["open_deg"]
H, E, n = np.array(D["H"]), np.array(D["E"]), np.array(D["n"][:2]); s = -D["back"]
hinge_m = H - n * s; edge_m = E - n * s                     # back-skin hinge and free edge, mount xy
m = mj.MjModel.from_xml_path(f"{src}/kitchen.xml"); d = mj.MjData(m)
d.qpos[m.joint("fridge_hinge").qposadr[0]] = math.radians(th); mj.mj_forward(m, d)
G = m.geom("door_slab"); c = d.geom_xpos[G.id][:2]; R = d.geom_xmat[G.id].reshape(3, 3); half = G.size
hinge_w = c - half[1] * R[:2, 1] + half[0] * R[:2, 0]      # outer (handle-side) face at the hinge, world xy
dw, dm = R[:2, 1], (edge_m - hinge_m) / np.linalg.norm(edge_m - hinge_m)
phi = math.atan2(dw[1], dw[0]) - math.atan2(dm[1], dm[0])
Rz = np.array([[math.cos(phi), -math.sin(phi)], [math.sin(phi), math.cos(phi)]])
o = hinge_w - Rz @ (hinge_m + [back, 0.0])                   # mount origin, world xy (chair BACK_M further back)
z = d.xpos[m.body("chair").id][2]
os.makedirs(out, exist_ok=True)
for f in ("kitchen.json", "look.json", "mesh", "ramms"):
    p = os.path.join(out, f); os.path.lexists(p) and os.remove(p); os.symlink(os.path.realpath(os.path.join(src, f)), p)
x = open(f"{src}/kitchen.xml").read()
x = re.sub(r'<body name="chair"[^>]*>', f'<body name="chair" mocap="true" pos="{o[0]:.6f} {o[1]:.6f} {z:.6f}" quat="{math.cos((phi+yaw)/2):.9f} 0 0 {math.sin((phi+yaw)/2):.9f}">', x, count=1)
open(f"{out}/kitchen.xml", "w").write(x)
json.dump({"arm_joints_rad": L["q0"], "door_deg": {"fridge_hinge": th}}, open(f"{out}/start.json", "w"), indent=2)
print(f"door {th:.1f} deg; chair yaw {math.degrees(phi):.2f} deg at {o.round(4).tolist()} (back {back} m, turned {math.degrees(yaw):+.0f} deg); width twin {2*half[1]:.3f} vs look {np.linalg.norm(edge_m-hinge_m):.3f}")
