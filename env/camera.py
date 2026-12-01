"""Headless RGB-D from the current MuJoCo state, at recorded camera intrinsics."""
import os

os.environ.setdefault("MUJOCO_GL", "egl")
os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")

import mujoco as mj
import numpy as np


class Cameras:
    """Keep one renderer per resolution. RGB is uint8 and optical z is uint16 mm."""

    def __init__(self, model, profile):
        self.model = model
        self.profile = profile
        self.renderers = {}
        self.options = mj.MjvOption()
        self.options.geomgroup[4] = 1  # render the mounted arm and chair
        self.options.geomgroup[3] = 0  # collision shapes
        self.options.sitegroup[:] = 0

    def renderer(self, size):
        size = tuple(size)
        if size not in self.renderers:
            width, height = size
            self.renderers[size] = mj.Renderer(self.model, height=height, width=width)
        return self.renderers[size]

    def frame(self, data, name):
        spec = self.profile["cameras"][name]
        renderer = self.renderer(spec["size"])
        renderer.update_scene(data, camera=f"{name}_camera", scene_option=self.options)
        rgb = renderer.render()
        renderer.enable_depth_rendering()
        try:
            meters = renderer.render()
        finally:
            renderer.disable_depth_rendering()
        return rgb, np.rint(1e3 * meters).clip(0, 65535).astype(np.uint16)

    def close(self):
        for renderer in self.renderers.values():
            renderer.close()
        self.renderers.clear()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
