import csv
import os

from uav import UAV, save_uavs_to_csv
from task import Task, save_tasks_to_csv
from priority_allocator import (
    PriorityAllocator,
    GreedyThroughputAllocator
)
from visualize import (
    plot_task_allocation,
    plot_battery_levels,
    plot_success_rate
)


def create_uavs():
    return [
        UAV(1, 100, 200, 90, 2.5, 10, 0.5, 0.01),
        UAV(2, 250, 180, 75, 2.0, 8, 0.4, 0.02),
        UAV(3, 320, 90, 60, 1.8, 12, 0.3, 0.03),
        UAV(4, 150, 300, 95, 3.0, 20, 0.6, 0.04),
        UAV(5, 400, 250, 50, 1.5, 6, 0.2, 0.05)
    ]


def run_algorithm(name, allocator, tasks):
    uavs = create_uavs()

    allocation_count = {uav.id: 0 for uav in uavs}
    results = []

    allocated_tasks = 0
    failed_tasks = 0
    total_energy = 0.0

    print(f"\n{'=' * 15} {name} {'=' * 15}")

    for task in tasks:
        selected_uav = allocator.allocate(uavs, task)

        if selected_uav is not None:
            allocated_tasks += 1
            allocation_count[selected_uav.id] += 1

            energy_used = allocator.calculate_energy(
                task, selected_uav
            )
            total_energy += energy_used

            results.append({
                "Task ID": task.task_id,
                "Size (MB)": task.size_mb,
                "CPU Cycles": task.cpu_cycles,
                "Priority": task.priority,
                "Deadline": task.deadline,
                "Allocated UAV": selected_uav.id,
                "Status": "Success"
            })

            print(
                f"Task {task.task_id} allocated "
                f"to UAV {selected_uav.id}"
            )

        else:
            failed_tasks += 1

            results.append({
                "Task ID": task.task_id,
                "Size (MB)": task.size_mb,
                "CPU Cycles": task.cpu_cycles,
                "Priority": task.priority,
                "Deadline": task.deadline,
                "Allocated UAV": "None",
                "Status": "Failed"
            })

            print(f"Task {task.task_id} failed")

    total_tasks = len(tasks)

    success_rate = (
        allocated_tasks / total_tasks * 100
        if total_tasks > 0 else 0
    )

    remaining_battery = {
        uav.id: uav.battery for uav in uavs
    }

    initial_battery = {
        uav.id: initial_uav.battery
        for uav, initial_uav in zip(uavs, create_uavs())
    }

    summary = {
        "Algorithm": name,
        "Total Tasks": total_tasks,
        "Successful Tasks": allocated_tasks,
        "Failed Tasks": failed_tasks,
        "Success Rate (%)": round(success_rate, 2),
        "Total Energy (J)": round(total_energy, 4),
        "Remaining Battery (%)": round(
            sum(remaining_battery.values()) / len(uavs), 2
        )
    }

    print(f"\nResults for {name}")
    print(f"Successful tasks: {allocated_tasks}")
    print(f"Failed tasks: {failed_tasks}")
    print(f"Success rate: {success_rate:.2f}%")
    print(f"Total estimated energy: {total_energy:.4f} J")
    print(
        "Average remaining battery: "
        f"{summary['Remaining Battery (%)']:.2f}%"
    )

    return {
        "summary": summary,
        "results": results,
        "uavs": uavs,
        "allocation_count": allocation_count,
        "initial_battery": initial_battery,
        "remaining_battery": remaining_battery
    }


def main():
    print("====== UAV NETWORK ======")

    initial_uavs = create_uavs()

    for uav in initial_uavs:
        uav.display()
        print()

    save_uavs_to_csv(initial_uavs)

    # Generate the tasks only once.
    tasks = Task.generate_tasks(10)

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
   }

    tasks.sort(key=lambda task: priority_order[task.priority])

    save_tasks_to_csv(tasks)

    # Run both algorithms with fresh UAV states.
    priority_result = run_algorithm(
        "Priority-Based Allocator",
        PriorityAllocator(),
        tasks
    )

    greedy_result = run_algorithm(
        "Greedy Throughput Allocator",
        GreedyThroughputAllocator(),
        tasks
    )

    # Save the original priority allocator's task results.
    filename = "allocation_results.csv"

    with open(filename, "w", newline="", encoding="utf-8") as file:
        fieldnames = [
            "Task ID",
            "Size (MB)",
            "CPU Cycles",
            "Priority",
            "Deadline",
            "Allocated UAV",
            "Status"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(priority_result["results"])

    print(
        f"\nPriority allocation results saved to: "
        f"{os.path.abspath(filename)}"
    )

    # Save the comparison summary.
    comparison_file = "algorithm_comparison.csv"

    summaries = [
        priority_result["summary"],
        greedy_result["summary"]
    ]

    with open(
        comparison_file, "w", newline="", encoding="utf-8"
    ) as file:
        fieldnames = [
            "Algorithm",
            "Total Tasks",
            "Successful Tasks",
            "Failed Tasks",
            "Success Rate (%)",
            "Total Energy (J)",
            "Remaining Battery (%)"
        ]

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(summaries)

    print(
        f"Algorithm comparison saved to: "
        f"{os.path.abspath(comparison_file)}"
    )

    # Display comparison.
    print("\n====== ALGORITHM COMPARISON ======")

    for summary in summaries:
        print(f"\n{summary['Algorithm']}")
        print(
            f"Success rate: {summary['Success Rate (%)']}%"
        )
        print(
            f"Successful tasks: {summary['Successful Tasks']}"
        )
        print(f"Failed tasks: {summary['Failed Tasks']}")
        print(
            f"Total estimated energy: "
            f"{summary['Total Energy (J)']} J"
        )
        print(
            f"Average remaining battery: "
            f"{summary['Remaining Battery (%)']}%"
        )

    # Preserve graphs for the priority-based algorithm.
    plot_task_allocation(
        priority_result["allocation_count"]
    )

    plot_battery_levels(
        priority_result["initial_battery"],
        priority_result["remaining_battery"]
    )

    plot_success_rate(
        priority_result["summary"]["Successful Tasks"],
        priority_result["summary"]["Failed Tasks"]
    )

    print("\n====== PRIORITY ALLOCATOR: FINAL UAV STATUS ======")

    for uav in priority_result["uavs"]:
        print(f"\nUAV {uav.id}")
        print(f"Remaining Battery: {uav.battery:.2f}%")
        print(f"CPU Load: {uav.current_load:.2e} cycles")


if __name__ == "__main__":
    main()