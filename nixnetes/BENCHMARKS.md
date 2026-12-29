# Acceptance and benchmark protocol

Measure rootless Nixnetes versus rootless kind/Podman and VM prototype on
same dedicated Linux host, versions, single node, exact hello workload and
disjoint private state/ports. Include separate engine/runtime overhead.

- Cold Nix downloads/build/time/peak RAM/store disk separately from warm
  cached startup. Record exact versions and host hardware.
- 10 independent cold and warm starts at 1, 1.5, 2, 4 GiB caps, two CPUs.
  1/1.5 GiB are unsupported upstream; explicit experimental flag only.
  4 GiB total-host support requires 10/10 starts with host headroom;
  if only 2 GiB works, do not claim 4 GiB-host support.
- Readiness time to API, node Ready and actual HTTP Hello; cgroup peak
  memory/CPU, idle/loaded footprint, separate forwarder overhead, disk
  allocation and residue. Do not substitute estimates.
- Actual loopback-only bind and second-host denial; host gateway/DNS/LAN
  checks with benign test workloads; existing kubeconfigs/cluster unchanged.
- Graceful and force stop, restart and purge, verify no residual units, ports,
  mounts or child processes. Occupied ports, invalid invocation, absent
  prerequisites, failed startup and subordinate-owned data cleanup tests.
- Retain raw results and failure counts, no false success.

No complete rootless boot yet. Tiny userns and delegated scope succeeded on
NixOS laptop (~4.4 GiB available RAM, 15 GiB free disk). Workstation had only
~5.3 GiB available, nearly full 8 GiB swap, no Nix. Heavy compile/boot deferred.

The actual user-service controller set did not contain cpuset, even when
explicitly requested in a transient service; this host is unsupported under
the current K3s prerequisites. A Nix dry run for patched v1.36 profile reported
18 derivations to build, 30 fetch paths, 78.0 MiB download and 689.3 MiB unpacked
incremental. This is not peak compiler usage, total closure or measured
startup footprint.

## Exact measurement procedure (proposed, not run)

