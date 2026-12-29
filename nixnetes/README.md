# Nixnetes

**Version-pinned, rootless, reproducible local Kubernetes in two commands — no VM or external Docker engine required.**

Nixnetes packages pinned K3s (`v1.35.10+k3s1` and `v1.36.6+k3s1`), standalone `kubectl` (`1.36.3`), RootlessKit (`2.3.6`), and offline airgap image archives inside an immutable Nix flake. Every cluster runs inside isolated user, mount, network (`--net=none` with internal veth/dummy routing), PID, cgroup v2, UTS, and IPC namespaces under a bounded systemd user unit.

## Quick start (verified on `v1.35.10+k3s1` and `v1.36.6+k3s1`)

Requires `x86_64` Linux, Nix with flakes enabled, a `systemd --user` manager with `cpu`, `memory`, `pids`, and `cpuset` cgroup v2 delegation, unprivileged user namespaces, `newuidmap`/`newgidmap` (`/etc/subuid` + `/etc/subgid`), and `overlayfs`.

```bash
nix run .#v1-36 -- doctor
nix run .#v1-36 -- up
curl http://127.0.0.1:18080/   # -> Hello from Nixnetes!
```

Common lifecycle, storage, and image commands:

```bash
nix run .#v1-36 -- status
nix run .#v1-36 -- kubectl -- get pods,sc -A
nix run .#v1-36 -- import ./my-image.tar
nix run .#v1-36 -- down            # stop unit, retain state & PVs
nix run .#v1-36 -- down --purge    # stop and remove all cluster-managed data
```

Available flake outputs:
- `.#v1-35` — K3s `v1.35.10+k3s1` (`default`)
- `.#v1-36` — K3s `v1.36.6+k3s1`
- `.#pg-image` — Nix-pinned `nixnetes-postgres:16` OCI image with `nixnetes-pg-lock` single-writer `flock(2)` enforcement

See [BENCHMARKS.md](BENCHMARKS.md) for measured two-pin native acceptance, PostgreSQL 16 stress/crash recovery, and soak results, and [CHANGELOG.md](CHANGELOG.md) for `v0.1.0` release notes and known limitations.

## Resource defaults & architecture notes

Default server unit limit 2 GiB RAM, two CPU equivalents and zero swap includes
RootlessKit, K3s/containerd and port driver. An explicit `--swap-memory`
in MiB (0–4096) allows a bounded swap budget, not a reservation or performance
guarantee. The transient doctor probe requires readable
`memory.swap.max=0` under the existing delegated memory controller;
actual service limit is checked against the requested byte value before
reporting readiness. Hosts without a working swap-limit interface fail
closed. No host swap settings change. Existing experimental state without
a recorded swap policy can only be stopped/purged before reuse.

The delegated-service preflight has a 30-second client cap (not a mandatory
wait), and the isolated namespace probe a 10-second cap. Timeout, cancellation
or an inconclusive helper failure is not evidence of unsupported hardware;
no cluster is created without successful probes. Only fixed failed capability
checks are reported as unsupported, never raw systemd output. The transient
probe has its own finite start/runtime/stop limits and failure cleanup attempts
to stop only its verified unique user service. Manager failure or an
unobserved late start cannot be treated as proven cleanup; no cluster starts.
These preflight limits are separate from the existing `up --timeout` readiness
budget and do not change any capability or cgroup requirement.
The stock-compatible PID budget is explicitly finite: `--tasks-max 2048`,
`--pod-max-pids 128`, and `--max-pods 10` (including system pods). These
are provisional lab-target defaults, not measured production capacity.
`TasksMax` limits all tasks (including threads) in the owned service.
Both K3s pins accept the kubelet `pod-max-pids` and `max-pods` flags.
Allowed ranges are 1024–8192 total tasks, 64–512 per pod and 4–30 pods;
`max-pods × pod-max-pids + 768 <= tasks-max` reserves non-pod tasks.
This is a conservative budget, not a scheduler reservation. The doctor
requires a finite 64-task test unit; launch checks the actual service's
`pids.max` before starting RootlessKit, and the host CLI verifies the exact
recorded cap before readiness and every live command. It rechecks exact
unit generation and both recorded caps after successful API/Hello probes,
before reporting readiness or ready status. Missing, unlimited,
or changed caps fail closed. Legacy state lacking a PID budget can still
be stopped/purged via owned identity; recreate before reuse. Actual
per-pod enforcement and service capacity must be tested on both pins.
The stock profile still requires cpuset delegation; no no-cpuset fallback.

