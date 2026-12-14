from dataclasses import dataclass, field
import math
from .execution import quote, execute


@dataclass
class Pool:
    lower: float
    upper: float
    fee: float = 0.003
    real_c: float = 0.0
    real_m: float = 0.0
    liquidity: float = 0.0
    fee_balance: float = 0.0
    contributions: dict = field(default_factory=dict)
    phase: str = field(default='empty', init=False)
    version: int = field(default=0, init=False)

    def __post_init__(self):
        if not all(math.isfinite(value) for value in [self.lower, self.upper, self.fee]):
            raise ValueError('Pool parameters must be finite')
        if not 0 < self.lower < self.upper or not 0 <= self.fee < 1:
            raise ValueError('Pool requires positive ordered bounds and a valid swap fee')
        if self.real_c or self.real_m or self.liquidity or self.fee_balance or self.contributions:
            raise ValueError('Initialize reserves through add_liquidity, not constructor balances')

    @property
    def equilibrium(self):
        return 4 * self.lower * self.upper / (math.sqrt(self.lower) + math.sqrt(self.upper)) ** 2

    @property
    def virtual_c(self):
        return self.liquidity / math.sqrt(self.upper)

    @property
    def virtual_m(self):
        return self.liquidity * math.sqrt(self.lower)

    @property
    def total_c(self):
        return self.real_c + self.virtual_c

    @property
    def total_m(self):
        return self.real_m + self.virtual_m

    @property
    def price(self):
        return self.total_m / self.total_c

    def add_liquidity(self, identity, c_tokens):
        if self.phase not in {'empty', 'initialized'} or not math.isfinite(c_tokens):
            raise ValueError('Liquidity can be added only during initialization')
        if c_tokens <= 0 or self.lower <= 0 or self.upper <= self.lower:
            raise ValueError('Invalid liquidity or bounds')
        if self.liquidity and abs(self.price - self.equilibrium) > 1e-8:
            raise ValueError('Liquidity additions belong to initialization only')
        addition = c_tokens / (1 / math.sqrt(self.equilibrium) - 1 / math.sqrt(self.upper))
        m_tokens = addition * (math.sqrt(self.equilibrium) - math.sqrt(self.lower))
        self.real_c += c_tokens
        self.real_m += m_tokens
        self.liquidity += addition
        self.contributions[identity] = self.contributions.get(identity, 0.0) + addition
        self.phase = 'initialized'
        self.version += 1
        return m_tokens

    def quote_buy(self, quantity):
        return quote(self, 'buy', quantity).monetary

    def quote_sell(self, quantity):
        return quote(self, 'sell', quantity).monetary

    def buy(self, quantity):
        return execute(self, quote(self, 'buy', quantity))

    def sell(self, quantity):
        return execute(self, quote(self, 'sell', quantity))

    def return_unsold(self, quantity, proceeds, fee):
        if self.phase not in {'initialized', 'trading', 'settling'}:
            raise ValueError('Pool cannot settle in its current lifecycle phase')
        if any(not math.isfinite(value) or value < 0 for value in [quantity, proceeds, fee]):
            raise ValueError('Settlement values must be finite and nonnegative')
        if quantity > self.real_c + 1e-8 or fee > self.fee_balance + 1e-8:
            raise ValueError('Settlement exceeds remaining real reserves or fee balance')
        self.real_c -= quantity
        self.real_m += proceeds
        self.fee_balance -= fee
        self.phase = 'settling'
        self.version += 1

    def finalize(self):
        if self.liquidity <= 0 or self.phase == 'closed':
            raise ValueError('Pool is empty or already finalized')
        allocations = {identity: (amount / self.liquidity * self.real_c,
                                  amount / self.liquidity * (self.real_m + self.fee_balance))
                       for identity, amount in self.contributions.items()}
        self.real_c = self.real_m = self.liquidity = self.fee_balance = 0.0
        self.contributions.clear()
        self.phase = 'closed'
        self.version += 1
        return allocations

    def manipulation_capital(self, multiplier):
        target = self.price * multiplier
        if not self.lower <= target <= self.upper:
            return math.inf
        invariant = self.total_c * self.total_m
        if multiplier >= 1:
            return (math.sqrt(invariant * target) - self.total_m) * (1 + self.fee)
        quantity = math.sqrt(invariant / target) - self.total_c
        return quantity * self.price
