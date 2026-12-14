from collections import defaultdict
from dataclasses import dataclass, asdict
import math


@dataclass(frozen=True)
class Posting:
    sequence: int
    time: int
    stage: str
    reason: str
    asset: str
    sender: str
    receiver: str
    amount: float
    reference: str


class Ledger:
    """Real-asset accounting; virtual reserves never enter participant balances."""

    def __init__(self, time):
        self.time = time
        self.balances = defaultdict(lambda: defaultdict(float))
        self.opening_totals = defaultdict(float)
        self.postings = []

    def fund(self, account, asset, amount):
        if not math.isfinite(amount) or amount < 0:
            raise ValueError('Opening balances must be finite and nonnegative')
        self.balances[account][asset] += amount
        self.opening_totals[asset] += amount

    def transfer(self, sender, receiver, asset, amount, stage, reason, reference='', allow_debt=False):
        if not math.isfinite(amount) or amount < -1e-9:
            raise ValueError('Invalid ledger transfer')
        amount = max(amount, 0.0)
        if not allow_debt and self.balances[sender][asset] + 1e-8 < amount:
            raise ValueError(f'Insufficient {asset} balance for {sender}')
        self.balances[sender][asset] -= amount
        self.balances[receiver][asset] += amount
        self.postings.append(Posting(len(self.postings), self.time, stage, reason, asset,
                                     sender, receiver, amount, reference))

    def records(self):
        return [asdict(posting) for posting in self.postings]

    def conservation_residuals(self):
        totals = defaultdict(float)
        for balances in self.balances.values():
            for asset, amount in balances.items():
                totals[asset] += amount
        return {asset: totals[asset] - opening for asset, opening in self.opening_totals.items()}


@dataclass
class SellerReceipt:
    identity: str
    pool_key: tuple
    submitted: float
    deliverable: float
    proceeds: float
    fee: float
    sold: float = 0.0

    @property
    def unsold(self):
        return self.submitted - self.sold

    def reversal(self):
        fraction = self.unsold / self.submitted
        return self.unsold, self.proceeds * fraction, self.fee * fraction

    def realized_utility(self, lower, penalty):
        fraction = self.sold / self.submitted
        return (self.proceeds - self.fee) * fraction - lower * self.sold - penalty
