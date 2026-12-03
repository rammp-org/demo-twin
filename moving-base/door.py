import struct, sys
with open(sys.argv[1], "rb") as f:
    seq, _, t, door = struct.unpack("<QQdd", f.read(32))
with open(sys.argv[1].replace("state.bin", "base.bin"), "rb") as f:
    b = struct.unpack("<11d", f.read(88))
print(f"plant door {door:.2f} deg at plant t {t:.1f} s; base odom x {b[4]:+.3f} y {b[5]:+.3f} yaw {b[6]*57.2958:+.2f} deg")
