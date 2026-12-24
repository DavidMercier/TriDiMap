"""Compare 3D KAMM clustering variants on reproducible synthetic volumes."""

from __future__ import annotations

import argparse
import csv
from itertools import product
from pathlib import Path
import sys

import numpy as np
import scipy
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler

from example_kamm_3d_figures import VOXEL_SPACING_UM, synthetic_particle_volume
from tridimap_ml import cluster_map


ROOT = Path(__file__).resolve().parents[1]
PHYSICAL_RADIUS_UM = 2.0
METHODS = (
    "E,H",
    "E,H,KAMM shell 1",
    "E,H,KAMM shell 2",
    "E,H,normalized distance shell 1",
    "E,H,KAMM physical ball 2 um",
)


def _shell_offsets(order: int) -> list[tuple[int, int, int]]:
    return [
        offset
        for offset in product(range(-order, order + 1), repeat=3)
        if sum(abs(delta) for delta in offset) == order
    ]


def valid_neighbor_coverage(
    modulus: np.ndarray, hardness: np.ndarray, order: int
) -> np.ndarray:
    """Fraction of possible 3D shell neighbors with valid measurements."""
    e, h = np.asarray(modulus), np.asarray(hardness)
    if e.ndim != 3 or e.shape != h.shape or not e.size:
        raise ValueError("E and H must be nonempty 3D arrays with the same shape.")
    if order not in (1, 2):
        raise ValueError("order must be 1 or 2.")
    valid = np.isfinite(e) & np.isfinite(h) & (e > 0) & (h > 0)
    offsets = _shell_offsets(order)
    counts = np.zeros(e.shape, dtype=int)
    for offset in offsets:
        bounds = [
            (max(0, -delta), min(size, size - delta))
            for size, delta in zip(e.shape, offset)
        ]
        if any(start >= stop for start, stop in bounds):
            continue
        current = tuple(slice(start, stop) for start, stop in bounds)
        other = tuple(
            slice(start + delta, stop + delta)
            for (start, stop), delta in zip(bounds, offset)
        )
        counts[current] += valid[other]
    return np.where(valid, counts / len(offsets), np.nan)


def _physical_ball_offsets(
    spacing_um: tuple[float, float, float], radius_um: float
) -> list[tuple[int, int, int]]:
    bounds = tuple(int(np.floor(radius_um / step)) for step in spacing_um)
    offsets = []
    for offset in product(*(range(-bound, bound + 1) for bound in bounds)):
        if not any(offset):
            continue
        distance_squared = sum(
            (delta * step) ** 2 for delta, step in zip(offset, spacing_um)
        )
        if distance_squared <= radius_um**2 + 1e-12:
            offsets.append(offset)
    return offsets


def _local_mean(
    modulus: np.ndarray,
    hardness: np.ndarray,
    offsets: list[tuple[int, int, int]],
    metric: str,
) -> np.ndarray:
    e = np.asarray(modulus, dtype=float)
    h = np.asarray(hardness, dtype=float)
    if e.ndim != 3 or e.shape != h.shape or not e.size:
        raise ValueError("E and H must be nonempty 3D arrays with the same shape.")
    if metric not in ("kamm", "normalized"):
        raise ValueError("metric must be 'kamm' or 'normalized'.")
    valid = np.isfinite(e) & np.isfinite(h) & (e > 0) & (h > 0)
    if not valid.any():
        raise ValueError("At least one positive finite E-H pair is required.")
    if metric == "kamm":
        with np.errstate(over="ignore"):
            product_map = e * h
        if not np.isfinite(product_map[valid]).all():
            raise ValueError("E*H overflows; check input values and GPa units.")
        scale_e = scale_h = 1.0
    else:
        scale_e = max(float(np.std(e[valid], ddof=0)), 1e-12)
        scale_h = max(float(np.std(h[valid], ddof=0)), 1e-12)

    totals = np.zeros(e.shape, dtype=float)
    counts = valid.astype(float)
    for offset in offsets:
        bounds = [
            (max(0, -delta), min(size, size - delta))
            for size, delta in zip(e.shape, offset)
        ]
        if any(start >= stop for start, stop in bounds):
            continue
        current = tuple(slice(start, stop) for start, stop in bounds)
        other = tuple(
            slice(start + delta, stop + delta)
            for (start, stop), delta in zip(bounds, offset)
        )
        pair = valid[current] & valid[other]
        if metric == "kamm":
            difference = np.abs(product_map[current] - product_map[other])
        else:
            difference = np.hypot(
                (e[current] - e[other]) / scale_e,
                (h[current] - h[other]) / scale_h,
            )
        totals[current] += np.where(pair, difference, 0.0)
        counts[current] += pair
    with np.errstate(divide="ignore", invalid="ignore"):
        average = totals / counts
    return np.where(valid, average, np.nan)


def normalized_property_distance(
    modulus: np.ndarray, hardness: np.ndarray, order: int = 1
) -> np.ndarray:
    """Mean normalized Euclidean E/H difference on an exact index shell."""
    if order not in (1, 2):
        raise ValueError("order must be 1 or 2.")
    return _local_mean(
        modulus, hardness, _shell_offsets(order), metric="normalized"
    )


