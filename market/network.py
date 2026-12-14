import math
import networkx as nx
import numpy as np


def wireless_rate(distance_km, bandwidth_mhz, transmit_watts, fading_power, interference=0.0):
    if distance_km <= 0 or bandwidth_mhz <= 0 or transmit_watts <= 0:
        raise ValueError('Distance, bandwidth and power must be positive')
    bandwidth = bandwidth_mhz * 1e6
    noise_density = 10 ** ((-174.0 - 30.0) / 10.0)
    path_loss = 128.1 + 37.6 * math.log10(distance_km)
    gain = 10 ** (-path_loss / 10.0) * fading_power
    return bandwidth * math.log2(1 + transmit_watts * gain / (noise_density * bandwidth + interference)) / 1e6


def build_backhaul(stations, probability, seed):
    random = np.random.default_rng(seed)
    graph = nx.erdos_renyi_graph(stations, probability, seed=seed)
    for source, target in graph.edges:
        graph[source][target]['mbps'] = float(random.uniform(80, 120))
    return graph


def end_to_end(graph, source, target, wireless_mbps):
    if source == target:
        return wireless_mbps
    try:
        path = nx.shortest_path(graph, source, target)
    except nx.NetworkXNoPath:
        return 0.0
    return min([wireless_mbps] + [graph[left][right]['mbps'] for left, right in zip(path, path[1:])])
