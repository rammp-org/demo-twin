"""Convert the recorded Robotiq knuckle angle to the twin's linked jaw pose."""
import mujoco as mj
import numpy as np

KNUCKLE = "arm_robotiq_85_left_knuckle_joint"


class Jaw:
    def __init__(self, model):
        self.model = model
        joints = [model.joint(f"2f85_{side}_{link}_joint").id
                  for side in ("left", "right")
                  for link in ("driver", "coupler", "spring_link", "follower")]
        self.qpos = model.jnt_qposadr[joints]
        fixed_qpos = np.setdiff1d(np.arange(model.nq), self.qpos)
        fixed_dof = np.setdiff1d(np.arange(model.nv), model.jnt_dofadr[joints])
        actuator = model.actuator("2f85_fingers_actuator").id
        data = mj.MjData(model)
        mj.mj_resetDataKeyframe(model, data, model.key("look").id)
        fixed_pose = data.qpos[fixed_qpos].copy()
        gravity = model.opt.gravity.copy()
        disable = model.opt.disableflags
        model.opt.gravity[:] = 0.
        model.opt.disableflags |= mj.mjtDisableBit.mjDSBL_CONTACT
        try:
            # Follow the existing linkage constraints without pinching an
            # object. A slow ramp makes a table of settled poses by joint angle.
            ramp = np.linspace(0., 255., round(3. / model.opt.timestep))
            poses = [data.qpos[self.qpos].copy()]
            for command in np.r_[ramp, np.repeat(255., 40)]:
                data.ctrl[actuator] = command
                mj.mj_step(model, data)
                poses.append(data.qpos[self.qpos].copy())
                data.qpos[fixed_qpos] = fixed_pose
                data.qvel[fixed_dof] = 0.
        finally:
            model.opt.gravity[:] = gravity
            model.opt.disableflags = disable
        poses = np.asarray(poses)
        self.angle, keep = np.unique(poses[:, 0], return_index=True)
        self.poses = poses[keep]

    def apply(self, data, value):
        data.qpos[self.qpos] = [np.interp(value, self.angle, joint) for joint in self.poses.T]
        mj.mj_forward(self.model, data)
