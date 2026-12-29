# Nixnetes

**Version-pinned, rootless, reproducible local Kubernetes in two commands, with no VM or external Docker required.**

## Why Nixnetes
- **Zero global install:** Runs K3s (`v1.35.10+k3s1` and `v1.36.6+k3s1`) and `kubectl` (`1.36.3`) from an immutable Nix flake.
- **Rootless & isolated:** Runs inside RootlessKit user, mount, network (`--net=none`), PID, cgroup v2, UTS, and IPC namespaces under a bounded systemd user unit.
- **Offline-first:** Uses Nix-pinned K3s airgap archives and `nixnetes import` for local OCI/Docker tarballs.
- **Stateful & safe:** Includes `local-path` StorageClass for learners plus `--experimental-persistent` with `nixnetes-volume-guard` and `nixnetes-pg-lock` (`flock(2)` single-writer fencing).

---

## Quick Start

```bash
# 1. Check host prerequisites
nix run .#v1-36 -- doctor

# 2. Start rootless Kubernetes + Hello World demo
nix run .#v1-36 -- up
curl http://127.0.0.1:18080/   # -> Hello from Nixnetes!
```

### Common Commands
- `nix run .#v1-36 -- status`: check cluster and demo readiness
- `nix run .#v1-36 -- kubectl -- get pods,sc -A`: run pinned `kubectl`
- `nix run .#v1-36 -- import ./image.tar`: import an OCI/Docker image into the running cluster
- `nix run .#v1-36 -- down`: stop cluster and keep state/PVs
- `nix run .#v1-36 -- down --purge`: stop cluster and delete all cluster-managed data

### Flake Outputs
- `.#v1-35`: K3s `v1.35.10+k3s1` (`default`)
- `.#v1-36`: K3s `v1.36.6+k3s1`
- `.#pg-image`: Nix-pinned `nixnetes-postgres:16` image with `nixnetes-pg-lock`

---

## CLI Reference

Run via `nix run .#v1-36 -- <command>` (or `nix run .#v1-35 -- <command>`). All commands accept `--name <cluster>` (default: `default`) and `--state-dir <abs-path>`.

- **`nixnetes doctor`**: Check host prerequisites (Nix store artifacts, cgroup v2 delegation, user namespaces, subordinate IDs) without changing system settings.
- **`nixnetes up`**: Start the rootless cluster and Hello World demo.
  - Ports & resources: `--api-port 16443`, `--demo-port 18080`, `--memory 2048` (MiB), `--cores 2`, `--swap-memory 0`
  - PID budgets: `--tasks-max 2048`, `--pod-max-pids 128`, `--max-pods 10`
  - Timing & modes: `--timeout 300s`, `--timing` (emit milestone JSON on stderr), `--experimental-persistent` (enable static `nixnetes-postgres` PV + `writer.lock`), `--experimental-learner` (restricted learner credentials), `--experimental-low-memory` (1024-2047 MiB benchmarks only)
- **`nixnetes status`**: Report cluster and demo readiness (`--quick` checks unit identity only).
- **`nixnetes kubectl -- <args>`**: Run pinned `kubectl` (`1.36.3`) against the cluster.
  - Wrapper options (before `--`): `--request-timeout 30s`, `--operation-timeout 180s`, `--trusted-admin`
- **`nixnetes kubeconfig`**: Print the private `kubeconfig.json` path (not its contents; accepts `--trusted-admin`).
- **`nixnetes import <archive>`**: Import an OCI/Docker image tarball (`.tar`, `.tar.gz`, `.tar.zst`) into the running cluster's `containerd`.
- **`nixnetes down`**: Stop the cluster user unit while retaining data and PVs.
  - Options: `--timeout 60s`, `--force` (kill owned unit), `--purge` (delete all cluster-managed data)
- **`nixnetes help`**: Print CLI usage summary.

---

## Tested Benchmarks & Stress Results (`v0.1.0`)

