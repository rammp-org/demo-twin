import sys, numpy as np, mujoco as mj
m = mj.MjModel.from_xml_path(sys.argv[1]); d = mj.MjData(m)
h = m.joint("fridge_hinge"); d.qpos[h.qposadr[0]] = np.radians(float(sys.argv[2])); mj.mj_forward(m, d)
print("hinge anchor", d.xanchor[h.id].round(4), "axis", d.xaxis[h.id].round(3), "range", np.degrees(h.range).round(1))
for g in ("door_slab",):
    G = m.geom(g); print(g, "pos", d.geom_xpos[G.id].round(4), "size", G.size.round(4), "x-axis", d.geom_xmat[G.id].reshape(3,3)[:,0].round(3), "y-axis", d.geom_xmat[G.id].reshape(3,3)[:,1].round(3))
print("chair", d.xpos[m.body("chair").id].round(4), d.xquat[m.body("chair").id].round(4))
print("handle_site", d.site("handle_site").xpos.round(4))
names = [m.geom(i).name for i in range(m.ngeom) if m.geom(i).name and ("cabinet" in m.geom(i).name or "fridge" in m.geom(i).name)]
print(len(names), names[:30])
d.qpos[h.qposadr[0]] = 0; mj.mj_forward(m, d); G = m.geom("door_slab")
print("closed slab pos", d.geom_xpos[G.id].round(4), "x-axis", d.geom_xmat[G.id].reshape(3,3)[:,0].round(3))
for g in ("fridge_case_left_side", "fridge_case_right_side", "fridge_case_top", "fridge_case_back"):
    G = m.geom(g); print(g, d.geom_xpos[G.id].round(3), G.size.round(3), d.geom_xmat[G.id].reshape(3,3)[:,0].round(2))
