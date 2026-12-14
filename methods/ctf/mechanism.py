from time import perf_counter
import torch
from market.model import direct_trade, external_trade
from .networks import DiffusionActor
from .contracts import decode_contract, constraints


class CTF:
    def __init__(self, checkpoint, types, max_quantity=28.9, max_payment=1000.0, tolerance=1e-4):
        saved = torch.load(checkpoint, map_location='cpu', weights_only=True)
        if saved['state_dim'] != 6 or saved['action_dim'] != 2 * len(types):
            raise ValueError('CTF checkpoint must use six state features and two actions per type')
        self.actor = DiffusionActor(saved['state_dim'], saved['action_dim'])
        self.actor.load_state_dict(saved['actor'])
        self.actor.eval()
        self.types = torch.tensor(types, dtype=torch.float32).unsqueeze(0)
        self.max_quantity, self.max_payment, self.tolerance = max_quantity, max_payment, tolerance
        self.price_log = []

    def run(self, slot):
        trades = []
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
                    quantity, payment = decode_contract(self.actor(state), self.max_quantity, self.max_payment)
                    ir, ic = constraints(quantity, payment, self.types)
                if ir.item() > self.tolerance or ic.item() > self.tolerance:
                    continue
                for amount, cost in zip(quantity[0].tolist(), payment[0].tolist()):
                    if amount < buyer.quantity or amount <= 0:
                        continue
                    price = cost / amount
                    actual_cost = price * buyer.quantity
                    if price >= seller.ask and slot.affordable(buyer, actual_cost):
                        candidates.append((slot.score(buyer, seller, actual_cost), seller.identity, seller, price))
            if not candidates:
                trades.append(external_trade(slot, buyer, started))
                continue
            _, _, seller, price = min(candidates, key=lambda item: (item[0], item[1]))
            trades.append(direct_trade(slot, buyer, seller, price, price, started))
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': price})
        return trades
