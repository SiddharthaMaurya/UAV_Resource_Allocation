import argparse
import csv
import os
import statistics

from uav import UAV, save_uavs_to_csv
from task import Task, save_tasks_to_csv

from priority_allocator import (
    PriorityAllocator,
    GreedyThroughputAllocator,
    RoundRobinAllocator,
)
from amora_allocator import StaticMOAllocator, AMORAAllocator

from visualize import (
    plot_task_allocation,
    plot_battery_levels,
    plot_success_rate,
    plot_algorithm_comparison,
)


def create_uavs():
    return [
        UAV(1, 100, 200, 100, 90, 2.5, 10, 23, 7),
        UAV(2, 250, 180, 120, 75, 2.0, 8, 23, 7),
        UAV(3, 320, 90, 150, 60, 1.8, 12, 23, 7),
        UAV(4, 150, 300, 100, 95, 3.0, 20, 23, 7),
        UAV(5, 400, 250, 180, 50, 1.5, 6, 23, 7),
    ]


def analyze_failure_reasons(allocator, uavs, task):
    reasons = {"Battery": 0, "CPU": 0, "Deadline": 0}
    ux, uy = allocator._task_coords(task=task)

    for uav in uavs:
        if uav.battery <= 0:
            reasons["Battery"] += 1
            continue

        if not allocator.can_handle_task(uav, task):
            reasons["CPU"] += 1
            continue

        energy_required = allocator.calculate_energy(task, uav)
        battery_required = allocator.energy_to_battery_percent(energy_required)
        if uav.battery < battery_required:
            reasons["Battery"] += 1
            continue

        distance = allocator.calculate_distance(uav, ux, uy)
        throughput = allocator.calculate_throughput(
            uav, distance=distance, user_x=ux, user_y=uy
        )
        delay = allocator.calculate_delay(task, uav, throughput)
        if delay > task.deadline:
            reasons["Deadline"] += 1

    return reasons


def compute_jain_fairness(values):
    if not values:
        return 0.0
    total = sum(values)
    sum_sq = sum(v ** 2 for v in values)
    if sum_sq <= 0:
        return 0.0
    return (total ** 2) / (len(values) * sum_sq)


