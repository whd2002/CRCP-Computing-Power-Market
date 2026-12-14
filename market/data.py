import json
from pathlib import Path
import pandas as pd
from market.model import Buyer, Seller, Slot
from market.input_contract import enforce_inputs


def load_slots(root):
    root = Path(root)
    buyers = pd.read_csv(root / 'buyers.csv', dtype={'identity': str, 'gpu': str})
    sellers = pd.read_csv(root / 'sellers.csv', dtype={'identity': str, 'gpu': str})
    pools = pd.read_csv(root / 'pools.csv')
    links = pd.read_csv(root / 'links.csv', dtype={'buyer': str, 'seller': str})
    normalization = json.loads((root / 'normalization.json').read_text())
    enforce_inputs(buyers, sellers, pools, links, normalization)
    times = sorted(set(buyers.time) | set(sellers.time))
    for time in times:
        pool_rows = pools[pools.time == time]
        bounds = {(int(row.region), row.gpu): (float(row.lower), float(row.upper)) for row in pool_rows.itertuples()}
        liquidity = {(int(row.region), row.gpu): float(row.lp_c) for row in pool_rows.itertuples()}
        if any(lower <= 0 or upper <= lower for lower, upper in bounds.values()):
            raise ValueError('Each pool requires 0 < lower < upper')
        buyer_rows = buyers[buyers.time == time]
        seller_rows = sellers[sellers.time == time]
        buyer_objects = [Buyer(str(row.identity), int(row.region), row.gpu, float(row.quantity),
                               float(row.budget), float(row.bid), float(row.min_up), float(row.min_down))
                         for row in buyer_rows.itertuples()]
        seller_objects = [Seller(str(row.identity), int(row.region), row.gpu, float(row.quantity),
                                 float(row.ask), float(row.available)) for row in seller_rows.itertuples()]
        if len({item.identity for item in buyer_objects}) != len(buyer_objects):
            raise ValueError('Buyer identities must be unique within each slot')
        if len({item.identity for item in seller_objects}) != len(seller_objects):
            raise ValueError('Seller identities must be unique within each slot')
        if any(item.quantity <= 0 for item in buyer_objects + seller_objects):
            raise ValueError('Orders require positive quantities')
        if any(item.available < 0 for item in seller_objects):
            raise ValueError('Available capacity cannot be negative')
        yield Slot(int(time), buyer_objects, seller_objects, bounds, liquidity,
                   {(str(row.buyer), str(row.seller)): (float(row.up), float(row.down))
                    for row in links[links.time == time].itertuples()}, normalization)
