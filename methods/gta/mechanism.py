from time import perf_counter
from market.model import direct_trade, external_trade
from .game import PricingGame, BestResponseSolver, GameConfig
from .response import provider_market_report


class GTA:
    """Finite-grid noncooperative price competition adapted to the common market."""

    def __init__(self, grid_size=21, max_rounds=30, tolerance=1e-5, refinement_levels=2,
                 damping=1.0, seed=2026, warm_start=False, score_breakpoints=True, randomized_updates=False):
        self.grid_size = grid_size
        self.max_rounds = max_rounds
        self.tolerance = tolerance
        self.price_log = []
        self.config = GameConfig(grid_size=grid_size, max_rounds=max_rounds, price_tolerance=tolerance,
                                 refinement_levels=refinement_levels, damping=damping, seed=seed,
                                 score_breakpoints=score_breakpoints, randomized_updates=randomized_updates)
        self.warm_start = warm_start
        self.previous_prices = {}

    def allocation(self, slot, prices):
        return PricingGame(slot).allocate(prices)[0]

    def run(self, slot):
        start = perf_counter()
        game = PricingGame(slot)
        solver = BestResponseSolver(game, self.config)
        prices, self.termination = solver.solve(self.previous_prices if self.warm_start else None)
        self.previous_prices = prices.copy()
        self.converged = self.termination == 'sampled_best_response_stationary'
        self.rounds = len(solver.history)
        self.pricing_ms = (perf_counter() - start) * 1000
        assignment, volumes = game.allocate(prices)
        self.diagnostics = {'best_response_rounds': solver.history,
                            'response_search': [dict(row, time=slot.time) for row in solver.responses.values()],
                            'market_allocation': provider_market_report(game, prices, assignment, volumes),
                            'provider_outcomes': [{'time': slot.time, 'seller': identity, 'price': price,
                                                   'volume': volumes.get(identity, 0.0),
                                                   'sampled_regret': solver.regrets[identity],
                                                   'termination': self.termination}
                                                  for identity, price in prices.items()]}
        sellers = {seller.identity: seller for seller in slot.sellers}
        trades = []
        for buyer in slot.buyers:
            started = perf_counter()
            identity = assignment.get(buyer.identity)
            if identity is None:
                trades.append(external_trade(slot, buyer, started))
                continue
            seller = sellers[identity]
            trades.append(direct_trade(slot, buyer, seller, prices[identity], prices[identity], started))
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': prices[identity]})
        return trades
