from priority_allocator import PriorityAllocator


class StaticMOAllocator(PriorityAllocator):
    """Ablation baseline: Multi-objective utility with fixed priority weights
    (no state-adaptive battery, load, or urgency weight modulation).
    """

    ENERGY_REF_JOULES = 15.0

    PRIORITY_WEIGHTS = {
        "High": {
            "throughput": 0.20,
            "delay": 0.45,
            "energy": 0.15,
            "load": 0.20,
        },
        "Medium": {
            "throughput": 0.30,
            "delay": 0.25,
            "energy": 0.20,
            "load": 0.25,
        },
        "Low": {
            "throughput": 0.20,
            "delay": 0.15,
            "energy": 0.35,
            "load": 0.30,
        },
    }

    def get_weights(self, task, uavs):
        """Return normalized static priority weights."""
        return self.PRIORITY_WEIGHTS[task.priority].copy()

    def compute_subscores(self, uav, task, metrics=None):
        """Compute bounded [0, 1] normalized sub-objectives (higher is better)."""
        if metrics is None:
            ux, uy = self._task_coords(task=task)
            distance = self.calculate_distance(uav, ux, uy)
            throughput = self.calculate_throughput(
                uav, distance=distance, user_x=ux, user_y=uy
            )
            delay = self.calculate_delay(task, uav, throughput)
            energy = self.calculate_energy(task, uav)
            battery_required = self.energy_to_battery_percent(energy)
        else:
            throughput = metrics["throughput"]
            delay = metrics["delay"]
            energy = metrics["energy"]
            battery_required = metrics["battery_required"]

        if delay > task.deadline or uav.battery < battery_required:
            return None

        max_capacity = self.max_cpu_capacity(uav)
        projected_load = (
            min((uav.current_load + task.cpu_cycles) / max_capacity, 1.0)
            if max_capacity > 0 else 1.0
        )

        # 1. Throughput score [0, 1]
        throughput_score = min(throughput / self.MAX_THROUGHPUT_REF, 1.0)

        # 2. Deadline slack / delay satisfaction [0, 1]
        delay_score = max(0.0, 1.0 - (delay / task.deadline))

        # 3. Energy efficiency + post-task residual battery health [0, 1]
        energy_efficiency = 1.0 / (1.0 + energy / self.ENERGY_REF_JOULES)
        residual_battery = max(0.0, (uav.battery - battery_required) / 100.0)
        energy_score = 0.5 * energy_efficiency + 0.5 * residual_battery

        # 4. Load balance score [0, 1]
        load_score = 1.0 - projected_load

        return {
            "throughput": throughput_score,
            "delay": delay_score,
            "energy": energy_score,
            "load": load_score,
            "projected_load": projected_load,
        }

    def calculate_utility_with_weights(self, uav, task, weights, metrics=None):
        scores = self.compute_subscores(uav, task, metrics=metrics)
        if scores is None:
            return float("-inf")

        return (
            weights["throughput"] * scores["throughput"]
            + weights["delay"] * scores["delay"]
            + weights["energy"] * scores["energy"]
            + weights["load"] * scores["load"]
        )

    def allocate(self, uavs, task):
        weights = self.get_weights(task, uavs)
        best_uav = None
        best_utility = float("-inf")
        best_energy = None

        for uav in uavs:
            metrics = self.evaluate_candidate(uav, task)
            if metrics is None:
                continue

            utility = self.calculate_utility_with_weights(
                uav, task, weights, metrics=metrics
            )

            if self.verbose:
                print(
                    f"{self.__class__.__name__} | Task {task.task_id} | "
                    f"UAV {uav.id} | Throughput={metrics['throughput']:.2f} Mbps | "
                    f"Delay={metrics['delay']:.4f}s | Utility={utility:.4f}"
                )

            if utility > best_utility:
                best_utility = utility
                best_uav = uav
                best_energy = metrics["energy"]

        if best_uav is not None:
            energy_used = self.commit_allocation(best_uav, task, best_energy)
            if self.verbose:
                print(
                    f"\n{self.__class__.__name__} selected UAV {best_uav.id} | "
                    f"Energy={energy_used:.4f} J | "
                    f"Remaining Battery={best_uav.battery:.2f}%"
                )
        elif self.verbose:
            print(f"Task {task.task_id} could not be allocated.")

        return best_uav


class AMORAAllocator(StaticMOAllocator):
    """Adaptive Multi-Objective Resource Allocation (AMORA).

    Dynamically modulates multi-objective weights at decision time using:
      1. Task priority and deadline urgency (tight deadlines elevate delay weight),
      2. Fleet-level battery stress (weakest/average battery elevates energy &
         battery-preservation weight),
      3. Fleet-level CPU congestion (rising load elevates load-balancing weight).
    Evaluating all candidate UAVs under a unified task-state weight vector ensures
    strict Pareto consistency while preserving fleet lifetime and QoS.
    """

    DEADLINE_REF_SEC = 60.0
    LAMBDA_DELAY = 0.20
    LAMBDA_BATTERY = 0.40
    LAMBDA_LOAD = 0.25

    def calculate_adaptive_weights(self, task, uavs):
        """Compute normalized state-conditioned weights for the current task & fleet."""
        weights = self.PRIORITY_WEIGHTS[task.priority].copy()

        # 1. Task deadline urgency factor in [0, 1]
        deadline_urgency = max(
            0.0, min(1.0, 1.0 - (task.deadline / self.DEADLINE_REF_SEC))
        )
        weights["delay"] += self.LAMBDA_DELAY * deadline_urgency

        # 2. Fleet battery stress (sensitive to the most depleted UAV)
        if uavs:
            min_battery = min(u.battery for u in uavs) / 100.0
            avg_battery = (sum(u.battery for u in uavs) / len(uavs)) / 100.0
            battery_stress = 0.65 * (1.0 - min_battery) + 0.35 * (1.0 - avg_battery)
        else:
            battery_stress = 0.0
        weights["energy"] += self.LAMBDA_BATTERY * max(0.0, battery_stress)

        # 3. Fleet CPU utilization pressure
        if uavs:
            loads = []
            for u in uavs:
                cap = self.max_cpu_capacity(u)
                loads.append(min(u.current_load / cap, 1.0) if cap > 0 else 1.0)
            avg_load = sum(loads) / len(loads)
        else:
            avg_load = 0.0
        weights["load"] += self.LAMBDA_LOAD * avg_load

        total = sum(weights.values())
        for key in weights:
            weights[key] /= total

        return weights

    def get_weights(self, task, uavs):
        return self.calculate_adaptive_weights(task, uavs)

    def calculate_amora_utility(self, uav, task, distance=None, uavs=None):
        """Convenience method returning AMORA utility for a (uav, task) pair."""
        fleet = uavs if uavs is not None else [uav]
        weights = self.calculate_adaptive_weights(task, fleet)
        return self.calculate_utility_with_weights(uav, task, weights)
