---
title: Bucket coverage
status: draft
date: 2026-12-02
provenance: agent
---

> **Provenance: agent.** Written 2026-12-02 by an agent, at Barnabé's request: he reframed the delivery problem of [Q22](../../open_questions.md) per bucket and asked what that buys, then asked for a proposal in the properties and a toy model. The framing and the quotes are his. The model, its numbers and the reading of them are the agent's. Nobody has reviewed them.
> - **The measured node list** was read from outside the repo. Only the aggregate figures below come from it, as [`AGENTS.md`](../../../AGENTS.md) asks. It has stake per node, as a count of validators, and no bandwidth.
> - **The miss rates** are the Shadow study's at 1,600 votes per subnet ([one-subnet study](../../pq-gasper/gossipsub/results/pq-gasper-one-subnet.md)). Everything else in [`model.py`](model.py) is a toy input. Nothing here is simulated or measured.

# Bucket coverage

## The reframing

`human` (Barnabé, 2026-12-02) The goal is not "getting each finality (FG) vote from the validator who signs it to that vote's aggregators in time, at a bandwidth every class of node can carry", but "ensuring with very high probability that votes from a bucket are aggregated in time". A bucket is "a set of votes meant to be aggregated by some aggregator". "Then we need to find the level of redundancy of aggregators given some assumptions on a distribution of stake and bandwidth resources across the nodes. In particular, it is too strong to assume that we need every node to be able to make perfect aggregates always."

What changes:

- **The test is the aggregators', not every node's.** The Shadow study passes a load only if 99 % of the nodes of every link class hold every vote. Under the reframing a node that does not aggregate may hold less. At 1,600 votes per subnet, 1 Gbit nodes missed 0.020 % of the votes, while home nodes missed 4.1 % and 12.8 %.
- **Stake picks the aggregators, and stake sits on the larger nodes.** So a draw by stake lands mostly on well-provisioned machines.
- **Redundancy is computed.** With a merge that unites, several partial aggregates of one bucket combine, and a vote is lost only if every aggregator of its bucket misses it.
- **Finality is a sum over buckets.** One bucket may fail. What has to hold is that a round's aggregated votes reach 2/3 of stake.

What it does not change: the bytes still move, an aggregator receives its whole topic, and a vote that leaves its signer late is missed by every aggregator.

## Stake per node, from the measured node list

13,613 nodes, of which 10,902 run validators, with 727,723 validators in all.

| Validators on the node | Share of nodes with validators | Share of stake |
|---|---:|---:|
| 1 | 19.5 % | 0.3 % |
| 2–8 | 56.1 % | 3.2 % |
| 9–32 | 12.7 % | 2.9 % |
| 33–128 | 4.9 % | 5.1 % |
| 129–512 | 4.1 % | 16.7 % |
| 513–2,048 | 2.2 % | 33.9 % |
| 2,049 and more | 0.6 % | 37.9 % |

The 1,000 largest nodes hold 91.7 % of the stake, and the 100 largest 45.8 %. If every node with 129 validators or more is fast, 88.5 % of the stake is on fast nodes, and 93.6 % from 33 validators up. That is an assumption: the list does not measure bandwidth.

## Bandwidth from the staking survey

