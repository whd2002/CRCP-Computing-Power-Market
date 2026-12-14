from dataclasses import dataclass
import numpy as np


@dataclass
class RiskProfile:
    attendance: float = 0.9
    availability: float = 1.0
    seller_overload_limit: float = 0.1
    buyer_failure_limit: float = 0.1
    scenarios: int = 128
    seed: int = 2026


class ScenarioBank:
    """Common random scenarios reused across candidate overbooking rates."""

    def __init__(self, slot, profile, attendance=None, availability=None):
        self.slot, self.profile = slot, profile
        random = np.random.default_rng(profile.seed + slot.time)
        self.present = {}
        self.capacity = {}
        for buyer in slot.buyers:
            probability = (attendance or {}).get(buyer.identity, profile.attendance)
            self.present[buyer.identity] = random.binomial(1, probability, profile.scenarios).astype(bool)
        for seller in slot.sellers:
            probability = (availability or {}).get(seller.identity, profile.availability)
            self.capacity[seller.identity] = random.binomial(1, probability, profile.scenarios) * seller.available

    def evaluate(self, assignment, payments, rewards):
        sellers = {seller.identity: seller for seller in self.slot.sellers}
        loads = {identity: np.zeros(self.profile.scenarios) for identity in sellers}
        for buyer in self.slot.buyers:
            if buyer.identity in assignment:
                loads[assignment[buyer.identity]] += buyer.quantity * self.present[buyer.identity]
        seller_risks = {identity: float(np.mean(loads[identity] > capacity + 1e-9))
                        for identity, capacity in self.capacity.items()}
        remaining = {identity: capacity.copy() for identity, capacity in self.capacity.items()}
        buyer_risks, expected_welfare, expected_margin = {}, 0.0, 0.0
        for buyer in sorted(self.slot.buyers, key=lambda item: (-item.bid, item.identity)):
            identity = assignment.get(buyer.identity)
            if identity is None:
                continue
            attended = self.present[buyer.identity]
            success = attended & (remaining[identity] + 1e-9 >= buyer.quantity)
            remaining[identity] -= success * buyer.quantity
            buyer_risks[buyer.identity] = float(np.sum(attended & ~success) / max(1, np.sum(attended)))
            expected_welfare += float(np.mean(success)) * buyer.quantity * (buyer.bid - sellers[identity].ask)
            expected_margin += float(np.mean(success)) * buyer.quantity * (payments[buyer.identity] - rewards[identity])
        feasible = (max(seller_risks.values(), default=0) <= self.profile.seller_overload_limit
                    and max(buyer_risks.values(), default=0) <= self.profile.buyer_failure_limit
                    and expected_margin >= -1e-8)
        return {'feasible': feasible, 'seller_risk': max(seller_risks.values(), default=0),
                'buyer_risk': max(buyer_risks.values(), default=0), 'expected_welfare': expected_welfare,
                'expected_auctioneer_margin': expected_margin}
