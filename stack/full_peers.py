#!/usr/bin/env python3
"""Launch native planner, SAM3 and orchestrator peers inside the isolated DDS namespace."""
import argparse
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import time


def native_architecture(image):
    return subprocess.run(
        ["docker", "image", "inspect", "--format", "{{.Architecture}}", image],
        text=True, capture_output=True
    ).stdout.strip()


def peer_commands(args):
    selected = json.loads((args.run / "selected-peers.json").read_text())
    native = {"x86_64": "amd64", "aarch64": "arm64"}[platform.machine()]
    for peer, node in (("planner", "rammp_curobo"), ("sam3", "sam3"), ("orchestrator", "rammp_orchestrator")):
        if args.only and peer not in args.only:
            continue
        if (args.remote == "local" and peer != "orchestrator") or (args.remote == "gpu" and peer == "orchestrator"):
            continue
        config = selected[peer]
        variable = f"WS13_{peer.upper()}"
        image = os.environ.get(f"{variable}_IMAGE", config["image"])
        if native_architecture(image) != native:
            raise RuntimeError(f"{image} is unavailable locally for {native}; set {variable}_IMAGE to a compatible build")
        command = json.loads(os.environ.get(f"{variable}_COMMAND", "null")) or config.get("command")
        if not command:
            command = json.loads(subprocess.check_output(
                ["docker", "image", "inspect", "--format", "{{json .Config.Cmd}}", image], text=True
            ))
        if not command:
            raise RuntimeError(f"No command for {peer}; set {variable}_COMMAND to a JSON argv array")
        if not isinstance(command, list) or not all(isinstance(arg, str) for arg in command):
            raise ValueError(f"{variable}_COMMAND must be a JSON argv array")
        cpu_set = ",".join(map(str, sorted(os.sched_getaffinity(0))))
        cmd = [
            "docker", "run", "--rm", "--pull", "never", "--name", f"{args.name}-{peer}",
            "--cpuset-cpus", cpu_set, "--cpus", "1", "--memory", "4g", "--user", f"{os.getuid()}:{os.getgid()}",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "-e", "ROS_DOMAIN_ID=46", "-e", "RMW_IMPLEMENTATION=rmw_fastrtps_cpp",
            "-e", "HOME=/run-ws13", "-e", "ROS_LOG_DIR=/run-ws13/ros",
            "-e", f"XDG_CACHE_HOME=/run-ws13/{peer}-cache",
            "-v", f"{args.run}:/run-ws13",
            "-v", f"{args.stage}/deployment/config/robots/gen_1_5:/config/robot:ro",
        ]
        if args.remote:
            cmd.extend(("--network", "host", "-e", "ROS_LOCALHOST_ONLY=0",
                        "-e", "FASTRTPS_DEFAULT_PROFILES_FILE=/run-ws13/fastdds.xml"))
            if args.shared_worlds:
                cmd.extend(("-v", f"{args.shared_worlds}:/run-ws13/worlds"))
        else:
            cmd.extend(("--network", f"container:{args.name}", "--ipc", f"container:{args.name}",
                        "-e", "ROS_LOCALHOST_ONLY=1"))
        if peer in ("planner", "sam3"):
            cmd.extend(("--gpus", "all"))
        if peer == "sam3":
            # Mapping the runtime's engine cache into the run keeps the installed image immutable.
            cmd.extend(("-v", f"{args.run}/sam3-cache:/cache/engines"))
        yield peer, cmd + [image, *command, "--ros-args", "--params-file", f"/run-ws13/{node}.yaml"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("run", type=Path)
    parser.add_argument("stage", type=Path)
    parser.add_argument("--only", nargs="+", choices=("planner", "sam3", "orchestrator"))
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--remote", choices=("local", "gpu"))
    parser.add_argument("--shared-worlds", type=Path)
    args = parser.parse_args()
    runs_remote_planner = args.remote == "gpu" and (not args.only or "planner" in args.only)
    if (runs_remote_planner and args.shared_worlds is None
            or args.shared_worlds is not None and not args.shared_worlds.is_dir()):
        parser.error("--remote needs --shared-worlds on the shared filesystem")
    if args.remote and not (args.run / "fastdds.xml").is_file():
        parser.error("Generate the run's fastdds.xml with dds_profile.py")
    commands = list(peer_commands(args))
    if args.check:
        return
    if args.remote != "gpu":
        wait_for_graph(args.name)
    try:
        run_peers(args, commands)
    finally:
        for peer, _ in commands:
            subprocess.run(["docker", "stop", "-t", "2", f"{args.name}-{peer}"], capture_output=True)


def wait_for_graph(name):
    for _ in range(200):
        running = subprocess.run(["docker", "inspect", "--format", "{{.State.Running}}", name],
                                 text=True, capture_output=True).stdout.strip()
        if running == "true":
            return
        time.sleep(.1)
    raise RuntimeError(f"Graph container {name} did not start")


def run_peers(args, commands):
    procs = {}
    for peer, command in commands:
        (args.run / f"{peer}-cache").mkdir(exist_ok=True)
        with (args.run / f"{peer}.log").open("w") as log:
            procs[peer] = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    while True:
        for peer, proc in procs.items():
            status = proc.poll()
            if status is not None:
                raise RuntimeError(f"{peer} container exited {status}; see {args.run / (peer + '.log')}")
        time.sleep(.2)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: exit(143))
    main()
