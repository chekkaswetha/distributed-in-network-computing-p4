# main1.py

from load_balancer import init_switches, route_packet, print_load


def simulate_adaptive_load_balancing():
    print("\n Adaptive Load Balancing Simulation\n")

    # Step 1: Define all switches in topology
    switches = ["s0", "s1", "s2", "s3", "s4", "s5", "s6"]

    # Step 2: Initialize load for each switch
    init_switches(switches)

    # Step 3: ILP output (distribution result from DINC)
    element_distribution = {
        "E0": ["s0", "s1", "s4", "s5"],   # duplicated across switches
        "E1": ["s2", "s3"],
        "E2": ["s6"]
    }

    print(" ILP Distribution Result:\n")
    for element, sw_list in element_distribution.items():
        print(f"{element} → {sw_list}")

    print("\n Routing packets using Adaptive Load Balancer...\n")

    # Step 4: Simulate packet flow for element E0
    candidates = element_distribution["E0"]

    for i in range(10):
        selected_switch = route_packet(candidates)
        print(f"Packet {i+1} → {selected_switch}")

    # Step 5: Show final load distribution
    print_load()


# Run the simulation
if __name__ == "__main__":
    simulate_adaptive_load_balancing()
