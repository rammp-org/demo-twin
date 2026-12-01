"""Private shared RGB-D transport between host MuJoCo and Humble container."""
import struct

FRAME_HEADER = struct.Struct("<QQdII9d")
CAMERAS = (("wrist", 10), ("scene", 15))
