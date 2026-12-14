from dataclasses import dataclass, field
import math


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
        return m_tokens

    def quote_buy(self, quantity):
        if quantity <= 0 or quantity > self.real_c + 1e-10:
            raise ValueError('Insufficient real C-Tokens')
        return self.total_c * self.total_m / (self.total_c - quantity) - self.total_m

    def quote_sell(self, quantity):
        if quantity <= 0:
            raise ValueError('Quantity must be positive')
        proceeds = self.total_m - self.total_c * self.total_m / (self.total_c + quantity)
        if proceeds > self.real_m + 1e-10:
            raise ValueError('Insufficient real M-Tokens')
        return proceeds

    def buy(self, quantity):
        payment = self.quote_buy(quantity)
        self.real_c -= quantity
        self.real_m += payment
        self.fee_balance += payment * self.fee
        return payment, payment * self.fee

    def sell(self, quantity):
        proceeds = self.quote_sell(quantity)
        self.real_c += quantity
        self.real_m -= proceeds
        self.fee_balance += proceeds * self.fee
        return proceeds, proceeds * self.fee

    def return_unsold(self, quantity, proceeds, fee):
        self.real_c -= quantity
        self.real_m += proceeds
        self.fee_balance -= fee

    def finalize(self):
        allocations = {identity: (amount / self.liquidity * self.real_c,
                                  amount / self.liquidity * (self.real_m + self.fee_balance))
                       for identity, amount in self.contributions.items()}
        self.real_c = self.real_m = self.liquidity = self.fee_balance = 0.0
        self.contributions.clear()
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