See [systemd resource control](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html#MemorySwapMax=)
and [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html).
These settings cover the owned service cgroup, not host-wide swap or
arbitrary escaped processes. Runtime enforcement is not yet independently
verified for this candidate. Upstream documents two cores/2 GiB minimum.
1–1.5 GiB caps only explicit experimental benchmark mode. No 4 GiB-host
support claim. Rootless shares kernel; trusted workloads only. Network policy
and local storage controllers are disabled; there is no external interface. Kernel-module autoload may persist on the host after use, as observed in independent testing; no zero-host-state-change claim. This is not a hostile-workload or production tenant security boundary.

Selected host loopback API and Hello ports map to child 6443 and 30080 via
RootlessKit builtin port driver; no wildcard direct rootless K3s bind. The
inner script checks distinct actual service-parent namespace IDs, private root
propagation, private tmpfs copy-ups and initial lo-only network/no route before
any mounting, network changes or namespace-local sysctl. The host state
root must remain 0700; the isolated child uses umask 022 for runtime
files consumed by non-root pods, with explicit 0600 for credentials.
Before mutation the child also verifies each copy-up leaf has no mount
of its own (or descendant mount), and is absent, an unlinkable symlink
in the private tmpfs, or an empty namespace-root-owned directory there.
The legacy K3s asset fallback path under /var/lib/rancher is replaced
inside that private tmpfs; the symlink's original target is not followed.
Server HOME and XDG lookup/write paths use a private ephemeral /run
directory, so K3s's compatibility kubeconfig link cannot target the
caller's home. These guards are covered by synthetic tests; real-runtime
confirmation on both pinned profiles is still required.
Kube-proxy masquerade-all supports in-cluster DNS in the isolated network.
The standalone host kubectl 1.36.3 is pinned by the same immutable Nixpkgs
revision; its supported client skew covers both server profiles
([Kubernetes version-skew policy](https://kubernetes.io/releases/version-skew-policy/#kubectl)).
Unlike the embedded K3s client, it does not extract a second runtime into
the caller's home. Client HOME, XDG directories and discovery cache are
confined to the managed 0700 data directory. A recorded client must match
the current immutable Nix profile exactly; client trees reject unowned
entries, writable-for-other entries, symlinks, hardlinked regular files and
special files. Pinned kubectl 1.36.3/client-go explicitly chmods generated
discovery/HTTP cache files to 0660 despite umask 077. Before subsequent
client invocations, only expected loopback discovery/HTTP cache filenames
inside the anchored owner-only 0700 cache directory may be normalized to
0600 after UID/GID, device/inode, single-link and exact mode checks via
no-follow file descriptors; other writable files, directories and cache
modes remain rejected. The exact pinned Go 1.26.10 temporary names
(discovery filename plus canonical decimal uint32 suffix, or
`http/.diskv-temp/<uint32>` from diskv v2.0.1) are also normalized if
stranded by a killed client. They are retained, never renamed or removed;
other paths and names still refuse normalization. [diskv temp writer](https://github.com/peterbourgon/diskv/blob/v2.0.1/diskv.go#L117-L131),
[Go temp naming](https://github.com/golang/go/blob/go1.26.10/src/os/tempfile.go).
[client-go discovery](https://github.com/kubernetes/client-go/blob/v0.36.3/discovery/cached/disk/cached_discovery.go#L173-L207)
and [HTTP cache](https://github.com/kubernetes/client-go/blob/v0.36.3/discovery/cached/disk/round_tripper.go).
The optional synthetic loopback API fixture uses the exact preinstalled
client (`NIXNETES_TEST_PINNED_KUBECTL`); all readiness commands plus a
second cycle passed locally. Real K3s boot remains independently pending.
Credential export and teardown anchor the cluster/data directories with
relative no-follow opens, verify the recorded data inode/device and
ownership marker, and use descriptor-relative read, replace and unlink.
A changed or linked data path retains metadata and refuses nested access.
The listener check requires procfs and a valid TCP table. An unavailable
IPv6 TCP table (ENOENT only) is supported; missing IPv4, permission and
other read failures, malformed tables or non-loopback listeners fail closed.
Only the known complete Linux TCP common header through inode and known
states 01–0D are accepted; 0A is LISTEN, 0D is the bound-inactive diagnostic
state. Unrecognized future table layouts/states require review, not an
assumption that a port is free. See [kernel TCP states](https://github.com/torvalds/linux/blob/v6.18/include/net/tcp_states.h),
[IPv4 proc formatter](https://github.com/torvalds/linux/blob/v6.18/net/ipv4/tcp_ipv4.c#L2792-L2814)
and [IPv6 proc formatter](https://github.com/torvalds/linux/blob/v6.18/net/ipv6/tcp_ipv6.c#L2140-L2163).
Attached/bundled shorthand flags or underscores in long option names are not accepted; use canonical flags and separate values. Host
plugins, external editor and kuberc preferences are disabled. The
readiness client runs the executable directly without a shell. Its process
deadline cancels the direct command; arbitrary descendant/plugin process
control is not claimed. The owned server service uses its own cgroup
cleanup checks. Concurrent modification by another process with the same
host UID and malicious manifests remain outside this project's threat
model. The overall readiness
deadline bounds subprocesses and the HTTP check; timeout performs the
owned-unit stop and retains diagnostic state. A failed post-launch observation
or metadata save attempts scoped cleanup only if the exact recorded invocation
can be verified; unknown/mismatched active identities are not adopted or
killed. Cleanup uncertainty is reported and the state retained for inspection. Old experimental cluster
state must be stopped/purged with its original profile before reuse.
For a fresh experimental learner startup, after the exact observed generation
is stopped and both selected ports are confirmed free of listeners, the CLI
attempts anchored removal of its managed learner and admin credential exports.
An unknown identity, uncertain stop, listener, invalid data ownership or
unsafe linked credential causes cleanup to be reported as unconfirmed; some
managed files may already be gone and an admin export may remain. The success
message reports that no managed exports remain, including when there was
nothing to remove. State and logs are retained for inspection; explicit
`down` or `down --purge` uses the existing ownership and credential checks
and may refuse again. Safely review the exact managed paths and stop identity
before any manually authorized removal; never follow unexpected links,
force-unlock the state, or blindly delete directories. An abruptly killed
CLI cannot run this failure cleanup; stale exports may remain and require
the same explicit stop and safe review. The original startup failure or
cancellation is preserved; this is not certificate/key revocation,
deletion of retained PKI, or a claim about externally copied keys.
Retained private `data/k3s/server` can hold CA/server/client PKI, bootstrap
and node/join tokens and the cluster datastore; those are sensitive even
after a successful ordinary stop. Exported `data/kubeconfig`,
`kubeconfig.json`, `learner-kubeconfig.json` and interrupted temporary
credential stages may remain after a failed cleanup or killed CLI.
Do not print or copy these contents into diagnostics. Keep the state root
owner-private, inspect only identity/permissions and explicitly stop the
exact owned generation before any separately authorized review or cleanup.
Credential file removal is not revocation, nor deletion of cluster PKI or
backup copies. No automatic cleanup of unknown temporary files.
A killed private writer can leave a top-level temporary entry named
.nixnetes- followed by 32 lowercase hexadecimal characters or a canonical
decimal uint32 from the legacy Go CreateTemp writer. It may hold an admin
kubeconfig, ownership token or private state; the name does not identify
its payload. If state.json is missing, both ordinary and serialized down
report absence only for a verified empty or absent cluster directory; any
remaining entries, incomplete inventory or unverified identity refuse
cleanup and preserve metadata without reading a staged payload. After exact stop and selected-port absence, ordinary down and
down --purge refuse cleanup if such a stage is present, or the bounded
private-stage inventory cannot be completed. At preflight refusal, recorded
state, credentials and data remain for inspection without a stopped-state
commit; if a stage is discovered on a later recheck, the stopped-state
commit or earlier cleanup may already have occurred. No successful purge
or revocation is claimed. Stage contents and names are
not logged, opened, or removed automatically, even when the entry is a
link or other unexpected type. Use separately authorized identity-only
review before any manual remediation; never print staged contents or
blindly retry purge.
Existing state records a runtime device number and inode, not a durable
filesystem/subvolume/file-handle receipt. A legitimate reboot/remount can
change the device number; an unexpected replacement can look similar.
Current stock and learner/persistent profiles fail closed on either case:
no automatic identity rewrite, credential export, reuse or purge on an
unverified root, even if the marker and inode appear unchanged.
An exact stop can succeed while credential cleanup refuses; retained admin
or learner exports may remain and are not revoked. Do not force-unlock,
edit the ownership record to adopt a different device, or blindly
chmod/chown/delete state. Preserve the old root and backups; independently
verify actual stop, filesystem/subvolume identity and data provenance.
For supported recovery, restore a separately verified logical backup into
a newly created independently owned state root and verify data integrity
before any separately authorized cleanup of the old root. Without an
independently verified backup or identity evidence, retain for manual
inspection; do not infer continuity from a copied marker. Reboot recovery
across changed device numbers is currently unsupported, not a durability
claim. See [identity recovery notes](research/reboot-identity.md).
The learner profile rejects state under private namespace masks
`/var`, `/tmp` and `/run`. This includes the default on systems whose
real home is `/var/home/...`; a `/home/...` symlink to that directory is
not a bypass, since every state path component must be a real directory.
Select an existing privately owned 0700 directory on a real unmasked
filesystem path, for example `--state-dir /home/your-user/nixnetes-state`
**only if every component really exists without symlinks**; otherwise
choose a different independently suitable actual path. Alternatively set
an absolute `XDG_STATE_HOME` on such a path. Use the same state directory
for status, down and purge. Do not use a symlink alias, automatic temporary
fallback (including `/tmp`), permission weakening, or remount the host.
If no suitable directory is available, the learner profile is unsupported.
This correction is not independently runtime-tested yet.

Experimental learner mounts now request explicit capacity and inode limits
from the verified finite service memory budget, for fresh `/tmp`, `/var/tmp`,
`/run`, `/var`, `/var/lib` and `/var/log` masks only. At a 2 GiB service
cap, `/tmp` and `/run` each have 128 MiB, `/var/tmp` and `/var/lib` each
64 MiB, and `/var` and `/var/log` each 32 MiB; each permits 128 inodes
per MiB. The script checks reported effective capacities and safety flags
before network or K3s launch. Stock/persistent mounts are unchanged.
These are filesystem allocation ceilings, not memory reservation,
workload quotas, or a guarantee against OOM or ENOSPC; other filesystem
areas and processes share the memory budget. Both supported pins need
native disposable-lab verification and safe bounded temp pressure testing
before release. See [learner temporary masks](research/learner-private-tmp-var.md).

Config/data/logs/
kubelet state private; no host sysctl or global mounts adjusted. Private
kubeconfig YAML is strictly parsed and rewritten to the selected loopback
forward. Owned service identity/cgroup/ports are checked before teardown;
purge requires matching private state marker, device/inode, subordinate
map digest, no symlink or mount and a bounded matching user namespace cleanup.
Retains ownership metadata if incomplete. The pinned util-linux 2.42.4
user-namespace helper waits for mapping subprocesses then directly execs
pinned coreutils 9.11 rm (no fork/kill-child wrapper). Go waits/reaps
the data-mutating PID before releasing the lifecycle lock. A kernel-stalled
mutator may delay exit beyond the deadline; no unrelated process is
signaled. If canceled before the exec, ID mapping helpers may exist but
do not delete cluster data; their termination is not asserted.
[util-linux source](https://github.com/util-linux/util-linux/blob/v2.42.4/sys-utils/unshare.c)
and [coreutils removal source](https://github.com/coreutils/coreutils/blob/v9.11/src/remove.c).
The direct-exec cancellation path is covered by a harmless synthetic
process test, not an independently tested actual namespace purge.

### Concurrent startup control (experimental)

The exact pinned kubectl receives only the root flock descriptor as an
extra inherited fd, so the open-file-description lock remains held even
if the parent CLI dies while the direct client is still alive. Parent
cleanup closes its own reference rather than explicitly unlocking the
shared description. Real systemd/K3s launch and purge helpers do not
inherit it. A busy down never force-clears a writer lock; retry once the
client exits. Arbitrary executable descendants or external same-UID
cache writers remain outside this claim. A Linux parent-death SIGKILL applies to the direct pinned client; the
creating Go thread remains locked through Start and Wait to avoid normal
thread retirement. The pinned Go syscall implementation records the parent
PID and self-signals if the parent dies before installing PR_SET_PDEATHSIG.
The child remains in the normal terminal group for interactive commands.
The wrapper snapshots terminal attributes for direct foreground commands
whose stdin and stdout refer to the same terminal. An ordinary pipeline
(including a pager such as less), redirected output or background job must
not restore another job's modes or report a false restoration error.

One narrow recovery exception covers an explicitly interactive trusted
`exec` or `attach` with foreground terminal stdin and redirected stdout:
separate `-i -t` or literal `--stdin[=true|false]` and
`--tty[=true|false]` flags, one target, known container/namespace/timeout
or quiet options, and `--` before the remote exec command. Example:
`nixnetes kubectl -- exec -i -t my-pod -- sh | tee session.txt`.
This is only a local terminal recovery hint, not permission to execute a
command. Existing stock/trusted argument restrictions (including refusal
of bundled/attached short flags) and learner access restrictions are
unchanged. Unknown option forms, remote arguments after `--`, ambiguous
arguments or disabled stdin/TTY do not activate this extra recovery.

For the redirected exception, restore only after the wrapper successfully
issues its context cancellation kill to the exact direct child and reaps
it as SIGKILL, not after normal exit or a deadline/normal-exit race. A
client that exits normally remains responsible for its own TTY cleanup.
For either path the wrapper restores changed attributes only if that same
terminal remains in its own foreground process group, checking ownership
again before the write. No unrelated terminal reopen or process-group
signal. A failed restoration while still foreground is reported alongside
the original operation error. Job-control handoff, detached terminal,
hung kernel, wrapper SIGKILL, missing snapshot, or unrecognized redirected
interactive forms are outside the guarantee; recover if needed from the
owning foreground shell with `stty sane`. This is local terminal recovery
only, not a guarantee of server-side cancellation.
The lock remains held until real exit (kernel-stalled processes or arbitrary
descendants can still hold it); never remove the lock file or assume a
time-based stale owner. Interrupt or exit the original foreground command,
then retry down; if busy persists, inspect your own processes rather than
force-unlocking or guessing a PID. Current tests exercise the
real pinned kubectl 1.36.3 with a synthetic TLS API, normal completion,
abrupt owned CLI-parent death and failed child start. Real K3s and
long-lived interactive commands remain separate acceptance cases.

All normal CLI operations under the same canonical state root, including
`kubectl` and active readiness probes, hold the exclusive lifecycle lock until
the client process returns. A second `kubectl` fails busy rather than racing
cache discovery/atomic rename. Different state roots have independent client
caches; direct external clients must not share the managed cache. Cache
entry disappearance during validation is refused, not silently ignored.

Missing guest kubeconfig before initial creation, API client exit/timeout and
HTTP not-ready remain retryable. Both selected K3s versions write the guest
configuration non-atomically (client-go WriteToFile); anchored but invalid
content gets at most a two-second revalidation window, and is never passed
to kubectl. Invalid private credential/cache identity, persistent content
rejection or
pinned client launch failure is a local refusal: startup stops the exact
owned unit and retains state/logs; status reports the refusal without stopping.
Diagnostic reasons are fixed and never include raw client stderr or credentials.

While another lifecycle command holds the root-wide lock, status reports a
read-only identity snapshot with a separate two-second context budget and exits
nonzero (readiness not verified) rather than asserting Ready. It returns a
busy/indeterminate error if the manager does not respond in that time.
For a running generation, status has an independent 45-second observation
budget, including its sequential checks and bounded retries (at most 48
attempts, retaining the former rapid-retry upper bound). Each kubectl
process retains its eight-second cap, the Hello HTTP request its two-second
cap, user-manager queries their five-second cap, and incomplete kubeconfig
content its two-second retry window. Caller cancellation or an earlier
deadline still takes precedence. Only all successful current observations and
final exact generation/cap verification may report ready; a timeout is
indeterminate, not proof that the workload failed. Status never stops a
generation and does not extend startup's readiness deadline. It holds the
existing lifecycle lock while observing; another command may report busy
during that period. The context budget cannot bound a hung kernel or
synchronous filesystem syscall.
A repeated up only checks health of an existing running generation; local
probe refusal, cancellation or timeout never stops that existing unit.
During foreground up, SIGINT/SIGTERM and a delivered SIGHUP cancel through
the same readiness gate and bounded scoped-stop cleanup only for the newly
launched, exactly recorded invocation. Explicitly inherited ignored SIGHUP
(for example nohup) remains ignored. A completed up intentionally leaves its
owned service running after the CLI exits; later terminal closure is not a
request to stop it. Use explicit down for that. Noninteractive systemd startup/observation helpers are in a
separate process group so terminal interruption cannot kill launch
observation mid-flight merely by signaling the CLI group; individual
helper calls retain their own time limits. An interrupt observed before
launch creates no new unit; one racing launch waits for bounded identity
observation. Interrupted/failed launch with unknown identity retains
private state and cannot claim cleanup. Existing cluster health checks
are canceled without stopping. Multiple interrupts during bounded cleanup
do not release the lock; SIGKILL or kernel-stalled processes remain
outside graceful cancellation guarantees.
A down request
may ask the exact starting invocation to cancel over a private local
authenticated abstract Unix socket, then waits for the existing lifecycle
lock. It does not bypass that lock or signal the CLI. Generation changes
(including a new target replacing initial absence or blank identity) cause
refusal rather than stopping a replacement; retry explicitly. The down
timeout covers socket, lock wait, stop and purge under one monotonic budget.
A cancellation acknowledgement is not an assertion the cluster stopped.
If cancellation wins during an identity/probe failure, the terminal
cancellation remains reported; mismatched identity forbids stopping, and
uncertain cleanup stays explicitly unconfirmed with private state retained.
Up may still need its separate bounded scoped-stop cleanup allowance.
If another command (including kubectl) holds the lock beyond the down
budget, down reports the busy lock and refuses concurrent stop.
A timed-out cleanup reports uncertainty and preserves metadata; short
local filesystem operations are not hard-real-time bounded.

This concurrency path has synthetic fake-manager and local socket tests;
it is not independently verified against actual K3s yet.

## Development

    go test -race ./...
    go vet ./...
    nix flake check --no-build

[Architecture experiment](docs/ADR-0002-outer-rootlesskit-experiment.md),
[benchmark protocol](BENCHMARKS.md),
[threat model](docs/THREAT_MODEL.md), [contributing](CONTRIBUTING.md),
[governance](GOVERNANCE.md), [security](SECURITY.md), [releasing](RELEASING.md).
Licensed [Apache-2.0](LICENSE).

## Experimental trusted static PostgreSQL volume (not native-verified)

This is **opt-in, stock trusted local development only**, separate from the
restricted learner experiment. Do not use production/valuable data. Both
pinned runtime acceptance tests, offline image import, backup/restore and
actual rootless mount/PVC binding are outstanding. This is storage plumbing, **not currently a supported PostgreSQL runtime**. No stable release or in-place upgrade claim.

**Release blocker: legacy schema6 static storage is RWO, not single-writer.**
Do not start valuable PostgreSQL data or run the old unguarded database
workload. Same-node consumers may write concurrently. A new protected
lock layout, immutable writer image and admission profile require native
proof; retain existing data and never automatically migrate it. See
[the single-writer contract](research/single-writer-contract.md).

    nix run .#v1-36 -- up --experimental-persistent --name pg-lab --memory 4096 --cores 4
    nix run .#v1-36 -- kubectl --name pg-lab -- get storageclass nixnetes-static
    nix run .#v1-36 -- kubectl --name pg-lab -- get pv nixnetes-postgres

Use an explicitly fresh owned state root outside the private runtime and
copy-up paths; retain exactly the same profile/name/root/ports/resources
and `--experimental-persistent` on subsequent `up`. Both pins use one
static Linux local PV (`nixnetes-postgres`, RWO, Filesystem, 1Gi **declared
capacity only**) with exact isolated node affinity and a nondefault
`nixnetes-static` StorageClass (`kubernetes.io/no-provisioner`, Retain,
WaitForFirstConsumer, expansion disabled). No dynamic provisioner, privileged
helper Pod, hostPath workload volume, external storage or host daemon socket
is enabled. This is not hostile-workload isolation: stock owner remains
trusted admin. Do not mix persistent mode with learner, change persisted
profile identity, or run older CLI against schema6 state. The persisted
Nix store client/launcher paths, version, and resource settings are part of
that identity. A rebuilt flake or changed store path is a different profile
even with an unchanged Kubernetes version string. Keep the exact original
profile closure available; Nix garbage collection can remove unrooted
paths. Do not edit state to force an upgrade.

The only backing root is `data/persistent/postgres` beneath the verified,
owned private data directory. The profile records its device and inode,
rejects unrecorded/existing replacement roots, mount crossings and links;
inside the already verified child user/mount/PID/network namespaces a
pinned helper walks the tree descriptor-relative without following symlinks
or opening devices and refuses hardlinked regular files, unexpected UID/GID,
special/writable modes and unsupported mount identity. Nested directories
may inherit the root's setgid mode only with GID999; setuid, sticky,
group/other write and setgid regular files remain refused. Root directory only
is initialized from empty namespace-root-owned 0700 to namespace UID0,
GID999 and 02770; this exact child root is bind-mounted on private
`/var/lib/nixnetes-postgres` with identity plus nosuid/nodev/noexec readback.
No host mount changes or global permissions are needed. The host state
ancestor remains 0700. Readiness checks the exact StorageClass/PV API
specification as well as existing API/Hello gates. An Available PV without
a claim passes declaration readiness. If Bound, the PV claim reference must
match the non-deleting Bound PVC by exact UID, namespace, name, volumeName,
class, access mode and filesystem mode; incomplete transitions wait and
Released/Failed or inconsistent references refuse. This is read-only
reciprocal identity, not manager ownership, single-writer fencing or data
integrity. Same-owner concurrent modification/hostile workload
remains outside the threat model.

The ordinary PVC below illustrates the intended binding contract, not a
supported database deployment. Only use it in an independently approved
disposable acceptance lab. Keep one claim in its original namespace, not
one claim per replica. Local PV is single-node, no failover. An explicit
volumeName pre-binds the intended PV; scheduling must satisfy the recorded
isolated node affinity. WaitForFirstConsumer is not a promise that a
pre-bound claim remains Pending until a Pod exists. Do not override node
placement, run a second writer or delete/recreate the PVC to move it.
Retain can leave a PV Released with the old claim reference; readiness
refuses and preserves the root, rather than recycling the volume.
See [upstream PV binding and reclaim](https://kubernetes.io/docs/concepts/storage/persistent-volumes/).

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: postgres-data
spec:
  accessModes: [ReadWriteOnce]
  volumeMode: Filesystem
  storageClassName: nixnetes-static
  volumeName: nixnetes-postgres
  resources:
    requests:
      storage: 1Gi
```

For future native acceptance consider only an explicitly reviewed
PostgreSQL **16 or newer** image, at a recorded patch version and exact
immutable digest. Older 14/15 builds can leave multiple links to a WAL
file after interruption; [upstream WAL rename change](https://www.postgresql.org/message-id/E1o8XBQ-001Erl-Lh%40gemulon.postgresql.org)
documents the failure mechanism. This is a conservative test eligibility
floor, not a statement that every older minor release is affected or that
newer releases are universally safe. The current guard rejects every
multiply linked regular file; a retained hardlink means refusal, not
permission to unlink or copy around it. No link-mode pg_upgrade, in-place
major upgrade or arbitrary existing PGDATA import is supported.
Require an official reviewed pre-cached PostgreSQL image whose exact
immutable digest has been verified offline to support PostgreSQL UID/GID 999
contract (verify the image's postgres account and actual container effective
UID/GID, not a tag or distribution assumption). A Debian variant may meet
this contract, but a different UID/GID, including any Alpine variant that
does not match, is unsupported; do not remap, chown or relax the guard to
make an image fit. No image is claimed verified here. Use `imagePullPolicy: Never`, `PGDATA=/data/pgdata`, PVC mounted at `/data`,
bounded separate emptyDir for `/tmp` and `/var/run/postgresql`, explicitly
non-root, all capabilities dropped, no service-account token, read-only
container root, requests/limits, fsync and synchronous_commit enabled.
Do not set `fsGroup` (it can recursively mutate on-disk group/permissions);
no external tablespaces/symlinks, WAL symlink, multiple pods writing the
same claim or host-facing DB Service. Use an ephemeral synthetic password
in a Kubernetes Secret via stdin, never log it. Upstream airgap and bundled
Hello archives are the only current guaranteed pinned inputs; supply a
separately reviewed offline immutable image pack through a safe importer
before this experiment. No runtime pull, egress, host socket or ad hoc
image import bypass is authorized by this profile. An immutable digest and
imagePullPolicy: Never identify an image, not a persistent cache pin.
Kubelet disk-pressure eviction or image garbage collection may remove an
unused image; a replacement Pod can then fail to start with no network
fallback. Disk exhaustion can evict the sole DB Pod; no safe autorestart
is implied. Keep a verified offline image archive outside cluster state,
monitor space, and stop rather than forcing cache retention or disabling
eviction. Safe importer, re-import/GC/eviction acceptance on both pins are
outstanding. See [image lifecycle](https://kubernetes.io/docs/concepts/architecture/garbage-collection/)
and [pull policies](https://kubernetes.io/docs/concepts/containers/images/).

**Limits:** Kubernetes 1Gi capacity is scheduling metadata, not filesystem
quota. The metadata-only preflight scan bounds directory depth (64) and
entries (250,000); it does not read file contents or enforce live disk quota,
physical blocks or runtime growth. Valid accumulated database/WAL file
sizes do not by themselves refuse restart. The checked volume descriptor
must report at least 256 MiB available to unprivileged users at startup
(this is minimal headroom, not sufficient capacity for every workload,
a reservation or an enforceable quota). Low or unknown free space refuses
startup with data retained; inspect safely rather than removing database
files or purging to recover. Use bounded synthetic data and monitor actual
allocated bytes/free space continuously; if real quota isolation is required, do not use
this prototype. A real per-volume quota or dedicated separately approved
storage filesystem requires additional design, host prerequisites and
independent tests. No dynamic storage, CSI, encryption, HA, automatic
backup, snapshot or production durability guarantee.

Ordinary down and failed startup retain all verified database files and
cluster PKI (export cleanup is not certificate revocation). Only attempt
exact stock persistent up in an independently approved disposable lab
with a known-good unchanged volume and profile. If a PV or StorageClass
has a deletion timestamp, the static spec changes, or the class becomes
default, readiness refuses. A newly launched owned generation stops on
local readiness refusal; an already running generation is not implicitly
stopped. There is no general offline repair or automatic claimRef/finalizer
clearing. A Released or Failed PV cannot pass the binding readiness gate;
no automatic repair or rebinding is attempted. Stop normally using the original exact profile if
ownership permits; retain the root, logs and backup. Do not purge to
recover from failed DB startup. See [maintenance and recovery proposal](research/persistent-maintenance-recovery.md).

**`down --purge` intentionally deletes
verified PostgreSQL data** and the owned cluster, only after stop and
listener/identity confirmation. Missing/mismatched volume root or uncertain
unrecorded path refuses purge; inspect manually, never force-unlock or
blindly remove paths. A persistent purge creates a private root-wide
refusal marker before credential or data cleanup. An interrupted purge
leaves that marker and blocks lifecycle operations, including new cluster
creation, in the same state root. Only the original synchronous operation
can clear it after confirmed data and cluster removal. No automatic
recovery or resumed deletion is supported; inspect interrupted operations
manually. Older binaries do not recognize this marker: do not mix versions
or roll back to an older CLI against a pending state root. This guard is
for cooperating current CLIs in trusted rootless development, not
protection against same-UID filesystem manipulation, and actual process
death/filesystem durability acceptance remains outstanding. The Retain
reclaim policy is not a backup; removing
a PVC can leave PV Released. Before an explicit purge, export and test
restoring a synthetic backup into a fresh separately owned lab. Both pins
must independently prove DB init, ordinary PVC binding, committed-row and
checksum integrity after pod and graceful cluster restart, bounded stress,
safe backup/restore, read-only/negative isolation and exact cleanup before
stable release. Keep metrics-server, ingress, network policy enforcement
and learner storage unsupported rather than bypassing isolation.

### Status while another command is active

`nixnetes status` verifies readiness through a complete owned-generation
observation; it keeps the lifecycle lock during any actual credential/client or
endpoint probe. Between failed attempts it briefly releases the lock, then only
retries if the original root, lock, cluster directory and full state still
match and generation/resource checks pass again. If a competing operation owns
the lock or changes identity, the observation is refused rather than resumed
from stale readiness stages. A single slow complete observation may still hold
the root-wide lock; this is not an instantaneous or atomic readiness snapshot.
The existing nonblocking flock/retry mechanism provides no FIFO fairness or
latency guarantee for a competing command. Do not run full status repeatedly
as a polling loop: use quick status for informational monitoring, and run a
full readiness observation explicitly when needed. A failed quick or busy
snapshot does not prove that a workload failed.

For frequent informational polling, `nixnetes status --quick` observes only the
exact unit identity without taking the lifecycle lock or contacting Kubernetes,
exporting credentials, creating state, or claiming readiness. Quick mode and
the busy fallback use a separate two-second context budget (earlier caller
cancellation/deadline wins). This bounds manager/subprocess observation,
not synchronous filesystem or kernel stalls. Its deliberately
nonzero exit status means readiness remains unverified. Use full `status`, not
quick mode, for readiness checks. Both modes refuse pending persistent purge.
