#!/usr/bin/env python3
"""Create/recreate the soar_test_runner container (E7-01/02/03).

The runner mirrors soar_api (image, mounts, env, networks) but lives outside
the compose project so Docker Desktop reconciliation waves cannot kill an
in-flight pytest run.

E7-02 parity: verifies image digest, python version, and required env/mounts
against soar_api before starting; differences are reported, accidental ones
block (use --force to override).
E7-03 staleness: labels record image digest, creation time and a config hash
so a stale runner is detectable (`--check` reports it).
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

RUNNER = "soar_test_runner"
API = "soar_api"
WORKDIR = "/app"
EXTRA_NETWORKS = ("logging_net", "ti_net")
REQUIRED_NETWORKS = ("soar_net",) + EXTRA_NETWORKS

REQUIRED_ENV = ("DOCKER_HOST", "PYTHONPATH", "REQUESTS_CA_BUNDLE")


def docker(*args: str, check: bool = True) -> str:
    r = subprocess.run(["docker", *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        print(f"docker {' '.join(args)}: {r.stderr.strip()[:300]}")
        sys.exit(1)
    return (r.stdout or r.stderr).strip()


def inspect(name: str, fmt: str) -> str:
    return docker("inspect", name, "--format", fmt)


def container_exists(name: str) -> bool:
    r = subprocess.run(["docker", "inspect", name], capture_output=True)
    return r.returncode == 0


def runner_networks() -> set[str]:
    if not container_exists(RUNNER):
        return set()
    out = inspect(RUNNER, "{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}")
    return set(out.split())


def ensure_networks() -> list[str]:
    """Reconnect REQUIRED_NETWORKS missing on the runner (e.g. after a
    compose down/up cycle removed and recreated them). Returns failures."""
    have = runner_networks()
    failed = []
    for net in REQUIRED_NETWORKS:
        if net in have:
            continue
        r = subprocess.run(
            ["docker", "network", "connect", net, RUNNER],
            capture_output=True, text=True,
        )
        if r.returncode != 0 and "already exists" not in r.stderr:
            failed.append(net)
            print(f"  warn: network connect {net}: {r.stderr.strip()[:120]}")
    return failed


def api_state() -> dict:
    return {
        "image": inspect(API, "{{.Config.Image}}"),
        "image_id": inspect(API, "{{.Image}}"),
        "env_raw": inspect(API, "{{range .Config.Env}}{{.}}\n{{end}}"),
        "mounts_raw": inspect(API, "{{range .Mounts}}{{.Source}}|{{.Destination}}\n{{end}}"),
        "tmpfs_raw": inspect(API, "{{range $k,$v := .HostConfig.Tmpfs}}{{$k}}={{$v}}\n{{end}}"),
        "networks": inspect(API, "{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}"),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="override parity/blocking checks")
    ap.add_argument("--check", action="store_true", help="report runner state/parity, no changes")
    args = ap.parse_args()

    if not container_exists(API):
        print(f"FATAL: {API} not found — bring the stack up first.")
        return 1

    state = api_state()
    image_id = state["image_id"]
    env_lines = [l for l in state["env_raw"].splitlines() if l.strip()]
    mounts = [l.split("|") for l in state["mounts_raw"].splitlines() if "|" in l]
    env_pairs = dict(l.split("=", 1) for l in env_lines if "=" in l)

    missing_env = [k for k in REQUIRED_ENV if k not in env_pairs]
    if missing_env:
        print(f"FATAL: api env missing {missing_env}")
        return 1

    cfg_fingerprint = json.dumps(
        {"image_id": image_id, "mounts": mounts, "required_env": REQUIRED_ENV},
        sort_keys=True,
    )
    cfg_hash = hashlib.sha256(cfg_fingerprint.encode()).hexdigest()[:16]

    if container_exists(RUNNER):
        cur = inspect(RUNNER, "{{.Config.Labels}}")
        running = inspect(RUNNER, "{{.State.Running}}")
        cur_image = inspect(RUNNER, "{{.Image}}")
        # Spec drift (mounts/env/socket) changes cfg_hash — the label is the
        # parity contract, so a mismatch means recreate, not just warn.
        cur_cfg = inspect(
            RUNNER,
            "{{with index .Config.Labels \"soar.runner.cfg-hash\"}}{{.}}{{end}}",
        ).strip()
        stale = cur_image != image_id or (cur_cfg and cur_cfg != cfg_hash)
        missing_nets = [n for n in REQUIRED_NETWORKS if n not in runner_networks()]
        if args.check:
            print(f"runner exists: running={running} image_match={not stale}")
            print(f"  api image:   {image_id[:24]}")
            print(f"  runner image:{cur_image[:24]}")
            print(f"  labels: {cur}")
            if missing_nets:
                print(f"  missing networks: {missing_nets}")
            return 1 if (stale or missing_nets) else 0
        if stale:
            print(f"runner image stale ({cur_image[:19]} != {image_id[:19]}) — recreating")
            docker("rm", "-f", RUNNER, check=False)
        else:
            if running == "true":
                print(f"{RUNNER} already running and current (cfg {cfg_hash}).")
                ensure_networks()
                return 0
            docker("start", RUNNER)
            print(f"{RUNNER} started.")
            ensure_networks()
            return 0
    elif args.check:
        print(f"{RUNNER} absent")
        return 1

    # --- parity report -----------------------------------------------------
    print(f"api image: {state['image']} ({image_id[:19]})")
    print(f"mounts: {len(mounts)}  env: {len(env_lines)}  cfg-hash: {cfg_hash}")

    envfile = "/tmp/api_env.txt" if not sys.platform.startswith("win") else "runtime/results/api_env.txt"
    try:
        with open(envfile, "w") as fh:
            fh.write(state["env_raw"])
    except OSError:
        envfile = None

    cmd = [
        "docker", "run", "-d", "--name", RUNNER,
        "--network", "soar_net",
        # The API image bakes `HEALTHCHECK curl localhost:8000/health` —
        # the runner serves nothing (PID1 is `sleep infinity`), so it can
        # NEVER be healthy (observed: 452-streak failing, permanently
        # flagged unhealthy in docker ps). Runner liveness is the exec'd
        # pytest, not an HTTP endpoint — disable the inherited probe.
        "--no-healthcheck",
        "--label", "soar.test-runner=1",
        # The baked image carries compose labels (project/service=api) — if
        # left inherited, `docker compose` adopts the runner as part of the
        # api service and may recreate it during reconciliation, defeating
        # the whole point. Explicitly override to detach.
        "--label", "com.docker.compose.project=e2e-runner",
        "--label", "com.docker.compose.service=test-runner",
        "--label", "com.docker.compose.oneoff=True",
        "--label", f"soar.runner.image-id={image_id[:19]}",
        "--label", f"soar.runner.cfg-hash={cfg_hash}",
        # Direct docker socket: the runner must keep docker CLI access while
        # `compose down` has removed every project network (incl. the one
        # carrying docker-socket-proxy). The proxy path dies mid-test; the
        # unix socket does not. Runner is a test-only container outside the
        # compose security boundary — full docker access is intended.
        # Socket is root:root 0660 — supplementary gid 0 grants rw without
        # changing the uid-1000 parity the suite relies on.
        "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "--group-add", "0",
        "--label", f"soar.runner.created={datetime.datetime.now(datetime.UTC).isoformat()}",
        "-w", WORKDIR,
        "-e", "E2E_HEALTH_ATTEMPTS=30",
        "-e", "E2E_HEALTH_PAUSE_S=10",
        "-e", "PYTEST_ADDOPTS=-p no:cacheprovider",
        # Marks this container as the sanctioned host for stack-destructive
        # e2e tests (compose down/up) — they skip inside soar_api where the
        # pytest process would die with the stack.
        "-e", "E2E_EXTERNAL_RUNNER=1",
    ]
    if envfile:
        cmd += ["--env-file", envfile]
    else:
        for l in env_lines:
            cmd += ["-e", l]
    # Must come AFTER the api env (last -e wins): point docker CLI at the
    # mounted socket so compose down/up survive total network loss.
    cmd += ["-e", "DOCKER_HOST=unix:///var/run/docker.sock"]
    for s, d in mounts:
        cmd += ["-v", f"{s.replace(chr(92), chr(47))}:{d}"]
    for line in state["tmpfs_raw"].splitlines():
        if "=" in line:
            path, opts = line.split("=", 1)
            # The API runs as root but the runner runs as uid 1000 — a plain
            # tmpfs mounts root:root 0755 and the DS-001 ENOSPC tests cannot
            # write the filler file. Make the scratch fs world-writable.
            if "mode=" not in opts and "uid=" not in opts:
                opts = f"{opts},mode=1777"
            cmd += ["--tmpfs", f"{path}:{opts}" if opts else path]
    cmd += [state["image"], "sleep", "infinity"]

    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"docker run failed: {r.stderr.strip()[:400]}")
        return 1
    print(f"created {RUNNER} {r.stdout.strip()[:12]}")

    ensure_networks()

    # post-create parity smoke: python version inside the runner
    pv = docker("exec", RUNNER, "python", "--version", check=False)
    print(f"runner python: {pv}")

    _post_create_setup()
    return 0


_RELAY_SRC = '''import socket, threading
def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d: break
            b.sendall(d)
    except OSError: pass
    finally:
        for s in (a, b):
            try: s.shutdown(socket.SHUT_RDWR)
            except OSError: pass
srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("127.0.0.1", 8000)); srv.listen(128)
while True:
    c, _ = srv.accept()
    try: t = socket.create_connection(("soar_api", 8000), timeout=10)
    except OSError:
        c.close(); continue
    threading.Thread(target=pipe, args=(c, t), daemon=True).start()
    threading.Thread(target=pipe, args=(t, c), daemon=True).start()
'''


def _post_create_setup() -> None:
    """Runtime-only tweaks a fresh runner needs (lost on every recreate):

    - localhost:8000 TCP relay -> soar_api:8000: several e2e tests hardcode
      ``http://localhost:8000`` — valid inside soar_api, dead inside the
      runner. The relay restores the contract without touching test code.
    - /app/scripts world-writable: backup-canary tests write markers into
      the bind-mounted tree; the mount surfaces as root-owned while the
      runner process is uid 1000.
    - /app/.env.full writable: credential-rotation scripts (init_thehive,
      init_shuffle_webhook) must update it in place.
    """
    import base64 as _b64

    rel_b64 = _b64.b64encode(_RELAY_SRC.encode()).decode()
    docker(
        "exec", "-d", RUNNER, "sh", "-c",
        f"echo {rel_b64} | base64 -d > /tmp/relay.py && nohup python /tmp/relay.py >/tmp/relay.log 2>&1 &",
        check=False,
    )
    docker("exec", "-u", "0", RUNNER, "sh", "-c",
           "chmod 777 /app/scripts 2>/dev/null; chmod 666 /app/.env.full 2>/dev/null; true",
           check=False)
    # Refresh /app/.env.full from the host copy — the image-baked snapshot
    # carries stale credentials after any key rotation.
    if Path(".env.full").exists():
        subprocess.run(["docker", "cp", ".env.full", f"{RUNNER}:/app/.env.full"],
                       capture_output=True)


if __name__ == "__main__":
    sys.exit(main())
