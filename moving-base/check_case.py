import sys, json, math, numpy as np, mujoco as mj
case = sys.argv[1]; m = mj.MjModel.from_xml_path(f"{case}/kitchen.xml"); d = mj.MjData(m); S = json.load(open(f"{case}/start.json"))
for i, q in enumerate(S["arm_joints_rad"]): d.qpos[m.joint(f"joint_{i+1}").qposadr[0]] = q
d.qpos[m.joint("fridge_hinge").qposadr[0]] = math.radians(S["door_deg"]["fridge_hinge"]); mj.mj_forward(m, d)
mount = m.body("arm_mount").id; Rm, pm = d.xmat[mount].reshape(3, 3), d.xpos[mount]
ee = m.body("arm_end_effector_link").id; tool = Rm.T @ (d.xpos[ee] - pm)
G = m.geom("door_slab"); c, R = d.geom_xpos[G.id], d.geom_xmat[G.id].reshape(3, 3)
gap = (d.xpos[ee] - c) @ R[:, 0] - G.size[0]
print("ee in mount", tool.round(3), "| gap to door outer face %.3f m, along door from centre %.3f" % (gap, (d.xpos[ee] - c) @ R[:, 1]))
print("contacts:", [(m.geom(k.geom[0]).name or m.body(m.geom_bodyid[k.geom[0]]).name, m.geom(k.geom[1]).name or m.body(m.geom_bodyid[k.geom[1]]).name, round(k.dist, 3)) for k in d.contact[:d.ncon]][:12])
