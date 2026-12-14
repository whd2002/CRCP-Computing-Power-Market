import numpy as np
import pandas as pd


def cluster_regions(nodes, regions=37, seed=2026):
    from sklearn.cluster import KMeans
    coordinates = nodes[['longitude', 'latitude']].to_numpy(dtype=float)
    reference_latitude = np.deg2rad(coordinates[:, 1].mean())
    projected = coordinates * np.array([111.32 * np.cos(reference_latitude), 110.57])
    result = nodes.copy()
    result['region'] = KMeans(n_clusters=regions, n_init=10, random_state=seed).fit_predict(projected)
    return result


def configuration_alpha(rental_price, reference_price):
    ratio = np.asarray(rental_price, dtype=float) / np.asarray(reference_price, dtype=float)
    if np.any(~np.isfinite(ratio)) or np.any((ratio < 0.7) | (ratio > 1.6)):
        raise ValueError('Observed conversion factors lie outside the paper range; review the source configuration mapping')
    return ratio


def positive_workload_increments(workloads):
    ordered = workloads.sort_values(['identity', 'time']).copy()
    ordered['increase'] = ordered.groupby('identity').workload.diff().clip(lower=0).fillna(0)
    return ordered


def range_scale(values, historical_min, historical_max, output_min, output_max):
    if historical_max <= historical_min:
        raise ValueError('A positive historical range is required')
    values = np.asarray(values, dtype=float)
    return output_min + (values - historical_min) / (historical_max - historical_min) * (output_max - output_min)


def assign_servers_by_density(seller_nodes, servers):
    ordered_nodes = seller_nodes.sort_values('buyer_density', ascending=False)
    ordered_servers = servers.sort_values('capacity', ascending=False)
    if len(ordered_nodes) != len(ordered_servers):
        raise ValueError('Provide an explicit node/server cardinality mapping before rank assignment')
    mapping = pd.DataFrame({'seller': ordered_nodes.identity.to_numpy(), 'server': ordered_servers.identity.to_numpy()})
    return mapping
