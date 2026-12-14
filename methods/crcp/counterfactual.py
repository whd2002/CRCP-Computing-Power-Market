from copy import deepcopy
from .mechanism import CRCP
from .economics import externality_penalty


def utilities(engine):
    return {**{f'buyer:{identity}': amount for identity, amount in engine.buyer_utilities.items()},
            **{f'seller:{identity}': amount for identity, amount in engine.seller_utilities.items()}}


def compare_report(slot, role, identity, reported_quantity, convention='deviation_gain', **parameters):
    if role not in {'buyer', 'seller'} or reported_quantity <= 0:
        raise ValueError('Choose a participant role and a positive reported quantity')
    honest_engine, reported_engine = CRCP(**parameters), CRCP(**parameters)
    honest_engine.run(deepcopy(slot))
    reported_slot = deepcopy(slot)
    participants = reported_slot.buyers if role == 'buyer' else reported_slot.sellers
    participant = next((item for item in participants if item.identity == identity), None)
    if participant is None:
        raise KeyError(identity)
    true_quantity = participant.quantity
    participant.quantity = reported_quantity
    reported_trades = reported_engine.run(reported_slot)
    honest, reported = utilities(honest_engine), utilities(reported_engine)
    key = f'{role}:{identity}'
    if role == 'buyer' and reported_quantity > true_quantity:
        internal = any(trade.buyer == identity and not trade.external for trade in reported_trades)
        if internal:
            reported[key] -= slot.bounds[participant.region, participant.gpu][1] * (reported_quantity - true_quantity)
    charge = externality_penalty(honest, reported, key, convention) if reported_quantity < true_quantity else 0.0
    return {'role': role, 'identity': identity, 'true_quantity': true_quantity, 'reported_quantity': reported_quantity,
            'honest_utility': honest[key], 'reported_utility_before_externality': reported[key],
            'externality_charge': charge, 'net_deviation_gain': reported[key] - charge - honest[key],
            'convention': convention}


def deviation_sweep(slot, role, identity, multipliers=(0.5, 0.75, 1.0, 1.25, 1.5), **parameters):
    participants = slot.buyers if role == 'buyer' else slot.sellers
    original = next(item.quantity for item in participants if item.identity == identity)
    return [compare_report(slot, role, identity, original * multiplier, **parameters) for multiplier in multipliers]
