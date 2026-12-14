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
        torch.nn.utils.clip_grad_norm_(self.discriminator.parameters(), 10.0)
        self.discriminator_optimizer.step()
        for parameter in self.discriminator.parameters():
            parameter.requires_grad_(False)
        adversarial = self.discriminator(state, action, first)
        critic_loss = nn.functional.mse_loss(first, target) + nn.functional.mse_loss(second, target)
        critic_loss += self.gan_weight * binary(adversarial, torch.ones_like(adversarial))
        self.critic_optimizer.zero_grad()
        critic_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.critic.parameters(), 10.0)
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
            torch.nn.utils.clip_grad_norm_(self.actor.parameters(), 10.0)
            self.actor_optimizer.step()
            for parameter in self.critic.parameters():
                parameter.requires_grad_(True)
            with torch.no_grad():
                for online, target_network in [(self.actor, self.target_actor), (self.critic, self.target_critic)]:
                    for parameter, target_parameter in zip(online.parameters(), target_network.parameters()):
                        target_parameter.lerp_(parameter, self.tau)
        return float(critic_loss.detach()), float(discriminator_loss.detach())

    def checkpoint(self, metadata):
        return {'actor': self.actor.state_dict(), 'critic': self.critic.state_dict(),
                'target_actor': self.target_actor.state_dict(), 'target_critic': self.target_critic.state_dict(),
                'discriminator': self.discriminator.state_dict(), 'updates': self.updates,
                'actor_optimizer': self.actor_optimizer.state_dict(),
                'critic_optimizer': self.critic_optimizer.state_dict(),
                'discriminator_optimizer': self.discriminator_optimizer.state_dict(), **metadata}

    def restore(self, checkpoint):
        for name in ['actor', 'critic', 'target_actor', 'target_critic', 'discriminator']:
            getattr(self, name).load_state_dict(checkpoint[name])
        for name in ['actor_optimizer', 'critic_optimizer', 'discriminator_optimizer']:
            getattr(self, name).load_state_dict(checkpoint[name])
        self.updates = checkpoint['updates']


def main():
    parser = argparse.ArgumentParser(description='Train the CTF adaptation on an explicitly supplied replay archive')
    parser.add_argument('--replay', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--steps', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--contract-mode', choices=['raw', 'envelope', 'legacy_unit_price'], default='raw')
    parser.add_argument('--types', nargs='+', type=float, default=[2.0, 5.0, 10.0])
    parser.add_argument('--max-payment', type=float, default=1000.0)
    parser.add_argument('--max-quantity', type=float, default=28.9)
    parser.add_argument('--resume')
    args = parser.parse_args()
    torch.manual_seed(args.seed)
    random = np.random.default_rng(args.seed)
    from .replay import ReplayBuffer
    replay = ReplayBuffer.load(args.replay, args.seed)
    state_dim, action_dim = replay.arrays['state'].shape[1], replay.arrays['action'].shape[1]
    agent = DiffGANTD3(state_dim, action_dim, args.device)
    if args.resume:
        agent.restore(torch.load(args.resume, map_location=args.device, weights_only=True))
    for _ in range(args.steps):
        agent.update(replay.sample(256, args.device))
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    torch.save(agent.checkpoint({'state_dim': state_dim, 'action_dim': action_dim, 'seed': args.seed,
                                'types': args.types, 'contract_mode': args.contract_mode,
                                'max_quantity': args.max_quantity, 'max_payment': args.max_payment,
                                'implementation': 'independent-diffgan-td3-adaptation'}), args.output)


if __name__ == '__main__':
    main()
