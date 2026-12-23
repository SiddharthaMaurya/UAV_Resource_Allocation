<<<<<<< HEAD
README.md


UAV Resource Allocation
A Python-based simulation project for task allocation across Unmanned
Aerial Vehicles (UAVs). The simulator evaluates available UAVs and
selects a suitable UAV for each task using a priority-aware utility
function while considering distance, communication throughput, delay,
CPU capacity, and battery availability.

Project type: Academic mini project
Language: Python
Main goal: Simulate and evaluate resource-aware task allocation in
UAV networks.

Features
Generates tasks with different sizes, CPU-cycle requirements,
priorities, and deadlines.

Models multiple UAVs with different positions, CPU capabilities,
bandwidth, transmit power, and battery levels.

Estimates UAV-to-user distance, communication throughput,
transmission delay, computation delay, and energy consumption.

Uses a utility-based allocation strategy that considers throughput,
delay, energy, and task priority.

Checks task deadlines, available CPU capacity, and battery
constraints before allocating a task.

Tracks successful and failed allocations and the number of tasks
assigned to each UAV.

Exports allocation results to allocation_results.csv.

Generates visualizations for:

Task distribution across UAVs

Initial versus remaining UAV battery

Successful versus failed task allocations

How It Works
For each generated task, the allocator evaluates the candidate UAVs:

Check availability: Skip UAVs with no remaining battery.

Check CPU capacity: Verify that the UAV can accommodate the task
under the simulation's CPU-load limit.

Estimate communication and computation: Calculate distance,
throughput, transmission delay, and computation delay.

Check deadline and battery: Reject candidates that cannot meet
the task deadline or do not have enough estimated battery capacity.

Calculate utility: Score eligible UAVs using a weighted utility
function.

Select a UAV: Allocate the task to the eligible UAV with the
highest utility.

Update resources: Increase the selected UAV's current load and
deduct estimated energy use from its battery.

Record results: Save the task outcome and update the simulation
statistics.

The utility model currently rewards throughput and penalizes normalized
delay and energy consumption. Task priority is also included in the
utility calculation.

Important: This is a simulation model. Values and equations are
implementation assumptions and should not be interpreted as measurements
from real UAV hardware. Check the source code and project report for the
exact model used.

Project Structure
UAV_Resource_Allocation/
├── main.py                  # Runs the simulation and reports results
├── uav.py                   # UAV model and UAV data utilities
├── task.py                  # Task model and task generation
├── priority_allocator.py    # Utility calculation and task allocation logic
├── visualize.py             # Plots simulation results
├── allocation_results.csv   # Generated allocation report (after running)
├── task_allocation.png      # Generated task distribution plot
├── battery_levels.png       # Generated battery comparison plot
└── success_rate.png         # Generated success/failure plot
The generated CSV and image files appear after the simulation runs.
Depending on your local setup, your repository may also contain input
datasets or additional helper files.

Requirements
Python 3.10 or later recommended

matplotlib

Install the dependency:

python -m pip install matplotlib
If your project uses a virtual environment, activate it before
installing dependencies or running the program.

Run the Project
Clone your repository:

git clone <YOUR_GITHUB_REPOSITORY_URL>
Move into the project directory:

cd UAV_Resource_Allocation
Install the dependency:

python -m pip install matplotlib
Run the simulation:

python main.py
The program prints allocation decisions and summary statistics in the
terminal. It also writes the allocation report to
allocation_results.csv and opens the result plots. Close each plot
window to continue if the program appears to pause.

Output and Evaluation
1. Allocation results --- allocation_results.csv
The CSV records each task's details and allocation status. Current
columns include:

Task ID

Size (MB)

CPU Cycles

Priority

Deadline

Allocated UAV

Status

2. Task allocation plot --- task_allocation.png
Shows how many tasks were assigned to each UAV.

3. Battery levels plot --- battery_levels.png
Compares each UAV's initial battery level with its remaining battery
after allocation.

4. Success rate plot --- success_rate.png
Shows the proportions of successfully allocated tasks and failed tasks
for the run.

