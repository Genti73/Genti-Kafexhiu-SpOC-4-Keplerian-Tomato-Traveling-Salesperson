# Keplerian Tomato Traveling Salesperson (SpOC 4, Challenge 2)

Solution for the Keplerian Tomato Traveling Salesperson Problem (KTTSP) from ESA's Space Optimisation Challenge 4 (SpOC 4, GECCO 2026).

**Author:** Genti Kafexhiu (individual work)

**Course:** Algorithm Design and Analysis (Dizajni dhe Analiza e Algoritmeve)

**Problem statement and official files:** https://github.com/esa/SpOC4 (Challenge 2)

## The problem in one paragraph

N tomatoes orbit the Moon on fixed Keplerian orbits. A spacecraft must visit every tomato exactly once and finish as early as possible. A transfer from tomato i to tomato j, departing at time t with time of flight tof, is a Lambert problem whose total ΔV depends on both t and tof. Every transfer must cost at most ΔV_max = 100 m/s, except for at most E = 5 transfers that may cost up to 600 m/s. Waiting at a tomato is free. The objective is the arrival time at the last tomato. It resembles a Traveling Salesperson Problem, but the edge costs are time-dependent and most edges are infeasible.

## Results

| Instance | Tomatoes | Best total time f | Method | Status |
|---|---|---|---|---|
| easy (= small) | 49 | **116.74 days** | DFS with memoisation on precomputed edge tables, then continuous time refinement | valid (own validator) |
| easy, no tables | 49 | 123.03 days (118.13 with an earlier revision of the script) | lazy beam search (no precomputation) | valid (own validator) |
| medium | 181 | **221.92 days** | lazy beam search with plane-sweep rules | valid (own validator) |
| hard (= large) | 1051 | **344.85 days** | phased greedy sweep over all candidates (`fastsweep.py`), 4 exceptions used | valid (official evaluator class, `check_official.py`) |

Solutions with f = 117.04 and f = 117.38 on easy were also confirmed with the official evaluator class (`kttsp_udp.py`, copied from the ESA repository). The hard solution (`solutions/hard_f344.850.json`) was confirmed with the same class: permutation, ΔV and time constraints are all satisfied. All final solutions can be re-checked with the commands in "Verification" below. Solutions are stored in `solutions/`.

For context, the best score on the public leaderboard for small is around 101 days and for large 272.712 days; this repository's results are not claimed to be ranked there.

## Main ideas

* **A lower bound on ΔV from angular momentum.** A burn at radius r changes the angular momentum by at most r·|Δv|, and the Lambert arc conserves it. Hence ΔV ≥ |h_j − h_i| / r_max. This depends only on the orbital planes, not on time, so it cheaply discards almost all pairs (only ~6% of ordered pairs of easy can ever be cheap).
* **Structure of the instances.** All tomatoes share (almost) the same node line, so the plane is set by the inclination. Tomatoes form three clusters (inclination ≈ 0, π/2, π), each with a group of low-orbit tomatoes, linked by a "staircase" of single tomatoes with equal inclination steps (6° in easy, 3° in medium, about 1.2° in hard). Low-orbit groups can only be entered and left with the special high-ΔV transfers, which explains why the budget of 5 exceptions is almost fully used.
* **Earliest arrival is always best** (waiting is free), which gives a dominance rule that makes an exhaustive memoised search possible on precomputed tables.
* **Continuous refinement.** For a fixed visiting order, taking the earliest possible arrival at every hop is optimal; a fine local search of departure time and time of flight recovers what a coarse table loses.
* For larger instances, evaluate transfers lazily (only for a few candidate successors chosen with the lower bound) inside a beam search, with rules that exploit the staircase.

### Hard instance (1051 tomatoes)

The hard instance has 601 high-orbit tomatoes (three dense clusters of about 155-160 plus a staircase of 131 single tomatoes) and three low-orbit groups of 150 at inclinations ≈ 0, π/2 and π. The lazy beam search failed on it: choosing the 6 successors with the smallest lower bound is a poor proxy for time, and it also wasted exceptions on high-to-high hops, which made the remaining low-orbit groups unreachable.

`fastsweep.py` replaces it with a fixed macro plan that needs only 4 of the 5 exceptions:

1. visit the low group at inclination 0 (all 150 tomatoes),
2. exception transfer to the high orbit, sweep the high cluster at 0 and the staircase up to π/2,
3. exception transfer into the low group at π/2 (150 tomatoes), exception transfer back,
4. sweep the high cluster at π/2 and the staircase up to π, then the high cluster at π,
5. exception transfer into the low group at π and finish there.

Inside each phase the next tomato is chosen among **all** unvisited candidates allowed by the lower bound (in the sweep phases only those inside an inclination window, so no tomato is left behind), ranked by a cheap geometric estimate and evaluated by an earliest-arrival search with pruning against the best arrival found so far. Time spent per phase: low group about 10 days, high cluster about 26 days, staircase about 1.7 days per tomato. The staircase is the bottleneck: its transfers sit at ΔV ≈ 99 m/s and need 1-3 days each because a single tomato must be caught at the right phase.

`beamstair.py` is an experimental beam search for the staircase segments; with a wider window it did not improve on the greedy choice in the tests that were run, so it is not part of the final result.

## Repository layout

The scripts import each other and read files with relative paths, so the layout is intentionally flat.

| Purpose | Files |
|---|---|
| Problem data | `problems/easy.kttsp`, `problems/medium.kttsp`, `problems/hard.kttsp` |
| Utilities (from ESA, header patched) | `utils_users.py`, `kttsp_udp.py` (official evaluator), `submission_helper.py` |
| Validation | `validator.py`, `check_official.py`, `check_margin.py` |
| Analysis of the problem | `explore1.py` ... `explore5.py`, `analyze_instance.py`, `diag_bridges.py`, `probe_hop.py`, `compare_hops.py`, `check_path_fine.py`, `show_windows.py`, `check_missing_cross.py` |
| Edge-table construction | `build_table.py`, `build_exc_table.py`, `build_exc_hh.py`, `build_fine.py`, `extend_fine.py` |
| Solvers | `static_search.py`, `solver.py`, `solver_beam.py`, `solver_dfs.py`, `harvest_polish.py`, `lazy_beam.py` |
| Hard instance solver | `fastsweep.py` (library and phase logic), `run_all.py` (resumable driver), `save_sol.py` (state to JSON), `beamstair.py` (experimental) |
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

Quickest route (no precomputation), roughly 25 min for easy and 90 min for medium:

```
python lazy_beam.py problems\easy.kttsp   10 6 4 3 - 0.04 1
python lazy_beam.py problems\medium.kttsp 10 6 6 3 - 0.04 1
```

Arguments after the instance: beam width per family, easy successors, structural exception candidates, stranding penalty, resume file (`-` for none), interval tolerance, sweep on/off. The script validates its result and writes `best_lazy_<instance>_f<value>.json`.

Hard instance (single core, roughly 25-30 minutes in total):

```
python run_all.py 100000 fs_state.pkl
python save_sol.py fs_state.pkl best_fast_hard.json
python check_official.py best_fast_hard.json problems\hard.kttsp
python polish.py best_fast_hard.json 0.01 problems\hard.kttsp
```

`run_all.py` takes a time limit in seconds per call and a checkpoint file, and can be restarted: it continues from the stored state. `polish.py` is optional and recomputes every hop on a finer grid for the fixed order.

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

Both check the permutation, the departure ordering, the ΔV limits with at most E exceptions and the total time. Solutions keep a safety margin below the ΔV limits (0.02 m/s in the polished easy and medium solutions, 0.1 m/s in the hard solution before polishing).

## Limitations

* Results are heuristic. The memoised search is complete only when it exhausts the search space (the final runs were time-limited), and even then only with respect to the discretised edge tables, not the continuous problem. The lower-bound filter is a pruning device.
* The plane-sweep rules and the fixed macro plan for hard rely on the structure of the SpOC 4 instances (inclination staircase, three clusters with low-orbit groups).
* The hard result (344.85 days) is far from the best leaderboard value (272.712 days). The staircase, about 130 tomatoes at roughly 1.7 days each, accounts for most of the gap; a better choice of the staircase order is the main open improvement.

## Credits

The problem, instance files, `utils_users.py`, the evaluator class and the submission helper are by ESA's Advanced Concepts Team (SpOC 4). All solver code, analysis and documentation in this repository were written by the author.