Measured on an isolated non-root Linux lab (`x86_64`, Ubuntu 26.04.1 LTS, 24 threads, 19 GiB available RAM, NVMe ext4, systemd cgroup v2):

### Cluster & Learning Workflows
- **`v1-35` (`v1.35.10+k3s1`, 2 GiB / 2 cores):** Cold boot `23.35s`; `local-path` StorageClass, `nixnetes import` (`2.0s`), ConfigMap/Secret, Deploy, Scale (`1->2`), Rolling Update, Rollback, CoreDNS + ClusterIP TCP, `down` -> `up`, and `down --purge` all passed.
- **`v1-36` (`v1.36.6+k3s1`, 2 GiB / 2 cores):** Warm restart `9.68s`; full stateless E2E and `down --purge` passed.
- **Go `vet` & `-race`:** All 8 Go packages passed (`go test -race -count=1 ./...`).

### PostgreSQL 16 Stress, Crash Recovery & Fencing (`--experimental-persistent`)
- **4 GiB / 4 cores (`pgbench` `scale=10`, 1M rows, 8 clients, 45s):** **`3,292.75 TPS`**, `148,174` txns, `0` failed, `2.43 ms` avg latency, `2031.1 MiB` peak RAM.
- **2 GiB / 2 cores (`pgbench` `scale=2`, 200k rows, 4 clients, 20s):** **`1,281.58 TPS`**, `25,632` txns, `0` failed, `3.12 ms` avg latency, `1665.3 MiB` peak RAM.
- **Single-writer `flock(2)` fencing:** 3/3 concurrent competing writers refused immediately (`exclusive writer lock busy: resource temporarily unavailable`).
- **Mid-flight `SIGKILL` crash recovery:** Killed `postgres-0` mid-write under active 8-client load; WAL recovery preserved exact TPC-B ACID balance (`1000000|-1227237|-1227237|-1227237|-1227237` and `200000|180496|180496|180496|180496`).
- **Backup & Restore:** `data_checksums=on`, graceful restart, and `pg_dump`/`pg_restore` verified with identical checksums (`200000|-83243|6e0cc728bdc88c08ff6a33a7c664d0e5`).
- **90-second soak (`pgbench` 2c/10 TPS):** Steady `1583–1595 MiB` RAM, `164–168` PIDs, `0` errors, clean `down --purge`.

---

## Prerequisites & Defaults
- **Host:** `x86_64` Linux, Nix with flakes, `systemd --user` with `cpu`/`memory`/`pids`/`cpuset` cgroup v2 delegation, unprivileged user namespaces, `newuidmap`/`newgidmap`, `overlayfs`.
- **Default unit caps:** `2048 MiB` RAM, `2` CPU cores, `0` swap (`--swap-memory` optional), `TasksMax=2048`, `pod-max-pids=128`, `max-pods=10`.
- **Ports:** Loopback only (`127.0.0.1:16443` API, `127.0.0.1:18080` demo).

## Known Limitations
- Single-node rootless cluster; `NetworkPolicy`, `traefik`, `servicelb`, `metrics-server`, and `helm-controller` are disabled.
- Intended for trusted local development and learning workloads, not a multi-tenant hostile-workload security boundary or production HA distribution.
- `nixnetes-pg-lock` fences cooperating PostgreSQL writers at the kernel `flock(2)` level; Kubernetes `ValidatingAdmissionPolicy` Pod-shape enforcement is not yet wired.

---

## Documentation
- [BENCHMARKS.md](BENCHMARKS.md): full benchmark protocol and raw observed results
- [CHANGELOG.md](CHANGELOG.md): release notes for `v0.1.0`
- [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md): isolation model and security boundaries
- [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [RELEASING.md](RELEASING.md) · [LICENSE](LICENSE) (Apache-2.0)

## Acknowledgments
- Built under the **GoDisai** and **Kaniyam Foundation** open source internship in response to [TossHack26 Problem Statement #24](https://github.com/tossconf/TossHack26-ProblemStatements/issues/24).
