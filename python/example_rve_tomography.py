"""Cluster aligned E/H depth slices jointly and export a volumetric RVE.

Without --input this runs an illustrative synthetic indentation-depth stack.
Real inputs are NPZ files with E/H in GPa, shape (Y, X, Z), and 1D x/y/z
voxel-centre axes in one common length unit. No curve-to-slice reconstruction
or interpolation is performed here.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from rve_exporter import export_rve_volume
from tridimap_ml import FEATURE_SETS, cluster_map


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Aligned NPZ with E, H, x, y, z")
    parser.add_argument("--output", type=Path, default=Path("tomography_rve.zip"))
    parser.add_argument("--unit", required=True, help="Common XYZ length unit (e.g. um)")
    parser.add_argument("--clusters", type=int, default=2)
    parser.add_argument("--order", type=int, choices=(1, 2), default=1)
    parser.add_argument("--method", choices=("kmeans", "gmm"), default="kmeans")
    parser.add_argument("--feature-set", choices=tuple(FEATURE_SETS), default="kamm",
                        help="eh, kamm (H,E,KAMM), mechanical ratios, or all nine features")
    parser.add_argument("--fill-unassigned", action="store_true",
                        help="Explicitly fill unassigned labels using physical XYZ distances")
    args = parser.parse_args()
    try:
        if args.input is None:
            x, y, z = np.arange(6.) * 2, np.arange(4.) * 2, np.arange(5.) * 0.1 + 0.1
            yy, xx, zz = np.meshgrid(y, x, z, indexing="ij")
            phase = xx + 4 * zz > 5
            h = 1.5 + 3 * phase + 0.05 * yy + 0.1 * zz
            e = 60 + 100 * phase + yy + zz
            source = "synthetic indentation-depth response stack; not experimental data"
        else:
            with np.load(args.input, allow_pickle=False) as data:
                e, h = data["E"], data["H"]
                x, y, z = data["x"], data["y"], data["z"]
            source = str(args.input)
        if e.ndim != 3 or e.shape != (y.size, x.size, z.size):
            raise ValueError("E must have shape (len(y), len(x), len(z)); H must match.")
        result = cluster_map(
            e, h, n_clusters=args.clusters, feature_set=args.feature_set,
            method=args.method, order=args.order,
        )
        output = export_rve_volume(
            x, y, z, result.labels.transpose(1, 0, 2), args.output,
            length_unit=args.unit, fill_unassigned=args.fill_unassigned,
            clustering_method=args.method,
            feature_set=",".join(FEATURE_SETS[args.feature_set]) + f"; 3D shell {args.order}",
            input_source=source,
        )
    except (OSError, KeyError, ValueError) as error:
        parser.error(str(error))
    print(f"Volumetric RVE exported to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
