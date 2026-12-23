import unittest

from uav import UAV
from task import Task
from priority_allocator import (
    PriorityAllocator,
    GreedyThroughputAllocator,
    RoundRobinAllocator,
)
from amora_allocator import StaticMOAllocator, AMORAAllocator
from main import create_uavs, run_algorithm, compute_jain_fairness


class TestCommunicationAndPhysics(unittest.TestCase):
    def setUp(self):
        self.alloc = PriorityAllocator()
        self.uav_near = UAV(1, 200, 200, 100, 90, 2.5, 10, 23, 7)
        self.uav_far = UAV(2, 500, 500, 100, 90, 2.5, 10, 23, 7)

    def test_distance_and_elevation(self):
        d_near = self.alloc.calculate_distance(self.uav_near, 200, 200)
        d_far = self.alloc.calculate_distance(self.uav_far, 200, 200)
        self.assertAlmostEqual(d_near, 100.0)
        self.assertGreater(d_far, d_near)

        elev_near = self.alloc.calculate_elevation_angle(self.uav_near, 200, 200)
        elev_far = self.alloc.calculate_elevation_angle(self.uav_far, 200, 200)
        self.assertAlmostEqual(elev_near, 90.0)
        self.assertGreater(elev_near, elev_far)

    def test_los_probability_and_throughput_monotonicity(self):
        p_high = self.alloc.calculate_los_probability(85.0)
        p_low = self.alloc.calculate_los_probability(15.0)
        self.assertTrue(0.0 < p_low < p_high < 1.0)

        t_near = self.alloc.calculate_throughput(self.uav_near, user_x=200, user_y=200)
        t_far = self.alloc.calculate_throughput(self.uav_far, user_x=200, user_y=200)
        self.assertGreater(t_near, t_far)
        self.assertGreater(t_far, 0.0)

    def test_delay_and_energy_positive(self):
        task = Task(1, size_mb=50, cpu_cycles=5e9, priority="High", deadline=10)
        t = self.alloc.calculate_throughput(self.uav_near, user_x=200, user_y=200)
        delay = self.alloc.calculate_delay(task, self.uav_near, t)
        energy = self.alloc.calculate_energy(task, self.uav_near)
        self.assertGreater(delay, 0.0)
        self.assertGreater(energy, 0.0)


class TestAdmissionAndAllocators(unittest.TestCase):
    def test_task_generation_reproducibility_and_spatial_bounds(self):
        t1 = Task.generate_tasks(10, seed=42, spatial=True, area_size=(500.0, 500.0))
        t2 = Task.generate_tasks(10, seed=42, spatial=True, area_size=(500.0, 500.0))
        self.assertEqual(
            [(x.task_id, x.priority, x.user_x, x.user_y) for x in t1],
            [(x.task_id, x.priority, x.user_x, x.user_y) for x in t2],
        )
        for t in t1:
            self.assertTrue(0.0 <= t.user_x <= 500.0)
            self.assertTrue(0.0 <= t.user_y <= 500.0)

    def test_rejects_depleted_or_overloaded_uav(self):
        alloc = AMORAAllocator()
        dead_uav = UAV(1, 200, 200, 100, battery=0.0, cpu=3.0, bandwidth=20, transmit_power=23, noise=7)
        task = Task(1, size_mb=20, cpu_cycles=2e9, priority="High", deadline=10)
        self.assertIsNone(alloc.allocate([dead_uav], task))

        overloaded = UAV(2, 200, 200, 100, battery=90.0, cpu=1.0, bandwidth=20, transmit_power=23, noise=7)
        overloaded.current_load = 9.5e9  # max capacity is 1.0 * 1e9 * 10 = 10e9
        self.assertIsNone(alloc.allocate([overloaded], task))

    def test_rejects_deadline_violation(self):
        alloc = AMORAAllocator()
        uav = UAV(1, 200, 200, 100, battery=90.0, cpu=1.0, bandwidth=10, transmit_power=23, noise=7)
        impossible_task = Task(1, size_mb=100, cpu_cycles=9e9, priority="High", deadline=1)
        self.assertIsNone(alloc.allocate([uav], impossible_task))

    def test_amora_adaptive_weights_properties(self):
        amora = AMORAAllocator()
        fresh_uavs = create_uavs()
        stressed_uavs = create_uavs()
        stressed_uavs[4].battery = 10.0  # low battery stress

        task_tight = Task(1, size_mb=30, cpu_cycles=3e9, priority="Medium", deadline=10)
        task_slack = Task(2, size_mb=30, cpu_cycles=3e9, priority="Medium", deadline=55)

        w_fresh = amora.calculate_adaptive_weights(task_slack, fresh_uavs)
        w_stressed = amora.calculate_adaptive_weights(task_slack, stressed_uavs)
        self.assertAlmostEqual(sum(w_fresh.values()), 1.0, places=6)
        self.assertAlmostEqual(sum(w_stressed.values()), 1.0, places=6)
        self.assertGreater(w_stressed["energy"], w_fresh["energy"])

        w_tight = amora.calculate_adaptive_weights(task_tight, fresh_uavs)
        self.assertGreater(w_tight["delay"], w_fresh["delay"])

        loaded_uavs = create_uavs()
        for u in loaded_uavs:
            u.current_load = amora.max_cpu_capacity(u) * 0.8
        w_loaded = amora.calculate_adaptive_weights(task_slack, loaded_uavs)
        self.assertGreater(w_loaded["load"], w_fresh["load"])

    def test_uav_reset_slot_load_preserves_battery(self):
        uav = UAV(1, 100, 200, 100, battery=80.0, cpu=2.5, bandwidth=10, transmit_power=23, noise=7)
        uav.current_load = 5e9
        uav.battery = 72.5
        uav.reset_slot_load()
        self.assertEqual(uav.current_load, 0)
        self.assertEqual(uav.battery, 72.5)

    def test_all_five_allocators_run_end_to_end(self):
        tasks = Task.generate_tasks(10, seed=42, spatial=True)
        for name, alloc in [
            ("RR", RoundRobinAllocator()),
            ("Greedy", GreedyThroughputAllocator()),
            ("Priority", PriorityAllocator()),
            ("StaticMO", StaticMOAllocator()),
            ("AMORA", AMORAAllocator()),
        ]:
            res = run_algorithm(name, alloc, tasks, verbose=False)
            self.assertEqual(res["summary"]["Total Tasks"], 10)
            self.assertGreater(res["summary"]["Successful Tasks"], 0)

    def test_jain_fairness_bounds(self):
        self.assertAlmostEqual(compute_jain_fairness([1.0, 1.0, 1.0]), 1.0)
        self.assertAlmostEqual(compute_jain_fairness([1.0, 0.0, 0.0]), 1.0 / 3.0)


if __name__ == "__main__":
    unittest.main()
