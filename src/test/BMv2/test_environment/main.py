# ===================== IMPORTS =====================
import os
import sys

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../utils/'))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../'))

from p4_mininet import P4Switch, P4Host
from mininet.net import Mininet
from mininet.topo import Topo
from mininet.log import setLogLevel
from mininet.cli import CLI

# LOAD BALANCER
from load_balancer import init_switches, route_packet, print_load, release_load

import json
import argparse
from time import sleep

_THIS_DIR = os.path.dirname(os.path.realpath(__file__))
_THRIFT_BASE_PORT = 9090

build_dir = './build'
os.makedirs(build_dir, exist_ok=True)

parser = argparse.ArgumentParser(description='Mininet demo')
parser.add_argument('--behavioral-exe', type=str, required=True)
args = parser.parse_args()

BMv2_network_config = json.load(open('./temp/BMv2_network_config.json', 'r'))

# ===================== TOPOLOGY =====================
class DINC_topology(Topo):
    def __init__(self, sw_path, BMv2_network_config, **opts):
        super().__init__(**opts)

        switches = []

        for id in BMv2_network_config['switch id']:
            program_id = BMv2_network_config['switch to P4 file'][str(id)]
            program = program_id.split('/')[2].split('.')[0]

            json_file = './build/' + program + '.json'
            info_file = './build/' + program + '.p4info.txt'

            os.system(f"p4c-bm2-ss --std p4-16 ./P4/{program}.p4 -o {json_file} --p4runtime-files {info_file}")

            switch = self.addSwitch(
                f's{int(id)}',
                sw_path=sw_path,
                json_path=json_file,
                thrift_port=_THRIFT_BASE_PORT + int(id),
                pcap_dump=False,
                device_id=int(id)
            )

            switches.append(switch)

            if int(id) in BMv2_network_config['switch to server']:
                host_id = 254 if int(id) == 0 else int(id)

                host = self.addHost(
                    f'h{int(id)}',
                    ip=f"10.0.0.{host_id}",
                    mac=f'10:00:00:00:00:{int(id):02x}'
                )

                self.addLink(host, switch, port2=88)

        for pair in BMv2_network_config['switch to switch']:
            i_switch = BMv2_network_config['switch to switch'][pair][0]
            j_switch = BMv2_network_config['switch to switch'][pair][1]
            i_port = int(BMv2_network_config['switch port'][pair][0])
            j_port = int(BMv2_network_config['switch port'][pair][1])

            self.addLink(
                switches[i_switch],
                switches[j_switch],
                port1=i_port,
                port2=j_port
            )

# ================= PATH COMPUTATION =================
def build_graph(config):
    graph = {}

    for pair in config['switch to switch']:
        s1 = config['switch to switch'][pair][0]
        s2 = config['switch to switch'][pair][1]

        n1 = f"s{s1}"
        n2 = f"s{s2}"

        graph.setdefault(n1, []).append(n2)
        graph.setdefault(n2, []).append(n1)

    return graph


def get_path(graph, src, dst):
    from collections import deque

    queue = deque([[src]])
    visited = set()

    while queue:
        path = queue.popleft()
        node = path[-1]

        if node == dst:
            return path

        if node not in visited:
            visited.add(node)
            for neighbor in graph.get(node, []):
                queue.append(path + [neighbor])

    return []

# ===================== MAIN =====================
def main():

    topo = DINC_topology(args.behavioral_exe, BMv2_network_config)

    net = Mininet(
        topo=topo,
        host=P4Host,
        switch=P4Switch,
        controller=None,
        autoStaticArp=True
    )

    switch_names = [f"s{int(i)}" for i in BMv2_network_config['switch id']]
    init_switches(switch_names)

    net.start()
    os.system('bash insert_rules.sh')

    # ================= HOST CONFIG =================
    for n in BMv2_network_config['switch id']:
        if int(n) in BMv2_network_config['switch to server']:
            h = net.get(f'h{int(n)}')

            for off in ["rx", "tx", "sg"]:
                h.cmd(f"/sbin/ethtool --offload eth0 {off} off")

            h.cmd("sysctl -w net.ipv6.conf.all.disable_ipv6=1")
            h.cmd("sysctl -w net.ipv6.conf.default.disable_ipv6=1")
            h.cmd("sysctl -w net.ipv6.conf.lo.disable_ipv6=1")
            h.cmd("sysctl -w net.ipv4.tcp_congestion_control=reno")
            h.cmd("iptables -I OUTPUT -p icmp --icmp-type destination-unreachable -j DROP")

    sleep(1)

    print("\nReady !")

    # ================= INPUT =================
    print("\nAvailable switches:", switch_names)

    src_switch = input("Enter Source Switch: ").strip()
    dst_switch = input("Enter Destination Switch: ").strip()

    if src_switch not in switch_names or dst_switch not in switch_names:
        print(" Invalid input! Use switch names...")
        net.stop()
        return

    # ================= BEFORE =================
    print("\n================ BEFORE (STATIC ROUTING) ================\n")
    for i in range(10):
        print(f"[STATIC] Packet {i+1} → s0")

    print("\nAll traffic handled by s0 → OVERLOAD")

    # ================= AFTER =================
    print("\n================ AFTER (PATH-AWARE LOAD BALANCING) ================\n")

    graph = build_graph(BMv2_network_config)
    current_path = get_path(graph, src_switch, dst_switch)

    if not current_path:
        print(" No path found!")
        net.stop()
        return

    print(f"Computed Path: {current_path}")

    candidates = ["s0", "s1", "s4", "s5"]

    init_switches(switch_names)
    processing_queue = []

    for i in range(10):
        selected = route_packet(candidates, path=current_path)
        print(f"[LOAD BALANCER] Packet {i+1} → {selected}")

        processing_queue.append(selected)

        if len(processing_queue) > 3:
            finished = processing_queue.pop(0)
            release_load(finished)

    print_load()

    print("\nLoad is now distributed across path-aware switches")

    # ================= CLI =================
    CLI(net)

    net.stop()

# ===================== RUN =====================
if __name__ == '__main__':
    setLogLevel('info')
    main()