The node list has no bandwidth. The [EthStaker Staking Survey 2026](https://github.com/ethstaker/staking-survey-data/blob/330caf184ae33e075b73985b0d330317fa29c84b/Staking-Survey-2026/2026-survey-dataset.csv) has home upload and download next to the number of validators a respondent runs with their own capital. Barnabé pointed to it on 2026-12-02, and noted that its respondents are self-selected. 284 respondents gave both an upload figure and a validator count. The upload used is the measured one where given (243), else the advertised one (41). Measured upload is a median 0.95 of advertised.

**Its bins matched to the node list's.** The survey counts validators per person, and the list counts them per node. They are put side by side as if a person ran one node.

| Validators | Nodes in the list | Stake in the list | Survey respondents |
|---|---:|---:|---:|
| 1–5 | 7,015 | 2.4 % | 162 |
| 6–15 | 2,099 | 2.5 % | 61 |
| 16–50 | 668 | 2.4 % | 29 |
| 51–100 | 287 | 2.9 % | 13 |
| More than 100 | 833 | 89.8 % | 19 |

So the survey speaks for the 10 % of stake on nodes of 100 validators or fewer, and for most of the nodes. It says almost nothing about the 90 % above, which 19 respondents represent.

**Upload of the respondents, by validators run:**

| Validators | n | < 15 | 15–25 | 25–50 | 50–100 | 100–500 | 500–950 | ≥ 950 Mbit/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1–5 | 162 | 7 % | 2 % | 11 % | 13 % | 26 % | 19 % | 21 % |
| 6–15 | 61 | 5 % | 5 % | 8 % | 8 % | 30 % | 25 % | 20 % |
| 16–50 | 29 | 0 % | 14 % | 14 % | 0 % | 28 % | 17 % | 28 % |
| 51–100 | 13 | 0 % | 0 % | 0 % | 15 % | 31 % | 46 % | 8 % |
| More than 100 | 19 | 5 % | 5 % | 0 % | 5 % | 16 % | 21 % | 47 % |

- **Below 100 validators, the number run hardly predicts the upload.** A node's size says little about its link in the home range.
- **The respondents' uplinks are well above EIP-7870's 25 Mbit/s.** 85 % have 40 Mbit/s or more and 70 % have 100 or more. That is the self-selected part: these are stakers who answer a staking survey.

**Upload needed, from the Shadow study.** A home class failed once forwarding one subnet took about half its uplink. At 1,600 votes per subnet that forwarding was about 17 to 21 Mbit/s over 4 to 8 s (115 % of 15, 85 % of 25), so passing takes about 40 Mbit/s of upload. If forwarding grows in proportion to the votes, 6,250 per subnet takes about 170 (the agent's extrapolation, not simulated).

**Share of stake and of nodes at or above an upload:**

| Upload at least, Mbit/s | 25 | 40 | 100 | 170 | 350 | 1,000 |
|---|---:|---:|---:|---:|---:|---:|
| Validator nodes (survey shares on the list's nodes) | 90 % | 85 % | 70 % | 62 % | 49 % | 21 % |
| Stake, nodes above 100 validators as surveyed | 89.7 % | 89.2 % | 83.2 % | 82.3 % | 76.1 % | 44.2 % |
| Stake, nodes above 100 validators taken as ≥ 1 Gbit | 99.2 % | 98.6 % | 97.4 % | 96.5 % | 95.0 % | 91.5 % |

What it means here:

- **For the aggregators, drawn by stake:** about 96 to 99 % of stake is on nodes that would keep up at 1,600 to 6,250 votes per subnet, if the large nodes are in data centres. That is the 98 % row of the toy runs below, where finality hardly depends on bandwidth.
- **For the mesh, which is counted in nodes:** about 62 % of validator nodes would keep up at 6,250 if all forward. If those below stop forwarding, most nodes still carry the subnet. The 2,711 nodes without validators in the list are not covered by the survey.
- **What this rests on.** The 170 Mbit/s is an extrapolation. An uplink also carries blocks, blobs and the execution layer. Validator counts understate stake once validators consolidate, in both sources alike. And the large nodes' links are assumed, not measured.

## The model

[`model.py`](model.py), stdlib, about 25 s. Each bucket has k aggregators drawn by stake.

- **Each aggregator** is faulty and silent with probability f (the faulty stake share). Otherwise it is down with probability o = 1 %, and otherwise it falls in a link class by stake share and misses that class's share of the bucket's votes.
- **Each vote.** A share b reaches no aggregator, on the signer's side. Otherwise each live aggregator misses it independently. Faulty validators do not vote.
- **Shocks.** With probability e a slot is degraded: miss rates × M and outage o_shock for every aggregator at once.
- **Finality.** A round of 8 slots × 64 buckets finalises if (1 − f) × the mean aggregated share of the buckets is at least 2/3. The probability that it does not is bounded above (Chernoff, exact for the law of a bucket).

The figure reported is **f\***: the largest faulty stake share at which a round fails with probability at most 10⁻⁹, about once in 3,000 years of 96 s rounds. The gadget itself tolerates 1/3. What networking costs is the distance from 1/3.

## What the toy runs show

**1. With stake as concentrated as measured, bandwidth hardly matters for finality.** f\* by aggregators per bucket, no shocks:

| 1 Gbit share of stake | k = 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| 98 % | 0.124 | 0.230 | 0.277 | 0.300 | 0.312 | 0.319 |
| 80 % | 0.120 | 0.228 | 0.276 | 0.300 | 0.312 | 0.319 |
| 50 % | 0.113 | 0.225 | 0.274 | 0.299 | 0.312 | 0.319 |

Multiplying every miss rate by 16, as a stand-in for a heavier subnet, lowers f\* at k = 4 from 0.300 to 0.299 at 98 % and to 0.281 at 80 %.

**2. What sets k is faulty aggregators.** A bucket is lost when all its k aggregators are faulty, with probability about f^k, so finality needs (1 − f)(1 − f^k) ≥ 2/3. That alone gives f\* = 0.184, 0.278, 0.312, 0.326, 0.331 and 0.332 for k = 1 to 6. The model is lower by the price of 10⁻⁹ over only 512 buckets per round. So k = 4 keeps about 0.30 of the gadget's 0.333, and k = 6 about 0.32.

**3. Correlated failures cost the most.** With a fifth of slots shocked (miss rates × 10, 30 % outage), f\* at k = 4 falls to 0.257 at 98 % fast stake and 0.193 at 50 %. Independent misses are the optimistic part of the model, and the measurement it needs most is how often slots go bad together, and how badly.

**4. A vote that leaves its signer late is not fixed by redundancy.** With b = 1 %, a given vote is missed 1 % of the time from k = 2 on, against 10⁻⁸ for k = 4 without it. That is a fairness question for home stakers, and it belongs to attestation broadcast, on the signer's side.

## What this needs next

The runs that would measure items 1 and 3 are planned in [`SIMULATION.md`](SIMULATION.md), a runbook for a new machine.

1. **Miss rates of the aggregator classes at the target load.** The 1 Gbit miss rate at 6,250 votes per subnet, or at whatever load Q22 settles on, with home nodes on and off forwarding. Only per-class rates are needed, and only for the classes that hold the stake.
2. **Bandwidth of the large nodes.** The survey covers the nodes of 100 validators or fewer, a self-selected sample of them. The 90 % of stake above is assumed to be on fast links. A measurement of those links, even coarse, would replace the assumption.
3. **Correlation.** How often a slot is bad for most aggregators at once, from the Shadow runs or from mainnet.
4. **The adversary.** f\* is for faulty stake drawn at random. With a public draw an attacker targets the drawn aggregators, and the figure is then the machine count of [DoS resilience](../../../properties/aggregation-broadcast.md), not f\*.
5. **k against cost.** Every aggregator of a bucket receives its whole topic, so k multiplies the nodes that carry it at full load, not the bytes on the topic.
