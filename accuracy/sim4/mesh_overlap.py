"""Check whether the visual gripper triangles also enter the bay boxes."""
import argparse
from pathlib import Path
import sys

import mujoco as mj
import numpy as np
import trimesh

ENV = Path(__file__).resolve().parents[2] / "env"
sys.path.insert(0, str(ENV))
from replay_contacts import ARM_JOINTS, Jaw


def depth_in_box(model, data, geom, box):
    mesh_id = model.geom_dataid[geom]
    start, count = model.mesh_vertadr[mesh_id], model.mesh_vertnum[mesh_id]
    vertices = model.mesh_vert[start:start + count]
    start, count = model.mesh_faceadr[mesh_id], model.mesh_facenum[mesh_id]
    faces = model.mesh_face[start:start + count]
    vertices = vertices @ data.geom_xmat[geom].reshape(3, 3).T + data.geom_xpos[geom]
    box_rotation = data.geom_xmat[box].reshape(3, 3)
    vertices = (vertices - data.geom_xpos[box]) @ box_rotation
    dims = model.geom_size[box]
    for axis, extent in zip(np.eye(3), dims, strict=True):
        for normal in (axis, -axis):
            vertices, faces, _ = trimesh.intersections.slice_faces_plane(vertices, faces, normal, -extent * normal)
            if not len(faces):
                return None
    # Centroids catch clipped triangles whose vertices all land on a box face.
    samples = np.concatenate([vertices[np.unique(faces)], vertices[faces].mean(axis=1)])
    return float((dims - abs(samples)).min(axis=1).max() * 1000)


def compare(model_path, archive, box_name, times, bodies):
    model = mj.MjModel.from_xml_path(str(model_path))
    data = mj.MjData(model)
    jaw = Jaw(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    joints = [model.joint(name).qposadr[0] for name in ARM_JOINTS]
    box = model.geom(box_name).id
    ids = {model.body(body).id for body in bodies}
    visual = [i for i, body in enumerate(model.geom_bodyid)
              if body in ids and model.geom_group[i] == 4 and model.geom_type[i] == mj.mjtGeom.mjGEOM_MESH]
    with np.load(archive) as arm:
        for time in times:
            i = np.abs(arm["t"] - time).argmin()
            data.qpos[joints] = arm["joints"][i]
            jaw.apply(data, arm["gripper"][i])
            result = {model.body(model.geom_bodyid[g]).name: depth_in_box(model, data, g, box)
                      for g in visual}
            print(f'{arm["t"][i]:.3f} s', result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("box")
    parser.add_argument("--times", type=float, nargs="+", required=True)
    parser.add_argument("--bodies", nargs="+", required=True)
    args = parser.parse_args()
    compare(args.model, args.archive, args.box, args.times, args.bodies)
