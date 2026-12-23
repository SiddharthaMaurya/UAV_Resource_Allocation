import math


class PriorityAllocator:
    """Base UAV resource allocator with Air-to-Ground LoS/NLoS communication,
    latency, energy, and priority-weighted utility models.
    """

    # Communication model parameters
    CARRIER_FREQUENCY = 2e9       # 2 GHz
    SPEED_OF_LIGHT = 3e8          # m/s
    REFERENCE_TEMPERATURE = 290   # Kelvin

    LOS_EXCESS_LOSS = 1.0         # dB
    NLOS_EXCESS_LOSS = 20.0       # dB

    # Urban environment parameters
    ENV_A = 9.61
    ENV_B = 0.16

    # Battery and compute model parameters
    BATTERY_CAPACITY = 1000.0     # Joules
    SLOT_DURATION = 10.0          # seconds per scheduling slot
    CPU_ACTIVE_POWER_W = 5.0      # Assumed CPU active power (Watts)
    MAX_THROUGHPUT_REF = 250.0    # Mbps reference for normalization

    # Default ground user position (used when task has no spatial coords)
    USER_X = 200.0
    USER_Y = 200.0

    def __init__(self, verbose=False):
        self.verbose = verbose

    def _task_coords(self, task=None, user_x=None, user_y=None):
        """Resolve ground user coordinates from explicit args, task, or defaults."""
        if user_x is not None and user_y is not None:
            return user_x, user_y
        if task is not None:
            return (
                getattr(task, "user_x", self.USER_X),
                getattr(task, "user_y", self.USER_Y),
            )
        return self.USER_X, self.USER_Y

    # --------------------------------------------------
    # CPU FEASIBILITY
    # --------------------------------------------------

    def max_cpu_capacity(self, uav):
        return uav.cpu * 1e9 * self.SLOT_DURATION

    def can_handle_task(self, uav, task):
        return (
            uav.current_load + task.cpu_cycles
            <= self.max_cpu_capacity(uav)
        )

    # --------------------------------------------------
    # DISTANCE AND ELEVATION
    # --------------------------------------------------

    def calculate_distance(self, uav, user_x=None, user_y=None):
        ux, uy = self._task_coords(user_x=user_x, user_y=user_y)
        horizontal_distance = math.sqrt(
            (uav.x - ux) ** 2 + (uav.y - uy) ** 2
        )
        return math.sqrt(horizontal_distance ** 2 + uav.altitude ** 2)

    def calculate_elevation_angle(self, uav, user_x=None, user_y=None):
        ux, uy = self._task_coords(user_x=user_x, user_y=user_y)
        horizontal_distance = math.sqrt(
            (uav.x - ux) ** 2 + (uav.y - uy) ** 2
        )
        return math.degrees(math.atan2(uav.altitude, horizontal_distance))

    # --------------------------------------------------
    # LOS PROBABILITY
    # --------------------------------------------------

    def calculate_los_probability(self, elevation_angle):
        a = self.ENV_A
        b = self.ENV_B
        return 1.0 / (1.0 + a * math.exp(-b * (elevation_angle - a)))

    # --------------------------------------------------
    # FREE SPACE & EXPECTED PATH LOSS
    # --------------------------------------------------

    def calculate_fspl(self, distance):
        distance = max(distance, 1.0)
        return 20.0 * math.log10(
            (4.0 * math.pi * distance * self.CARRIER_FREQUENCY)
            / self.SPEED_OF_LIGHT
        )

    def calculate_path_loss(self, uav, user_x=None, user_y=None):
        ux, uy = self._task_coords(user_x=user_x, user_y=user_y)
        distance = self.calculate_distance(uav, ux, uy)
        elevation_angle = self.calculate_elevation_angle(uav, ux, uy)
        los_probability = self.calculate_los_probability(elevation_angle)
        fspl = self.calculate_fspl(distance)

        los_path_loss = fspl + self.LOS_EXCESS_LOSS
        nlos_path_loss = fspl + self.NLOS_EXCESS_LOSS

        return (
            los_probability * los_path_loss
            + (1.0 - los_probability) * nlos_path_loss
        )

    # --------------------------------------------------
    # POWER CONVERSIONS
    # --------------------------------------------------

    def dbm_to_watts(self, power_dbm):
        return 10.0 ** ((power_dbm - 30.0) / 10.0)

    def watts_to_dbm(self, power_watts):
        if power_watts <= 0:
            return float("-inf")
        return 10.0 * math.log10(power_watts * 1000.0)

    # --------------------------------------------------
    # RECEIVED POWER, NOISE & SHANNON THROUGHPUT
    # --------------------------------------------------

    def calculate_received_power(
        self, uav, distance=None, user_x=None, user_y=None
    ):
        ux, uy = self._task_coords(user_x=user_x, user_y=user_y)
        path_loss = self.calculate_path_loss(uav, ux, uy)
        received_power_dbm = uav.transmit_power - path_loss
        return self.dbm_to_watts(received_power_dbm)

    def calculate_noise_power(self, uav):
        bandwidth_hz = uav.bandwidth * 1e6
        thermal_noise_dbm = (
            -174.0 + 10.0 * math.log10(bandwidth_hz) + uav.noise
        )
        return self.dbm_to_watts(thermal_noise_dbm)

    def calculate_throughput(
        self, uav, distance=None, user_x=None, user_y=None
    ):
        bandwidth_hz = uav.bandwidth * 1e6
        received_power = self.calculate_received_power(
            uav, distance=distance, user_x=user_x, user_y=user_y
        )
        noise_power = self.calculate_noise_power(uav)
        snr = received_power / noise_power
        rate = bandwidth_hz * math.log2(1.0 + snr)
        return rate / 1e6

    # --------------------------------------------------
    # DELAY & ENERGY MODELS
    # --------------------------------------------------

    def calculate_transmission_delay(self, task, throughput):
        if throughput <= 0:
            return float("inf")
        return (task.size_mb * 8.0) / throughput

    def calculate_computation_delay(self, task, uav):
        cpu_frequency = uav.cpu * 1e9
        return task.cpu_cycles / cpu_frequency

    def calculate_delay(self, task, uav, throughput):
        transmission_delay = self.calculate_transmission_delay(task, throughput)
        computation_delay = self.calculate_computation_delay(task, uav)
        return transmission_delay + computation_delay

    def calculate_energy(self, task, uav):
        ux, uy = self._task_coords(task=task)
        distance = self.calculate_distance(uav, ux, uy)
        throughput = self.calculate_throughput(
            uav, distance=distance, user_x=ux, user_y=uy
        )
        transmission_delay = self.calculate_transmission_delay(task, throughput)
        transmit_power_w = self.dbm_to_watts(uav.transmit_power)
        transmission_energy = transmit_power_w * transmission_delay

        computation_delay = self.calculate_computation_delay(task, uav)
        computation_energy = self.CPU_ACTIVE_POWER_W * computation_delay

        return transmission_energy + computation_energy

    def energy_to_battery_percent(self, energy_joules):
        return (energy_joules / self.BATTERY_CAPACITY) * 100.0

    # --------------------------------------------------
    # FEASIBILITY & RESOURCE COMMITMENT HELPERS
    # --------------------------------------------------

    def evaluate_candidate(self, uav, task):
        """Evaluate communication, QoS, and resource feasibility for (uav, task).

        Returns a dict with metrics if all hard constraints pass, or None otherwise.
        """
        if uav.battery <= 0:
            return None

        if not self.can_handle_task(uav, task):
            return None

        ux, uy = self._task_coords(task=task)
        distance = self.calculate_distance(uav, ux, uy)
        throughput = self.calculate_throughput(
            uav, distance=distance, user_x=ux, user_y=uy
        )
        delay = self.calculate_delay(task, uav, throughput)

        if delay > task.deadline:
            return None

        energy = self.calculate_energy(task, uav)
        battery_required = self.energy_to_battery_percent(energy)

        if uav.battery < battery_required:
            if self.verbose:
                print(f"UAV {uav.id} -> Insufficient battery")
            return None

        return {
            "distance": distance,
            "throughput": throughput,
            "delay": delay,
            "energy": energy,
            "battery_required": battery_required,
        }

    def commit_allocation(self, uav, task, energy_used=None):
        """Deduct CPU capacity and battery energy after selecting a UAV."""
        if energy_used is None:
            energy_used = self.calculate_energy(task, uav)
        uav.current_load += task.cpu_cycles
        uav.battery = max(
            0.0, uav.battery - self.energy_to_battery_percent(energy_used)
        )
        return energy_used

    # --------------------------------------------------
    # PRIORITY UTILITY & ALLOCATION
    # --------------------------------------------------

    def calculate_utility(self, uav, distance, task):
        ux, uy = self._task_coords(task=task)
        throughput = self.calculate_throughput(
            uav, distance=distance, user_x=ux, user_y=uy
        )
        delay = self.calculate_delay(task, uav, throughput)

        if delay > task.deadline:
            return float("-inf")

        energy = self.calculate_energy(task, uav)
        normalized_throughput = min(throughput / self.MAX_THROUGHPUT_REF, 1.0)
        normalized_delay = delay / task.deadline
        normalized_energy = energy / 100.0

        max_capacity = self.max_cpu_capacity(uav)
        if max_capacity > 0:
            cpu_utilization = min(
                (uav.current_load + task.cpu_cycles) / max_capacity, 1.0
            )
        else:
            cpu_utilization = 1.0

        priority_weights = {
            "High": (0.50, 0.30, 0.20),
            "Medium": (0.60, 0.20, 0.20),
            "Low": (0.70, 0.15, 0.15),
        }

        w_throughput, w_delay, w_energy = priority_weights[task.priority]
        w_cpu = 0.15

        return (
            w_throughput * normalized_throughput
            - w_delay * normalized_delay
            - w_energy * normalized_energy
            - w_cpu * cpu_utilization
        )

    def allocate(self, uavs, task):
        best_uav = None
        best_utility = float("-inf")
        best_energy = None

        for uav in uavs:
            metrics = self.evaluate_candidate(uav, task)
            if metrics is None:
                continue

            utility = self.calculate_utility(uav, metrics["distance"], task)

            if self.verbose:
                print(
                    f"UAV {uav.id} -> "
                    f"Throughput: {metrics['throughput']:.2f} Mbps, "
                    f"Distance: {metrics['distance']:.2f} m, "
                    f"Delay: {metrics['delay']:.2f} s, "
                    f"Utility: {utility:.4f}"
                )

            if utility > best_utility:
                best_utility = utility
                best_uav = uav
                best_energy = metrics["energy"]

        if best_uav is not None:
            energy_used = self.commit_allocation(best_uav, task, best_energy)
            if self.verbose:
                print(
                    f"UAV {best_uav.id} -> "
                    f"Energy used: {energy_used:.4f} J, "
                    f"Remaining battery: {best_uav.battery:.2f}%"
                )

        return best_uav


