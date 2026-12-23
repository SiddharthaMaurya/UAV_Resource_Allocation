import os
import csv
import matplotlib.pyplot as plt


def _finalize_figure(output_path, show=False):
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    if show:
        plt.show()
    plt.close()


def plot_task_allocation(allocation_count, output_path="task_allocation.png", show=False):
    uav_ids = list(allocation_count.keys())
    task_counts = list(allocation_count.values())

    plt.figure(figsize=(8, 5))
    plt.bar(uav_ids, task_counts, color="skyblue", edgecolor="black", alpha=0.85)
    plt.xlabel("UAV ID")
    plt.ylabel("Number of Tasks Allocated")
    plt.title("Task Allocation per UAV (AMORA)")
    plt.xticks(uav_ids)
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    _finalize_figure(output_path, show=show)


def plot_battery_levels(
    initial_battery, remaining_battery, output_path="battery_levels.png", show=False
):
    uav_ids = list(initial_battery.keys())
    initial_values = [initial_battery[uav_id] for uav_id in uav_ids]
    remaining_values = [remaining_battery[uav_id] for uav_id in uav_ids]

    x = list(range(len(uav_ids)))
    width = 0.35

    plt.figure(figsize=(8, 5))
    plt.bar(
        [i - width / 2 for i in x],
        initial_values,
        width=width,
        label="Initial Battery",
        color="lightgreen",
        edgecolor="black",
        alpha=0.85,
    )
    plt.bar(
        [i + width / 2 for i in x],
        remaining_values,
        width=width,
        label="Remaining Battery",
        color="salmon",
        edgecolor="black",
        alpha=0.85,
    )

    plt.xlabel("UAV ID")
    plt.ylabel("Battery Level (%)")
    plt.title("Initial vs Remaining Battery Levels of UAVs (AMORA)")
    plt.xticks(x, [f"UAV {uav_id}" for uav_id in uav_ids])
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    _finalize_figure(output_path, show=show)


def plot_success_rate(
    allocated_tasks, failed_tasks, output_path="success_rate.png", show=False
):
    labels = ["Successfully Allocated", "Failed"]
    values = [allocated_tasks, failed_tasks]

    plt.figure(figsize=(7, 5))
    if failed_tasks == 0:
        plt.pie([allocated_tasks], labels=[labels[0]], autopct="%1.1f%%", startangle=90)
    else:
        plt.pie(values, labels=labels, autopct="%1.1f%%", startangle=90)

    plt.title("Task Allocation Success Rate (AMORA)")
    _finalize_figure(output_path, show=show)


def _short_algo_name(name):
    mapping = {
        "Round-Robin Allocator": "Round-Robin",
        "Greedy Throughput Allocator": "Greedy",
        "Priority-Based Allocator": "Priority",
        "Static-MO Allocator": "Static-MO",
        "AMORA Adaptive Allocator": "AMORA",
    }
    return mapping.get(name, name)


