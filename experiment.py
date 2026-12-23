import copy
import csv
import math
import statistics

from scipy import stats

from main import create_uavs, run_algorithm, compute_jain_fairness
from task import Task
from priority_allocator import (
    PriorityAllocator,
    GreedyThroughputAllocator,
    RoundRobinAllocator,
)
from amora_allocator import StaticMOAllocator, AMORAAllocator
from visualize import (
    plot_scaling_experiments,
    plot_multislot_lifetime,
    plot_ablation_and_priority_qos,
)

# =====================================
# EXPERIMENT CONFIGURATION
# =====================================

NUMBER_OF_SCALING_RUNS = 100
TASK_COUNTS = [10, 20, 30, 40, 50]
STARTING_SEED = 42

NUMBER_OF_MULTISLOT_RUNS = 50
MAX_SLOTS = 40
TASKS_PER_SLOT = 10
DEPLETION_THRESHOLD_PCT = 5.0

PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def get_algorithms():
    return {
        "Round-Robin Allocator": RoundRobinAllocator(verbose=False),
        "Greedy Throughput Allocator": GreedyThroughputAllocator(verbose=False),
        "Priority-Based Allocator": PriorityAllocator(verbose=False),
        "Static-MO Allocator": StaticMOAllocator(verbose=False),
        "AMORA Adaptive Allocator": AMORAAllocator(verbose=False),
    }


def _safe_mean(values):
    return round(statistics.mean(values), 4) if values else 0.0


def _safe_std(values):
    return round(statistics.stdev(values), 4) if len(values) > 1 else 0.0


def _paired_significance(amora_vals, base_vals):
    """Return paired t-test and Wilcoxon signed-rank p-values."""
    diffs = [a - b for a, b in zip(amora_vals, base_vals)]
    if all(abs(d) < 1e-12 for d in diffs):
        return 1.0, 1.0

    _, t_p = stats.ttest_rel(amora_vals, base_vals)
    try:
        _, w_p = stats.wilcoxon(amora_vals, base_vals)
    except ValueError:
        w_p = 1.0

    t_p = 1.0 if math.isnan(t_p) else float(t_p)
    w_p = 1.0 if math.isnan(w_p) else float(w_p)
    return round(t_p, 6), round(w_p, 6)


# =====================================
# EXPERIMENT 1: TASK SCALING STUDY
# =====================================

