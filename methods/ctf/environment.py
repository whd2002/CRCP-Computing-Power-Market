from dataclasses import dataclass
import numpy as np
import torch
from .contracts import decode_contract, constraints, maximum_violations, incentive_compatible_menu


@dataclass
class ContractConfig:
    types: tuple = (2.0, 5.0, 10.0)
    max_quantity: float = 28.9
    max_payment: float = 1000.0
    constraint_weight: float = 100.0
    capacity_weight: float = 100.0
    project_contracts: bool = True


class TraceContractEnvironment:
    """Finite-horizon contract decisions on supplied chronological market states."""

    def __init__(self, states, probabilities, unit_cost, capacity, config):
        self.states = np.asarray(states, dtype=np.float32)
        self.probabilities = np.asarray(probabilities, dtype=np.float32)
        self.unit_cost = np.asarray(unit_cost, dtype=np.float32)
        self.capacity = np.asarray(capacity, dtype=np.float32)
        self.config = config
        count = len(self.states)
        if self.states.shape != (count, 6) or self.probabilities.shape != (count, len(config.types)):
            raise ValueError('Expected [N,6] states and [N,K] type probabilities')
        if count < 2 or self.capacity.shape != (count,) or self.unit_cost.shape != (count,):
            raise ValueError('Chronological training arrays have inconsistent lengths')
        if np.any(self.probabilities < 0) or not np.allclose(self.probabilities.sum(axis=1), 1):
            raise ValueError('Each type distribution must sum to one')
        if np.any(np.diff(config.types) <= 0):
            raise ValueError('Contract types must be strictly increasing')
        self.cursor = 0

    def reset(self, start=0):
        if not 0 <= start < len(self.states) - 1:
            raise ValueError('Invalid episode start')
        self.cursor = start
        return self.states[start].copy()

    def step(self, action):
        configuration = self.config
        tensor = torch.as_tensor(action, dtype=torch.float32).reshape(1, -1)
        if tensor.shape[1] != 2 * len(configuration.types):
            raise ValueError('Action must contain one allocation and one payment parameter per type')
        types = torch.tensor(configuration.types).reshape(1, -1)
        if configuration.project_contracts:
            quantity, payment = incentive_compatible_menu(tensor, types, configuration.max_quantity, configuration.max_payment)
        else:
            quantity, payment = decode_contract(tensor, configuration.max_quantity, configuration.max_payment)
        ir, ic = constraints(quantity, payment, types)
        maximum_ir, maximum_ic = maximum_violations(quantity, payment, types)
        probability = torch.tensor(self.probabilities[self.cursor]).reshape(1, -1)
        expected_quantity = float((quantity * probability).sum())
        revenue = float((payment * probability).sum())
        cost = float(self.unit_cost[self.cursor]) * expected_quantity
        capacity_violation = max(0.0, expected_quantity - float(self.capacity[self.cursor]))
        utility = revenue - cost - configuration.constraint_weight * float(ir + ic)
        utility -= configuration.capacity_weight * capacity_violation
        information = {'provider_revenue': revenue, 'provider_cost': cost, 'expected_quantity': expected_quantity,
                       'ir_violation': float(maximum_ir), 'ic_violation': float(maximum_ic), 'capacity_violation': capacity_violation}
        self.cursor += 1
        done = self.cursor >= len(self.states) - 1
        return self.states[self.cursor].copy(), utility, done, information
