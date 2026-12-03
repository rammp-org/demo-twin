"""SIM2 contact plant under the existing MON5 cyclic-device protocol."""
import json
import math

import mmap
import struct
import time

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

import physics_device as base

CyclicDevice = base.Device

# STUNE1 moving base. base.bin: command vx, vy, wz (base_link) and its Unix time, written by ros_peers;
# odom x, y, yaw, vx, vy, wz (base_link) and plant time, written here.
BASE_CMD = struct.Struct("<4d")
BASE_ODOM = struct.Struct("<7d")  # at offset BASE_CMD.size
BASE_T_MOUNT = (0.6017, 0.2817, 0.502)  # base_link -> arm_mount, no rotation (chair deployment)
BASE_TAU_S = 0.25  # first-order lag of the base velocity
BASE_STALE_S = 0.3


def planar(x, y, yaw, z=0.):
    m = np.eye(4)
    m[:2, :2] = [[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]]
    m[:3, 3] = x, y, z
    return m


def seal_torque(angle_deg, peak_nm, peak_deg, zero_deg):
    if angle_deg <= 0. or angle_deg >= zero_deg:
        return 0.
    if angle_deg <= peak_deg:
        return peak_nm * angle_deg / peak_deg
    return peak_nm * (zero_deg - angle_deg) / (zero_deg - peak_deg)


