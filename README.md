# Keplerian Tomato Traveling Salesperson (SpOC 4, Challenge 2)

Solution for the Keplerian Tomato Traveling Salesperson Problem (KTTSP) from ESA's Space Optimisation Challenge 4 (SpOC 4, GECCO 2026).

**Author:** Genti Kafexhiu (individual work)
**Course:** Algorithm Design and Analysis (Dizajni dhe Analiza e Algoritmeve)
**Problem statement and official files:** https://github.com/esa/SpOC4 (Challenge 2)
**Detailed write-up of the approach (Albanian):** [docs/APPROACH_sq.md](docs/APPROACH_sq.md)

## The problem in one paragraph

N tomatoes orbit the Moon on fixed Keplerian orbits. A spacecraft must visit every tomato exactly once and finish as early as possible. A transfer from tomato i to tomato j, departing at time t with time of flight tof, is a Lambert problem whose total ΔV depends on both t and tof. Every transfer must cost at most ΔV_max = 100 m/s, except for at most E = 5 transfers that may cost up to 600 m/s. Waiting at a tomato is free. The objective is the arrival time at the last tomato. It resembles a Traveling Salesperson Problem, but the edge costs are time-dependent and most edges are infeasible.

## Results

| Instance | Tomatoes | Best total time f | Method | Status |
|---|---|---|---|---|
| easy (= small) | 49 | **116.74 days** | DFS with memoisation on precomputed edge tables, then continuous time refinement | valid (own validator) |
| easy, no tables | 49 | 123.03 days (118.13 with an earlier revision of the script) | lazy beam search (no precomputation) | valid (own validator) |
| medium | 181 | **175.31 days** | static-cost staircase TSP (`static_pipeline.py`), 4 exceptions used; the earlier lazy beam search gave 221.92 days | valid (official evaluator class) |
| hard (= large) | 1051 | **283.26 days** | phased sweep with the staircases solved as a static-cost TSP (`static_pipeline.py`), 4 exceptions used | valid (official evaluator class) |

Solutions with f = 117.04 and f = 117.38 on easy were also confirmed with the official evaluator class (`kttsp_udp.py`, copied from the ESA repository). The medium solution (`solutions/medium_f175.310.json`) and the hard solution (`solutions/hard_f283.260.json`) were confirmed with the same class: the permutation, ΔV and time constraints are all satisfied. All final solutions can be re-checked with the commands in "Verification" below. Solutions are stored in `solutions/`.

For context, the best scores on the public leaderboard are around 101 days for small and 272.712 days for large; this repository's hard result is about 4% above the latter. These results are not claimed to be ranked there.

## Main ideas

* **A lower bound on ΔV from angular momentum.** A burn at radius r changes the angular momentum by at most r·|Δv|, and the Lambert arc conserves it. Hence ΔV ≥ |h_j − h_i| / r_max. This depends only on the orbital planes, not on time, so it cheaply discards almost all pairs (only ~6% of ordered pairs of easy can ever be cheap).
* **Structure of the instances.** All tomatoes share (almost) the same node line, so the plane is set by the inclination. Tomatoes form three clusters (inclination ≈ 0, π/2, π), each with a group of low-orbit tomatoes, linked by a "staircase" of single tomatoes with equal inclination steps (6° in easy, 3° in medium, about 1.2° in hard). Low-orbit groups can only be entered and left with the special high-ΔV transfers, which explains why the budget of 5 exceptions is almost fully used.
* **Earliest arrival is always best** (waiting is free), which gives a dominance rule that makes an exhaustive memoised search possible on precomputed tables.
* **Continuous refinement.** For a fixed visiting order, taking the earliest possible arrival at every hop is optimal; a fine local search of departure time and time of flight recovers what a coarse table loses.
* For larger instances, evaluate transfers lazily (only for a few candidate successors chosen with the lower bound) inside a beam search, with rules that exploit the staircase.

### Hard instance (1051 tomatoes)

The hard instance has 601 high-orbit tomatoes (three dense clusters of about 155-160 plus a staircase of 131 single tomatoes) and three low-orbit groups of 150 at inclinations ≈ 0, π/2 and π. The lazy beam search failed on it: choosing the 6 successors with the smallest lower bound is a poor proxy for time, and it wasted exceptions on high-to-high hops, which made the remaining low-orbit groups unreachable.

**Macro plan (4 of the 5 exceptions are used).**

1. Visit the low group at inclination 0 (all 150 tomatoes).
2. Exception transfer to the high orbit, sweep the high cluster at 0 and the staircase up to π/2.
3. Exception transfer into the low group at π/2 (150 tomatoes), exception transfer back.
4. Sweep the high cluster at π/2 and the staircase up to π, then the high cluster at π.
5. Exception transfer into the low group at π and finish there.

