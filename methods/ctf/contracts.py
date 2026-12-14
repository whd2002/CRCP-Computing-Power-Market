import torch


def decode_contract(action, max_quantity, max_payment):
    normalized = (action + 1) / 2
    half = normalized.shape[-1] // 2
    quantity = torch.sort(normalized[..., :half], dim=-1).values * max_quantity
    payment = normalized[..., half:] * max_payment
    return quantity, payment


def constraints(quantity, payment, types):
    utility = types[..., :, None] * torch.log1p(quantity[..., None, :]) - payment[..., None, :]
    truthful = torch.diagonal(utility, dim1=-2, dim2=-1)
    individual_rationality = torch.relu(-truthful).mean(dim=-1)
    incentive_compatibility = torch.relu(utility - truthful.unsqueeze(-1)).mean(dim=(-2, -1))
    return individual_rationality, incentive_compatibility


def reward(quantity, payment, types, probabilities, cost, penalty=100.0):
    ir, ic = constraints(quantity, payment, types)
    revenue = ((payment - cost * quantity) * probabilities).sum(dim=-1)
    return revenue - penalty * (ir + ic)