# --------------------------------------------------
# GREEDY THROUGHPUT ALLOCATOR
# --------------------------------------------------

class GreedyThroughputAllocator(PriorityAllocator):
    """Baseline that greedily picks the feasible UAV with highest throughput."""

    def allocate(self, uavs, task):
        best_uav = None
        best_throughput = float("-inf")
        best_energy = None

        for uav in uavs:
            metrics = self.evaluate_candidate(uav, task)
            if metrics is None:
                continue

            if metrics["throughput"] > best_throughput:
                best_throughput = metrics["throughput"]
                best_uav = uav
                best_energy = metrics["energy"]

        if best_uav is not None:
            self.commit_allocation(best_uav, task, best_energy)

        return best_uav


# --------------------------------------------------
# ROUND-ROBIN ALLOCATOR
# --------------------------------------------------

class RoundRobinAllocator(PriorityAllocator):
    """Classical cyclic load-balancing baseline over feasible UAVs."""

    def __init__(self, verbose=False):
        super().__init__(verbose=verbose)
        self._cursor = 0

    def allocate(self, uavs, task):
        if not uavs:
            return None

        n = len(uavs)
        for offset in range(n):
            idx = (self._cursor + offset) % n
            uav = uavs[idx]
            metrics = self.evaluate_candidate(uav, task)
            if metrics is not None:
                self.commit_allocation(uav, task, metrics["energy"])
                self._cursor = (idx + 1) % n
                return uav

        return None
