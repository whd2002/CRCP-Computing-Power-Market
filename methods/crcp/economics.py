def shortfall_penalty(reported, delivered, upper, beta=1.1, tolerance=0.0):
    if beta <= 1 or tolerance < 0:
        raise ValueError('beta > 1 and tolerance >= 0 required')
    return beta * upper * max(reported - delivered - tolerance, 0.0)


def externality_penalty(honest_utilities, reported_utilities, deviator, convention='literal'):
    others = set(honest_utilities) | set(reported_utilities)
    harm = sum(max(honest_utilities.get(identity, 0.0) - reported_utilities.get(identity, 0.0), 0.0)
               for identity in others if identity != deviator)
    honest = honest_utilities.get(deviator, 0.0)
    reported = reported_utilities.get(deviator, 0.0)
    if convention not in {'literal', 'deviation_gain'}:
        raise ValueError('Unknown penalty convention')
    gain = honest - reported if convention == 'literal' else reported - honest
    return max(0.0, harm, gain)


def lp_utility(lower, initial_c, initial_m, final_c, final_m):
    return lower * (final_c - initial_c) + final_m - initial_m
