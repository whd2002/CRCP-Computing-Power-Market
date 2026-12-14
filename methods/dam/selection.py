from dataclasses import dataclass
import math


@dataclass(frozen=True)
class AllocationState:
    value: float
    buyers: tuple


def pareto_prune(states):
    frontier = {}
    best = -math.inf
    for used in sorted(states):
        candidate = states[used]
        if candidate.value > best + 1e-12:
            frontier[used] = candidate
            best = candidate.value
    return frontier


def capacity_selection(buyers, capacity, values, quantum=0.1):
    if not math.isfinite(capacity) or capacity < 0 or not math.isfinite(quantum) or quantum <= 0:
        raise ValueError('Capacity must be nonnegative and quantity quantum positive')
    units = int(math.floor(capacity / quantum + 1e-9))
    states = {0: AllocationState(0.0, ())}
    peak_states = 1
    excluded = []
    for buyer in buyers:
        weight = int(math.ceil(buyer.quantity / quantum - 1e-9))
        value = float(values[buyer.identity])
        if weight > units or value <= 0:
            excluded.append(buyer.identity)
            continue
        additions = dict(states)
        for used, state in states.items():
            destination = used + weight
            if destination > units:
                continue
            trial = AllocationState(state.value + value, state.buyers + (buyer.identity,))
            existing = additions.get(destination)
            if existing is None or trial.value > existing.value + 1e-12:
                additions[destination] = trial
        peak_states = max(peak_states, len(additions))
        states = pareto_prune(additions)
    used, best = max(states.items(), key=lambda item: (item[1].value, -item[0]))
    quantities = {buyer.identity: buyer.quantity for buyer in buyers}
    actual = sum(quantities[identity] for identity in best.buyers)
    return best.buyers, {'capacity': capacity, 'rounded_capacity': units * quantum,
                         'selected_quantity': actual, 'reserved_grid_quantity': used * quantum,
                         'unused_capacity': capacity - actual, 'selected_value': best.value,
                         'selected_count': len(best.buyers), 'peak_states': peak_states,
                         'frontier_states': len(states), 'preexcluded_count': len(excluded)}
