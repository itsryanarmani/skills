---
name: edr-quiet
description: "Stop a managed endpoint sensor (CrowdStrike Falcon, SentinelOne, Defender) from starving a developer Mac without uninstalling it, so the host keeps reporting, with reduced process visibility. Covers why sensor CPU scales with event count rather than work done, the measured dead end (backgrounding the sensor stalled a burst 163x because the kernel waits on its authorisation replies; renice saved nothing), and the layout that measured 3.9x-19x less sensor CPU: run agent processes in a local Linux VM and bind-mount VM-local storage over just the reproducible build directories, so source stays on the host. Includes the bind-mount hazards (git-tracked dirs, mounts lost on VM restart, host tools reading an empty tree) and the security sign-off this needs, because it does reduce what the sensor observes. Use when an agent session or build pins several cores and the traces point at the security sensor."
---

# EDR quiet

A managed endpoint sensor is often the largest single CPU consumer on a developer
laptop, and the usual fixes fail because they attack the wrong thing.

**Get security sign-off before rolling this out.** Running agent processes in a VM
reduces what the sensor observes on the host. The sensor stays installed, licensed
and reporting — this is not a bypass — but its visibility into the agent's process
tree does drop, and most security teams want to agree to that rather than discover
it.

## The one idea

**Sensor cost scales with events, not with work.** Two classes dominate:

- **Process events.** Recent sensor builds classify every child process an agent
  spawns. On one laptop, CrowdStrike Falcon 8.12 logged **~156,000 such events in
  four hours**.
- **File events.** Every create, write, rename and delete in a build tree.

One burst of 2,000 file creates plus 300 process spawns cost that sensor **6.0 s of
CPU**, while the same burst natively took **1.9 s of wall time**. Sensor CPU and
wall time are different currencies; do not compare them, and do not credit the
sensor with the whole wall difference — a Linux VM forks and execs faster than
macOS regardless of any sensor.

Its **memory is not the problem**: ~416 MB resident across every sensor process on a
36 GB machine. That is a lower bound, not a full accounting of compressed or wired
memory, but it is nowhere near a RAM shortage.

## What must not be done

- **Do not reprioritise the sensor process.** Falcon is an Endpoint Security client,
  and the believed mechanism is that the kernel waits on its AUTH replies, so a lower
  scheduling class inverts priority. Only the result was measured: `taskpolicy -b`
  turned a 1.9 s burst into **310 s** (163x). `renice 19` saved no work and cost ~5%
  in file-op latency. NOTIFY-only sensors would not stall this way.
- **Do not uninstall or unload it** when the host must keep reporting. Uninstalling
  takes the console record offline. Nothing in this tool does it.
- **Do not try to relocate the sensor into the VM.** On macOS it is a sealed system
  extension activated by the OS and enrolled through MDM, and its host identity is
  minted by the vendor cloud at registration. A Linux sensor in a VM registers as a
  *second host with a new id*, so the Mac's record keeps running alongside it.

## What works

```sh
orbctl create ubuntu:noble edr-vm
orbctl run -m edr-vm bash -lc 'sudo mkdir -p /etc/systemd/system/user.slice.d
  printf "[Slice]\nCPUQuota=800%%\nMemoryMax=8G\n" |
  sudo tee /etc/systemd/system/user.slice.d/50-edr-quiet.conf >/dev/null
  sudo systemctl daemon-reload'
orbctl run -m edr-vm bash -lc 'npm i -g @anthropic-ai/claude-code'  # or bun add -g

# Bind VM-local storage over ONE project's build dir. Hash the path per project:
P=/mnt/mac/Users/you/code/app          # that project, as the VM sees it
orbctl run -m edr-vm bash -lc "H=\$(printf %s '$P' | md5sum | cut -c1-12)
  mkdir -p $P/node_modules
  sudo mkdir -p /var/quiet/\$H/nm && sudo chown \$(id -u) /var/quiet/\$H/nm
  sudo mount --bind /var/quiet/\$H/nm $P/node_modules && cd $P && exec claude"
```

Measured on one Apple-silicon laptop (12 cores, macOS 27), one burst shape, two
repeats. A single case, and the burst is **synthetic** — each side writes to its own
`/tmp`, with no source reads, lockfile writes or git traffic. Treat the numbers as
an upper bound, not a measured session:

| Where | Wall | Sensor CPU |
|---|---:|---:|
| Host, native | 1,900 ms | 6,000 ms |
| VM, writing to the shared host filesystem | 485 ms | 800 ms |
| VM, build dirs on VM-local storage | 207 ms | 310 ms |

- Processes only: **3.9x less wall, 7.5x less sensor CPU.**
- Processes and build output: **9.2x less wall, 19x less sensor CPU.**

A large reduction, **not zero**. Lockfiles, post-install scripts writing outside the
build dirs, git operations and source reads over the shared mount still produce host
events. Nor is the latest figure attributable to the sensor alone: only the sensor-CPU
column isolates it.

## Verify it, do not assume it

```sh
orbctl run -m edr-vm bash -lc 'mountpoint -q /mnt/mac/Users/you/code/app/node_modules &&
  df -h /mnt/mac/Users/you/code/app/node_modules'     # expect the VM disk
orbctl run -m edr-vm bash -lc 'echo probe > /mnt/mac/Users/you/code/app/node_modules/probe.txt'
ls -A ~/code/app/node_modules && rm -f ~/code/app/node_modules/probe.txt
```

A fresh host dir stays empty; a populated one still shows its old contents under the
mount. Either way the host must not see `probe.txt`. If it does, the mount did not
take and the build is still churning the host.

## Traps

- **Offload only reproducible output.** Never `src/`, tests, config or lockfiles.
- **Never offload a git-tracked directory** such as a committed `dist/` or
  `vendor/`. Inside the VM `git status` reports mass changes and a commit there can
  delete the tracked files. Check with `git check-ignore -q <dir>`.
- **Only directories that already exist get mounted**, apart from `node_modules`. A
  project's first `.next` or `.turbo` run still writes to the host.
- **Host tools go blind.** An IDE, language server or host-side deploy reading an
  offloaded `node_modules` sees an empty or stale tree.
- **Mounts do not survive a VM restart**, and nothing reports it: the next build
  silently runs on the host and the saving vanishes.
- **Deleting or rebuilding the VM destroys the offloaded data.** Fine for output,
  fatal for stateful generated trees such as a generated database client.
- **`rm -rf node_modules` and `git clean -fdx` can fail with `EBUSY`** on a mount
  point. Unmount first.
- **A GUI launcher does not read shell rc files**, so a `claude` shell function
  covers interactive terminals only; IDE and dock launches still start the host
  binary at the old cost.
- **OrbStack 2.2.5 accepts `machine.<name>.cpu` / `memory_mib` and does not apply
  them** to an existing machine. Enforce the ceiling inside the VM.
