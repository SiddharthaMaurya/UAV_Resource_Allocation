from main import create_uavs
from priority_allocator import PriorityAllocator

allocator = PriorityAllocator()
uavs = create_uavs()

print("\n========== COMMUNICATION MODEL VALIDATION ==========\n")

for uav in uavs:

    distance = allocator.calculate_distance(
        uav, 200, 200
    )

    elevation = allocator.calculate_elevation_angle(
        uav, 200, 200
    )

    los_probability = allocator.calculate_los_probability(
        elevation
    )

    fspl = allocator.calculate_fspl(distance)

    path_loss = allocator.calculate_path_loss(
        uav, 200, 200
    )

    received_power = allocator.calculate_received_power(
        uav, distance
    )

    noise_power = allocator.calculate_noise_power(uav)

    received_dbm = allocator.watts_to_dbm(
        received_power
    )

    noise_dbm = allocator.watts_to_dbm(
        noise_power
    )

    snr = received_power / noise_power

    throughput = allocator.calculate_throughput(
        uav, distance
    )

    print(f"UAV {uav.id}")
    print(f"3D Distance: {distance:.2f} m")
    print(f"Elevation Angle: {elevation:.2f} degrees")
    print(f"LoS Probability: {los_probability:.4f}")
    print(f"FSPL: {fspl:.2f} dB")
    print(f"Average Path Loss: {path_loss:.2f} dB")
    print(f"Received Power: {received_dbm:.2f} dBm")
    print(f"Noise Power: {noise_dbm:.2f} dBm")
    print(f"SNR: {10 * __import__('math').log10(snr):.2f} dB")
    print(f"Throughput: {throughput:.2f} Mbps")
    print("-------------------------------------------")