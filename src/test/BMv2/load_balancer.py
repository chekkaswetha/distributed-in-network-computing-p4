# ================= LOAD BALANCER =================

switch_load = {}

def init_switches(switches):
    global switch_load
    switch_load = {s: 0 for s in switches}

def route_packet(candidates, path=None):
    # if path is given → restrict to valid path switches
    if path:
        candidates = [s for s in candidates if s in path]

    # fallback safety
    if not candidates:
        return None

    # select least loaded
    selected = min(candidates, key=lambda s: switch_load[s])
    switch_load[selected] += 1
    return selected

def release_load(switch):
    if switch in switch_load and switch_load[switch] > 0:
        switch_load[switch] -= 1

def print_load():
    print("\n--- Current Switch Load ---")
    for s in switch_load:
        print(f"{s} : {switch_load[s]}")
    print("--------------------------")
