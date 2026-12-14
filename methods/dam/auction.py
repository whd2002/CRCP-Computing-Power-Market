import math
import numpy as np
from .selection import capacity_selection


def knapsack(buyers, capacity, values, quantum=0.1):
    units = int(math.floor(capacity / quantum + 1e-9))
    states = {0: (0.0, ())}
    for buyer in buyers:
        weight = int(math.ceil(buyer.quantity / quantum - 1e-9))
        additions = {}
        for used, (utility, selected) in states.items():
            destination = used + weight
            if destination <= units:
                candidate = (utility + values[buyer.identity], selected + (buyer.identity,))
                existing = additions.get(destination, states.get(destination, (-math.inf, ())))
                if candidate[0] > existing[0]:
                    additions[destination] = candidate
        for destination, candidate in additions.items():
            if candidate[0] > states.get(destination, (-math.inf, ()))[0]:
                states[destination] = candidate
    return max(states.values(), key=lambda value: value[0])[1]


def members(slot, capacities, bids=None, asks=None, quantum=0.1, pair_bids=None, diagnostics=None):
    bids = bids or {buyer.identity: buyer.bid for buyer in slot.buyers}
    asks = asks or {seller.identity: seller.ask for seller in slot.sellers}
    def offered(buyer, seller):
        return min(bids[buyer.identity], (pair_bids or {}).get((buyer.identity, seller.identity), bids[buyer.identity]))
    average = {buyer.identity: sum(offered(buyer, seller) for seller in slot.sellers) / max(1, len(slot.sellers))
               for buyer in slot.buyers}
    buyers = sorted(slot.buyers, key=lambda buyer: (-average[buyer.identity], buyer.identity))
    sellers = sorted(slot.sellers, key=lambda seller: (asks[seller.identity], seller.identity))
    best = (0, 0, 0)
    for buyer_count in range(1, len(buyers)):
        for seller_count in range(1, len(sellers)):
            if average[buyers[buyer_count].identity] < asks[sellers[seller_count].identity]:
                continue
            boundary = (buyer_count + 1 == len(buyers) or seller_count + 1 == len(sellers)
                        or average[buyers[buyer_count + 1].identity] < asks[sellers[seller_count + 1].identity])
            capacity = sum(capacities[seller.identity] for seller in sellers[:seller_count])
            demand = sum(buyer.quantity for buyer in buyers[:buyer_count])
            if boundary and demand <= capacity and buyer_count > best[0]:
                best = (buyer_count, buyer_count, seller_count)
    assignments = {}
    for seller in reversed(sellers[:best[2]]):
        eligible = []
        for buyer in buyers[:best[1]]:
            up, down = slot.rates(buyer, seller)
            if (buyer.identity not in assignments and buyer.gpu == seller.gpu
                    and up >= buyer.min_up and down >= buyer.min_down
                    and offered(buyer, seller) >= max(asks[seller.identity], average[buyer.identity])):
                eligible.append(buyer)
        values = {buyer.identity: (offered(buyer, seller) - asks[seller.identity]) * buyer.quantity
                  for buyer in eligible}
        selected, allocation_report = capacity_selection(eligible, capacities[seller.identity], values, quantum)
        if diagnostics is not None:
            diagnostics.append(dict(allocation_report, seller=seller.identity, time=slot.time, gpu=seller.gpu,
                                    eligible_buyers=len(eligible), admitted_buyers=best[1], admitted_sellers=best[2]))
        assignments.update({identity: seller.identity for identity in selected})
    return assignments


def critical_prices(slot, capacities, assignment, quantum=0.1, iterations=28, pair_bids=None, diagnostics=None):
    if iterations < 1:
        raise ValueError('Critical-price search needs at least one iteration')
    bids = {buyer.identity: buyer.bid for buyer in slot.buyers}
    asks = {seller.identity: seller.ask for seller in slot.sellers}
    payments = {}
    revenues = {}
    for identity, seller_id in assignment.items():
        buyer = next(item for item in slot.buyers if item.identity == identity)
        upper = min(bids[identity], (pair_bids or {}).get((identity, seller_id), bids[identity]),
                    buyer.budget / buyer.quantity, slot.bounds[buyer.region, buyer.gpu][1])
        lower = asks[seller_id]
        if upper < lower:
            payments[identity] = upper
            continue
        trial = bids.copy()
        for step in range(iterations):
            if upper - lower <= 1e-7:
                break
            middle = (lower + upper) / 2
            trial[identity] = middle
            if members(slot, capacities, trial, asks, quantum, pair_bids).get(identity) == seller_id:
                upper = middle
            else:
                lower = middle
        payments[identity] = upper
        if diagnostics is not None:
            diagnostics.append({'role': 'buyer', 'identity': identity, 'counterparty': seller_id,
                                'lower_bound': lower, 'upper_bound': upper, 'price': upper,
                                'iterations': step + 1, 'time': slot.time})
    for seller_id in set(assignment.values()):
        lower, upper = asks[seller_id], max(bids.values(), default=asks[seller_id])
        trial = asks.copy()
        for step in range(iterations):
            if upper - lower <= 1e-7:
                break
            middle = (lower + upper) / 2
            trial[seller_id] = middle
            if seller_id in members(slot, capacities, bids, trial, quantum, pair_bids).values():
                lower = middle
            else:
                upper = middle
        revenues[seller_id] = lower
        if diagnostics is not None:
            diagnostics.append({'role': 'seller', 'identity': seller_id, 'lower_bound': lower,
                                'upper_bound': upper, 'price': lower, 'iterations': step + 1, 'time': slot.time})
    return payments, revenues


def estimate_overload(slot, assignment, attendance, scenarios, random):
    loads = {seller.identity: np.zeros(scenarios) for seller in slot.sellers}
    for buyer in slot.buyers:
        if buyer.identity in assignment:
            loads[assignment[buyer.identity]] += random.binomial(1, attendance, scenarios) * buyer.quantity
    return max((float(np.mean(loads[seller.identity] > seller.available)) for seller in slot.sellers), default=0.0)