Because tasks are generated randomly, results can vary between runs. Use
the same task set and the same initial UAV state when comparing
allocation strategies.

Current Simulation Considerations
The user location and several radio/resource parameters are
configured in the Python source files.

CPU capacity, energy consumption, and battery capacity are
simplified simulation models.

A task that cannot meet the deadline or resource constraints may
remain unallocated.

The current implementation is intended for academic simulation and
demonstration, not direct deployment on real UAV hardware.

Possible Future Improvements
Compare the priority-based allocator with a baseline strategy using
the same tasks and initial UAV conditions.

Add reproducible random seeds and configurable simulation
parameters.

Improve and validate the communication, energy, and battery models
against the selected research paper.

Evaluate additional metrics such as average delay, total energy
consumption, throughput, and per-priority success rate.

Add more UAVs, user locations, and larger task workloads.

Add automated tests and dependency management with a
requirements.txt file.

Research Reference
If this project is being implemented against the selected base paper,
include the paper's full title, authors, journal, year, and DOI in your
report and verify that the implementation matches the paper's equations.

Base-paper DOI supplied for this project: 10.1109/JIOT.2025.3597502

Author
Siddhartha Maurya
=======
# UAV Resource Allocation — AMORA Framework

Python simulation, benchmarking, and statistical evaluation framework for **Adaptive Multi-Objective Resource Allocation (AMORA)** in heterogeneous Unmanned Aerial Vehicle (UAV)-assisted Mobile Edge Computing (MEC) networks.

---

## 1. Research Overview & Key Novelty

Traditional UAV task offloading heuristics optimize single metrics (e.g., **Greedy Throughput** maximizes wireless rate, causing hot-spot overloading and rapid UAV battery exhaustion) or enforce rigid balancing (**Round-Robin**, which ignores channel quality and task deadlines). Even static multi-objective utility schemes rely on fixed priority weights that fail to adapt as UAV batteries deplete or compute queues saturate.

**AMORA (`AMORAAllocator`)** introduces a **state-conditioned adaptive multi-attribute utility framework** with:
1. **Hard QoS & Resource Admission Control:** Enforces battery availability, per-slot CPU cycle capacity (`10 s` scheduling slot), energy feasibility, and strict task deadline satisfaction prior to scoring.
2. **4-Objective Bounded Utility Formulation:** Jointly evaluates normalized wireless throughput ($S_{\text{thr}}$), deadline slack ($S_{\text{del}}$), combined task energy efficiency & post-task residual battery health ($S_{\text{eng}}$), and projected CPU load balance ($S_{\text{load}}$).
3. **Triple-Trigger State-Adaptive Weight Modulation:** Dynamically shifts the unified task-level weight vector $\mathbf{w}(t, \mathcal{U})$ based on:
   - **Deadline Urgency** ($\delta_t$): prioritizes low-latency UAVs for tight-deadline / High-priority tasks,
   - **Fleet Battery Stress** ($\bar{d}_B$, weighted toward the weakest UAV): elevates energy & battery preservation as batteries deplete, extending network lifetime,
   - **Fleet CPU Congestion** ($\bar{\rho}$): elevates load balancing as average slot utilization rises.
4. **Pareto-Consistent Candidate Comparison:** Evaluates all candidate UAVs under the same state-adapted normalized weights per task, preventing per-UAV weight distortion while preserving monotonic battery protection.

---

## 2. Project Structure

