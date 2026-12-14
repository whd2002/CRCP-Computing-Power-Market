import torch
from torch import nn


def mlp(inputs, outputs, width=128):
    return nn.Sequential(nn.Linear(inputs, width), nn.SiLU(), nn.Linear(width, width),
                         nn.SiLU(), nn.Linear(width, outputs))


class DiffusionActor(nn.Module):
    def __init__(self, state_dim, action_dim, steps=8, width=128):
        super().__init__()
        if state_dim < 1 or action_dim < 1 or steps < 2 or width < 1:
            raise ValueError('Invalid diffusion network dimensions')
        self.action_dim = action_dim
        self.steps = steps
        self.width = width
        self.denoiser = mlp(state_dim + action_dim + 1, action_dim, width)
        beta = torch.linspace(1e-4, 0.02, steps)
        self.register_buffer('beta', beta)
        self.register_buffer('alpha', 1 - beta)
        self.register_buffer('alpha_bar', torch.cumprod(1 - beta, dim=0))
        self.register_buffer('initial_noise', torch.linspace(-1, 1, action_dim))

    def forward(self, state, noise=None):
        if state.ndim != 2:
            raise ValueError('Actor input must contain a batch dimension')
        if noise is not None and noise.shape != (len(state), self.action_dim):
            raise ValueError('Diffusion noise must match the batch and action dimensions')
        action = self.initial_noise.expand(state.shape[0], -1) if noise is None else noise
        for step in reversed(range(self.steps)):
            time = torch.full((len(state), 1), step / self.steps, device=state.device)
            epsilon = self.denoiser(torch.cat([state, action, time], dim=-1))
            action = (action - self.beta[step] / torch.sqrt(1 - self.alpha_bar[step]) * epsilon) / torch.sqrt(self.alpha[step])
        return torch.tanh(action)


class TwinCritic(nn.Module):
    def __init__(self, state_dim, action_dim, width=128):
        super().__init__()
        self.first = mlp(state_dim + action_dim, 1, width)
        self.second = mlp(state_dim + action_dim, 1, width)

    def forward(self, state, action):
        features = torch.cat([state, action], dim=-1)
        return self.first(features), self.second(features)


class ReturnDiscriminator(nn.Module):
    def __init__(self, state_dim, action_dim, width=128):
        super().__init__()
        self.network = mlp(state_dim + action_dim + 1, 1, width)

    def forward(self, state, action, returns):
        return self.network(torch.cat([state, action, returns], dim=-1))