**Greedy phases (`fastsweep.py`, 344.94 days).** Inside a cluster or low group the next tomato is chosen among *all* unvisited candidates allowed by the lower bound, ranked by a cheap geometric estimate and evaluated by an earliest-arrival search with pruning against the best arrival found so far. A low group takes about 10 days and a high cluster about 26 days, but the 131 staircase tomatoes cost about 1.6 days each and make up most of the total time: their transfers sit at ΔV ≈ 99 m/s and need 1-3 days because a single tomato must be caught at the right phase.

**Beam re-optimisation of the staircases (`improve.py`, 327.58 days).** A beam of width 1 ranks the candidates by arrival time plus a penalty of 0.3 days for every unvisited tomato of the segment that lies behind the candidate in inclination. Several window and penalty variants are tried and the best order is kept. The result of such heuristics varies by about ±8 days for almost identical settings, and wider beams or windows did not help.

**Staircases as a static-cost TSP (`static_pipeline.py` and `staticdp.py`, 283.26 days).** The decisive observation is that the duration of a transfer between two staircase tomatoes hardly depends on the departure time: for random pairs the correlation of the earliest-arrival duration is 0.98 between two epochs one day apart and 0.93 for epochs 30 days apart (median change 0.28 days over 30 days), because the relative geometry of two near-circular orbits with almost equal radius changes only slowly. The staircase is therefore a Hamiltonian-path problem with an almost static cost matrix, and the variation seen above came from the choice of the order, not from timing. For each staircase segment:

1. For every ordered pair with lower bound ΔV ≤ 85 m/s (about 850 pairs per segment) compute the earliest-arrival duration with a coarse Lambert grid (0.1 d departures, 0.05 d flights), at a reference epoch that follows the expected progress along the staircase.
2. Find the cheapest Hamiltonian path with a dynamic programme / beam (state = current tomato, lowest unvisited tomato, bitmask of the visited tomatoes in a window of 9 steps), with no Lambert call during the search. The end tomato is restricted to those from which the next phase can start.
3. Recompute the real times for that order on a fine grid (`replay`), then repeat step 1 with the reference epochs taken from this schedule (second pass) and keep the better result.

The first staircase segment dropped from 142.6 days (best heuristic variant) to 125.0 days, and the whole route from 327.58 to 283.26 days. Clusters and low-orbit groups are still solved greedily.

### Medium instance (181 tomatoes)

Medium has the same structure as hard on a smaller scale: three low-orbit groups of 20, three high clusters of 22-24 and a staircase of 53 single tomatoes with 3° (0.052 rad) steps, so only tomatoes at most 3 steps apart can be linked with ΔV ≤ 100 m/s. The same pipeline is run from scratch (`python static_pipeline.py - ...`): low group at 0, exception transfer, high cluster at 0, first staircase (static-cost TSP), low group at π/2, high cluster at π/2, second staircase (static-cost TSP), high cluster at π and the low group at π (4 exceptions). This reduced the result from 221.92 to 175.31 days. The two staircases take 108 of the 175 days (about 2 days per tomato), the clusters 48 days and the low groups 10 days. Things that did not change the result: a finer grid for the pair costs, a second cost pass, `polish.py`, and a static-cost TSP with local search for the clusters (about 0.3 days better on cluster 0, not used). Other start tomatoes in the first low group gave 175.31 or 176.91 days.

## Repository layout

The scripts import each other and read files with relative paths, so the layout is intentionally flat.

| Purpose | Files |
|---|---|
| Problem data | `problems/easy.kttsp`, `problems/medium.kttsp`, `problems/hard.kttsp` |
| Utilities (from ESA, header patched) | `utils_users.py`, `kttsp_udp.py` (official evaluator), `submission_helper.py` |
| Validation | `validator.py`, `check_official.py`, `check_margin.py` |
| Analysis of the problem | `explore1.py` ... `explore5.py`, `analyze_instance.py`, `diag_bridges.py`, `probe_hop.py`, `compare_hops.py`, `check_path_fine.py`, `show_windows.py`, `check_missing_cross.py` |
| Edge-table construction | `build_table.py`, `build_exc_table.py`, `build_exc_hh.py`, `build_fine.py`, `extend_fine.py` |
| Solvers (easy, medium) | `static_search.py`, `solver.py`, `solver_beam.py`, `solver_dfs.py`, `harvest_polish.py`, `lazy_beam.py` |
| Solvers (hard) | `fastsweep.py` and `run_all.py` (greedy phases), `save_sol.py` (state to JSON), `beamstair.py` and `improve.py` (beam re-optimisation), `static_pipeline.py` and `staticdp.py` (static-cost staircases, best result) |
| Refinement | `polish.py` |
| Submission | `make_submission.py`, `make_submission_large.py` |
| One-off patch scripts | `patch_*.py` (kept as a record of the development steps) |
| Solutions | `solutions/*.json` |

