from dataclasses import dataclass, asdict
import math


@dataclass(frozen=True)
class SwapQuote:
    side: str
    quantity: float
    monetary: float
    fee: float
    average_price: float
    marginal_before: float
    marginal_after: float
    relative_slippage: float
    pool_version: int

    @property
    def participant_payment(self):
        return self.monetary + self.fee if self.side == 'buy' else -(self.monetary - self.fee)

    def record(self):
        return asdict(self)


def quote(pool, side, quantity, budget=None, max_slippage=None):
    if pool.phase not in {'initialized', 'trading'}:
        raise ValueError('Quotes are available only during an active pool lifetime')
    if side not in {'buy', 'sell'} or not math.isfinite(quantity) or quantity <= 0:
        raise ValueError('A swap requires a valid side and finite positive quantity')
    total_c, total_m = pool.total_c, pool.total_m
    if side == 'buy':
        if quantity > pool.real_c or quantity >= total_c:
            raise ValueError('Purchase exceeds real computing reserves')
        monetary = total_m * quantity / (total_c - quantity)
        after_c, after_m = total_c - quantity, total_m + monetary
    else:
        monetary = total_m * quantity / (total_c + quantity)
        if monetary > pool.real_m + 1e-10:
            raise ValueError('Sale exceeds real monetary reserves')
        after_c, after_m = total_c + quantity, total_m - monetary
    before, average = total_m / total_c, monetary / quantity
    slippage = abs(average / before - 1)
    fee = monetary * pool.fee
    if budget is not None and side == 'buy' and monetary + fee > budget + 1e-10:
        raise ValueError('Quoted total exceeds buyer budget')
    if max_slippage is not None and slippage > max_slippage:
        raise ValueError('Quoted price impact exceeds the requested slippage bound')
    return SwapQuote(side, quantity, monetary, fee, average, before, after_m / after_c,
                     slippage, pool.version)


def execute(pool, quotation):
    if quotation.pool_version != pool.version:
        raise ValueError('Pool changed after quotation; request a new quote')
    current = quote(pool, quotation.side, quotation.quantity)
    if current != quotation:
        raise ValueError('Quotation terms do not match current pool state')
    direction = -1 if quotation.side == 'buy' else 1
    next_c = pool.real_c + direction * quotation.quantity
    next_m = pool.real_m - direction * quotation.monetary
    if next_c < -1e-9 or next_m < -1e-9:
        raise ValueError('Swap would create negative real reserves')
    pool.real_c, pool.real_m = max(0.0, next_c), max(0.0, next_m)
    pool.fee_balance += quotation.fee
    pool.phase = 'trading'
    pool.version += 1
    return quotation.monetary, quotation.fee


def affordable_quantity(pool, budget, max_slippage=None):
    if not math.isfinite(budget) or budget < 0:
        raise ValueError('Budget must be finite and nonnegative')
    effective = budget / (1 + pool.fee)
    quantity = pool.total_c * effective / (pool.total_m + effective)
    quantity = min(pool.real_c, quantity)
    if max_slippage is not None:
        if not math.isfinite(max_slippage) or max_slippage < 0:
            raise ValueError('Slippage tolerance must be finite and nonnegative')
        quantity = min(quantity, pool.total_c * max_slippage / (1 + max_slippage))
    return max(0.0, quantity)
