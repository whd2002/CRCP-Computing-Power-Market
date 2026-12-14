import math
import numpy as np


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


def members(slot, capacities, bids=None, asks=None, quantum=0.1, pair_bids=None):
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
        selected = knapsack(eligible, capacities[seller.identity], values, quantum)
        assignments.update({identity: seller.identity for identity in selected})
    return assignments


def critical_prices(slot, capacities, assignment, quantum=0.1, iterations=28, pair_bids=None):
    bids = {buyer.identity: buyer.bid for buyer in slot.buyers}
    asks = {seller.identity: seller.ask for seller in slot.sellers}
    payments = {}
    revenues = {}
    for identity, seller_id in assignment.items():
        lower, upper = asks[seller_id], bids[identity]
        trial = bids.copy()
        for _ in range(iterations):
            middle = (lower + upper) / 2
            trial[identity] = middle
            if identity in members(slot, capacities, trial, asks, quantum, pair_bids):
                upper = middle
            else:
                lower = middle
        payments[identity] = upper
    for seller_id in set(assignment.values()):
        lower, upper = asks[seller_id], max(bids.values(), default=asks[seller_id])
        trial = asks.copy()
        for _ in range(iterations):
            middle = (lower + upper) / 2
            trial[seller_id] = middle
            if seller_id in members(slot, capacities, bids, trial, quantum, pair_bids).values():
                lower = middle
            else:
                upper = middle
        revenues[seller_id] = lower
    return payments, revenues


def estimate_overload(slot, assignment, attendance, scenarios, random):
    loads = {seller.identity: np.zeros(scenarios) for seller in slot.sellers}
    for buyer in slot.buyers:
        if buyer.identity in assignment:
            loads[assignment[buyer.identity]] += random.binomial(1, attendance, scenarios) * buyer.quantity
    return max((float(np.mean(loads[seller.identity] > seller.available)) for seller in slot.sellers), default=0.0)
