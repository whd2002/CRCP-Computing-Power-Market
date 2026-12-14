from time import perf_counter
import torch
from market.model import direct_trade, external_trade
from .networks import DiffusionActor
from .contracts import decode_contract, maximum_violations, incentive_compatible_menu


class CTF:
    def __init__(self, checkpoint, types, max_quantity=28.9, max_payment=1000.0, tolerance=1e-4,
                 buyer_types=None):
        saved = torch.load(checkpoint, map_location='cpu', weights_only=True)
        if saved['state_dim'] != 6 or saved['action_dim'] != 2 * len(types):
            raise ValueError('CTF checkpoint must use six state features and two actions per type')
        self.actor = DiffusionActor(saved['state_dim'], saved['action_dim'])
        self.actor.load_state_dict(saved['actor'])
        self.actor.eval()
        if saved.get('types', list(types)) != list(types):
            raise ValueError('Checkpoint type ordering differs from inference types')
        self.contract_mode = saved.get('contract_mode', 'legacy_unit_price')
        self.max_quantity = float(saved.get('max_quantity', max_quantity))
        self.max_payment = float(saved.get('max_payment', max_payment))
        self.buyer_types = buyer_types or {}
        self.types = torch.tensor(types, dtype=torch.float32).unsqueeze(0)
        self.tolerance = tolerance
        self.price_log = []

    def run(self, slot):
        trades = []
        self.menu_records, self.selection_records = [], []
        for buyer in slot.buyers:
            started = perf_counter()
            candidates = []
            for seller in slot.sellers:
                if not slot.eligible(buyer, seller):
                    continue
                lower, upper = slot.bounds[seller.region, seller.gpu]
                up, down = slot.rates(buyer, seller)
                state = torch.tensor([[buyer.quantity / self.max_quantity, seller.remaining / self.max_quantity,
                                       lower / upper, buyer.budget / self.max_payment, up / 120, down / 120]], dtype=torch.float32)
                with torch.no_grad():
                    action = self.actor(state)
                    decoder = incentive_compatible_menu if self.contract_mode == 'envelope' else None
                    quantity, payment = (decoder(action, self.types, self.max_quantity, self.max_payment)
                                         if decoder else decode_contract(action, self.max_quantity, self.max_payment))
                    ir, ic = maximum_violations(quantity, payment, self.types)
                self.menu_records.append({'time': slot.time, 'buyer': buyer.identity, 'seller': seller.identity,
                                          'maximum_ir_violation': ir.item(), 'maximum_ic_violation': ic.item(),
                                          'contract_mode': self.contract_mode})
                if ir.item() > self.tolerance or ic.item() > self.tolerance:
                    continue
                options = []
                for amount, cost in zip(quantity[0].tolist(), payment[0].tolist()):
                    if amount < buyer.quantity or amount <= 0 or amount > seller.remaining or cost < 0:
                        continue
                    actual_amount = buyer.quantity if self.contract_mode == 'legacy_unit_price' else amount
                    actual_cost = cost * buyer.quantity / amount if self.contract_mode == 'legacy_unit_price' else cost
                    theta = self.buyer_types.get(buyer.identity, buyer.bid)
                    type_utility = theta * float(torch.log1p(torch.tensor(actual_amount))) - actual_cost
                    if actual_cost >= seller.ask * actual_amount and type_utility >= 0 and slot.affordable(buyer, actual_cost):
                        options.append((type_utility, actual_amount, actual_cost))
                if options:
                    type_utility, amount, cost = max(options, key=lambda item: (item[0], -item[2]))
                    candidates.append((slot.score(buyer, seller, cost), seller.identity, seller, cost, amount, type_utility))
            if not candidates:
                trades.append(external_trade(slot, buyer, started))
                continue
            _, _, seller, cost, amount, type_utility = min(candidates, key=lambda item: (item[0], item[1]))
            price = cost / buyer.quantity
            trade = direct_trade(slot, buyer, seller, price, price, started)
            seller.remaining -= amount - buyer.quantity
            trade.seller_utility = cost - slot.bounds[seller.region, seller.gpu][0] * amount
            trades.append(trade)
            self.selection_records.append({'time': slot.time, 'buyer': buyer.identity, 'seller': seller.identity,
                                           'requested': buyer.quantity, 'reserved': amount, 'payment': cost,
                                           'excess_service': amount - buyer.quantity, 'type_utility': type_utility})
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': price})
        self.diagnostics = {'contract_feasibility': self.menu_records, 'contract_selection': self.selection_records}
        return trades