## Reproducing the results

Environment (Windows, Anaconda/Miniconda):

```
conda create -n tomato python=3.10
conda activate tomato
conda install -c conda-forge "pykep<3" numpy matplotlib
```

pykep must be version 2.x.

Lazy beam search for easy and medium (earlier approach, no precomputation), roughly 25 min for easy and 90 min for medium:

```
python lazy_beam.py problems\easy.kttsp   10 6 4 3 - 0.04 1
python lazy_beam.py problems\medium.kttsp 10 6 6 3 - 0.04 1
```

Arguments after the instance: beam width per family, easy successors, structural exception candidates, stranding penalty, resume file (`-` for none), interval tolerance, sweep on/off. The script validates its result and writes `best_lazy_<instance>_f<value>.json`.

Hard instance (single core; roughly 25-30 minutes for `run_all.py` and about 10 more for `static_pipeline.py`):

```
python run_all.py 100000 fs_state.pkl
python save_sol.py fs_state.pkl best_fast_hard.json
python static_pipeline.py best_fast_hard.json best_static_hard.json 100000 1
python check_official.py best_static_hard.json problems\hard.kttsp
python make_submission_large.py best_static_hard.json
```

`run_all.py` and `static_pipeline.py` take a time limit in seconds per call and can be restarted with the same command: they continue from the stored state (`fs_state.pkl`, `<output>_state.pkl`). The last argument of `static_pipeline.py` is the number of processes used for the pair costs. It keeps the first 305 tomatoes of the input solution and rebuilds everything after them.

Medium instance (about 3 minutes, single core; `-` means start from scratch):

```
set KTTSP_INST=problems/medium.kttsp
set KTTSP_DLB=95
set KTTSP_TOFMAX=8
set KTTSP_PASSES=1
python static_pipeline.py - best_static_medium.json 100000 1
python check_official.py best_static_medium.json problems\medium.kttsp
```

The environment variables of `static_pipeline.py` and its modules (defaults in brackets): `KTTSP_INST` (problems/hard.kttsp), `KTTSP_DLB` (85, maximum lower bound of the pairs whose cost is computed), `KTTSP_TOFMAX` (4.5, longest flight in days), `KTTSP_PASSES` (2), `KTTSP_START` (0, index of the first tomato in the low group at 0) and `KTTSP_PCGRID` (0.1,0.05, departure and flight step of the pair costs). Open a new prompt, or clear them with `set KTTSP_INST=`, before running the hard instance again.

Table-based route for easy (several hours of computation):

```
python explore1.py                  # coarse minimum-ΔV matrix
python explore5.py                  # confirmed cheap pairs (easy_union.npz)
python build_table.py               # cheap-transfer table
python build_exc_table.py           # exception table, low <-> high orbit
python build_exc_hh.py              # exception table inside the high orbit
python build_fine.py easy           # finer tables (0.02 d)
python build_fine.py exc
python extend_fine.py easy          # horizon 150 d, flights up to 10 d
python extend_fine.py exc
# copy edge_table_*_fine2.npz to edge_table_easy.npz / edge_table_exc.npz
python solver_dfs.py 300            # exhaustive memoised search
python polish.py best_solution.json 0.01
```

## Verification

```
python validator.py solution.json problems\easy.kttsp          # own validator (prints every hop)
python check_official.py solution.json problems\easy.kttsp     # official evaluator class
```

Both check the permutation, the departure ordering, the ΔV limits with at most E exceptions and the total time. Solutions keep a safety margin below the ΔV limits (0.02 m/s for the polished easy and medium solutions, 0.1 m/s for the hard solution).

## Limitations

* Results are heuristic. The memoised search is complete only when it exhausts the search space (the final runs were time-limited), and even then only with respect to the discretised edge tables, not the continuous problem. The lower-bound filter is a pruning device.
* The plane-sweep rules and the fixed macro plan for hard and medium rely on the structure of the SpOC 4 instances (inclination staircase, three clusters with low-orbit groups).
* The hard result (283.26 days) is about 10 days above the best leaderboard value (272.712 days). The static-cost model for the staircases uses coarse costs at reference epochs, and the clusters and low-orbit groups are still greedy; applying the same idea to them is the main open improvement. One of the 5 allowed exceptions is not used.

## Credits

The problem, instance files, `utils_users.py`, the evaluator class and the submission helper are by ESA's Advanced Concepts Team (SpOC 4). All solver code, analysis and documentation in this repository were written by the author.
