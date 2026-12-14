from collections import defaultdict
from time import perf_counter
from market.model import Trade, external_trade
from .pool import Pool
from .economics import shortfall_penalty, lp_utility
from .ledger import Ledger, SellerReceipt
from .routing import Router
from .liquidity_analysis import pool_exposure, lp_position


class CRCP:
    def __init__(self, fee=0.003, beta=1.1, tolerance=0.0, lp_contributions=None):
        if not 0 <= fee < 1 or beta <= 1 or tolerance < 0:
            raise ValueError('Invalid fee, penalty multiplier, or tolerance')
        self.fee, self.beta, self.tolerance = fee, beta, tolerance
        self.lp_contributions = {}
        for key, contributions in (lp_contributions or {}).items():
            if isinstance(key, str):
                time, region, gpu = key.split(':', 2)
                key = int(time), int(region), gpu
            self.lp_contributions[key] = contributions
        self.price_log, self.attack_log, self.settlements = [], [], []
        self.pools = {}

    @staticmethod
    def pool_account(key):
        return f'pool:{key[0]}:{key[1]}'

    @staticmethod
    def service_asset(key):
        return f'C:{key[0]}:{key[1]}'

    def record_price(self, key, stage, transaction):
        pool = self.pools[key]
        self.price_log.append({'time': self.slot.time, 'trade': transaction, 'region': key[0],
                               'gpu': key[1], 'price': pool.price, 'stage': stage,
                               'real_c': pool.real_c, 'real_m': pool.real_m,
                               'virtual_c': pool.virtual_c, 'virtual_m': pool.virtual_m})

    def initialize(self, slot):
        self.slot = slot
        self.ledger = Ledger(slot.time)
        self.receipts, self.deposits, self.seller_utilities, self.buyer_utilities = {}, {}, {}, {}
        self.lp_utilities, self.rejected_sellers, self.lp_positions = {}, [], []
        self.pools = {key: Pool(*bounds, fee=self.fee) for key, bounds in slot.bounds.items()}
        for buyer in slot.buyers:
            self.ledger.fund(f'buyer:{buyer.identity}', 'M', buyer.budget)
        for seller in slot.sellers:
            self.ledger.fund(f'seller:{seller.identity}', self.service_asset((seller.region, seller.gpu)), seller.quantity)
        for key, pool in self.pools.items():
            contributions = self.lp_contributions.get((slot.time, *key), {'aggregate-lp': slot.liquidity[key]})
            if not contributions or abs(sum(contributions.values()) - slot.liquidity[key]) > 1e-7:
                raise ValueError('Named LP deposits must sum to the prepared pool liquidity')
            self.deposits[key] = {}
            for identity, amount in contributions.items():
                monetary = pool.add_liquidity(identity, amount)
                account = f'lp:{identity}:{key[0]}:{key[1]}'
                self.deposits[key][identity] = (amount, monetary)
                self.ledger.fund(account, self.service_asset(key), amount)
                self.ledger.fund(account, 'M', monetary)
                self.ledger.transfer(account, self.pool_account(key), self.service_asset(key), amount,
                                     'initialization', 'LP computing contribution', identity)
                self.ledger.transfer(account, self.pool_account(key), 'M', monetary,
                                     'initialization', 'LP monetary contribution', identity)
            self.record_price(key, 'initialized', 0)

    def submit_sellers(self):
        for index, seller in enumerate(self.slot.sellers):
            key = seller.region, seller.gpu
            pool = self.pools[key]
            try:
                proceeds, fee = pool.sell(seller.quantity)
            except ValueError as error:
                seller.remaining = 0.0
                self.rejected_sellers.append({'time': self.slot.time, 'seller': seller.identity, 'reason': str(error)})
                self.seller_utilities[seller.identity] = 0.0
                continue
            seller.remaining = min(seller.quantity, seller.available)
            self.receipts[seller.identity] = SellerReceipt(seller.identity, key, seller.quantity,
                                                          seller.available, proceeds, fee)
            account, pool_account = f'seller:{seller.identity}', self.pool_account(key)
            self.ledger.transfer(account, pool_account, self.service_asset(key), seller.quantity,
                                 'transaction', 'seller deposit', seller.identity)
            self.ledger.transfer(pool_account, account, 'M', proceeds,
                                 'transaction', 'seller provisional proceeds', seller.identity)
            self.ledger.transfer(account, pool_account + ':fees', 'M', fee,
                                 'transaction', 'seller fee', seller.identity)
            self.record_price(key, 'seller_submission', index + 1)

    def process_buyers(self):
        self.router = Router(self.slot, self.pools, self.receipts)
        trades = []
        for buyer in self.slot.buyers:
            started = perf_counter()
            route = self.router.select(buyer)
            if route is None:
                trades.append(external_trade(self.slot, buyer, started))
                self.buyer_utilities[buyer.identity] = 0.0
                continue
            key = route.pool_key
            pool = self.pools[key]
            payment, fee = pool.buy(buyer.quantity)
            self.router.sellers[route.seller_id].remaining -= buyer.quantity
            receipt = self.receipts[route.seller_id]
            receipt.sold += buyer.quantity
            pool_account, buyer_account = self.pool_account(key), f'buyer:{buyer.identity}'
            self.ledger.transfer(buyer_account, pool_account, 'M', payment, 'transaction', 'buyer payment', buyer.identity)
            self.ledger.transfer(buyer_account, pool_account + ':fees', 'M', fee, 'transaction', 'buyer fee', buyer.identity)
            self.ledger.transfer(pool_account, buyer_account, self.service_asset(key), buyer.quantity,
                                 'transaction', 'nontransferable service right', buyer.identity)
            revenue = (receipt.proceeds - receipt.fee) * buyer.quantity / receipt.submitted
            utility = self.slot.bounds[buyer.region, buyer.gpu][1] * buyer.quantity - payment - fee
            self.buyer_utilities[buyer.identity] = utility
            trades.append(Trade(buyer.identity, route.seller_id, key[0], key[1], buyer.quantity,
                                payment + fee, revenue, utility, revenue - pool.lower * buyer.quantity,
                                payment / buyer.quantity, False, (perf_counter() - started) * 1000))
            self.record_price(key, 'buyer_execution', len(trades))
        return trades

    def finalize(self, trades):
        trade_index = defaultdict(list)
        for trade in trades:
            if not trade.external:
                trade_index[trade.seller].append(trade)
        self.utility_adjustments = []
        for identity, receipt in self.receipts.items():
            key = receipt.pool_key
            pool = self.pools[key]
            unsold, return_m, refund_fee = receipt.reversal()
            pool.return_unsold(unsold, return_m, refund_fee)
            account, pool_account = f'seller:{identity}', self.pool_account(key)
            self.ledger.transfer(pool_account, account, self.service_asset(key), unsold,
                                 'finalization', 'unsold service return', identity)
            self.ledger.transfer(pool_account + ':fees', account, 'M', refund_fee,
                                 'finalization', 'proportional fee refund', identity)
            self.ledger.transfer(account, pool_account, 'M', return_m,
                                 'finalization', 'provisional proceeds reversal', identity)
            penalty = shortfall_penalty(receipt.submitted, receipt.deliverable, pool.upper, self.beta, self.tolerance)
            self.ledger.transfer(account, 'penalty-escrow', 'M', penalty, 'finalization',
                                 'recorded shortfall liability', identity, allow_debt=True)
            self.seller_utilities[identity] = receipt.realized_utility(pool.lower, penalty)
            self.settlements.append({'time': self.slot.time, 'seller': identity, 'sold': receipt.sold,
                                     'unsold': unsold, 'refund_fee': refund_fee, 'return_m': return_m,
                                     'penalty': penalty, 'utility': self.seller_utilities[identity]})
            if trade_index[identity]:
                trade_index[identity][0].seller_utility -= penalty
            elif penalty:
                self.utility_adjustments.append({'time': self.slot.time, 'seller': identity,
                                                  'seller_utility': -penalty, 'reason': 'unmatched seller shortfall'})
        for key, pool in self.pools.items():
            account, lower, fees = self.pool_account(key), pool.lower, pool.fee_balance
            self.ledger.transfer(account + ':fees', account, 'M', fees, 'finalization', 'release LP fees')
            for identity, (final_c, final_m) in pool.finalize().items():
                lp_account = f'lp:{identity}:{key[0]}:{key[1]}'
                self.ledger.transfer(account, lp_account, self.service_asset(key), final_c,
                                     'finalization', 'LP computing distribution', identity)
                self.ledger.transfer(account, lp_account, 'M', final_m,
                                     'finalization', 'LP monetary distribution', identity)
                self.lp_utilities[key, identity] = lp_utility(lower, *self.deposits[key][identity], final_c, final_m)
                self.lp_positions.append(dict(lp_position(lower, *self.deposits[key][identity], final_c, final_m),
                                              time=self.slot.time, region=key[0], gpu=key[1], provider=identity))

    def run(self, slot):
        started = perf_counter()
        self.initialize(slot)
        self.submit_sellers()
        trades = self.process_buyers()
        exposure = [dict(pool_exposure(pool), time=slot.time, region=key[0], gpu=key[1])
                    for key, pool in self.pools.items()]
        for key, pool in self.pools.items():
            for multiplier in [0.1, 0.5, 1.5, 2.0]:
                self.attack_log.append({'time': slot.time, 'region': key[0], 'gpu': key[1],
                                        'multiplier': multiplier, 'capital': pool.manipulation_capital(multiplier)})
        self.finalize(trades)
        self.utility_summary = {'buyer_utility': sum(self.buyer_utilities.values()),
                                'seller_utility': sum(self.seller_utilities.values()),
                                'lp_utility': sum(self.lp_utilities.values())}
        self.diagnostics = {'ledger': self.ledger.records(), 'routing': self.router.routes,
                            'pool_exposure': exposure, 'lp_positions': self.lp_positions,
                            'buyer_rejections': self.router.rejections, 'seller_rejections': self.rejected_sellers,
                            'settlement': [row for row in self.settlements if row['time'] == slot.time],
                            'utility_adjustments': self.utility_adjustments,
                            'conservation': [{'time': slot.time, 'asset': asset, 'residual': residual}
                                             for asset, residual in self.ledger.conservation_residuals().items()]}
        self.slot_elapsed_ms = (perf_counter() - started) * 1000
        return trades
