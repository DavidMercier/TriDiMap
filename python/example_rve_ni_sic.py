"""Generate a clustered 3D RVE example from TriDiMap's Ni-SiC workbook."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
import numpy as np
from scipy.interpolate import griddata

from rve_exporter import export_rve_bundle


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "data_indentation" / "MTS_example1_25x25.xls"
OUTPUT_ZIP = ROOT / "docs" / "_downloads" / "ni_sic_3d_rve.zip"
OUTPUT_IMAGE = ROOT / "docs" / "_pictures" / "ni_sic_rve_example.png"
CLUSTER_COUNT = 2
RVE_THICKNESS_UM = 2.0  # assumed single-layer thickness, matching the map spacing
RVE_Z_LAYERS = 1


def _property_value(value, name, workbook_row):
    if str(value).strip() in ("", "****"):
        return np.nan
    try:
        return float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid {name} value on workbook row {workbook_row}.") from error


def load_mechanical_maps():
    import xlrd

    sheet = xlrd.open_workbook(WORKBOOK).sheet_by_name("Results")
    headers = [str(value).strip() for value in sheet.row_values(0)]
    columns = {
        "x": headers.index("X Test Position"),
        "y": headers.index("Y Test Position"),
        "modulus": next(i for i, value in enumerate(headers) if value.startswith("Avg Modulus")),
        "hardness": next(i for i, value in enumerate(headers) if value.startswith("Avg Hardness")),
        "test": headers.index("Test"),
    }

    positions = []
    for row_index in range(2, sheet.nrows):
        row = sheet.row_values(row_index)
        try:
            test_number = float(row[columns["test"]])
        except (TypeError, ValueError):
            continue
        if not np.isfinite(test_number) or not test_number.is_integer():
            continue
        try:
            x = float(row[columns["x"]])
            y = float(row[columns["y"]])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid X/Y position on workbook row {row_index + 1}.") from error
        modulus = _property_value(row[columns["modulus"]], "modulus", row_index + 1)
        hardness = _property_value(row[columns["hardness"]], "hardness", row_index + 1)
        positions.append((x, y, modulus, hardness))

    if not positions:
        raise ValueError(f"No numbered indentation measurements found in {WORKBOOK}.")
    data = np.asarray(positions, dtype=float)
    x_axis = np.unique(data[:, 0])
    y_axis = np.unique(data[:, 1])
    if x_axis.size * y_axis.size != data.shape[0]:
        raise ValueError("The Ni-SiC example must contain one measurement at every raster position.")

    ix = np.searchsorted(x_axis, data[:, 0])
    iy = np.searchsorted(y_axis, data[:, 1])
    modulus = np.full((x_axis.size, y_axis.size), np.nan)
    hardness = np.full_like(modulus, np.nan)
    seen = np.zeros(modulus.shape, dtype=bool)
    if np.unique(np.column_stack((ix, iy)), axis=0).shape[0] != data.shape[0]:
        raise ValueError("The Ni-SiC workbook contains duplicate X/Y positions.")
    modulus[ix, iy] = data[:, 2]
    hardness[ix, iy] = data[:, 3]
    seen[ix, iy] = True
    if not seen.all():
        raise ValueError("The Ni-SiC workbook does not form a complete rectangular raster.")
    return x_axis, y_axis, modulus, hardness


def interpolate_missing_properties(x_axis, y_axis, modulus, hardness):
    x_grid, y_grid = np.meshgrid(x_axis, y_axis, indexing="ij")
    valid = (
        np.isfinite(modulus)
        & np.isfinite(hardness)
        & (modulus > 0)
        & (hardness > 0)
    )
    missing = ~valid
    if not missing.any():
        return modulus, hardness, missing
    if np.count_nonzero(valid) < 3:
        raise ValueError("At least three valid map positions are needed for interpolation.")

    sample_points = np.column_stack((x_grid[valid], y_grid[valid]))
    target_points = np.column_stack((x_grid[missing], y_grid[missing]))

    def interpolate(values):
        linear = griddata(sample_points, values[valid], target_points, method="linear")
        nearest = griddata(sample_points, values[valid], target_points, method="nearest")
        interpolated = np.where(np.isfinite(linear), linear, nearest)
        if not np.isfinite(interpolated).all():
            raise ValueError("Spatial interpolation did not produce finite map values.")
        filled = values.copy()
        filled[missing] = interpolated
        return filled

    return interpolate(modulus), interpolate(hardness), missing


def save_figure(x_axis, y_axis, labels, dx, dy):
    colors = ["#2878B5", "#F28E2B"]
    colormap = ListedColormap(colors)
    normalization = BoundaryNorm(np.arange(0.5, CLUSTER_COUNT + 1.5), CLUSTER_COUNT)
    nx, ny = labels.shape
    label_volume = np.repeat(labels[:, :, None], RVE_Z_LAYERS, axis=2)
    x_edges = np.arange(nx + 1) * dx
    y_edges = np.arange(ny + 1) * dy
    z_edges = np.linspace(0, RVE_THICKNESS_UM, RVE_Z_LAYERS + 1)
    x_grid, y_grid, z_grid = np.meshgrid(x_edges, y_edges, z_edges, indexing="ij")

    fig = plt.figure(figsize=(12, 5.8), constrained_layout=True)
    map_axis = fig.add_subplot(1, 2, 1)
    image = map_axis.imshow(
        labels.T,
        origin="lower",
        extent=[0, nx * dx, 0, ny * dy],
        interpolation="nearest",
        cmap=colormap,
        norm=normalization,
        aspect="equal",
    )
    map_axis.set_title("Mechanical cluster map")
    map_axis.set_xlabel("X in RVE (µm)")
    map_axis.set_ylabel("Y in RVE (µm)")
    colorbar = fig.colorbar(image, ax=map_axis, ticks=np.arange(1, CLUSTER_COUNT + 1))
    colorbar.set_label("Statistical cluster")

    volume_axis = fig.add_subplot(1, 2, 2, projection="3d")
    for phase, color in enumerate(colors, start=1):
        volume_axis.voxels(
            x_grid,
            y_grid,
            z_grid,
            label_volume == phase,
            facecolors=color,
            edgecolor="white",
            linewidth=0.08,
        )
    volume_axis.set_title(
        f"Single-layer voxel RVE ({nx * dx:g} × {ny * dy:g} × "
        f"{RVE_THICKNESS_UM:g} µm)"
    )
    volume_axis.set_xlabel("X (µm)")
    volume_axis.set_ylabel("Y (µm)")
    volume_axis.set_zlabel("Z (µm)")
    volume_axis.set_zticks([0, RVE_THICKNESS_UM])
    volume_axis.set_box_aspect((nx * dx, ny * dy, RVE_THICKNESS_UM))
    volume_axis.view_init(elev=25, azim=-55)

    fig.suptitle("Ni-SiC example: two-cluster K-means (H, E and KAMM)")
    OUTPUT_IMAGE.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_IMAGE, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    from tridimap_ml import cluster_map

    x_axis, y_axis, modulus, hardness = load_mechanical_maps()
    modulus, hardness, interpolated_mask = interpolate_missing_properties(
        x_axis, y_axis, modulus, hardness
    )
    interpolated_count = int(np.count_nonzero(interpolated_mask))
    result = cluster_map(
        modulus,
        hardness,
        n_clusters=CLUSTER_COUNT,
        feature_set="kamm",
        method="kmeans",
        order=1,
        random_state=0,
    )
    x_grid, y_grid = np.meshgrid(x_axis, y_axis, indexing="ij")
    dx = float(np.diff(x_axis).mean())
    dy = float(np.diff(y_axis).mean())
    export_rve_bundle(
        x_grid.ravel(),
        y_grid.ravel(),
        result.labels.ravel(),
        OUTPUT_ZIP,
        thickness=RVE_THICKNESS_UM,
        nz=RVE_Z_LAYERS,
        length_unit="µm",
        clustering_method="K-means",
        feature_set="H,E,KAMM",
        input_source="raw E-H map",
        input_interpolated_xy_positions=interpolated_count,
        input_interpolation_method="linear with nearest-neighbor fallback",
        input_interpolated_mask=interpolated_mask.ravel(),
    )
    save_figure(x_axis, y_axis, result.labels, dx, dy)

    print(f"Source: {WORKBOOK}")
    print(f"Map: {len(x_axis)} x {len(y_axis)}; spacing {dx:g} x {dy:g} µm")
    print(
        f"Interpolated {interpolated_count} invalid E/H positions "
        "using linear interpolation with nearest-neighbor fallback."
    )
    print(f"Cluster voxel counts: {dict(zip(*np.unique(result.labels, return_counts=True)))}")
    print(f"RVE: {len(x_axis) * dx:g} x {len(y_axis) * dy:g} x {RVE_THICKNESS_UM:g} µm")
    print(f"ZIP: {OUTPUT_ZIP}")
    print(f"Figure: {OUTPUT_IMAGE}")


if __name__ == "__main__":
    main()
