import argparse
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
import platform
from time import perf_counter
import numpy as np
import pandas as pd
from market.data import load_slots
from market.model import metrics
from methods.crcp import CRCP
from methods.gta import GTA
from methods.dam import DAM


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--data', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--methods', nargs='+', choices=['CRCP', 'GTA', 'DAM', 'CTF'], default=['CRCP', 'GTA', 'DAM', 'CTF'])
    parser.add_argument('--checkpoint')
    parser.add_argument('--method-config', help='JSON object with CRCP/GTA/DAM/CTF constructor options')
    parser.add_argument('--audit', action='store_true', help='Export account, routing, game, auction, and contract details')
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--pool-region', type=int)
    parser.add_argument('--pool-gpu')
    parser.add_argument('--reference', help='JSON of fixed positive normalization constants')
    parser.add_argument('--plot', action='store_true', help='Explicitly opt into generating new figures')
    parser.add_argument('--plot-time', type=int, help='Select one hourly slot for Figure 10 plotting')
    return parser.parse_args()


def mechanism(name, args):
    configuration = json.loads(Path(args.method_config).read_text()) if getattr(args, 'method_config', None) else {}
    options = dict(configuration.get(name, {}))
    if name == 'CRCP':
        return CRCP(**options)
    if name == 'GTA':
        options.setdefault('seed', args.seed)
        return GTA(**options)
    if name == 'DAM':
        options.setdefault('seed', args.seed)
        return DAM(**options)
    if not args.checkpoint:
        raise ValueError('CTF requires --checkpoint; random weights are never used as a baseline')
    from methods.ctf.mechanism import CTF
    options.setdefault('types', [2.0, 5.0, 10.0])
    return CTF(args.checkpoint, **options)


def run(slots, name, args):
    engine = mechanism(name, args)
    transactions = []
    slot_rows = []
    adjustments = []
    audit = {}
    for source_slot in slots:
        slot = deepcopy(source_slot)
        started = perf_counter()
        trades = engine.run(slot)
        elapsed = (perf_counter() - started) * 1000
        transactions.extend(dict(asdict(trade), time=slot.time, method=name) for trade in trades)
        values = metrics(trades)
        values.update(getattr(engine, 'utility_summary', {}))
        adjustments.extend(getattr(engine, 'utility_adjustments', []))
        if getattr(args, 'audit', False):
            for category, rows in getattr(engine, 'diagnostics', {}).items():
                audit.setdefault(category, []).extend(dict(row, method=name) for row in rows)
        slot_rows.append(dict(values, time=slot.time, method=name, slot_ms=elapsed,
                              amortized_ms=elapsed / max(1, len(slot.buyers)),
                              demand=sum(buyer.quantity for buyer in slot.buyers),
                              supply=sum(seller.available for seller in slot.sellers)))
    transaction_table = pd.DataFrame(transactions)
    transaction_table.attrs['utility_adjustments'] = adjustments
    if audit:
        if not hasattr(args, '_audit_batches'):
            args._audit_batches = []
        args._audit_batches.append((name, audit))
    prices = pd.DataFrame(engine.price_log)
    if prices.empty:
        prices = pd.DataFrame(columns=['time', 'trade', 'region', 'gpu', 'price'])
    return transaction_table, pd.DataFrame(slot_rows), prices


