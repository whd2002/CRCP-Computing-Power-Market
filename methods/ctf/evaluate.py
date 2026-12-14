import argparse
import csv
import json
from pathlib import Path
import numpy as np
import torch
from .environment import ContractConfig, TraceContractEnvironment
from .policy import ContractPolicy


def evaluate_sequence(policy, environment):
    state = environment.reset()
    rows, done = [], False
    while not done:
        with torch.inference_mode():
            tensor = torch.as_tensor(state, device=policy.device).reshape(1, -1)
            action = policy.actor(tensor)[0].cpu().numpy()
        state, reward, done, details = environment.step(action)
        rows.append(dict(details, step=len(rows), reward=reward))
    return rows


def main():
    parser = argparse.ArgumentParser(description='Evaluate a supplied CTF checkpoint on a separate trace without training')
    parser.add_argument('--checkpoint', required=True)
    parser.add_argument('--trace', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--device', default='cpu')
    args = parser.parse_args()
    policy = ContractPolicy(args.checkpoint, device=args.device)
    if policy.mode == 'legacy_unit_price':
        raise ValueError('Trace contract evaluation requires raw or envelope checkpoint semantics')
    configuration = ContractConfig(tuple(policy.types[0].cpu().tolist()), policy.max_quantity,
                                   policy.max_payment, project_contracts=policy.mode == 'envelope')
    with np.load(args.trace, allow_pickle=False) as archive:
        environment = TraceContractEnvironment(archive['states'], archive['probabilities'], archive['unit_cost'],
                                               archive['capacity'], configuration)
    rows = evaluate_sequence(policy, environment)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    with (output / 'evaluation.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {'steps': len(rows), 'mean_reward': float(np.mean([row['reward'] for row in rows])),
               'mean_revenue': float(np.mean([row['provider_revenue'] for row in rows])),
               'maximum_ic_violation': max(row['ic_violation'] for row in rows),
               'maximum_ir_violation': max(row['ir_violation'] for row in rows),
               'checkpoint': str(args.checkpoint), 'trace': str(args.trace), 'training_performed': False}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
