from time import perf_counter
from market.model import direct_trade, external_trade
from .policy import ContractPolicy, state_features, choose_contract


class CTF:
    def __init__(self, checkpoint, types, max_quantity=28.9, max_payment=1000.0, tolerance=1e-4,
                 buyer_types=None, device='cpu', inference_batch_size=256):
        if tolerance < 0 or inference_batch_size < 1:
            raise ValueError('Invalid feasibility tolerance or inference batch size')
        self.policy = ContractPolicy(checkpoint, types, max_quantity, max_payment, device)
        self.buyer_types = buyer_types or {}
        self.tolerance, self.batch_size = tolerance, inference_batch_size
        self.price_log = []

    def run(self, slot):
        trades = []
        menu_records, option_records, selection_records = [], [], []
        sellers = {seller.identity: seller for seller in slot.sellers}
        reachable = {}
        for buyer_id, seller_id in slot.links:
            if seller_id in sellers:
                reachable.setdefault(buyer_id, []).append(seller_id)
        for buyer in slot.buyers:
            started = perf_counter()
            candidates = []
            eligible = [sellers[identity] for identity in reachable.get(buyer.identity, [])
                        if slot.eligible(buyer, sellers[identity])]
            for offset in range(0, len(eligible), self.batch_size):
                batch = eligible[offset:offset + self.batch_size]
                states = [state_features(slot, buyer, seller, self.policy.max_quantity, self.policy.max_payment)
                          for seller in batch]
                quantities, payments, ir, ic = self.policy.menus(states)
                for index, seller in enumerate(batch):
                    menu_records.append({'time': slot.time, 'buyer': buyer.identity, 'seller': seller.identity,
                                         'maximum_ir_violation': float(ir[index]),
                                         'maximum_ic_violation': float(ic[index]), 'contract_mode': self.policy.mode})
                    if ir[index] > self.tolerance or ic[index] > self.tolerance:
                        continue
                    choice, reports = choose_contract(slot, buyer, seller, quantities[index], payments[index],
                                                       self.buyer_types.get(buyer.identity, buyer.bid), self.policy.mode)
                    option_records.extend(dict(row, time=slot.time, buyer=buyer.identity, seller=seller.identity)
                                          for row in reports)
                    if choice is not None:
                        candidates.append((slot.score(buyer, seller, choice.payment), seller.identity, seller, choice))
            if not candidates:
                trades.append(external_trade(slot, buyer, started))
                continue
            _, _, seller, choice = min(candidates, key=lambda item: (item[0], item[1]))
            price = choice.payment / buyer.quantity
            trade = direct_trade(slot, buyer, seller, price, price, started)
            seller.remaining -= choice.reserved_quantity - buyer.quantity
            trade.seller_utility = choice.payment - slot.bounds[seller.region, seller.gpu][0] * choice.reserved_quantity
            trades.append(trade)
            selection_records.append({'time': slot.time, 'buyer': buyer.identity, 'seller': seller.identity,
                                      'option': choice.option, 'requested': buyer.quantity,
                                      'reserved': choice.reserved_quantity, 'payment': choice.payment,
                                      'excess_service': choice.reserved_quantity - buyer.quantity,
                                      'type_utility': choice.type_utility})
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': price})
        self.diagnostics = {'contract_feasibility': menu_records, 'contract_options': option_records,
                            'contract_selection': selection_records}
        return trades
