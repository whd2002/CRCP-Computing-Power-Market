import argparse
from copy import deepcopy
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .networks import DiffusionActor, TwinCritic, ReturnDiscriminator


class DiffGANTD3:
    def __init__(self, state_dim, action_dim, device='cpu', gamma=0.99, tau=0.005, gan_weight=0.01):
        self.device = device
        self.actor = DiffusionActor(state_dim, action_dim).to(device)
        self.critic = TwinCritic(state_dim, action_dim).to(device)
        self.target_actor = deepcopy(self.actor)
        self.target_critic = deepcopy(self.critic)
        self.discriminator = ReturnDiscriminator(state_dim, action_dim).to(device)
        self.actor_optimizer = torch.optim.Adam(self.actor.parameters(), lr=3e-4)
        self.critic_optimizer = torch.optim.Adam(self.critic.parameters(), lr=3e-4)
        self.discriminator_optimizer = torch.optim.Adam(self.discriminator.parameters(), lr=3e-4)
        self.gamma, self.tau, self.gan_weight = gamma, tau, gan_weight
        self.updates = 0

    def update(self, batch):
        state, action, reward, next_state, done = [tensor.to(self.device) for tensor in batch]
        with torch.no_grad():
            noise = (torch.randn_like(action) * 0.2).clamp(-0.5, 0.5)
            next_action = (self.target_actor(next_state) + noise).clamp(-1, 1)
            first, second = self.target_critic(next_state, next_action)
            target = reward + self.gamma * (1 - done) * torch.minimum(first, second)
        first, second = self.critic(state, action)
        real = self.discriminator(state, action, target)
        fake = self.discriminator(state, action, first.detach())
        binary = nn.BCEWithLogitsLoss()
        discriminator_loss = binary(real, torch.ones_like(real)) + binary(fake, torch.zeros_like(fake))
        self.discriminator_optimizer.zero_grad()
        discriminator_loss.backward()
        self.discriminator_optimizer.step()
        for parameter in self.discriminator.parameters():
            parameter.requires_grad_(False)
        adversarial = self.discriminator(state, action, first)
        critic_loss = nn.functional.mse_loss(first, target) + nn.functional.mse_loss(second, target)
        critic_loss += self.gan_weight * binary(adversarial, torch.ones_like(adversarial))
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        self.critic_optimizer.step()
        for parameter in self.discriminator.parameters():
            parameter.requires_grad_(True)
        self.updates += 1
        if self.updates % 2 == 0:
            for parameter in self.critic.parameters():
                parameter.requires_grad_(False)
            actor_loss = -self.critic(state, self.actor(state))[0].mean()
            self.actor_optimizer.zero_grad()
            actor_loss.backward()
            self.actor_optimizer.step()
            for parameter in self.critic.parameters():
                parameter.requires_grad_(True)
            with torch.no_grad():
                for online, target_network in [(self.actor, self.target_actor), (self.critic, self.target_critic)]:
                    for parameter, target_parameter in zip(online.parameters(), target_network.parameters()):
                        target_parameter.lerp_(parameter, self.tau)
        return float(critic_loss.detach()), float(discriminator_loss.detach())


def main():
    parser = argparse.ArgumentParser(description='Train the CTF adaptation on an explicitly supplied replay archive')
    parser.add_argument('--replay', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--steps', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()
    torch.manual_seed(args.seed)
    random = np.random.default_rng(args.seed)
    replay = np.load(args.replay, allow_pickle=False)
    arrays = [replay[key] for key in ['state', 'action', 'reward', 'next_state', 'done']]
    agent = DiffGANTD3(arrays[0].shape[1], arrays[1].shape[1], args.device)
    for _ in range(args.steps):
        indices = random.integers(len(arrays[0]), size=256)
        batch = [torch.tensor(array[indices], dtype=torch.float32) for array in arrays]
        agent.update(batch)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    torch.save({'actor': agent.actor.state_dict(), 'state_dim': arrays[0].shape[1],
                'action_dim': arrays[1].shape[1], 'seed': args.seed,
                'implementation': 'independent-diffgan-td3-adaptation'}, args.output)


if __name__ == '__main__':
    main()