class Device(CyclicDevice):
    def __init__(self, arm, episode, controls):
        super().__init__(arm, episode, controls)
        chair = self.model.body("chair")
        self.chair_mocap = chair.mocapid[0]
        mount = np.eye(4)
        mount[:3, 3] = BASE_T_MOUNT
        start = np.eye(4)
        start[:3, :3] = Rotation.from_quat(np.roll(chair.quat, -1)).as_matrix()
        start[:3, 3] = chair.pos
        self.world_T_odom = start @ np.linalg.inv(mount)
        self.base_T_mount = mount
        self.base_pose = np.zeros(3)
        self.base_twist = np.zeros(3)
        with (controls / "base.bin").open("w+b") as file:
            file.truncate(BASE_CMD.size + BASE_ODOM.size)
            self.base_file = mmap.mmap(file.fileno(), BASE_CMD.size + BASE_ODOM.size)
        self.contact_n = np.zeros((len(self.trace), 3), dtype=np.float32)
        self.pad_normal_n = np.zeros(len(self.trace), dtype=np.float32)
        self.hand = set(self.hand_geoms)
        self.door = set(self.door_geoms)
        self.pads = {self.model.geom(f"2f85_{side}_pad{i}").id
                     for side in ("left", "right") for i in (1, 2)}
        self.wrench = np.zeros(6)
        origin = self.data.xanchor[self.model.joint("fridge_hinge").id]
        radial = self.data.site("handle_site").xpos - origin
        self.closed_radial_yaw = math.atan2(radial[1], radial[0]) + self.data.qpos[self.hinge_qpos]

        annotation = mj.mj_name2id(self.model, mj.mjtObj.mjOBJ_TEXT, "close2_fault")
        self.close2_fault = None
        if annotation >= 0:
            address = self.model.text_adr[annotation]
            self.close2_fault = self.model.text_data[address:].split(b"\0", 1)[0].decode()
        self.close2_fault_applied = False

        calibration = episode.get("replay1")
        if calibration:
            self.seal = self.spring = 0.
            self.model.dof_frictionloss[self.hinge_dof] = calibration["coulomb_nm"]
            self.model.dof_damping[self.hinge_dof] = 0.
            handle = {i for i in self.door if self.model.geom(i).name.startswith("handle_")}
            # MuJoCo uses the higher-priority surface's friction, or the
            # componentwise maximum if the two priorities match.
            for index in self.pads | handle:
                self.model.geom_friction[index, 0] = episode["pad_mu"]

            peak, at, zero = (calibration[key] for key in ("seal_peak_nm", "seal_peak_deg", "seal_zero_deg"))
            if self.close2_fault in ("seal-0.5", "seal-1.5"):
                peak *= float(self.close2_fault.split("-")[1])
            elif self.close2_fault == "capture-2":
                at, zero = at * 2. / zero, 2.
            elif self.close2_fault == "friction-1.5":
                self.model.dof_frictionloss[self.hinge_dof] *= 1.5
            elif self.close2_fault == "friction-0.5":  # SCLOSE2
                self.model.dof_frictionloss[self.hinge_dof] *= 0.5
            elif (self.close2_fault or "").startswith("armfric-"):  # SCLOSE2: Coulomb friction on the arm joints
                big, wrist = (float(v) for v in self.close2_fault.split("-")[1:3])
                for k in range(1, 8):
                    self.model.dof_frictionloss[self.model.joint(f"joint_{k}").dofadr[0]] = big if k <= 4 else wrist
                print(f"SCLOSE2 arm joint friction {big} / {wrist} N m", flush=True)


            def passive(_model, data):
                angle = math.degrees(data.qpos[self.hinge_qpos])
                data.qfrc_passive[self.hinge_dof] -= seal_torque(angle, peak, at, zero)

            mj.set_mjcb_passive(passive)
            print(f"REPLAY1 plant {episode['replay1_speed']:.1f}×: {peak:.2f} N m at {at:.2f}°, "
                  f"zero at {zero:.2f}°, Coulomb {self.model.dof_frictionloss[self.hinge_dof]:.2f} N m, "
                  f"pad/handle μ={episode['pad_mu']:.2f}", flush=True)

    def inject_close2_fault(self):
        # SCLOSE2: the door moved by +-15 deg after the streaming close planned (between the look and the push)
        if (not self.close2_fault_applied and self.close2_fault in ("moved+15", "moved-15") and self.frame % 10 == 0):
            try:
                log = (self.controls / "fridge.log").read_text()
            except OSError:
                return
            if "streaming close: line path" not in log and "streaming close: arc path" not in log:
                return
            delta = 15. if self.close2_fault == "moved+15" else -15.
            self.data.qpos[self.hinge_qpos] += math.radians(delta)
            self.data.qvel[self.hinge_dof] = 0.
            self.close2_fault_applied = True
            print(f"SCLOSE2 injected {self.close2_fault} at plant time {self.data.time:.3f} s", flush=True)
            return
        if self.close2_fault_applied or self.frame % 10 or self.close2_fault not in ("rebound", "occluder", "occluder-home"):
            return
        state = self.controls / "data" / "door-close-interrupted.json"
        try:
            phase = json.loads(state.read_text()).get("phase")
        except (OSError, ValueError):
            return
        if phase != 4:
            return
        if self.close2_fault == "occluder-home":
            try:
                log = (self.controls / "fridge.log").read_text()
            except OSError:
                return
            if "back to the starting joints: done" not in log:
                return
        if self.close2_fault == "rebound":
            self.data.qpos[self.hinge_qpos] = math.radians(5.)
            self.data.qvel[self.hinge_dof] = 0.
        elif self.close2_fault in ("occluder", "occluder-home"):
            free = self.model.joint("close2_occluder_free")
            qadr, vadr = free.qposadr[0], free.dofadr[0]
            slab = self.model.geom("door_slab")
            normal = self.data.geom_xmat[slab.id].reshape(3, 3)[:, 0]
            centre = self.data.geom_xpos[slab.id] + normal * (slab.size[0] + .038)
            self.data.qpos[qadr:qadr+3] = centre
            self.data.qpos[qadr+3:qadr+7] = self.data.xquat[slab.bodyid[0]]
            self.data.qvel[vadr:vadr+6] = 0.
        self.close2_fault_applied = True
        print(f"CLOSE2 injected {self.close2_fault} at plant time {self.data.time:.3f} s", flush=True)

    def base_step(self):
        values = BASE_CMD.unpack_from(self.base_file)
        target = np.array(values[:3]) if time.time() - values[3] < BASE_STALE_S else np.zeros(3)
        self.base_twist += (target - self.base_twist) * base.DT / BASE_TAU_S
        x, y, yaw = self.base_pose
        vx, vy, wz = self.base_twist
        self.base_pose += base.DT * np.array([vx * math.cos(yaw) - vy * math.sin(yaw),
                                              vx * math.sin(yaw) + vy * math.cos(yaw), wz])
        world_T_mount = self.world_T_odom @ planar(*self.base_pose) @ self.base_T_mount
        self.data.mocap_pos[self.chair_mocap] = world_T_mount[:3, 3]
        self.data.mocap_quat[self.chair_mocap] = np.roll(Rotation.from_matrix(world_T_mount[:3, :3]).as_quat(), 1)
        BASE_ODOM.pack_into(self.base_file, BASE_CMD.size, *self.base_pose, *self.base_twist, self.data.time)

    def step(self, modes, position, velocity, drive, grip):
        index = self.frame
        self.base_step()
        self.inject_close2_fault()
        super().step(modes, position, velocity, drive, grip)
        if index >= len(self.contact_n):
            return
        fx, fy, fz = 0., 0., 0.
        normal = 0.
        for number, contact in enumerate(self.data.contact):
            a, b = contact.geom
            if a in self.hand and b in self.door:
                sign = 1.
            elif b in self.hand and a in self.door:
                sign = -1.
            else:
                continue
            mj.mj_contactForce(self.model, self.data, number, self.wrench)
            x, y, z = contact.frame.reshape(3, 3).T @ self.wrench[:3]
            fx += sign * x
            fy += sign * y
            fz += sign * z
            if a in self.pads or b in self.pads:
                normal += self.wrench[0]
        yaw = self.closed_radial_yaw - self.data.qpos[self.hinge_qpos]
        c, s = math.cos(yaw), math.sin(yaw)
        self.contact_n[index] = (fx * s - fy * c, fx * c + fy * s, fz)
        self.pad_normal_n[index] = normal

    def summary(self):
        n = min(self.frame, len(self.contact_n))
        np.savez(self.controls / "hand.npz", contact_n=self.contact_n[:n],
                 pad_normal_sum_n=self.pad_normal_n[:n],
                 columns=["opening_n", "radial_away_n", "up_n"])
        return super().summary()


if __name__ == "__main__":
    base.Device = Device
    base.main()