def run_algorithm(name, allocator, tasks, verbose=True, uavs=None):
    if uavs is None:
        uavs = create_uavs()

    initial_battery = {uav.id: uav.battery for uav in uavs}
    allocation_count = {uav.id: 0 for uav in uavs}

    results = []
    allocated_tasks = 0
    failed_tasks = 0
    failure_reasons = {"Battery": 0, "CPU": 0, "Deadline": 0}

    total_energy = 0.0
    total_delay = 0.0
    total_throughput = 0.0

    priority_stats = {
        p: {"total": 0, "success": 0, "delay_sum": 0.0}
        for p in ("High", "Medium", "Low")
    }

    if verbose:
        print(f"\n{'=' * 15} {name} {'=' * 15}")

    for task in tasks:
        priority_stats[task.priority]["total"] += 1
        selected_uav = allocator.allocate(uavs, task)

        if selected_uav is not None:
            allocated_tasks += 1
            allocation_count[selected_uav.id] += 1

            ux, uy = allocator._task_coords(task=task)
            distance = allocator.calculate_distance(selected_uav, ux, uy)
            throughput = allocator.calculate_throughput(
                selected_uav, distance=distance, user_x=ux, user_y=uy
            )
            delay = allocator.calculate_delay(task, selected_uav, throughput)
            energy = allocator.calculate_energy(task, selected_uav)

            total_energy += energy
            total_delay += delay
            total_throughput += throughput

            priority_stats[task.priority]["success"] += 1
            priority_stats[task.priority]["delay_sum"] += delay

            results.append({
                "Task ID": task.task_id,
                "Priority": task.priority,
                "Allocated UAV": selected_uav.id,
                "Throughput (Mbps)": round(throughput, 4),
                "Delay (s)": round(delay, 4),
                "Energy (J)": round(energy, 4),
                "Status": "Success",
            })

            if verbose:
                print(f"Task {task.task_id} allocated to UAV {selected_uav.id}")
        else:
            failed_tasks += 1
            task_reasons = analyze_failure_reasons(allocator, uavs, task)
            for reason, count in task_reasons.items():
                failure_reasons[reason] += count

            results.append({
                "Task ID": task.task_id,
                "Priority": task.priority,
                "Allocated UAV": "None",
                "Throughput (Mbps)": 0,
                "Delay (s)": 0,
                "Energy (J)": 0,
                "Status": "Failed",
            })

            if verbose:
                print(f"Task {task.task_id} failed")

    total_tasks = len(tasks)
    success_rate = (allocated_tasks / total_tasks * 100.0) if total_tasks > 0 else 0.0
    average_delay = (total_delay / allocated_tasks) if allocated_tasks > 0 else 0.0
    average_throughput = (
        (total_throughput / allocated_tasks) if allocated_tasks > 0 else 0.0
    )
    average_energy_per_task = (
        (total_energy / allocated_tasks) if allocated_tasks > 0 else 0.0
    )

    utilizations = []
    for uav in uavs:
        max_capacity = allocator.max_cpu_capacity(uav)
        utilizations.append(
            uav.current_load / max_capacity if max_capacity > 0 else 0.0
        )

    fairness = compute_jain_fairness(utilizations)

    remaining_battery = {uav.id: uav.battery for uav in uavs}
    battery_vals = list(remaining_battery.values())
    avg_remaining_battery = sum(battery_vals) / len(battery_vals)
    min_remaining_battery = min(battery_vals)
    battery_std = (
        statistics.stdev(battery_vals) if len(battery_vals) > 1 else 0.0
    )
    battery_fairness = compute_jain_fairness(battery_vals)

    def _prio_rate(prio):
        st = priority_stats[prio]
        return round((st["success"] / st["total"] * 100.0), 2) if st["total"] > 0 else 100.0

    def _prio_delay(prio):
        st = priority_stats[prio]
        return round((st["delay_sum"] / st["success"]), 4) if st["success"] > 0 else 0.0

    summary = {
        "Algorithm": name,
        "Total Tasks": total_tasks,
        "Successful Tasks": allocated_tasks,
        "Failed Tasks": failed_tasks,
        "Success Rate (%)": round(success_rate, 2),
        "High Priority Success (%)": _prio_rate("High"),
        "Medium Priority Success (%)": _prio_rate("Medium"),
        "Low Priority Success (%)": _prio_rate("Low"),
        "High Priority Avg Delay (s)": _prio_delay("High"),
        "Total Energy (J)": round(total_energy, 4),
        "Average Energy per Successful Task (J)": round(average_energy_per_task, 4),
        "Average Delay (s)": round(average_delay, 4),
        "Average Throughput (Mbps)": round(average_throughput, 4),
        "Jain Fairness Index": round(fairness, 4),
        "Remaining Battery (%)": round(avg_remaining_battery, 2),
        "Min Remaining Battery (%)": round(min_remaining_battery, 2),
        "Battery Std (%)": round(battery_std, 2),
        "Battery Fairness Index": round(battery_fairness, 4),
        "Battery Rejections": failure_reasons["Battery"],
        "CPU Rejections": failure_reasons["CPU"],
        "Deadline Rejections": failure_reasons["Deadline"],
    }

    if verbose:
        print(f"\nResults for {name}")
        for key, value in summary.items():
            if key != "Algorithm":
                print(f"{key}: {value}")

    return {
        "summary": summary,
        "results": results,
        "uavs": uavs,
        "allocation_count": allocation_count,
        "initial_battery": initial_battery,
        "remaining_battery": remaining_battery,
        "failure_reasons": failure_reasons,
        "priority_stats": priority_stats,
    }


