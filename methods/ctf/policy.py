from dataclasses import dataclass
import math
import torch
from .contracts import decode_contract, incentive_compatible_menu, maximum_violations
from .networks import DiffusionActor


FEATURES = ('requested_fraction', 'available_fraction', 'cloud_price_ratio',
            'budget_fraction', 'uplink_fraction', 'downlink_fraction')


@dataclass(frozen=True)
class ContractChoice:
    option: int
    reserved_quantity: float
    payment: float
    type_utility: float
    requested_quantity: float


def state_features(slot, buyer, seller, max_quantity, max_payment):
    lower, upper = slot.bounds[seller.region, seller.gpu]
    up, down = slot.rates(buyer, seller)
    return [buyer.quantity / max_quantity, seller.remaining / max_quantity, lower / upper,
            buyer.budget / max_payment, up / 120.0, down / 120.0]


class ContractPolicy:
    def __init__(self, checkpoint, types=None, max_quantity=28.9, max_payment=1000.0, device='cpu'):
        saved = torch.load(checkpoint, map_location=device, weights_only=True)
        grid = list(saved.get('types', types or []))
        if types is not None and grid != list(types):
            raise ValueError('Checkpoint and requested type ordering differ')
        if not grid or any(not math.isfinite(value) or value <= 0 for value in grid):
            raise ValueError('A finite positive type grid is required')
        if any(right <= left for left, right in zip(grid, grid[1:])):
            raise ValueError('Contract types must be strictly increasing')
        if saved['state_dim'] != len(FEATURES) or saved['action_dim'] != 2 * len(grid):
            raise ValueError('Checkpoint state/action dimensions do not match the market adapter')
        architecture = saved.get('architecture', {})
        self.actor = DiffusionActor(saved['state_dim'], saved['action_dim'],
                                    steps=architecture.get('steps', 8), width=architecture.get('width', 128)).to(device)
        self.actor.load_state_dict(saved['actor'])
        self.actor.eval()
        self.device = device
        self.types = torch.tensor(grid, dtype=torch.float32, device=device).reshape(1, -1)
        self.mode = saved.get('contract_mode', 'legacy_unit_price')
        if self.mode not in {'raw', 'envelope', 'legacy_unit_price'}:
            raise ValueError('Unrecognized checkpoint contract decoder')
        self.max_quantity = float(saved.get('max_quantity', max_quantity))
        self.max_payment = float(saved.get('max_payment', max_payment))
        if min(self.max_quantity, self.max_payment) <= 0:
            raise ValueError('Checkpoint normalization constants must be positive')

    def menus(self, states):
        features = torch.as_tensor(states, dtype=torch.float32, device=self.device)
        if features.ndim != 2 or features.shape[1] != len(FEATURES) or not torch.isfinite(features).all():
            raise ValueError('Policy expects finite [batch,6] state features')
        with torch.inference_mode():
            actions = self.actor(features)
            if self.mode == 'envelope':
                quantities, payments = incentive_compatible_menu(actions, self.types, self.max_quantity, self.max_payment)
            else:
                quantities, payments = decode_contract(actions, self.max_quantity, self.max_payment)
            ir, ic = maximum_violations(quantities, payments, self.types)
        return quantities.cpu().numpy(), payments.cpu().numpy(), ir.cpu().numpy(), ic.cpu().numpy()


def choose_contract(slot, buyer, seller, quantities, payments, theta, mode):
    if not math.isfinite(theta) or theta <= 0:
        raise ValueError('Buyer contract type must be finite and positive')
    accepted, records = [], []
    for index, (quantity, payment) in enumerate(zip(quantities, payments)):
        quantity, payment = float(quantity), float(payment)
        reasons = []
        if not math.isfinite(quantity) or not math.isfinite(payment) or quantity <= 0 or payment < 0:
            records.append({'option': index, 'reason': 'invalid_menu_entry'})
            continue
        reserved = buyer.quantity if mode == 'legacy_unit_price' else quantity
        payable = payment * buyer.quantity / quantity if mode == 'legacy_unit_price' else payment
        utility = theta * math.log1p(reserved) - payable
        if quantity < buyer.quantity:
            reasons.append('requested_quantity')
        if reserved > seller.remaining:
            reasons.append('provider_capacity')
        if payable < seller.ask * reserved:
            reasons.append('seller_individual_rationality')
        if not slot.affordable(buyer, payable):
            reasons.append('budget_or_cloud_cap')
        if utility < 0:
            reasons.append('buyer_type_utility')
        records.append({'option': index, 'quantity': reserved, 'payment': payable,
                        'type_utility': utility, 'reason': '|'.join(reasons) if reasons else 'feasible'})
        if not reasons:
            accepted.append(ContractChoice(index, reserved, payable, utility, buyer.quantity))
    choice = max(accepted, key=lambda item: (item.type_utility, -item.payment, -item.option)) if accepted else None
    return choice, records
