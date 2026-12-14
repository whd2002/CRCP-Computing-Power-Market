import argparse
import importlib
import json
from pathlib import Path
import pandas as pd
from .common import PlotOptions


def expected_tables(number, methods):
    if number == 8:
        return {f'{method}_8{panel}': [] for method in methods for panel in 'abcd'}
    if number == 9:
        return {'summary': [], **{f'{method}_{scale}_9c': ['time', 'region', 'gpu', 'price']
                                  for method in methods for scale in [0.5, 1.0, 1.5, 2.0]}}
    if number == 10:
        return {f'{method}_10{panel}': ['time', 'trade', 'region', 'gpu', 'price'] for method in methods for panel in 'abcd'}
    return {'summary': [], **{f'{method}_{mode}_11b': ['time', 'trade', 'region', 'gpu', 'price']
                              for method in methods for mode in ['rate', 'money']}}


def load_tables(directory, number, methods):
    tables = {}
    for name, empty_columns in expected_tables(number, methods).items():
        path = Path(directory) / f'{name}.csv'
        if not path.is_file():
            raise FileNotFoundError(f'Missing computed experiment table: {path}')
        try:
            tables[name] = pd.read_csv(path)
        except pd.errors.EmptyDataError:
            if not empty_columns:
                raise ValueError(f'Required experiment summary is empty: {path}') from None
            tables[name] = pd.DataFrame(columns=empty_columns)
    return tables


def render_tables(number, tables, options):
    if number not in {8, 9, 10, 11}:
        raise ValueError('Only manuscript experimental Figures 8–11 are supported')
    module = importlib.import_module(f'plotting.fig{number:02d}')
    module.render(tables, options)


def main():
    parser = argparse.ArgumentParser(description='Render supplied experiment CSV tables without running any market simulation')
    parser.add_argument('--figure', type=int, choices=[8, 9, 10, 11], required=True)
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--methods', nargs='+', choices=['CRCP', 'GTA', 'DAM', 'CTF'], default=['CRCP', 'GTA', 'DAM', 'CTF'])
    parser.add_argument('--formats', nargs='+', choices=['png', 'pdf', 'svg'], default=['png', 'pdf'])
    parser.add_argument('--dpi', type=int, default=300)
    parser.add_argument('--reference', help='JSON mapping metrics to fixed positive normalization constants')
    parser.add_argument('--time', type=int, help='Figure 10 hourly slot; defaults to the earliest recorded slot')
    args = parser.parse_args()
    references = json.loads(Path(args.reference).read_text()) if args.reference else {}
    options = PlotOptions(args.output, tuple(args.methods), tuple(args.formats), args.dpi,
                          references, args.time, args.input)
    tables = load_tables(args.input, args.figure, args.methods)
    render_tables(args.figure, tables, options)


if __name__ == '__main__':
    main()
