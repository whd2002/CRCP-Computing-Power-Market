from dataclasses import dataclass, asdict


@dataclass
class Reservation:
    buyer: str
    seller: str
    quantity: float
    buyer_price: float
    seller_price: float
    seller_default_rate: float
    buyer_absence_rate: float
    status: str = 'reserved'

    @property
    def buyer_payment(self):
        return self.quantity * self.buyer_price

    @property
    def seller_reward(self):
        return self.quantity * self.seller_price


class ContractBook:
    def __init__(self, slot, assignment, payments, rewards, compensation=0.1):
        self.contracts, self.transfers, self.excluded = {}, [], []
        buyers = {buyer.identity: buyer for buyer in slot.buyers}
        sellers = {seller.identity: seller for seller in slot.sellers}
        for identity, seller_id in assignment.items():
            buyer, seller = buyers[identity], sellers[seller_id]
            price, reward = payments[identity], rewards[seller_id]
            if price < reward - 1e-8 or reward < seller.ask - 1e-8 or not slot.affordable(buyer, price * buyer.quantity):
                self.excluded.append({'buyer': identity, 'seller': seller_id, 'reason': 'contract_IR_or_budget'})
                continue
            self.contracts[identity] = Reservation(identity, seller_id, buyer.quantity, price, reward,
                                                    compensation * price, compensation * reward)

    def default(self, identity, reason):
        contract = self.contracts[identity]
        contract.status = reason
        amount = contract.quantity * contract.seller_default_rate
        self.transfers.append({'buyer': identity, 'seller': contract.seller, 'amount': amount,
                               'direction': 'seller_to_buyer', 'reason': reason})

    def absent(self, identity):
        contract = self.contracts[identity]
        contract.status = 'buyer_absent'
        self.transfers.append({'buyer': identity, 'seller': contract.seller,
                               'amount': contract.quantity * contract.buyer_absence_rate,
                               'direction': 'buyer_to_seller', 'reason': 'buyer_absent'})

    def records(self, time):
        return [dict(asdict(contract), time=time) for contract in self.contracts.values()]

    def utility_adjustments(self):
        buyer, seller = {}, {}
        for transfer in self.transfers:
            amount = transfer['amount'] if transfer['direction'] == 'seller_to_buyer' else -transfer['amount']
            buyer[transfer['buyer']] = buyer.get(transfer['buyer'], 0.0) + amount
            seller[transfer['seller']] = seller.get(transfer['seller'], 0.0) - amount
        return buyer, seller
