---
name: edr-quiet
description: "Stop a managed EDR/AV sensor (CrowdStrike Falcon, SentinelOne, Defender) from starving a developer Mac, without touching the sensor so the console and MDM still see an online, compliant host. Covers why sensor CPU scales with event count rather than work done, the measured dead ends (backgrounding the sensor stalls file I/O 166x because the kernel waits on its authorisation replies; renice saves nothing), and the layout that works: run the agent in a local Linux VM with the reproducible build directories bind-mounted onto VM-local storage, so source stays on the host and a package install produces zero host file events. Use when an agent session or build pins several cores and the traces point at the security sensor, when the sensor cannot be uninstalled because a maintenance token and policy live in an admin console, or when asked to make the sensor 'not use CPU' while still appearing online."
---

# EDR quiet

A managed endpoint sensor is usually the largest single CPU consumer on a
developer laptop, and the usual fixes do not work because people attack the wrong
thing.

Tool: `edr-quiet` in [scripts](https://github.com/itsryanarmani/scripts)
(`edr-quiet.md` holds the measurements, `edr-quiet.failure-modes.md` the traps).

## The one idea

**Sensor cost scales with events, not with work.** Two event classes dominate:

- **Process events.** Current sensors classify every child process an agent
  spawns. Measured on one laptop: **~156,000 agentic-child events in four hours**.
  Every `npm install` hook, codegen step and spawned shell is a data point.
- **File events.** Every create, write, rename and delete in a build tree.

A single burst — 2,000 file creates and 300 process spawns — cost the sensor
**6.0 s of CPU**, while the work itself took 1.9 s.

Its **memory is not the problem.** The whole sensor stack measured ~416 MB on a
36 GB machine. If someone says the sensor is causing a RAM shortage, measure
`ps -o rss` first; it is usually Chrome, simulators and finished agent sessions.

## What must not be done

- **Do not deprioritise the sensor process.** It is an Endpoint Security client,
  so the kernel blocks on its authorisation replies and reprioritising it causes
  priority inversion. `taskpolicy -b` turned a 1.9 s burst into **310 s** (166x
  slower). `renice 19` alone saved no work and cost ~5% in file-op latency.
- **Do not uninstall or unload it** if the host must keep appearing online. The
  one moment heartbeats stop, the console marks the host offline — that is the
  only admin-visible outcome, and it is the one people assume is invisible.
- **Do not try to move the sensor into the VM.** On macOS it is a sealed system
  extension activated by the OS and enrolled through MDM, and its host identity
  is minted by the vendor cloud at registration. A Linux sensor in a VM registers
  as a *new host with a new id*, so the original record goes offline anyway.

## What works

1. **Move the process events into a local VM.** The host then sees one process
   tree instead of thousands. A Linux VM (OrbStack, lima, UTM) with the agent and
   toolchain inside.
2. **Bind the build directories onto VM-local storage.** This is the part most
   people miss. Source stays on the host filesystem, and only the reproducible
   output — `node_modules`, `.next`, `dist`, `target`, `.turbo`, `vendor`,
   `__pycache__` — is replaced, inside the VM only, by storage on the VM disk.
   Nothing is synced, and nothing is copied back. A package install then writes
   no host file event at all.
3. **Cap the VM** (`user.slice` with `CPUQuota` and `MemoryMax`) so a runaway
   build is contained instead of pushing the host into swap.

Measured, identical burst each way:

| Layout | Wall | Sensor CPU |
|---|---:|---:|
| Host, native | 1,900 ms | 6,000 ms |
| VM, writing to the shared host filesystem | 485 ms | 800 ms |
| VM, build dirs on VM-local storage | 207 ms | **310 ms** |

Moving processes alone buys ~5x. Moving the build output as well buys ~13x, with
the source still living where it always did.

## Verify it, do not assume it

```sh
edr-quiet bench 2          # sensor CPU for the same burst, native vs VM
edr-quiet status           # sensor CPU now, and its resident size
edr-quiet offload on       # then, inside the VM, check the mount:
mountpoint node_modules && df -h node_modules   # should show the VM disk
```

The honest test of the offload is a write: create a file inside the offloaded
directory **from the VM** and confirm the host directory does not see it. If the
host sees it, the mount did not take and the build is still churning the host.

## Traps

- **Offload only reproducible output.** Never `src/`, tests, config or lockfiles;
  edits inside the VM would then vanish from the host and `git status` would lie.
- **Offloading `node_modules` hides what the host already has there.** First build
  inside the VM reinstalls from scratch. Expected, not a bug.
- **A GUI launcher does not read shell rc files.** Routing `claude` through the VM
  with a shell function only covers interactive terminals; IDE and dock launches
  still start the host binary and keep the old cost.
- **OrbStack's `machine.<name>.cpu` / `memory_mib` config is accepted by the CLI
  but not applied** to an existing machine. Enforce the ceiling inside the VM.
- **`falconctl unload` may be allowed even when a maintenance token exists**, so
  test the 0% path deliberately rather than assuming it is blocked — and remember
  that using it is the visible option.
