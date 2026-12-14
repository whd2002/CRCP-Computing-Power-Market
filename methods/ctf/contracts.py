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


def maximum_violations(quantity, payment, types):
    utility = types[..., :, None] * torch.log1p(quantity[..., None, :]) - payment[..., None, :]
    truthful = torch.diagonal(utility, dim1=-2, dim2=-1)
    return torch.relu(-truthful).amax(dim=-1), torch.relu(utility - truthful.unsqueeze(-1)).amax(dim=(-2, -1))


def incentive_compatible_menu(action, types, max_quantity, max_payment):
    """Monotone allocation and discrete envelope payments for log-service utility."""
    count = types.shape[-1]
    raw = (action[..., :count] + 1) / 2
    quantity = torch.sort(raw, dim=-1).values * max_quantity
    value = torch.log1p(quantity)
    rent_control = (action[..., count:].mean(dim=-1, keepdim=True) + 1) / 2
    rent = rent_control * types[..., :1] * value[..., :1]
    increments = types[..., 1:] * (value[..., 1:] - value[..., :-1])
    first_payment = types[..., :1] * value[..., :1] - rent
    payment = torch.cat([first_payment, first_payment + torch.cumsum(increments, dim=-1)], dim=-1)
    scale = (max_payment / payment.amax(dim=-1, keepdim=True).clamp_min(1e-12)).clamp(max=1.0)
    quantity = torch.expm1(value * scale)
    payment = payment * scale
    return quantity, payment
