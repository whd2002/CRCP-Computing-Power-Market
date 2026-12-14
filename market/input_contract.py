import numpy as np


def require_columns(table, names, filename):
    missing = set(names) - set(table.columns)
    if missing:
        raise ValueError(f'{filename} is missing columns: {sorted(missing)}')


def numeric_domain(table, columns, filename, strictly_positive=()):
    for column in columns:
        values = table[column].to_numpy(dtype=float)
        if not np.all(np.isfinite(values)):
            raise ValueError(f'{filename}.{column} contains nonfinite values')
        if np.any(values < 0) or (column in strictly_positive and np.any(values <= 0)):
            raise ValueError(f'{filename}.{column} is outside its nonnegative/positive domain')


def unique_rows(table, columns, filename):
    if table.duplicated(columns).any():
        raise ValueError(f'{filename} contains duplicate keys: {columns}')


def enforce_inputs(buyers, sellers, pools, links, normalization):
    schemas = {
        'buyers.csv': (buyers, ['time', 'identity', 'region', 'gpu', 'quantity', 'budget', 'bid', 'min_up', 'min_down']),
        'sellers.csv': (sellers, ['time', 'identity', 'region', 'gpu', 'quantity', 'ask', 'available']),
        'pools.csv': (pools, ['time', 'region', 'gpu', 'lower', 'upper', 'lp_c']),
        'links.csv': (links, ['time', 'buyer', 'seller', 'up', 'down'])}
    for filename, (table, columns) in schemas.items():
        require_columns(table, columns, filename)
        if table[columns].isna().any().any():
            raise ValueError(f'{filename} contains missing required values')
    if buyers.empty:
        raise ValueError('At least one buyer request is required for an experiment')
    numeric_domain(buyers, ['time', 'region', 'quantity', 'budget', 'bid', 'min_up', 'min_down'], 'buyers.csv', ['quantity'])
    numeric_domain(sellers, ['time', 'region', 'quantity', 'ask', 'available'], 'sellers.csv', ['quantity'])
    numeric_domain(pools, ['time', 'region', 'lower', 'upper', 'lp_c'], 'pools.csv', ['lower', 'upper', 'lp_c'])
    numeric_domain(links, ['time', 'up', 'down'], 'links.csv')
    if (pools.upper <= pools.lower).any():
        raise ValueError('Every pool must have lower < upper')
    for table, columns, filename in [(buyers, ['time', 'identity'], 'buyers.csv'),
                                      (sellers, ['time', 'identity'], 'sellers.csv'),
                                      (pools, ['time', 'region', 'gpu'], 'pools.csv'),
                                      (links, ['time', 'buyer', 'seller'], 'links.csv')]:
        unique_rows(table, columns, filename)
    for filename, (table, _) in schemas.items():
        for key in ['time', 'region']:
            if key in table and (table[key] != np.floor(table[key])).any():
                raise ValueError(f'{filename}.{key} must use integer identifiers')
    pool_keys = set(zip(pools.time, pools.region, pools.gpu))
    for table, name in [(buyers, 'buyer'), (sellers, 'seller')]:
        absent = set(zip(table.time, table.region, table.gpu)) - pool_keys
        if absent:
            raise ValueError(f'Missing {name} pool bounds for {len(absent)} slot/region/GPU combinations')
    buyer_keys, seller_keys = set(zip(buyers.time, buyers.identity)), set(zip(sellers.time, sellers.identity))
    if set(zip(links.time, links.buyer)) - buyer_keys:
        raise ValueError('links.csv references a buyer absent from the corresponding slot')
    if set(zip(links.time, links.seller)) - seller_keys:
        raise ValueError('links.csv references a seller absent from the corresponding slot')
    for key in ['money', 'up', 'down']:
        values = normalization.get(key)
        if values is None or len(values) != 2 or not np.all(np.isfinite(values)) or values[1] < values[0]:
            raise ValueError(f'Invalid historical normalization interval: {key}')
