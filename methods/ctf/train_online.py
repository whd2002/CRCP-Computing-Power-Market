import argparse
import csv
import json
from dataclasses import asdict
from pathlib import Path
import numpy as np
import torch
from .environment import ContractConfig, TraceContractEnvironment
from .replay import ReplayBuffer
from .trainer import DiffGANTD3


def main():
    parser = argparse.ArgumentParser(description='Collect trace-conditioned contract experience and train DiffGAN-TD3')
    parser.add_argument('--trace', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--episodes', type=int, default=100)
    parser.add_argument('--warmup', type=int, default=1000)
    parser.add_argument('--batch-size', type=int, default=256)
    parser.add_argument('--capacity', type=int, default=100000)
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--types', nargs='+', type=float, default=[2.0, 5.0, 10.0])
    parser.add_argument('--max-payment', type=float, default=1000.0)
    parser.add_argument('--max-quantity', type=float, default=28.9)
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--exploration', type=float, default=0.1)
    parser.add_argument('--resume')
    parser.add_argument('--training-config', help='JSON object of LearningConfig fields')
    args = parser.parse_args()
    random = np.random.default_rng(args.seed)
    torch.manual_seed(args.seed)
    configuration = ContractConfig(tuple(args.types), args.max_quantity, args.max_payment)
    with np.load(args.trace, allow_pickle=False) as archive:
        environment = TraceContractEnvironment(archive['states'], archive['probabilities'], archive['unit_cost'],
                                               archive['capacity'], configuration)
    saved = torch.load(args.resume, map_location=args.device, weights_only=True) if args.resume else None
    learning = json.loads(Path(args.training_config).read_text()) if args.training_config else (saved or {}).get('learning_configuration')
    agent = DiffGANTD3(6, 2 * len(args.types), args.device, configuration=learning)
    replay = ReplayBuffer(args.capacity, 6, 2 * len(args.types), args.seed)
    if args.resume:
        if saved.get('contract_mode') != 'envelope' or saved.get('types') != args.types:
            raise ValueError('Resume checkpoint uses incompatible contract semantics')
        agent.restore(saved)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    total_steps = 0
    with (output / 'training.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=['episode', 'steps', 'reward', 'critic_loss', 'discriminator_loss',
                                                   'maximum_ir_violation', 'maximum_ic_violation', 'capacity_violation'])
        writer.writeheader()
        for episode in range(args.episodes):
            state, done, cumulative = environment.reset(), False, 0.0
            critic_loss = discriminator_loss = float('nan')
            max_ir = max_ic = max_capacity = 0.0
            while not done:
                if total_steps < args.warmup:
                    action = random.uniform(-1, 1, size=2 * len(args.types)).astype(np.float32)
                else:
                    with torch.no_grad():
                        action = agent.actor(torch.tensor(state, device=args.device).reshape(1, -1))[0].cpu().numpy()
                    action = np.clip(action + random.normal(0, args.exploration, len(action)), -1, 1)
                next_state, reward, done, info = environment.step(action)
                replay.append(state, action, reward, next_state, float(done))
                if total_steps >= args.warmup and replay.size >= args.batch_size:
                    critic_loss, discriminator_loss = agent.update(replay.sample(args.batch_size, args.device))
                cumulative += reward
                max_ir, max_ic = max(max_ir, info['ir_violation']), max(max_ic, info['ic_violation'])
                max_capacity = max(max_capacity, info['capacity_violation'])
                total_steps += 1
                state = next_state
            writer.writerow({'episode': episode, 'steps': total_steps, 'reward': cumulative,
                             'critic_loss': critic_loss, 'discriminator_loss': discriminator_loss,
                             'maximum_ir_violation': max_ir, 'maximum_ic_violation': max_ic,
                             'capacity_violation': max_capacity})
            stream.flush()
            metadata = {'state_dim': 6, 'action_dim': 2 * len(args.types), 'seed': args.seed,
                        'types': args.types, 'contract_mode': 'envelope', 'max_quantity': args.max_quantity,
                        'max_payment': args.max_payment, 'configuration': asdict(configuration),
                        'implementation': 'independent-diffgan-td3-adaptation', 'episode': episode}
            torch.save(agent.checkpoint(metadata), output / 'latest.pt')
        replay.save(output / 'replay.npz')


if __name__ == '__main__':
    main()
