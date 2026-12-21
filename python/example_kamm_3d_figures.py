"""Reproduce the documentation's synthetic 3D KAMM and tomography figures."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, Normalize, TwoSlopeNorm
from matplotlib.patches import Patch
import numpy as np
from scipy.ndimage import gaussian_filter

from tridimap_ml import ClusteringResult, DESCRIPTORS, cluster_map


ROOT = Path(__file__).resolve().parents[1]
MATRIX = "#DF9B32"
PARTICLE = "#1769A2"
CENTER = "#073B8C"
FIRST = "#F2C300"
SECOND = "#D93830"
DESCRIPTOR_LABELS = (
    ("KAMM", r"GPa$^2$"),
    ("KAEM", "GPa"),
    ("KAPM", "GPa"),
    ("KAMM_RATIO", "dimensionless"),
    ("KAMM_NORMPROD", "signed, dimensionless"),
)


def synthetic_particle_volume():
    """Return XYZ centres and YXZ E/H fields with a known spherical architecture.

    The seed, physical spheres, diffuse interfaces, depth trend and noise are
    illustrative choices, not a forward model of the indentation interaction.
    """
    rng = np.random.default_rng(2026)
    x, y, z = np.arange(24.) * 2 + 1, np.arange(24.) * 2 + 1, np.arange(16.) + .5
    yy, xx, zz = np.meshgrid(y, x, z, indexing="ij")
    particles = np.zeros(xx.shape, dtype=bool)
    for center, radius in zip(
        rng.uniform([0, 0, 1], [48, 48, 15], size=(15, 3)),
        rng.uniform(3.5, 6.5, size=15),
    ):
        particles |= (
            (xx - center[0])**2 + (yy - center[1])**2 + (zz - center[2])**2
        ) <= radius**2
    fraction = gaussian_filter(particles.astype(float), sigma=(.55, .55, 1.1))
    hardness = 2 + 2.6 * fraction + .015 * zz + rng.normal(0, .10, xx.shape)
    modulus = 60 + 85 * fraction + .2 * zz + rng.normal(0, 2, xx.shape)
    return x, y, z, modulus, hardness, particles


def _save(fig, directory: Path, name: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    fig.savefig(directory / name, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def save_neighbourhoods(directory: Path) -> None:
    fig = plt.figure(figsize=(13, 8), constrained_layout=True)
    grid2d = np.indices((7, 7))
    distance2d = np.abs(grid2d - 3).sum(axis=0)
    grid3d = np.indices((7, 7, 7))
    distance3d = np.abs(grid3d - 3).sum(axis=0)
    for column, order in enumerate((0, 1, 2)):
        title = "Reference only" if order == 0 else f"Order {order}: exact shell"
        axis = fig.add_subplot(2, 3, column + 1)
        colors = np.ones((7, 7, 4))
        if order:
            colors[distance2d == order] = matplotlib.colors.to_rgba(FIRST if order == 1 else SECOND)
        colors[3, 3] = matplotlib.colors.to_rgba(CENTER)
        axis.imshow(colors, origin="lower", extent=(0, 7, 0, 7))
        axis.set_xticks(np.arange(8))
        axis.set_yticks(np.arange(8))
        axis.grid(color="#777777", linewidth=.7)
        axis.tick_params(which="both", bottom=False, left=False, labelbottom=False, labelleft=False)
        axis.text(3.5, 3.5, "i", color="white", ha="center", va="center", weight="bold")
        count = int(np.count_nonzero(distance2d == order)) if order else 0
        axis.set_title(f"2D - {title}\n{count} neighbours + centre", fontsize=11)

        axis = fig.add_subplot(2, 3, column + 4, projection="3d")
        if order:
            axis.voxels(
                distance3d == order,
                facecolors=matplotlib.colors.to_rgba(FIRST if order == 1 else SECOND, .5),
                edgecolor="#555555", linewidth=.5,
            )
        axis.voxels(distance3d == 0, facecolors=CENTER, edgecolor="#555555", linewidth=.5)
        axis.text(3.5, 3.5, 3.5, "i", color="white", ha="center", va="center", weight="bold")
        for setter in (axis.set_xlim, axis.set_ylim, axis.set_zlim):
            setter(0, 7)
        axis.set_xticks([0, 3, 7])
        axis.set_yticks([0, 3, 7])
        axis.set_zticks([0, 3, 7])
        axis.set_xlabel("X index")
        axis.set_ylabel("Y index")
        axis.set_zlabel("Z index")
        axis.set_box_aspect((1, 1, 1))
        axis.view_init(elev=25, azim=-55)
        count = int(np.count_nonzero(distance3d == order)) if order else 0
        axis.set_title(f"3D - {title}\n{count} neighbours + centre", fontsize=11)
    fig.suptitle("KAMM neighbourhoods: Manhattan shells in 2D and 3D", fontsize=16)
    fig.legend(
        handles=[Patch(color=CENTER, label="Centre (zero self-difference)"),
                 Patch(color=FIRST, label="Order 1"),
                 Patch(color=SECOND, label="Order 2 (excludes order 1)")],
        loc="outside lower center", ncols=3, frameon=False,
    )
    _save(fig, directory, "kamm_2d_3d_neighbourhoods.png")


def _edges(axis):
    step = axis[1] - axis[0]
    return np.r_[axis - step / 2, axis[-1] + step / 2]


def _volume_axis(axis, edges) -> None:
    for setter, values in zip((axis.set_xlim, axis.set_ylim, axis.set_zlim), edges):
        setter(values[0], values[-1])
    axis.set_xlabel(r"X ($\mu$m)")
    axis.set_ylabel(r"Y ($\mu$m)")
    axis.set_zlabel(r"Depth ($\mu$m)")
    axis.set_box_aspect(tuple(values[-1] - values[0] for values in edges))
    axis.view_init(elev=26, azim=-55)


def save_rve(directory, x, y, z, particles, result: ClusteringResult) -> None:
    edges = [_edges(axis) for axis in (x, y, z)]
    coordinates = np.meshgrid(*edges, indexing="ij")
    truth = particles.transpose(1, 0, 2)
    labels = result.labels.transpose(1, 0, 2)
    cutaway = np.ones(labels.shape, dtype=bool)
    cutaway[len(x)//2:, :len(y)//2, :] = False
    fig = plt.figure(figsize=(12, 6), constrained_layout=True)
    for panel, assignments in enumerate((truth.astype(int) + 1, labels)):
        axis = fig.add_subplot(1, 2, panel + 1, projection="3d")
        visible = np.ones(labels.shape, dtype=bool) if panel == 0 else cutaway
        for phase, color in ((1, MATRIX), (2, PARTICLE)):
            alpha = .12 if panel == 0 and phase == 1 else .9
            axis.voxels(
                *coordinates, (assignments == phase) & visible,
                facecolors=matplotlib.colors.to_rgba(color, alpha),
                edgecolor=matplotlib.colors.to_rgba(color, .2), linewidth=.1,
            )
        _volume_axis(axis, edges)
        axis.set_title(
            "Known spherical architecture\ntransparent matrix"
            if panel == 0 else "Joint H,E,KAMM clusters\nquarter cutaway"
        )
    fig.suptitle("Synthetic 3D RVE: particle architecture and mechanical clusters", fontsize=15)
    fig.legend(
        handles=[Patch(color=MATRIX, label="Matrix / softer cluster"),
                 Patch(color=PARTICLE, label="Particles / harder cluster")],
        loc="outside lower center", ncols=2, frameon=False,
    )
    _save(fig, directory, "tomography_particle_rve.png")


def _slice_grid(directory, x, y, z, fields, name, title) -> None:
    depths = [len(z)//4, len(z)//2, 3*len(z)//4]
    extent = [_edges(x)[0], _edges(x)[-1], _edges(y)[0], _edges(y)[-1]]
    fig, axes = plt.subplots(
        len(fields), 3, figsize=(12, 3.25 * len(fields)),
        constrained_layout=True, squeeze=False,
    )
    for row, (label, unit, values, normalization, colormap, extension) in enumerate(fields):
        for column, depth in enumerate(depths):
            axis = axes[row, column]
            image = axis.imshow(
                values[:, :, depth], origin="lower", extent=extent,
                cmap=colormap, norm=normalization, interpolation="nearest",
            )
            axis.set_title(f"{label} at depth {z[depth]:g}" + r" $\mu$m", fontsize=10)
            axis.set_xlabel(r"X ($\mu$m)")
            axis.set_ylabel(r"Y ($\mu$m)")
        colorbar = fig.colorbar(image, ax=axes[row, :], shrink=.85, extend=extension)
        colorbar.set_label(unit)
    fig.suptitle(title, fontsize=15)
    _save(fig, directory, name)


def save_property_slices(directory, x, y, z, e, h) -> None:
    fields = [
        (name, "GPa", values, Normalize(values.min(), values.max()), "viridis", "neither")
        for name, values in (("Hardness", h), ("Elastic modulus", e))
    ]
    _slice_grid(
        directory, x, y, z, fields, "tomography_mechanical_slices.png",
        "Synthetic depth-resolved mechanical response (not experimental data)",
    )


def save_descriptor_slices(directory, x, y, z, result: ClusteringResult, order: int) -> None:
    fields = []
    for name, unit in DESCRIPTOR_LABELS:
        values = result.descriptors[name]
        if name == "KAMM_NORMPROD":
            bound = float(np.percentile(np.abs(values), 99))
            normalization = TwoSlopeNorm(vmin=-bound, vcenter=0, vmax=bound)
            colormap, extension = "coolwarm", "both"
        elif name == "KAMM_RATIO":
            low, high = np.percentile(values[values > 0], [1, 99])
            normalization = LogNorm(vmin=low, vmax=high)
            colormap, extension = "magma", "both"
            unit += " (log color scale)"
        else:
            normalization = Normalize(0, np.percentile(values, 99))
            colormap, extension = "viridis", "max"
        fields.append((name, unit, values, normalization, colormap, extension))
    _slice_grid(
        directory, x, y, z, fields, "tomography_kamm_descriptors.png",
        f"All five 3D descriptors - exact shell order {order}\n"
        "Shared scale across depths; color limits use the whole-volume 99th percentile",
    )


def save_scatter_matrix(directory, e, h, result: ClusteringResult) -> None:
    available = {"H": h, "E": e, **result.descriptors}
    names = ("H", "E", *DESCRIPTORS)
    matrix = np.column_stack([available[name][result.valid] for name in names])
    # Compress only the ratio's long tail; descriptor values are unchanged.
    matrix[:, 5] = np.log10(1 + matrix[:, 5])
    labels = [
        "H (GPa)", "E (GPa)", r"KAMM (GPa$^2$)", "KAEM (GPa)", "KAPM (GPa)",
        "log10(1 + KAMM_RATIO)", "KAMM_NORMPROD",
    ]
    chosen = np.random.default_rng(2026).choice(len(matrix), min(1500, len(matrix)), replace=False)
    sample = matrix[chosen]
    phases = result.labels[result.valid][chosen]
    fig, axes = plt.subplots(7, 7, figsize=(15, 15), layout="constrained")
    for row in range(7):
        for column in range(7):
            axis = axes[row, column]
            for phase, color in ((1, MATRIX), (2, PARTICLE)):
                members = phases == phase
                if row == column:
                    axis.hist(sample[members, column], bins=25, color=color, alpha=.5, density=True)
                else:
                    axis.scatter(sample[members, column], sample[members, row],
                                 s=2, alpha=.2, color=color, linewidths=0, rasterized=True)
            if row == 6:
                axis.set_xlabel(labels[column], fontsize=8)
            if column == 0:
                axis.set_ylabel("Density" if row == column else labels[row], fontsize=8)
            axis.tick_params(labelsize=7, labelbottom=row == 6, labelleft=column == 0)
            axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle(
        "Synthetic 3D mechanical / KAMM feature relationships\n"
        "1,500 reproducibly sampled voxels; colors: joint H,E,KAMM clusters",
        fontsize=15,
    )
    fig.legend(
        handles=[Patch(color=MATRIX, label="Softer cluster"),
                 Patch(color=PARTICLE, label="Harder cluster")],
        loc="outside lower center", ncols=2, frameon=False,
    )
    _save(fig, directory, "tomography_kamm_scatter_matrix.png")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=Path, default=ROOT / "docs" / "_pictures")
    parser.add_argument("--order", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    x, y, z, e, h, particles = synthetic_particle_volume()
    result = cluster_map(e, h, n_clusters=2, feature_set="kamm", order=args.order)
    save_neighbourhoods(args.output_directory)
    save_rve(args.output_directory, x, y, z, particles, result)
    save_property_slices(args.output_directory, x, y, z, e, h)
    save_descriptor_slices(args.output_directory, x, y, z, result, args.order)
    save_scatter_matrix(args.output_directory, e, h, result)
    print(f"Five synthetic 3D KAMM figures saved to {args.output_directory}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