| File | Purpose |
| :--- | :--- |
| [uav.py](uav.py) | `UAV` state model (3D coordinates, battery %, CPU GHz, bandwidth, Tx power, noise figure, slot load reset) |
| [task.py](task.py) | `Task` generator supporting fixed hotspot and spatially distributed ground users (`spatial=True`) |
| [priority_allocator.py](priority_allocator.py) | Urban Air-to-Ground LoS/NLoS Shannon channel, delay/energy physics, `PriorityAllocator`, `GreedyThroughputAllocator`, `RoundRobinAllocator` |
| [amora_allocator.py](amora_allocator.py) | `StaticMOAllocator` (non-adaptive ablation baseline) and `AMORAAllocator` (proposed adaptive algorithm) |
| [main.py](main.py) | 5-algorithm single-slot benchmark, CSV export (`algorithm_comparison.csv`), and summary plots |
| [experiment.py](experiment.py) | 100-seed spatial scaling study (`10–50` tasks) + 50-mission multi-slot lifetime study (`40` slots × `10` tasks) + paired t-test & Wilcoxon significance testing |
| [visualize.py](visualize.py) | Publication-ready figures saved to `plots/` and root PNGs |
| [communication_test.py](communication_test.py) | Standalone Air-to-Ground channel validation across the 5 UAVs |
| [diagnostic.py](diagnostic.py) | Per-task/per-UAV feasibility diagnostic table |
| [tests/test_allocation.py](tests/test_allocation.py) | Unit tests covering physics, constraints, AMORA monotonicity, and end-to-end runs |

---

## 3. Experimental Findings (Reproducible)

### A. Multi-Slot Battery-Constrained Mission (`50` Missions × `40` Slots × `10` Spatial Tasks/Slot)
From [multislot_summary.csv](multislot_summary.csv) and [statistical_tests_multislot.csv](statistical_tests_multislot.csv):

| Algorithm | First Depletion Slot (Mean ± Std) | Avg Jain's Fairness | High-Priority Success (%) | High-Priority Avg Delay (s) |
| :--- | :---: | :---: | :---: | :---: |
| Round-Robin | 15.20 ± 1.36 | 0.5545 ± 0.0194 | 69.17% | 6.1726 s |
| Greedy Throughput | 14.10 ± 0.99 | 0.4459 ± 0.0093 | 66.76% | 5.3651 s |
| Priority-Based | 15.92 ± 1.21 | 0.4699 ± 0.0090 | 66.40% | 5.3100 s |
| Static-MO (Ablation) | 22.36 ± 0.72 | 0.5747 ± 0.0124 | 67.35% | 5.1276 s |
| **AMORA (Proposed)** | **22.76 ± 0.62** | **0.5814 ± 0.0148** | **67.44%** | **5.1092 s** |

- **+61.4% fleet lifetime** vs. Greedy ($+8.66$ slots, $p < 0.0001$), **+49.7%** vs. Round-Robin ($p < 0.0001$), **+43.0%** vs. Priority-Based ($p < 0.0001$), and statistically significant gain over Static-MO ablation ($p = 0.000105$).
- Highest **Jain's Fairness Index** (`0.5814`, $p \le 2\times 10^{-6}$ vs. all baselines) and lowest **High-Priority Avg Delay** (`5.1092 s`).

### B. Heavy-Load Scaling (`100` Seeds, Spatial Users, [repeated_experiment_results.csv](repeated_experiment_results.csv))
- At **40 tasks/slot**: AMORA achieves `55.13%` success vs. Greedy `54.13%` ($p = 0.000285$) and Priority `54.38%` ($p = 0.002589$).
- At **50 tasks/slot**: AMORA achieves `45.58%` success vs. Greedy `43.96%` ($p < 10^{-6}$) and Priority `44.80%` ($p = 0.001415$), with the lowest energy per successful task (`11.56 J`).

---

## 4. Quick Start

```bash
pip install -r requirements.txt

# 1. Validate the Air-to-Ground communication model
python communication_test.py

# 2. Run single-slot 5-algorithm comparison
python main.py

# 3. Run full Monte Carlo scaling, multi-slot lifetime, statistical tests & plots
python experiment.py

# 4. Run automated unit tests
python -m unittest discover -s tests -v
```

Generated figures are saved in [plots/](plots/):
- `plots/algorithm_comparison.png`
- `plots/scaling_comparison.png`
- `plots/multislot_lifetime.png`
- `plots/ablation_priority_qos.png`
>>>>>>> 0df902e (Added a 3rd algorithm amora - adaptive multi-objective resource allocation)