def main(num_tasks=10, seed=None, spatial=False, show_plots=False):
    tasks = Task.generate_tasks(num_tasks, seed=seed, spatial=spatial)

    print(
        f"\n========== DEADLINE VALIDATION "
        f"(tasks={num_tasks}, seed={seed if seed is not None else 'random'}, "
        f"spatial={spatial}) ==========\n"
    )
    for task in tasks:
        print(
            f"Task {task.task_id} | "
            f"Priority: {task.priority} | "
            f"Deadline: {task.deadline}s"
        )

    print("\n====== UAV NETWORK ======")
    initial_uavs = create_uavs()
    for uav in initial_uavs:
        uav.display()
        print()

    save_uavs_to_csv(initial_uavs)

    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    tasks.sort(key=lambda task: priority_order[task.priority])
    save_tasks_to_csv(tasks)

    algorithms = [
        ("Round-Robin Allocator", RoundRobinAllocator(verbose=False)),
        ("Greedy Throughput Allocator", GreedyThroughputAllocator(verbose=False)),
        ("Priority-Based Allocator", PriorityAllocator(verbose=False)),
        ("Static-MO Allocator", StaticMOAllocator(verbose=False)),
        ("AMORA Adaptive Allocator", AMORAAllocator(verbose=False)),
    ]

    all_results = []
    for algo_name, allocator in algorithms:
        all_results.append(run_algorithm(algo_name, allocator, tasks, verbose=True))

    summaries = [r["summary"] for r in all_results]
    amora_result = all_results[-1]

    comparison_file = "algorithm_comparison.csv"
    fieldnames = list(summaries[0].keys())
    with open(comparison_file, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summaries)

    print(f"\nComparison saved to: {os.path.abspath(comparison_file)}")

    print("\n========== FINAL COMPARISON ==========")
    for summary in summaries:
        print(f"\n{summary['Algorithm']}")
        print(f"Success Rate: {summary['Success Rate (%)']}%")
        print(f"Energy: {summary['Total Energy (J)']} J")
        print(f"Average Delay: {summary['Average Delay (s)']} s")
        print(f"Average Throughput: {summary['Average Throughput (Mbps)']} Mbps")
        print(f"Jain Fairness: {summary['Jain Fairness Index']}")
        print(f"Min Remaining Battery: {summary['Min Remaining Battery (%)']}%")

    print("\n========== AMORA FINAL UAV STATUS ==========")
    for uav in amora_result["uavs"]:
        print(f"\nUAV {uav.id}")
        print(f"Remaining Battery: {uav.battery:.2f}%")
        print(f"CPU Load: {uav.current_load:.2e} cycles")
        print(f"Tasks Allocated: {amora_result['allocation_count'][uav.id]}")

    plot_task_allocation(amora_result["allocation_count"], show=show_plots)
    plot_battery_levels(
        amora_result["initial_battery"],
        amora_result["remaining_battery"],
        show=show_plots,
    )
    plot_success_rate(
        amora_result["summary"]["Successful Tasks"],
        amora_result["summary"]["Failed Tasks"],
        show=show_plots,
    )
    plot_algorithm_comparison(summaries, num_tasks=num_tasks, show=show_plots)

    print("\n========== SIMULATION COMPLETED ==========")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run UAV resource allocation comparison across 5 algorithms."
    )
    parser.add_argument(
        "--tasks", type=int, default=10, help="Number of tasks to generate (default: 10)"
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible tasks (omit for fresh random tasks each run)",
    )
    parser.add_argument(
        "--spatial",
        action="store_true",
        help="Distribute user coordinates across 500x500m instead of fixed (200, 200)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Display interactive matplotlib windows after saving PNG plots",
    )
    args = parser.parse_args()
    main(
        num_tasks=args.tasks,
        seed=args.seed,
        spatial=args.spatial,
        show_plots=args.show,
    )
