import csv
import os
import random


class Task:

    @staticmethod
    def generate_tasks(number, seed=None, spatial=False, area_size=(500.0, 500.0)):

        rng = random.Random(seed)

        tasks = []

        priorities = ["High", "Medium", "Low"]

        deadline_ranges = {
            "High": (5, 15),
            "Medium": (15, 30),
            "Low": (30, 60)
        }

        for i in range(number):

            priority = rng.choice(priorities)

            min_deadline, max_deadline = deadline_ranges[priority]

            deadline = rng.randint(min_deadline, max_deadline)

            if spatial:
                user_x = round(rng.uniform(0.0, area_size[0]), 2)
                user_y = round(rng.uniform(0.0, area_size[1]), 2)
            else:
                user_x = 200.0
                user_y = 200.0

            task = Task(
                task_id=i + 1,
                size_mb=rng.randint(10, 100),
                cpu_cycles=rng.randint(int(1e9), int(10e9)),
                priority=priority,
                deadline=deadline,
                user_x=user_x,
                user_y=user_y,
            )

            tasks.append(task)

        return tasks

    def __init__(
        self,
        task_id,
        size_mb,
        cpu_cycles,
        priority,
        deadline,
        user_x=200.0,
        user_y=200.0,
    ):

        self.task_id = task_id
        self.size_mb = size_mb
        self.cpu_cycles = cpu_cycles
        self.priority = priority
        self.deadline = deadline
        self.user_x = user_x
        self.user_y = user_y

    def display(self):

        print(f"Task ID: {self.task_id}")
        print(f"Size: {self.size_mb} MB")
        print(f"CPU Cycles: {self.cpu_cycles:.2e}")
        print(f"Priority: {self.priority}")
        print(f"Deadline: {self.deadline} seconds")


def save_tasks_to_csv(tasks):

    os.makedirs("data", exist_ok=True)

    with open(
        "data/tasks.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Task_ID",
            "Size_MB",
            "CPU_Cycles",
            "Priority",
            "Deadline_Seconds",
            "User_X",
            "User_Y"
        ])

        for task in tasks:

            writer.writerow([
                task.task_id,
                task.size_mb,
                task.cpu_cycles,
                task.priority,
                task.deadline,
                task.user_x,
                task.user_y
            ])