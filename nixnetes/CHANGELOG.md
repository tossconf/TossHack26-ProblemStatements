# Changelog

All notable changes to Nixnetes will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - Unreleased (Release Candidate)

### Added
- Rootless outer-RootlessKit + K3s local Kubernetes lifecycle (`up`, `status`, `down`, `kubeconfig`, `kubectl`, `import`, `doctor`).
- Nix-pinned K3s profiles `v1-35` (`v1.35.10+k3s1`) and `v1-36` (`v1.36.6+k3s1`) with pinned standalone `kubectl` (`1.36.3`) and offline airgap image archives.
- `nixnetes import <archive>` for importing OCI/Docker image tarballs into the running offline cluster's `containerd`.
- Enabled K3s `local-storage` (`local-path` StorageClass) for learner PVCs, alongside `--experimental-persistent` (`nixnetes-static` PV with `nixnetes-volume-guard` identity/ownership verification and `writer-lock/writer.lock` provisioning).
- `nixnetes-pg-lock` (`cmd/nixnetes-pg-lock`) and Nix-pinned `nixnetes-postgres:16` image (`packages.x86_64-linux.pg-image`) enforcing kernel `flock(LOCK_EX|LOCK_NB)` across `execve` for single-writer PostgreSQL fencing.
- Opt-in `--experimental-learner` restricted credential/policy mode and `--timing` monotonic startup milestone instrumentation.
- Verified two-pin native acceptance (`v1.35.10+k3s1` and `v1.36.6+k3s1`), PostgreSQL 16 unthrottled `pgbench` stress (`3,292.75 TPS` at 4 GiB/4 cores, `1,281.58 TPS` at 2 GiB/2 cores), 3x concurrent writer refusal, mid-flight `SIGKILL` WAL crash recovery, `pg_dump`/`pg_restore`, and 90s soak telemetry (see `BENCHMARKS.md`).
- Apache-2.0 license, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `GOVERNANCE.md`, `RELEASING.md`, `docs/THREAT_MODEL.md`, and issue/PR templates.

### Known Limitations / Unsupported Features
- Linux `x86_64` only with systemd user manager, cgroup v2 `cpu`/`memory`/`pids`/`cpuset` delegation, unprivileged user namespaces, and `newuidmap`/`newgidmap`.
- Single-node rootless cluster; `NetworkPolicy`, `traefik`, `servicelb`, `metrics-server`, and `helm-controller` are disabled.
- Not a multi-tenant hostile-workload boundary or production HA Kubernetes distribution; trusted local workloads only.
