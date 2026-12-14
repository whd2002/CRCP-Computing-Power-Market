import json
from pathlib import Path
from plotting.common import PlotOptions
from plotting.render import render_tables


def render(number, args, tables):
    references = json.loads(Path(args.reference).read_text()) if args.reference else {}
    options = PlotOptions(output=args.output, methods=tuple(args.methods), references=references,
                          time=getattr(args, 'plot_time', None))
    render_tables(number, tables, options)


def plot_figure8(args, tables):
    render(8, args, tables)


def plot_figure9(args, tables):
    render(9, args, tables)


def plot_figure10(args, tables):
    render(10, args, tables)


def plot_figure11(args, tables):
    render(11, args, tables)
