---
title: Bucket coverage — simulation runbook
status: draft
date: 2026-12-02
provenance: agent
---

> **Provenance: agent.** Written 2026-12-02 by an agent (Claude Code), at Barnabé's request, so that an Amp agent can provision a new machine and run the simulations that [bucket coverage](README.md) needs. Yann told Barnabé to load the repo into Amp and take it from there. The flags and paths below were checked against the repo on that day. Nothing here has been run, and Yann has not reviewed it.

# Simulation runbook: what 1 Gbit aggregators miss at 6,250 votes per subnet

**Read first:** [`AGENTS.md`](../../../AGENTS.md), then [the bucket coverage note](README.md), then the [one-subnet study](../../pq-gasper/gossipsub/results/pq-gasper-one-subnet.md), whose setup this reuses. Its tooling is in [`research/pq-gasper/gossipsub/`](../../pq-gasper/gossipsub/): [`sim/`](../../pq-gasper/gossipsub/sim/README.md) (generator, node, Shadow patches) and [`p2psims/`](../../pq-gasper/gossipsub/p2psims/README.md) (run scripts and analysis as they ran on Yann's machine). [`p2psims/analysis/results-notes.md`](../../pq-gasper/gossipsub/p2psims/analysis/results-notes.md) is the run registry, with memory and wall times.

## The question

The bucket model ([`model.py`](model.py)) needs three inputs that no run has measured:

1. **Per-node miss rate.** The share of a subnet's votes that a 1 Gbit node has not received at an aggregator's cutoff: 1.8, 2.4, 3.0 and 3.6 s after the votes go out (the `pq` spec's four tiers), and at 6 and 12 s for longer windows.
2. **Shared misses.** For k = 1 to 6 nodes drawn by stake among the 1 Gbit nodes, the share of votes that none of them holds at each cutoff. And the votes that every 1 Gbit node missed, by the link class of their signer.
3. **How these move with load and forwarding.** At 1,600, 3,200 and 6,250 votes per subnet. And with and without home nodes forwarding.

The study measured something else: whether 99 % of every link class held every vote at 8.0 s. Its 1 Gbit nodes missed 0.020 % of 1,600 votes at that point.

## Rules that apply here

- **The node list.** The runs sample hosts from a mainnet crawl, which is Barnabé's `nodes.csv` (the study called it `data/f9ba162f-nodes.csv`). It maps validators to nodes, so it must never be committed, pushed, pasted into an issue or a prompt, or left on a shared disk. Copy it to the machine out of band (`scp`), into `data/`, which is outside the repo checkout. Check it is the same file: the sha256 of its `validator_count` column, written as `validator_count\n` followed by one value per line in file order each ending in `\n`, is `1f17ea053564d7412f4a082e2fd58bc1108eeb88648497baee31302146a0bfa7` ([`p2psims/README.md`](../../pq-gasper/gossipsub/p2psims/README.md)). Only aggregates computed from it may go in the repo, and whoever measured it is not named.
- **Run directories stay on the machine.** They are large (the study's came to 338 GB) and hold the sampled hosts. Commit scripts, configs without the CSV, and aggregate outputs only.
- **Conventions.** Files written by an agent say so (`provenance: agent`, and a note at the top). Commit messages start with the path and say who asked.

## 1. The machine

- **OS.** Linux, a distribution Shadow 3.3 supports ([install guide](https://shadow.github.io/docs/guide/install_dependencies.html)). Shadow does not run on macOS.
- **Size.** Yann's machine has 96 cores and 503 GiB, and the study used up to 48 cores per run (`taskset -c 48-95`). Known peaks: 512 hosts × 4 slots at full peer targets, 84 GiB; 2,048 hosts, 200 to 380 GiB, at 20 to 43 min of wall time per simulated slot. 512 hosts at 6,250 votes is about as many deliveries as 2,048 at 1,600, so plan for 256 GiB at the least and 512 GiB to be safe, 48 cores or more, and 2 TB of NVMe.
- **Kernel settings.** Those of Shadow's guide (open files, `vm.max_map_count` and the others it lists).

## 2. Build

Follow [`sim/README.md`](../../pq-gasper/gossipsub/sim/README.md#run). The study ran on the **rtt6** build: Shadow v3.3.0 with `sim/shadow-3.3-fixes.patch`, `sim/shadow-3.3-jitter.patch` and `sim/shadow-3.3-rtt6.patch` ([`p2psims/README.md`](../../pq-gasper/gossipsub/p2psims/README.md)). The README's build block applies only the first. On Yann's machine rtt6 was built from an rtt5b tree plus `rtt6_patch.py` (results-notes, "rtt6 build"). So first check whether `shadow-3.3-rtt6.patch` applies to a clean v3.3.0 after the other two, or whether the rtt2 to rtt5b patches come first. Do not go on until the build matches what the study ran.

Then `wbsim`: the patched libp2p-gossipsub 0.49.5 (lazy queue, then sim scoring), built with rustc 1.95.0, as in the README.

## 3. Adapt the scripts

`p2psims/runs/run_lever.sh` and `run_pq1600.sh` hardcode `/home/yann/p2p-ministry-gossip2000`, `data/f9ba162f-nodes.csv`, the Shadow install path and `taskset -c 48-95`. Make each a variable with the old value as its default, so the scripts still describe what ran on Yann's machine.

## 4. Two generator changes

Both go in `sim/` with their own flag, off by default, so old runs regenerate the same.

1. **Home nodes that do not forward.** `--freeride-share F` ([`perturb.py`](../../pq-gasper/gossipsub/sim/perturb.py), L265–269) makes a random share of all hosts non-forwarding. Add a flag that does the same for every host not on 1 Gbit, or a share of them. `pq1600.py` already reports such hosts as their own classes (`<link>-leaf`).
2. **Links from the staking survey.** Today a host is on 1 Gbit if it runs more than `--fast-above` validators, or by `--fast-share`, and on `--links` / `--links-novalidator` otherwise. Add an option that draws a home host's upload from the survey's distribution for its number of validators. The shares are in [the bucket coverage note](README.md#bandwidth-from-the-staking-survey). Pick the download in proportion, or from the survey's download column. Keep hosts above 100 validators on 1 Gbit.

## 5. Check the setup against a known result

Before any new run, repeat one of the study's runs with this build and compare with its report:

- the 512-host run at 400 signatures, 512 × 20 slots: worst slots 98.8 % (50/15, 1 of 86), 99.2 % (50/25), 100 % (1 Gbit), and 0.023 / 0.004 / 0 % of signatures missing, in the lever table of the [study](../../pq-gasper/gossipsub/results/pq-gasper-one-subnet.md), with the flags of its "Commands and files" section and `run_pq1600.sh`;
- then the 2,048-host run at 400 if the machine holds it.

The per-class figures should match the report to within what two seeds give. If they do not, stop and find out why. Yann knows this setup best.

## 6. The analysis: `bucket.py`

New, next to [`pq1600.py`](../../pq-gasper/gossipsub/p2psims/analysis/pq1600.py), which shows how to read a run (`analyze.read_cfg`, per-node event logs, first receipt per message, the `sched` of who publishes what and when). Same node-slot rules as `pq1600.py`: a node-slot counts if the host is online from slot start to the cutoff, and a node's own votes are left out.

For each run, slot from 2 on, and cutoff c in {1.8, 2.4, 3.0, 3.6, 6, 12} s after publishing starts:

| Output | Definition |
|---|---|
| Per-node miss, by link class | Votes of the slot not held at c, over the slot's votes. Mean, p50, p90, p99 over node-slots |
| Union miss of k aggregators | Draw k online 1 Gbit hosts in proportion to their validators (with `--fast-above`, these hold most stake), 1,000 draws per slot. Share of the slot's votes that none holds at c. Mean and p99, for k = 1 to 6 |
| Missed by every 1 Gbit node | Votes that no online 1 Gbit host holds at c, as a share of the slot's votes, split by the link class of the signer's host |
| Late signers | Votes not yet held by half the 1 Gbit hosts at c, by signer link class. This stands in for b in `model.py` |
| Worst slot | The largest union miss at k = 4 over slots, at each cutoff |

Print markdown tables, aggregates only. Check it on a small flood run first (the README's 512-host flood example), where the answer can be counted by hand.

## 7. The runs

Base: `run_pq1600.sh` flags (full realism, cf2 binary, rtt6 build), `--single-subnet 16 --batch 16 --msg-bytes 2404`, 512 hosts. Votes go out at `--publish-start 4.0` as in the study; cutoffs are measured from there. Set the deadline at 12 s after publishing starts (`--deadline-ms 16000`, which is absolute from slot start; `--rel-deadline-ms` counts from each message's own publish time instead) so that the long windows are logged. Check in `pq1600.py` and `analyze.py` that nothing else assumes the 8.0 s deadline. Slots: as many as memory allows, at least 8 after warm-up.

| # | Votes per subnet | Home forwarding | Links | Seeds | Why |
|---|---:|---|---|---|---|
| 0 | 6,250 | yes | study's | 1, 4 slots | Memory probe. Watch peak RSS (`memlog.sh`) and size the rest from it |
| 1 | 1,600 | yes | study's | 1 | Ties the new metrics to the study's 1,600 run |
| 2 | 3,200 | yes | study's | 1 | |
| 3 | 6,250 | yes | study's | 1, 2 | The main point |
| 4 | 6,250 | no (home nodes are leaves) | study's | 1, 2 | Does taking home nodes off forwarding protect the 1 Gbit nodes and the home signers? |
| 5 | 6,250 | yes | survey | 1 | Effect of the measured link mix |
| 6 | 6,250 | no | survey | 1 | |
| 7 | 6,250 | the better of 3 and 4 | study's | 1 | 1,024 hosts, if memory allows: does it hold at a larger network? |

Run them one at a time unless memory allows two. Then run `bucket.py` and `pq1600.py` on each.

## 8. What to bring back

- A results note in this folder (`results.md`, `provenance: agent`): the build and its check against the study, the runs with their flags, peak memory and wall time, the `bucket.py` tables, and what they mean for `model.py`'s inputs: the 1 Gbit miss rate, the shared misses and b.
- Rerun `model.py` with those inputs, and say whether f\* at k = 3 to 6 moves.
- The scripts and generator changes, committed. Not the node list, and not the run directories.
- Anything that did not match the study, stated as such.