def resample(slots, scale, seed):
    random = np.random.default_rng(seed)
    all_buyers = sorted({buyer.identity for slot in slots for buyer in slot.buyers})
    all_sellers = sorted({seller.identity for slot in slots for seller in slot.sellers})
    selected_buyers = random.choice(all_buyers, max(1, round(len(all_buyers) * scale)), replace=scale > 1)
    selected_sellers = random.choice(all_sellers, max(1, round(len(all_sellers) * scale)), replace=scale > 1)
    result = []
    for source in slots:
        slot = deepcopy(source)
        buyers = {buyer.identity: buyer for buyer in source.buyers}
        sellers = {seller.identity: seller for seller in source.sellers}
        slot.buyers, slot.sellers = [], []
        buyer_origin, seller_origin = {}, {}
        for index, identity in enumerate(selected_buyers):
            if identity in buyers:
                buyer = deepcopy(buyers[identity])
                buyer.identity = f'{identity}~{index}'
                buyer_origin[buyer.identity] = identity
                slot.buyers.append(buyer)
        for index, identity in enumerate(selected_sellers):
            if identity in sellers:
                seller = deepcopy(sellers[identity])
                seller.identity = f'{identity}~{index}'
                seller_origin[seller.identity] = identity
                slot.sellers.append(seller)
        inverse_buyers, inverse_sellers = {}, {}
        for identity, original in buyer_origin.items():
            inverse_buyers.setdefault(original, []).append(identity)
        for identity, original in seller_origin.items():
            inverse_sellers.setdefault(original, []).append(identity)
        slot.links = {(buyer, seller): rates for (original_buyer, original_seller), rates in source.links.items()
                      for buyer in inverse_buyers.get(original_buyer, [])
                      for seller in inverse_sellers.get(original_seller, [])}
        slot.liquidity = {key: amount * scale for key, amount in source.liquidity.items()}
        result.append(slot)
    return result


def preferences(slots, mode, seed):
    random = np.random.default_rng(seed)
    profiles = [(1, 1, 1), (1, 0.2, 0.2), (0.2, 1, 1)]
    mixture = [0.2, 0.2, 0.6] if mode == 'rate' else [0.2, 0.6, 0.2]
    assignment = {identity: profiles[random.choice(3, p=mixture)]
                  for identity in sorted({buyer.identity for slot in slots for buyer in slot.buyers})}
    result = deepcopy(slots)
    for slot in result:
        for buyer in slot.buyers:
            buyer.weights = assignment[buyer.identity]
    return result


def save(args, tables):
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(output / f'{name}.csv', index=False)
    for batch, (method, categories) in enumerate(getattr(args, '_audit_batches', [])):
        for category, rows in categories.items():
            pd.DataFrame(rows).to_csv(output / f'audit_{batch:03d}_{method}_{category}.csv', index=False)
    configuration = json.loads(Path(args.method_config).read_text()) if getattr(args, 'method_config', None) else {}
    metadata = {'arguments': {key: value for key, value in vars(args).items() if not key.startswith('_')},
                'method_configuration': configuration, 'python': platform.python_version(), 'platform': platform.platform(),
                'provenance': 'computed-from-supplied-data', 'paper_results_injected': False,
                'normalization': 'raw unless --reference provided', 'time_unit': 'milliseconds'}
    (output / 'metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')


def summarize(table):
    internal = table[~table.external]
    total = table.quantity.sum()
    values = {'completion': internal.quantity.sum() / total if total else np.nan,
              'buyer_utility': table.buyer_utility.sum(), 'seller_utility': table.seller_utility.sum()}
    values['seller_utility'] += sum(row['seller_utility'] for row in table.attrs.get('utility_adjustments', []))
    for side in ['buyer', 'seller']:
        volumes = internal.groupby(side).quantity.sum()
        values[f'hhi_{side}'] = ((volumes / volumes.sum()) ** 2).sum() if len(volumes) else np.nan
    return values


def reference(args, key):
    if not args.reference:
        return 1.0
    values = json.loads(Path(args.reference).read_text())
    value = float(values[key])
    if value <= 0:
        raise ValueError('Normalization constants must be positive')
    return value


def select_pool(slots, args):
    if args.pool_region is not None and args.pool_gpu is not None:
        return args.pool_region, args.pool_gpu
    volume = {}
    for slot in slots:
        for seller in slot.sellers:
            key = seller.region, seller.gpu
            volume[key] = volume.get(key, 0.0) + seller.available
    ordered = sorted(volume, key=lambda key: volume[key])
    if not ordered:
        raise ValueError('No pool is available')
    return ordered[len(ordered) // 2]
