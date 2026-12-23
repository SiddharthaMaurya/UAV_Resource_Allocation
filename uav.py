import csv
class UAV:

    
    def __init__(
        self,
        uav_id,
        x,
        y,
        altitude,
        battery,
        cpu,
        bandwidth,
        transmit_power,
        noise
    ):
        self.id = uav_id
    
        self.x = x
        self.y = y
        self.altitude = altitude
    
        self.battery = battery
        self.cpu = cpu
        self.bandwidth = bandwidth
    
        # Transmit power in dBm
        self.transmit_power = transmit_power
    
        # Receiver noise figure in dB
        self.noise = noise

        self.initial_battery = battery
        self.current_load = 0

    def reset_slot_load(self):
        """Reset per-slot CPU utilization while keeping remaining battery."""
        self.current_load = 0
        

    def display(self):
        print(f"UAV: {self.id}")
        print(f"position: ({self.x}, {self.y})")
        print(f"battery: {self.battery}%")
        print(f"cpu: {self.cpu} GHz ")
        print(f"Bandwidth : {self.bandwidth} MHz")


def save_uavs_to_csv(uavs):

    import os
    os.makedirs("data", exist_ok=True)
    with open("data/uavs.csv", "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow([
            "UAV_ID",
            "X",
            "Y",
            "Altitude",
            "Battery",
            "CPU_GHz",
            "Bandwidth_MHz",
            "Transmit_Power_dBm",
            "Noise_Figure_dB"
        ])

        for uav in uavs:

            writer.writerow([
                uav.id,
                uav.x,
                uav.y,
                uav.altitude,
                uav.battery,
                uav.cpu,
                uav.bandwidth,
                uav.transmit_power,
                uav.noise
            ])