def physical_ball_kamm(
    modulus: np.ndarray,
    hardness: np.ndarray,
    spacing_um: tuple[float, float, float],
    radius_um: float,
) -> np.ndarray:
    """KAMM using an unweighted physical-distance ball plus the centre."""
    if (
        len(spacing_um) != 3
        or not np.all(np.isfinite(spacing_um))
        or any(step <= 0 for step in spacing_um)
        or not np.isfinite(radius_um)
        or radius_um <= 0
    ):
        raise ValueError("Spacing and physical radius must be finite and positive.")
    offsets = _physical_ball_offsets(spacing_um, radius_um)
    return _local_mean(modulus, hardness, offsets, metric="kamm")


def _cluster_with_descriptor(
    modulus: np.ndarray, hardness: np.ndarray, descriptor: np.ndarray
) -> np.ndarray:
    e, h, d = np.asarray(modulus), np.asarray(hardness), np.asarray(descriptor)
    valid = np.isfinite(e) & np.isfinite(h) & (e > 0) & (h > 0) & np.isfinite(d)
    features = np.column_stack((h[valid], e[valid], d[valid]))
    standardized = StandardScaler().fit_transform(features)
    predicted = KMeans(n_clusters=2, random_state=0, n_init=10).fit_predict(
        standardized
    )
    phase_order = sorted(
        range(2),
        key=lambda phase: float(h[valid][predicted == phase].mean()),
    )
    remap = np.empty(2, dtype=int)
    remap[phase_order] = (1, 2)
    labels = np.zeros(e.shape, dtype=int)
    labels[valid] = remap[predicted]
    return labels


def _score(labels: np.ndarray, particles: np.ndarray) -> tuple[float, float]:
    valid = labels > 0
    truth = particles[valid].astype(int)
    predicted = labels[valid]
    ari = float(adjusted_rand_score(truth, predicted))
    particle_prediction = predicted == 2
    dice = float(
        2 * np.count_nonzero(particle_prediction & (truth == 1))
        / (np.count_nonzero(particle_prediction) + np.count_nonzero(truth == 1))
    )
    return ari, dice


def _clusterings(
    modulus: np.ndarray, hardness: np.ndarray
) -> dict[str, np.ndarray]:
    baseline = cluster_map(
        modulus, hardness, n_clusters=2, feature_set="eh", order=1, random_state=0
    )
    shell_one = cluster_map(
        modulus, hardness, n_clusters=2, feature_set="kamm", order=1,
        random_state=0,
    )
    shell_two = cluster_map(
        modulus, hardness, n_clusters=2, feature_set="kamm", order=2,
        random_state=0,
    )
    normalized = _cluster_with_descriptor(
        modulus, hardness, normalized_property_distance(modulus, hardness, 1)
    )
    physical = _cluster_with_descriptor(
        modulus,
        hardness,
        physical_ball_kamm(
            modulus, hardness, VOXEL_SPACING_UM, PHYSICAL_RADIUS_UM
        ),
    )
    return {
        METHODS[0]: baseline.labels,
        METHODS[1]: shell_one.labels,
        METHODS[2]: shell_two.labels,
        METHODS[3]: normalized,
        METHODS[4]: physical,
    }


def run_benchmark(repeats: int, noise_scales: tuple[float, ...]) -> list[dict]:
    rows = []
    versions = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "scikit_learn": sklearn.__version__,
    }
    for noise_scale in noise_scales:
        for seed in range(2026, 2026 + repeats):
            _, _, _, modulus, hardness, particles = synthetic_particle_volume(
                seed=seed, noise_scale=noise_scale
            )
            for method, labels in _clusterings(modulus, hardness).items():
                ari, dice = _score(labels, particles)
                rows.append({
                    **versions,
                    "seed": seed,
                    "noise_scale": noise_scale,
                    "method": method,
                    "valid_voxels": int(np.count_nonzero(labels)),
                    "adjusted_rand_index": ari,
                    "particle_dice": dice,
                })
    return rows


def _print_summary(rows: list[dict]) -> None:
    print("noise  method                              ARI mean +/- SD   Dice mean +/- SD")
    groups = sorted({(row["noise_scale"], row["method"]) for row in rows})
    for noise_scale, method in groups:
        selected = [
            row for row in rows
            if row["noise_scale"] == noise_scale and row["method"] == method
        ]
        ari = np.array([row["adjusted_rand_index"] for row in selected])
        dice = np.array([row["particle_dice"] for row in selected])
        print(
            f"{noise_scale:>4g}   {method:<35} "
            f"{ari.mean():.4f} +/- {ari.std(ddof=1):.4f}   "
            f"{dice.mean():.4f} +/- {dice.std(ddof=1):.4f}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--noise-scales", default="0.5,1,2")
    parser.add_argument(
        "--output", type=Path,
        default=ROOT / "docs" / "_downloads" / "kamm_3d_benchmark.csv",
    )
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats must be at least 2 to report a standard deviation.")
    try:
        noise_scales = tuple(float(value) for value in args.noise_scales.split(","))
    except ValueError:
        parser.error("--noise-scales must be comma-separated nonnegative numbers.")
    if not noise_scales or any(
        not np.isfinite(value) or value < 0 for value in noise_scales
    ):
        parser.error("--noise-scales must be comma-separated nonnegative numbers.")

    rows = run_benchmark(args.repeats, noise_scales)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fields = (
        "python", "numpy", "scipy", "scikit_learn", "seed", "noise_scale",
        "method", "valid_voxels", "adjusted_rand_index", "particle_dice",
    )
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    _print_summary(rows)
    print(f"Per-volume metrics saved to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
