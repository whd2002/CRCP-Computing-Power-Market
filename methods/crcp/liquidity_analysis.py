import math
from .execution import quote


def pool_exposure(pool):
    if pool.liquidity <= 0:
        raise ValueError('Liquidity analysis requires an initialized pool')
    sell_capacity = max(0.0, pool.liquidity / math.sqrt(pool.lower) - pool.total_c)
    return {'price': pool.price, 'lower': pool.lower, 'upper': pool.upper,
            'real_computing': pool.real_c, 'real_monetary': pool.real_m,
            'virtual_computing': pool.virtual_c, 'virtual_monetary': pool.virtual_m,
            'buy_capacity': pool.real_c, 'sell_capacity': sell_capacity,
            'fee_balance': pool.fee_balance, 'liquidity': pool.liquidity,
            'relative_location': (pool.price - pool.lower) / (pool.upper - pool.lower),
            'reserve_product_residual': pool.total_c * pool.total_m - pool.liquidity ** 2}


def depth_schedule(pool, fractions=(0.1, 0.25, 0.5, 0.75, 0.9)):
    exposure = pool_exposure(pool)
    rows = []
    for side in ['buy', 'sell']:
        capacity = exposure[f'{side}_capacity']
        for fraction in fractions:
            if not 0 < fraction < 1:
                raise ValueError('Depth fractions must be strictly inside (0,1)')
            quantity = capacity * fraction
            if quantity <= 1e-12:
                continue
            quotation = quote(pool, side, quantity)
            rows.append(dict(quotation.record(), capacity_fraction=fraction))
    return rows


def lp_position(lower, deposited_c, deposited_m, allocated_c, allocated_m):
    initial = lower * deposited_c + deposited_m
    final = lower * allocated_c + allocated_m
    return {'deposited_c': deposited_c, 'deposited_m': deposited_m,
            'allocated_c': allocated_c, 'allocated_m': allocated_m,
            'initial_value': initial, 'final_value': final, 'utility': final - initial,
            'return_fraction': (final - initial) / initial if initial > 0 else math.nan}