def run_scaling_experiments(
    num_runs=NUMBER_OF_SCALING_RUNS,
    task_counts=TASK_COUNTS,
    spatial=True,
):
    all_results = []
    individual_results = []
    stat_rows = []

    tracked_metrics = [
        "Success Rate (%)",
        "High Priority Success (%)",
        "Medium Priority Success (%)",
        "Low Priority Success (%)",
        "High Priority Avg Delay (s)",
        "Total Energy (J)",
        "Average Energy per Successful Task (J)",
        "Average Delay (s)",
        "Average Throughput (Mbps)",
        "Jain Fairness Index",
        "Remaining Battery (%)",
        "Min Remaining Battery (%)",
    ]

    print("\n========== EXPERIMENT 1: TASK SCALING (SPATIAL USERS) ==========")

    for task_count in task_counts:
        print(f"\nTesting {task_count} tasks across {num_runs} seeds...")
        metrics = {
            name: {m: [] for m in tracked_metrics}
            for name in get_algorithms()
        }

        for run in range(num_runs):
            seed = STARTING_SEED + run
            tasks = Task.generate_tasks(task_count, seed=seed, spatial=spatial)
            tasks.sort(key=lambda t: PRIORITY_ORDER[t.priority])

            for name, allocator in get_algorithms().items():
                run_tasks = copy.deepcopy(tasks)
                result = run_algorithm(name, allocator, run_tasks, verbose=False)
                summary = result["summary"]

                individual_row = {
                    "Seed": seed,
                    "Task Count": task_count,
                    "Algorithm": name,
                }
                for metric in tracked_metrics:
                    val = summary[metric]
                    metrics[name][metric].append(val)
                    individual_row[metric] = val

                individual_results.append(individual_row)

            if (run + 1) % 25 == 0:
                print(f"  Completed {run + 1}/{num_runs} runs")

        for algo_name, algo_metrics in metrics.items():
            row = {
                "Algorithm": algo_name,
                "Task Count": task_count,
                "Number of Runs": num_runs,
                "Starting Seed": STARTING_SEED,
            }
            for metric_name, values in algo_metrics.items():
                row[f"{metric_name} Mean"] = _safe_mean(values)
                row[f"{metric_name} Std"] = _safe_std(values)
            all_results.append(row)

        # Statistical tests comparing AMORA vs each baseline
        amora_name = "AMORA Adaptive Allocator"
        for baseline in get_algorithms():
            if baseline == amora_name:
                continue
            for metric_name in (
                "Success Rate (%)",
                "High Priority Success (%)",
                "Jain Fairness Index",
                "Min Remaining Battery (%)",
                "Average Delay (s)",
            ):
                a_vals = metrics[amora_name][metric_name]
                b_vals = metrics[baseline][metric_name]
                t_p, w_p = _paired_significance(a_vals, b_vals)
                stat_rows.append({
                    "Task Count": task_count,
                    "Baseline": baseline,
                    "Metric": metric_name,
                    "AMORA Mean": _safe_mean(a_vals),
                    "Baseline Mean": _safe_mean(b_vals),
                    "Mean Diff (AMORA - Baseline)": round(
                        _safe_mean(a_vals) - _safe_mean(b_vals), 4
                    ),
                    "Paired t-test p": t_p,
                    "Wilcoxon p": w_p,
                    "Significant (p<0.05)": "Yes" if w_p < 0.05 else "No",
                })

    with open(
        "repeated_experiment_results.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=all_results[0].keys())
        writer.writeheader()
        writer.writerows(all_results)

    with open(
        "individual_experiment_results.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=individual_results[0].keys())
        writer.writeheader()
        writer.writerows(individual_results)

    with open(
        "statistical_tests_scaling.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=stat_rows[0].keys())
        writer.writeheader()
        writer.writerows(stat_rows)

    print("Saved repeated_experiment_results.csv, individual_experiment_results.csv, statistical_tests_scaling.csv")
    return all_results


# =====================================
# EXPERIMENT 2: MULTI-SLOT LIFETIME
# =====================================

def run_multislot_experiments(
    num_runs=NUMBER_OF_MULTISLOT_RUNS,
    max_slots=MAX_SLOTS,
    tasks_per_slot=TASKS_PER_SLOT,
):
    print("\n========== EXPERIMENT 2: MULTI-SLOT LIFETIME STUDY ==========")

    algo_names = list(get_algorithms().keys())
    trajectory_buckets = {
        algo: {
            slot: {"min_bat": [], "avg_bat": [], "cum_succ": []}
            for slot in range(1, max_slots + 1)
        }
        for algo in algo_names
    }
    mission_metrics = {
        algo: {
            "First Depletion Slot": [],
            "Cumulative Success Rate (%)": [],
            "High Priority Success (%)": [],
            "Medium Priority Success (%)": [],
            "Low Priority Success (%)": [],
            "High Priority Avg Delay (s)": [],
            "Average Energy per Task (J)": [],
            "Average Jain Fairness Index": [],
            "Final Min Battery (%)": [],
        }
        for algo in algo_names
    }

    for run in range(num_runs):
        base_seed = 1000 + run * 100
        slot_task_sets = []
        for slot in range(max_slots):
            tasks = Task.generate_tasks(
                tasks_per_slot, seed=base_seed + slot, spatial=True
            )
            tasks.sort(key=lambda t: PRIORITY_ORDER[t.priority])
            slot_task_sets.append(tasks)

        for name, allocator in get_algorithms().items():
            uavs = create_uavs()
            first_depletion_slot = max_slots
            depletion_recorded = False

            total_tasks_seen = 0
            total_tasks_ok = 0
            total_energy = 0.0
            slot_fairness = []
            prio_totals = {p: 0 for p in ("High", "Medium", "Low")}
            prio_ok = {p: 0 for p in ("High", "Medium", "Low")}
            prio_delay_sum = {p: 0.0 for p in ("High", "Medium", "Low")}

            for slot_idx, tasks in enumerate(slot_task_sets, start=1):
                for uav in uavs:
                    uav.reset_slot_load()

                slot_tasks = copy.deepcopy(tasks)
                res = run_algorithm(
                    name, allocator, slot_tasks, verbose=False, uavs=uavs
                )
                summ = res["summary"]

                total_tasks_seen += summ["Total Tasks"]
                total_tasks_ok += summ["Successful Tasks"]
                total_energy += summ["Total Energy (J)"]
                slot_fairness.append(summ["Jain Fairness Index"])

                for p in ("High", "Medium", "Low"):
                    prio_totals[p] += res["priority_stats"][p]["total"]
                    prio_ok[p] += res["priority_stats"][p]["success"]
                    prio_delay_sum[p] += res["priority_stats"][p]["delay_sum"]

                min_bat = min(u.battery for u in uavs)
                avg_bat = sum(u.battery for u in uavs) / len(uavs)
                cum_succ = (total_tasks_ok / total_tasks_seen) * 100.0

                if not depletion_recorded and min_bat <= DEPLETION_THRESHOLD_PCT:
                    first_depletion_slot = slot_idx
                    depletion_recorded = True

                trajectory_buckets[name][slot_idx]["min_bat"].append(min_bat)
                trajectory_buckets[name][slot_idx]["avg_bat"].append(avg_bat)
                trajectory_buckets[name][slot_idx]["cum_succ"].append(cum_succ)

            m = mission_metrics[name]
            m["First Depletion Slot"].append(first_depletion_slot)
            m["Cumulative Success Rate (%)"].append(
                (total_tasks_ok / total_tasks_seen) * 100.0
            )
            for p in ("High", "Medium", "Low"):
                m[f"{p} Priority Success (%)"].append(
                    (prio_ok[p] / prio_totals[p] * 100.0) if prio_totals[p] else 100.0
                )
            m["High Priority Avg Delay (s)"].append(
                (prio_delay_sum["High"] / prio_ok["High"])
                if prio_ok["High"]
                else 0.0
            )
            m["Average Energy per Task (J)"].append(
                (total_energy / total_tasks_ok) if total_tasks_ok else 0.0
            )
            m["Average Jain Fairness Index"].append(
                statistics.mean(slot_fairness)
            )
            m["Final Min Battery (%)"].append(min(u.battery for u in uavs))

        if (run + 1) % 10 == 0:
            print(f"  Completed {run + 1}/{num_runs} multi-slot missions")

    # Save trajectory CSV
    traj_rows = []
    for algo in algo_names:
        for slot in range(1, max_slots + 1):
            b = trajectory_buckets[algo][slot]
            traj_rows.append({
                "Algorithm": algo,
                "Slot": slot,
                "Min Battery (%) Mean": _safe_mean(b["min_bat"]),
                "Min Battery (%) Std": _safe_std(b["min_bat"]),
                "Avg Battery (%) Mean": _safe_mean(b["avg_bat"]),
                "Cumulative Success Rate (%) Mean": _safe_mean(b["cum_succ"]),
            })

    with open("multislot_trajectory.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=traj_rows[0].keys())
        writer.writeheader()
        writer.writerows(traj_rows)

    # Save mission summary CSV
    summary_rows = []
    for algo in algo_names:
        row = {
            "Algorithm": algo,
            "Num Missions": num_runs,
            "Slots per Mission": max_slots,
            "Tasks per Slot": tasks_per_slot,
        }
        for metric_name, vals in mission_metrics[algo].items():
            row[f"{metric_name} Mean"] = _safe_mean(vals)
            row[f"{metric_name} Std"] = _safe_std(vals)
        summary_rows.append(row)

    with open("multislot_summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary_rows[0].keys())
        writer.writeheader()
        writer.writerows(summary_rows)

    # Save statistical tests for multi-slot mission
    amora_name = "AMORA Adaptive Allocator"
    stat_rows = []
    for baseline in algo_names:
        if baseline == amora_name:
            continue
        for metric_name in (
            "First Depletion Slot",
            "Cumulative Success Rate (%)",
            "High Priority Success (%)",
            "Average Jain Fairness Index",
            "Final Min Battery (%)",
        ):
            a_vals = mission_metrics[amora_name][metric_name]
            b_vals = mission_metrics[baseline][metric_name]
            t_p, w_p = _paired_significance(a_vals, b_vals)
            stat_rows.append({
                "Baseline": baseline,
                "Metric": metric_name,
                "AMORA Mean": _safe_mean(a_vals),
                "Baseline Mean": _safe_mean(b_vals),
                "Mean Diff (AMORA - Baseline)": round(
                    _safe_mean(a_vals) - _safe_mean(b_vals), 4
                ),
                "Paired t-test p": t_p,
                "Wilcoxon p": w_p,
                "Significant (p<0.05)": "Yes" if w_p < 0.05 else "No",
            })

    with open(
        "statistical_tests_multislot.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=stat_rows[0].keys())
        writer.writeheader()
        writer.writerows(stat_rows)

    print("Saved multislot_trajectory.csv, multislot_summary.csv, statistical_tests_multislot.csv")
    return summary_rows


def run_experiments():
    run_scaling_experiments()
    run_multislot_experiments()

    plot_scaling_experiments("repeated_experiment_results.csv")
    plot_multislot_lifetime("multislot_trajectory.csv")
    plot_ablation_and_priority_qos("multislot_summary.csv")
    print("\n========== ALL EXPERIMENTS & PLOTS COMPLETED ==========")


if __name__ == "__main__":
    run_experiments()