On a dedicated non-root runner, record kernel, delegated controller set,
CPU model/logical count, available RAM/swap, Nix revision, runtime version and
image digest. Fix two CPU equivalents and comparable workload; use separate
state/config/ports and no existing cluster. Use the same host for both
backends; compare with [rootless kind/Podman](https://kind.sigs.k8s.io/docs/user/rootless/)
and record separate engine/node-image setup costs. K3d is a useful lightweight
container-engine baseline only on an appropriate dedicated runner, not by
changing the user's existing host Docker service. KuberNix already offers
Nix-managed rootless bootstrap/version overlays; no novelty claim.

1. Cold dependency acquisition: use a clean disposable image/store snapshot,
   not garbage collection of a shared machine. Distinguish actual download
   bytes from Nix dry-run estimates; record closure allocated bytes with
   nix path-info and per-cluster state allocated bytes with du. Our stock
   1.36 dry-run was 11 fetched paths, 169.8 MiB download, 435.0 MiB unpacked
   on one existing store; the patched direct candidate needed 18 derivations
   plus incremental downloads. These are not measured totals.
2. For a cached cold start (new state) and warm restart (retained state),
   timestamp with a monotonic clock before up, at Kubernetes API /readyz,
   all nodes Ready, exact Hello HTTP status/body. Record exit/result and
   median/p95 of 10 trials for each supported tier. Count every failure.
3. Sample whole owned user-service cgroup, not just parent PID. Obtain
   its ControlGroup from systemctl --user show; read memory.current,
   memory.peak, memory.events, cpu.stat, pids.current and io.stat when
   present. The server cgroup includes RootlessKit, SLiRP, K3s, containerd
   and descendants; separately collect demo-forward cgroup. Sum simultaneous
   memory.current samples to get observed aggregate peak; sum separate
   memory.peak values only as upper bound. Report sample interval (e.g.
   100 ms), oom/oom_kill deltas, CPU usage_usec delta, and unavailable
   metrics explicitly. Treat escaped/unaccounted runtime process as
   invalid measurement, not zero cost. Include Podman engine/containers
   and QEMU child processes in comparator accounting.
4. Repeat idle (after readiness) and bounded workload, record host baseline
   and available/swap change. Measure 1, 1.5, 2 and 4 GiB caps; 1/1.5 GiB
   are experimental, upstream K3s minimum is 2 GiB/two cores. Do not claim
   compatibility of a 4 GiB total host unless 10/10 controlled trials work
   with real runtime plus host headroom. If not, document unsupported.
5. Before and after shutdown: check exact owned unit/cgroup identity,
   no residual listener/mounts/process descendants, and verify existing
   host kubeconfig fingerprint unchanged. Measure shutdown duration,
   warm retained-state bytes, then separate purge duration/residue and
   clean-state behavior. Test both graceful and forced shutdown.
6. Record results as JSONL rows including source revision, profile, cap,
   trial, cold/warm, success/failure reason, milestone times, cgroup metrics,
   allocated state bytes, listener/mount/teardown checks. Preserve raw logs;
   don't invent missing values. Run non-loopback and host gateway/DNS/LAN
   tests against disposable benign fixtures only.

Current actual evidence is limited to bounded harmless RootlessKit HTTP
and teardown, successful namespace cleanup fixture, Nix package evaluation,
Go-only build and unit tests. No Kubernetes startup/footprint comparative
result is available from this laptop.

## Observed Native Acceptance & Stress Results (`feat/v0.1.0-release`)

Measured in an isolated non-root lab (`nixnetes-lab`, uid 1002, Ubuntu 26.04.1 LTS,
24 CPU threads, 19 GiB available RAM, NVMe ext4, systemd cgroup v2 delegation
`cpu cpuset io memory pids`, Nix 2.36.1) on both pinned K3s profiles:

### 1. Stateless Two-Pin E2E Acceptance (`--memory 2048 --cores 2`)
| Pin | Runtime | Cold/Warm Boot | `local-path` SC | `import` | Deploy/Scale/Roll/Rollback | DNS + ClusterIP | `down --purge` |
|---|---|---|---|---|---|---|---|
| `v1-35` | `v1.35.10+k3s1` | `23.353s` (cold) | PASS | `2.0s` | PASS | PASS (`10.43.32.78:8080`) | PASS |
| `v1-36` | `v1.36.6+k3s1` | `9.680s` (warm) | PASS | `2.0s` | PASS | PASS (`10.43.211.251:8080`) | PASS |

### 2. PostgreSQL 16 Acceptance (`--experimental-persistent`, `nixnetes-postgres:16` + `nixnetes-pg-lock`)
- **`pg-v135` (`v1.35.10+k3s1`, 4 GiB / 4 cores):** Cold boot `15.554s`, `data_checksums=on`, competing writer refused (`exclusive writer lock busy: resource temporarily unavailable`), `pgbench` `1c 5tps 10s` + `2c 10tps 30s` (0 failed txns), graceful restart, force-kill crash recovery, and `pg_dump`/`pg_restore` all passed with identical checksum.
- **`pg-v136` (`v1.36.6+k3s1`, 4 GiB / 4 cores):** Warm boot `6.291s`, `pgbench` `1c 5tps 10s` (`52` txns, `4.096 ms` avg) & `2c 10tps 30s` (`297` txns, `3.571 ms` avg, `9.913 tps`), identical checksum `200000|-83243|6e0cc728bdc88c08ff6a33a7c664d0e5` across restart, crash, and `pg_restore`.

### 3. PostgreSQL Stress, Multi-Writer Race & Mid-Flight `SIGKILL` Crash (`v1.36.6+k3s1`)
| Test Tier | Cap | Workload | Throughput / Latency | Peak RAM / PIDs | Concurrent Writers (3x) | Mid-Flight `SIGKILL` ACID Invariant |
|---|---|---|---|---|---|---|
| Heavy (`scale=10`, 1M rows) | `4096 MiB` / `4 cores` | `pgbench -c 8 -j 4 -T 45` | `148,174` txns, `0` failed, `3,292.75 TPS`, `2.430 ms` | `2031.1 MiB` / `163` | 3/3 refused (`EWOULDBLOCK`) | `1000000\|-1227237\|-1227237\|-1227237\|-1227237` (exact match) |
| Default (`scale=2`, 200k rows) | `2048 MiB` / `2 cores` | `pgbench -c 4 -j 2 -T 20` | `25,632` txns, `0` failed, `1,281.58 TPS`, `3.121 ms` | `1665.3 MiB` / `169` | 3/3 refused (`EWOULDBLOCK`) | `200000\|180496\|180496\|180496\|180496` (exact match) |

### 4. 90-Second Soak (`v1.36.6+k3s1`, 4 GiB / 4 cores, `pgbench -c 2 -j 2 -R 10 -T 90`)
- Cold boot `12.579s`; memory steady `1583.4`–`1595.4 MiB`, PIDs `164`–`168`, CPU `11.72s` -> `15.10s`, filesystem delta `+1.0 MiB`, `Hello from Nixnetes!` 200 OK on all 6 samples, clean `down --purge` (`0` residual units).