def plot_algorithm_comparison(
    summaries,
    num_tasks=None,
    output_path="plots/algorithm_comparison.png",
    show=False,
):
    algos = [_short_algo_name(s["Algorithm"]) for s in summaries]
    total_tasks = num_tasks or (summaries[0]["Total Tasks"] if summaries else 10)
    metrics = [
        ("Success Rate (%)", "Success Rate (%)", "#4C78A8"),
        ("Average Delay (s)", "Average Delay (s)", "#F58518"),
        ("Jain Fairness Index", "Jain's Fairness Index", "#54A24B"),
        ("Min Remaining Battery (%)", "Min Remaining Battery (%)", "#E45756"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for ax, (key, title, color) in zip(axes.flat, metrics):
        vals = [s[key] for s in summaries]
        bars = ax.bar(algos, vals, color=color, edgecolor="black", alpha=0.85)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.grid(axis="y", linestyle="--", alpha=0.45)
        ax.tick_params(axis="x", rotation=15)
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{val:.2f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    fig.suptitle(
        f"Single-Slot Baseline Comparison ({total_tasks} Tasks)",
        fontsize=13,
        fontweight="bold",
    )
    _finalize_figure(output_path, show=show)


def plot_scaling_experiments(
    repeated_csv_path="repeated_experiment_results.csv",
    output_path="plots/scaling_comparison.png",
    show=False,
):
    rows = []
    with open(repeated_csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    algo_order = [
        "Round-Robin Allocator",
        "Greedy Throughput Allocator",
        "Priority-Based Allocator",
        "Static-MO Allocator",
        "AMORA Adaptive Allocator",
    ]
    colors = {
        "Round-Robin Allocator": "#8C8C8C",
        "Greedy Throughput Allocator": "#F58518",
        "Priority-Based Allocator": "#4C78A8",
        "Static-MO Allocator": "#72B7B2",
        "AMORA Adaptive Allocator": "#E45756",
    }
    markers = {
        "Round-Robin Allocator": "v",
        "Greedy Throughput Allocator": "s",
        "Priority-Based Allocator": "^",
        "Static-MO Allocator": "D",
        "AMORA Adaptive Allocator": "o",
    }

    panels = [
        ("Success Rate (%)", "Task Success Rate (%)"),
        ("High Priority Success (%)", "High-Priority Success Rate (%)"),
        ("Jain Fairness Index", "CPU Jain's Fairness Index"),
        ("Min Remaining Battery (%)", "Weakest UAV Battery (%)"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    for ax, (metric, title) in zip(axes.flat, panels):
        for algo in algo_order:
            algo_rows = sorted(
                [r for r in rows if r["Algorithm"] == algo],
                key=lambda r: int(r["Task Count"]),
            )
            if not algo_rows:
                continue
            xs = [int(r["Task Count"]) for r in algo_rows]
            ys = [float(r[f"{metric} Mean"]) for r in algo_rows]
            stds = [float(r[f"{metric} Std"]) for r in algo_rows]

            lw = 2.5 if algo == "AMORA Adaptive Allocator" else 1.7
            ax.errorbar(
                xs,
                ys,
                yerr=stds,
                label=_short_algo_name(algo),
                color=colors.get(algo),
                marker=markers.get(algo, "o"),
                linewidth=lw,
                capsize=3,
                alpha=0.9,
            )

        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Tasks per Slot")
        ax.grid(True, linestyle="--", alpha=0.45)
        ax.legend(fontsize=8)

    fig.suptitle(
        "Monte Carlo Scaling Study (100 Seeds, Spatial Users, Mean ± Std)",
        fontsize=13,
        fontweight="bold",
    )
    _finalize_figure(output_path, show=show)


def plot_multislot_lifetime(
    trajectory_csv_path="multislot_trajectory.csv",
    output_path="plots/multislot_lifetime.png",
    show=False,
):
    rows = []
    with open(trajectory_csv_path, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    algo_order = [
        "Round-Robin Allocator",
        "Greedy Throughput Allocator",
        "Priority-Based Allocator",
        "Static-MO Allocator",
        "AMORA Adaptive Allocator",
    ]
    colors = {
        "Round-Robin Allocator": "#8C8C8C",
        "Greedy Throughput Allocator": "#F58518",
        "Priority-Based Allocator": "#4C78A8",
        "Static-MO Allocator": "#72B7B2",
        "AMORA Adaptive Allocator": "#E45756",
    }

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    for algo in algo_order:
        algo_rows = sorted(
            [r for r in rows if r["Algorithm"] == algo],
            key=lambda r: int(r["Slot"]),
        )
        if not algo_rows:
            continue
        slots = [int(r["Slot"]) for r in algo_rows]
        min_bat = [float(r["Min Battery (%) Mean"]) for r in algo_rows]
        cum_succ = [float(r["Cumulative Success Rate (%) Mean"]) for r in algo_rows]
        lw = 2.6 if algo == "AMORA Adaptive Allocator" else 1.7

        axes[0].plot(
            slots,
            min_bat,
            label=_short_algo_name(algo),
            color=colors.get(algo),
            linewidth=lw,
        )
        axes[1].plot(
            slots,
            cum_succ,
            label=_short_algo_name(algo),
            color=colors.get(algo),
            linewidth=lw,
        )

    axes[0].set_title("Minimum UAV Battery Over Time Slots", fontweight="bold")
    axes[0].set_xlabel("Time Slot (10 s each)")
    axes[0].set_ylabel("Weakest UAV Battery (%)")
    axes[0].axhline(0, color="black", linestyle=":", linewidth=1)
    axes[0].grid(True, linestyle="--", alpha=0.45)
    axes[0].legend(fontsize=8)

    axes[1].set_title("Cumulative Task Success Rate Over Mission", fontweight="bold")
    axes[1].set_xlabel("Time Slot (10 s each)")
    axes[1].set_ylabel("Cumulative Success Rate (%)")
    axes[1].grid(True, linestyle="--", alpha=0.45)
    axes[1].legend(fontsize=8)

    fig.suptitle(
        "Multi-Slot Battery-Constrained Mission Lifetime Analysis",
        fontsize=13,
        fontweight="bold",
    )
    _finalize_figure(output_path, show=show)


def plot_ablation_and_priority_qos(
    lifetime_summary_csv="multislot_summary.csv",
    output_path="plots/ablation_priority_qos.png",
    show=False,
):
    rows = []
    with open(lifetime_summary_csv, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    algos = [_short_algo_name(r["Algorithm"]) for r in rows]
    x = list(range(len(algos)))
    width = 0.25

    high_sr = [float(r["High Priority Success (%) Mean"]) for r in rows]
    med_sr = [float(r["Medium Priority Success (%) Mean"]) for r in rows]
    low_sr = [float(r["Low Priority Success (%) Mean"]) for r in rows]

    alive_slots = [float(r["First Depletion Slot Mean"]) for r in rows]
    alive_std = [float(r["First Depletion Slot Std"]) for r in rows]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    axes[0].bar(
        [i - width for i in x], high_sr, width=width, label="High Priority", color="#E45756", edgecolor="black"
    )
    axes[0].bar(
        x, med_sr, width=width, label="Medium Priority", color="#F58518", edgecolor="black"
    )
    axes[0].bar(
        [i + width for i in x], low_sr, width=width, label="Low Priority", color="#4C78A8", edgecolor="black"
    )
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(algos, rotation=15)
    axes[0].set_ylabel("Success Rate (%)")
    axes[0].set_ylim(0, 100)
    axes[0].set_title("Per-Priority QoS Differentiation", fontweight="bold")
    axes[0].grid(axis="y", linestyle="--", alpha=0.45)
    axes[0].legend(fontsize=8, ncol=3, loc="upper center")

    bar_colors = ["#8C8C8C", "#F58518", "#4C78A8", "#72B7B2", "#E45756"]
    bars = axes[1].bar(
        x,
        alive_slots,
        yerr=alive_std,
        capsize=4,
        color=bar_colors[: len(x)],
        edgecolor="black",
        alpha=0.9,
    )
    max_top = max(v + s for v, s in zip(alive_slots, alive_std))
    axes[1].set_ylim(0, max_top * 1.16)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(algos, rotation=15)
    axes[1].set_ylabel("Slots Until First UAV Depletion")
    axes[1].set_title("Network Lifetime (Ablation & Baselines)", fontweight="bold")
    axes[1].grid(axis="y", linestyle="--", alpha=0.45)
    for bar, val, std in zip(bars, alive_slots, alive_std):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            val + std + 0.4,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )

    fig.suptitle(
        "QoS Prioritization & Fleet Lifetime Across Algorithms",
        fontsize=13,
        fontweight="bold",
    )
    _finalize_figure(output_path, show=show)
