from main import create_uavs
from task import Task
from priority_allocator import PriorityAllocator


def diagnose_task(task):

    allocator = PriorityAllocator()
    uavs = create_uavs()

    user_x = 200
    user_y = 200

    print("\n" + "=" * 90)
    print(f"TASK {task.task_id} | Priority: {task.priority}")
    print("=" * 90)

    print(
        f"{'UAV':<6}"
        f"{'Throughput':<15}"
        f"{'Delay':<15}"
        f"{'Energy':<15}"
        f"{'CPU Feasible':<15}"
        f"{'Battery Feasible':<20}"
        f"{'Deadline':<12}"
        f"{'Utility':<15}"
    )

    for uav in uavs:

        distance = allocator.calculate_distance(
            uav, user_x, user_y
        )

        throughput = allocator.calculate_throughput(
            uav, distance
        )

        delay = allocator.calculate_delay(
            task, uav, throughput
        )

        energy = allocator.calculate_energy(
            task, uav
        )

        cpu_feasible = allocator.can_handle_task(
            uav, task
        )

        battery_capacity = allocator.BATTERY_CAPACITY

        battery_required = (
            energy / battery_capacity
        ) * 100

        battery_feasible = (
            uav.battery >= battery_required
        )

        deadline_feasible = (
            delay <= task.deadline
        )

        utility = allocator.calculate_utility(
            uav, distance, task
        )

        if not cpu_feasible:
            reason = "CPU"
        elif not battery_feasible:
            reason = "BATTERY"
        elif not deadline_feasible:
            reason = "DEADLINE"
        else:
            reason = "FEASIBLE"

        print(
            f"{uav.id:<6}"
            f"{throughput:<15.4f}"
            f"{delay:<15.4f}"
            f"{energy:<15.4f}"
            f"{str(cpu_feasible):<15}"
            f"{str(battery_feasible):<20}"
            f"{str(deadline_feasible):<12}"
            f"{utility:<15.4f}"
        )

        print(f"       Status: {reason}")


if __name__ == "__main__":

    tasks = Task.generate_tasks(5)

    for task in tasks:
        diagnose_task(task)