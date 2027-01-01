"""Offline synthetic research entry point. Run: python -m research.demo --output demo.csv."""
import argparse
import csv
from pathlib import Path
from research.synthetic import samples

def export_demo(output, seed=42, spacing=8, noise=0.35):
    """Create a new CSV; never overwrite existing user data."""
    if spacing not in (6, 8, 10):
        raise ValueError("Demo spacing must be 6, 8 or 10 m")
    rows = list(samples(seed=seed, spacing=spacing, noise=noise))
    with Path(output).open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["x_m", "depth_m", "au_g_t"])
        writer.writerows(rows)
    return len(rows)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--spacing", type=int, choices=(6, 8, 10), default=8)
    args = parser.parse_args(argv)
    try:
        count = export_demo(args.output, args.seed, args.spacing)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Export failed: {exc}\n")
    print(f"Synthetic 2D section: {count} samples; seed={args.seed}; spacing={args.spacing} m")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
