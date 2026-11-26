"""CLI orchestration. Try: python -m sci_lab 'Simple Pendulum' --offline."""

import argparse
import json
from pathlib import Path
import re
import sys

from . import __version__
from .analyzer import analyze
from .experiments_catalog import detect_variants, get_experiment
from .human_noise import NoiseConfig, simulate
from .matlab_exporter import export_matlab
from .report_builder import build_reports
from .researcher import research


def parser():
    p = argparse.ArgumentParser(description="Generate explicitly simulated science lab reports and MATLAB scripts.")
    p.add_argument("topic", nargs="?", help="Experiment title, in quotes")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--variant", default="A", help="Variant identifier; default A")
    p.add_argument("--list-variants", action="store_true")
    p.add_argument("--choose-variant", action="store_true", help="Interactively select an experiment variant")
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--points", type=int, default=10)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", type=Path, default=Path("outputs"))
    p.add_argument("--offline", action="store_true", help="Make no network requests")
    p.add_argument("--timeout", type=float, default=4, help="Per-request connect/read timeout in seconds")
    p.add_argument("--equation", help="Custom y expression in x; use ** for powers")
    p.add_argument("--x-min", type=float, default=.1)
    p.add_argument("--x-max", type=float, default=1.0)
    p.add_argument("--fit-x", default="x")
    p.add_argument("--fit-y", default="y")
    p.add_argument("--accepted", type=float, help="Reference slope for a custom model")
    p.add_argument("--x-label", default="x (user units)")
    p.add_argument("--y-label", default="y (user units)")
    for name in NoiseConfig.__annotations__:
        p.add_argument("--" + name.replace("_", "-"), type=float, help="Override measurement noise setting; see README for units")
    return p


def generate(args):
    if args.seed < 0 or not 0 < args.timeout <= 60:
        raise ValueError("Seed must be nonnegative; timeout must be > 0 and <= 60 seconds.")
    if args.points * args.trials > 2000:
        raise ValueError("Limit each report to 2000 raw readings (points * trials).")
    exp = get_experiment(args.topic, args.variant, equation=args.equation, x_min=args.x_min,
                         x_max=args.x_max, points=args.points, fit_x=args.fit_x, fit_y=args.fit_y,
                         accepted=args.accepted, x_label=args.x_label, y_label=args.y_label)
    noise = NoiseConfig(**{name: getattr(exp, name) if getattr(args, name) is None else getattr(args, name)
                           for name in NoiseConfig.__annotations__})
    data, metadata = simulate(exp, args.trials, args.seed, noise)
    result = analyze(exp, data)
    sources = research(exp, offline=args.offline, timeout=args.timeout)
    slug = re.sub(r"[^a-z0-9]+", "_", exp.title.lower()).strip("_")[:80] or "experiment"
    output = args.out / f"{slug}_{exp.variant.lower()}_seed{args.seed}"
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory already contains files: {output}. Choose a different --out or --seed.")
    output.mkdir(parents=True, exist_ok=True)
    metadata.update({"version": __version__, "experiment": exp.title, "variant": exp.variant,
                     "equation": exp.equation, "fit_x": exp.fit_x, "fit_y": exp.fit_y,
                     "constant_formula": exp.constant_formula, "accepted": exp.accepted,
                     "x_label": exp.x_label, "y_label": exp.y_label, "points": len(exp.x)})
    data.to_csv(output / "data.csv", index=False, float_format="%.17g")
    for name, content in [("metadata.json", metadata), ("analysis.json", result.to_dict()), ("research.json", sources)]:
        (output/name).write_text(json.dumps(content, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    build_reports(exp, data, result, sources, metadata, output)
    export_matlab(exp, data, result, output/f"analysis_{slug}.m", metadata)
    print(f"SIMULATED DATA: {exp.constant} = {result.constant:.6g} +/- {result.constant_se:.3g} {exp.constant_unit}")
    print(f"Reports, CSV, graph, provenance and MATLAB script: {output.resolve()}")
    return output


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "generate":
        argv.pop(0)
    p = parser()
    args = p.parse_args(argv)
    if not args.topic:
        p.error("Supply an experiment title, for example 'Simple Pendulum'.")
    variants = {"A": "User-specified custom equation"} if args.equation else detect_variants(args.topic)
    if args.list_variants or args.choose_variant:
        for key, value in variants.items():
            print(f"{key}: {value}")
        if args.list_variants:
            return 0
        try:
            args.variant = input("Select variant [A]: ").strip().upper() or "A"
        except EOFError:
            p.error("No interactive input available. Use --variant instead.")
    try:
        generate(args)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
