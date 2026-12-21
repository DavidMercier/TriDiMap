"""Export clustered mechanical maps or tomography volumes as voxel RVE bundles."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import tempfile
import zipfile

import numpy as np
from scipy.ndimage import distance_transform_edt


def _uniform_spacing(axis: np.ndarray, name: str) -> float:
    if axis.size < 2:
        raise ValueError(f"The raster needs at least two unique coordinates along {name}.")
    differences = np.diff(axis)
    spacing = float(differences[0])
    tolerance = max(abs(spacing) * 1e-9, 1e-12)
    if spacing <= 0 or not np.allclose(differences, spacing, rtol=1e-8, atol=tolerance):
        raise ValueError(f"Coordinates along {name} must be uniformly spaced.")
    return spacing


def _build_phase_map(
    x: np.ndarray, y: np.ndarray, labels: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float, float]:
    x = np.asarray(x, dtype=float).reshape(-1)
    y = np.asarray(y, dtype=float).reshape(-1)
    labels = np.asarray(labels, dtype=float).reshape(-1)
    if x.size == 0 or x.shape != y.shape or x.shape != labels.shape:
        raise ValueError("X, Y and cluster labels must be nonempty arrays of equal length.")
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("X and Y coordinates must be finite.")
    finite_labels = np.isfinite(labels)
    if np.isinf(labels).any() or not np.equal(
        labels[finite_labels], np.floor(labels[finite_labels])
    ).all():
        raise ValueError("Cluster labels must be integers or NaN for unassigned positions.")
    if np.any(labels[finite_labels] < 0):
        raise ValueError("Cluster labels must be nonnegative; zero denotes an unassigned voxel.")

    x_axis = np.unique(x)
    y_axis = np.unique(y)
    dx = _uniform_spacing(x_axis, "X")
    dy = _uniform_spacing(y_axis, "Y")
    if x_axis.size * y_axis.size != x.size:
        raise ValueError("The input must contain every position in a complete rectangular raster.")

    ix = np.searchsorted(x_axis, x)
    iy = np.searchsorted(y_axis, y)
    if np.unique(np.column_stack((ix, iy)), axis=0).shape[0] != x.size:
        raise ValueError("The input contains duplicate X/Y positions.")
    phase_map = np.zeros((x_axis.size, y_axis.size), dtype=np.int64)
    seen = np.zeros(phase_map.shape, dtype=bool)
    phase_map[ix, iy] = np.where(finite_labels, labels, 0).astype(np.int64)
    seen[ix, iy] = True
    if not seen.all():
        raise ValueError("The input must contain every position in a complete rectangular raster.")
    if not np.any(phase_map > 0):
        raise ValueError("The phase map has no assigned clusters to export.")
    interpolated = phase_map == 0
    if interpolated.any():
        nearest = distance_transform_edt(
            interpolated, sampling=(dx, dy), return_distances=False, return_indices=True
        )
        phase_map[interpolated] = phase_map[tuple(nearest[:, interpolated])]
    return phase_map, interpolated, x_axis, y_axis, dx, dy


def _write_triangle(stream, a, b, c) -> None:
    ab = np.subtract(b, a)
    ac = np.subtract(c, a)
    normal = np.cross(ab, ac)
    length = float(np.linalg.norm(normal))
    if length:
        normal /= length
    stream.write(
        f"  facet normal {normal[0]:.12g} {normal[1]:.12g} {normal[2]:.12g}\n"
        "    outer loop\n"
        f"      vertex {a[0]:.12g} {a[1]:.12g} {a[2]:.12g}\n"
        f"      vertex {b[0]:.12g} {b[1]:.12g} {b[2]:.12g}\n"
        f"      vertex {c[0]:.12g} {c[1]:.12g} {c[2]:.12g}\n"
        "    endloop\n"
        "  endfacet\n"
    )


def _write_exposed_face(stream, vertices) -> None:
    _write_triangle(stream, vertices[0], vertices[2], vertices[1])
    _write_triangle(stream, vertices[3], vertices[5], vertices[4])


def _write_phase_stls(directory: Path, volume: np.ndarray, dx: float, dy: float,
                      thickness: float, phases: np.ndarray) -> None:
    nx, ny, nz = volume.shape
    dz = thickness / nz
    streams = {}
    try:
        for phase in phases:
            path = directory / f"rve_phase_{phase}.stl"
            stream = path.open("w", encoding="ascii", newline="\n")
            stream.write(f"solid phase_{phase}\n")
            streams[int(phase)] = stream

        for i in range(nx):
            x0, x1 = i * dx, (i + 1) * dx
            for j in range(ny):
                y0, y1 = j * dy, (j + 1) * dy
                for k in range(nz):
                    phase = int(volume[i, j, k])
                    if phase == 0:
                        continue
                    stream = streams[phase]
                    z0, z1 = k * dz, (k + 1) * dz
                    if i == 0 or volume[i - 1, j, k] != phase:
                        _write_exposed_face(stream, (
                            (x0, y0, z0), (x0, y1, z0), (x0, y1, z1),
                            (x0, y0, z0), (x0, y1, z1), (x0, y0, z1),
                        ))
                    if i == nx - 1 or volume[i + 1, j, k] != phase:
                        _write_exposed_face(stream, (
                            (x1, y0, z0), (x1, y0, z1), (x1, y1, z1),
                            (x1, y0, z0), (x1, y1, z1), (x1, y1, z0),
                        ))
                    if j == 0 or volume[i, j - 1, k] != phase:
                        _write_exposed_face(stream, (
                            (x0, y0, z0), (x0, y0, z1), (x1, y0, z1),
                            (x0, y0, z0), (x1, y0, z1), (x1, y0, z0),
                        ))
                    if j == ny - 1 or volume[i, j + 1, k] != phase:
                        _write_exposed_face(stream, (
                            (x0, y1, z0), (x1, y1, z0), (x1, y1, z1),
                            (x0, y1, z0), (x1, y1, z1), (x0, y1, z1),
                        ))
                    if k == 0 or volume[i, j, k - 1] != phase:
                        _write_exposed_face(stream, (
                            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0),
                            (x0, y0, z0), (x1, y1, z0), (x0, y1, z0),
                        ))
                    if k == nz - 1 or volume[i, j, k + 1] != phase:
                        _write_exposed_face(stream, (
                            (x0, y0, z1), (x0, y1, z1), (x1, y1, z1),
                            (x0, y0, z1), (x1, y1, z1), (x1, y0, z1),
                        ))
        for phase, stream in streams.items():
            stream.write(f"endsolid phase_{phase}\n")
    finally:
        for stream in streams.values():
            stream.close()


def _node_id(i: int, j: int, k: int, nx: int, ny: int) -> int:
    return (k * (ny + 1) + j) * (nx + 1) + i + 1


def _iter_voxel_elements(volume: np.ndarray):
    nx, ny, nz = volume.shape
    element = 0
    for k in range(nz):
        for j in range(ny):
            for i in range(nx):
                phase = int(volume[i, j, k])
                if phase == 0:
                    continue
                element += 1
                nodes = (
                    _node_id(i, j, k, nx, ny), _node_id(i + 1, j, k, nx, ny),
                    _node_id(i + 1, j + 1, k, nx, ny), _node_id(i, j + 1, k, nx, ny),
                    _node_id(i, j, k + 1, nx, ny), _node_id(i + 1, j, k + 1, nx, ny),
                    _node_id(i + 1, j + 1, k + 1, nx, ny), _node_id(i, j + 1, k + 1, nx, ny),
                )
                yield element, phase, nodes


def _write_mesh_nodes(stream, nx: int, ny: int, nz: int,
                      dx: float, dy: float, thickness: float, *, abaqus: bool = False) -> None:
    node_count = (nx + 1) * (ny + 1) * (nz + 1)
    if abaqus:
        stream.write("*NODE\n")
    else:
        stream.write(f"$Nodes\n{node_count}\n")
    for k in range(nz + 1):
        z = thickness * k / nz
        for j in range(ny + 1):
            y = j * dy
            for i in range(nx + 1):
                x = i * dx
                nid = _node_id(i, j, k, nx, ny)
                if abaqus:
                    stream.write(f"{nid}, {x:.12g}, {y:.12g}, {z:.12g}\n")
                else:
                    stream.write(f"{nid} {x:.12g} {y:.12g} {z:.12g}\n")
    if not abaqus:
        stream.write("$EndNodes\n")


def _write_ansys_cdb(path: Path, volume: np.ndarray, dx: float, dy: float,
                     thickness: float) -> None:
    nx, ny, nz = volume.shape
    node_count = (nx + 1) * (ny + 1) * (nz + 1)
    element_count = int(np.count_nonzero(volume))

    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write("/PREP7\nET,1,185\n")
        stream.write(f"NBLOCK,6,SOLID,{node_count},{node_count}\n")
        stream.write("(1I9,3I9,3E20.12)\n")
        for k in range(nz + 1):
            z = thickness * k / nz
            for j in range(ny + 1):
                y = j * dy
                for i in range(nx + 1):
                    x = i * dx
                    stream.write(
                        f"{_node_id(i, j, k, nx, ny):9d}{0:9d}{0:9d}"
                        f"{x:20.12E}{y:20.12E}{z:20.12E}\n"
                    )
        stream.write("N,\n")
        stream.write(f"EBLOCK,8,185,{element_count},{element_count}\n")
        stream.write("(1I9,1I9,1I9,1I9,8I9)\n")
        for element, phase, nodes in _iter_voxel_elements(volume):
            stream.write(
                f"{element:9d}{phase:9d}{1:9d}{0:9d}"
                + "".join(f"{node:9d}" for node in nodes)
                + "\n"
            )
        stream.write("E,\n")
        for phase in np.unique(volume):
            if phase > 0:
                stream.write(f"ESEL,S,MAT,,{int(phase)}\nCM,PHASE{int(phase)},ELEM\n")
        stream.write("ALLSEL,ALL\nFINISH\n")


def _write_abaqus_inp(path: Path, volume: np.ndarray, dx: float, dy: float,
                      thickness: float, phases: np.ndarray) -> None:
    nx, ny, nz = volume.shape
    element_sets = {int(phase): [] for phase in phases}
    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write("*HEADING\nTriDiMap voxel RVE mesh\n")
        stream.write("** Coordinates use the length unit recorded in metadata.json.\n")
        _write_mesh_nodes(stream, nx, ny, nz, dx, dy, thickness, abaqus=True)
        stream.write("*ELEMENT, TYPE=C3D8\n")
        for element, phase, nodes in _iter_voxel_elements(volume):
            stream.write(f"{element}, " + ", ".join(str(node) for node in nodes) + "\n")
            element_sets[phase].append(element)
        for phase, elements in element_sets.items():
            stream.write(f"*ELSET, ELSET=PHASE{phase}\n")
            for start in range(0, len(elements), 16):
                stream.write(", ".join(str(element) for element in elements[start:start + 16]) + "\n")


def _write_gmsh_msh(path: Path, volume: np.ndarray, dx: float, dy: float,
                    thickness: float, phases: np.ndarray) -> None:
    nx, ny, nz = volume.shape
    element_count = int(np.count_nonzero(volume))
    with path.open("w", encoding="ascii", newline="\n") as stream:
        stream.write(
            "$MeshFormat\n2.2 0 8\n$EndMeshFormat\n"
            f"$PhysicalNames\n{len(phases)}\n"
        )
        for phase in phases:
            stream.write(f'3 {int(phase)} "PHASE_{int(phase)}"\n')
        stream.write(f"$EndPhysicalNames\n$Nodes\n{(nx + 1) * (ny + 1) * (nz + 1)}\n")
        for k in range(nz + 1):
            z = thickness * k / nz
            for j in range(ny + 1):
                y = j * dy
                for i in range(nx + 1):
                    x = i * dx
                    stream.write(f"{_node_id(i, j, k, nx, ny)} {x:.12g} {y:.12g} {z:.12g}\n")
        stream.write(f"$EndNodes\n$Elements\n{element_count}\n")
        for element, phase, nodes in _iter_voxel_elements(volume):
            stream.write(
                f"{element} 5 2 {phase} 1 " + " ".join(str(node) for node in nodes) + "\n"
            )
        stream.write("$EndElements\n")


def export_rve_bundle(
    x: np.ndarray,
    y: np.ndarray,
    labels: np.ndarray,
    output_zip: str | Path,
    *,
    thickness: float,
    nz: int = 1,
    length_unit: str = "unspecified",
    clustering_method: str = "unspecified",
    feature_set: str = "unspecified",
    input_source: str = "unspecified",
    input_interpolated_xy_positions: int = 0,
    input_interpolation_method: str = "none",
    input_interpolated_mask: np.ndarray | None = None,
) -> Path:
    """Write phase surfaces and FEM meshes with exactly one voxel layer in Z."""
    if isinstance(nz, (bool, np.bool_)) or not isinstance(nz, (int, np.integer)) or nz != 1:
        raise ValueError(
            "RVE export supports one Z layer only; the 2D map contains no through-thickness data."
        )
    if not np.isfinite(thickness) or thickness <= 0:
        raise ValueError("Extrusion thickness must be finite and positive.")
    if (
        isinstance(input_interpolated_xy_positions, (bool, np.bool_))
        or not isinstance(input_interpolated_xy_positions, (int, np.integer))
        or input_interpolated_xy_positions < 0
    ):
        raise ValueError("The interpolated input-position count must be a nonnegative integer.")

    (
        phase_map,
        label_interpolated,
        x_axis,
        y_axis,
        dx,
        dy,
    ) = _build_phase_map(x, y, labels)
    input_interpolated = np.zeros(phase_map.shape, dtype=bool)
    if input_interpolated_mask is not None:
        input_mask = np.asarray(input_interpolated_mask).reshape(-1)
        if input_mask.size != np.asarray(x).size:
            raise ValueError("The input interpolation mask must match the coordinate arrays.")
        if not np.issubdtype(input_mask.dtype, np.bool_) and not np.isin(input_mask, [0, 1]).all():
            raise ValueError("The input interpolation mask must contain only boolean values.")
        x_values = np.asarray(x, dtype=float).reshape(-1)
        y_values = np.asarray(y, dtype=float).reshape(-1)
        ix = np.searchsorted(x_axis, x_values)
        iy = np.searchsorted(y_axis, y_values)
        input_interpolated[ix, iy] = input_mask.astype(bool)
        mask_count = int(np.count_nonzero(input_interpolated))
        if input_interpolated_xy_positions not in (0, mask_count):
            raise ValueError("The input interpolation count does not match its mask.")
        input_interpolated_xy_positions = mask_count
    phases = np.unique(phase_map)
    phases = phases[phases > 0]
    cell_count = int(phase_map.size) * int(nz)
    if cell_count > 1_000_000:
        raise ValueError("The requested RVE exceeds the 1-million voxel export limit.")

    output_path = Path(output_zip)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    x_edges = np.arange(phase_map.shape[0] + 1, dtype=float) * dx
    y_edges = np.arange(phase_map.shape[1] + 1, dtype=float) * dy
    z_edges = np.linspace(0.0, float(thickness), int(nz) + 1)

    with tempfile.TemporaryDirectory(prefix="tridimap_rve_") as temporary:
        directory = Path(temporary)
        volume = phase_map[:, :, None]
        _write_phase_stls(directory, volume, dx, dy, float(thickness), phases)
        _write_ansys_cdb(directory / "rve.cdb", volume, dx, dy, float(thickness))
        _write_abaqus_inp(
            directory / "rve_abaqus.inp", volume, dx, dy, float(thickness), phases
        )
        _write_gmsh_msh(
            directory / "rve_gmsh.msh", volume, dx, dy, float(thickness), phases
        )
        np.savez_compressed(
            directory / "rve_voxel_map.npz",
            labels=np.repeat(phase_map[:, :, None], int(nz), axis=2),
            label_interpolated=label_interpolated,
            input_interpolated=input_interpolated,
            x_edges=x_edges,
            y_edges=y_edges,
            z_edges=z_edges,
        )
        with (directory / "cluster_map.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow((
                "X", "Y", "Cluster", "LabelInterpolated", "InputInterpolated"
            ))
            for i, x_value in enumerate(x_axis):
                for j, y_value in enumerate(y_axis):
                    writer.writerow((
                        f"{x_value:.17g}",
                        f"{y_value:.17g}",
                        int(phase_map[i, j]),
                        int(label_interpolated[i, j]),
                        int(input_interpolated[i, j]),
                    ))

        metadata = {
            "format": "TriDiMap extruded voxel RVE",
            "length_unit": length_unit,
            "grid_shape_xy": list(phase_map.shape),
            "grid_shape_xyz": [int(phase_map.shape[0]), int(phase_map.shape[1]), int(nz)],
            "voxel_array_axes": ["X", "Y", "Z"],
            "voxel_spacing_xy": [dx, dy],
            "thickness_z": float(thickness),
            "rve_size_xyz": [float(phase_map.shape[0] * dx), float(phase_map.shape[1] * dy), float(thickness)],
            "source_xy_first_center": [float(x_axis[0]), float(y_axis[0])],
            "cluster_ids": [int(phase) for phase in phases],
            "unassigned_xy_positions": 0,
            "interpolated_xy_positions": int(np.count_nonzero(label_interpolated)),
            "label_interpolation_method": (
                "nearest assigned cluster in XY" if label_interpolated.any() else "not needed"
            ),
            "clustering_method": clustering_method,
            "feature_set": feature_set,
            "input_source": input_source,
            "input_interpolated_xy_positions": int(input_interpolated_xy_positions),
            "input_interpolation_method": input_interpolation_method,
            "mesh_coordinates": "Local RVE origin at the first pixel edge; units follow length_unit",
            "mesh_formats": {
                "rve.cdb": "ANSYS SOLID185; MAT IDs and PHASE<n> components identify clusters",
                "rve_abaqus.inp": "Abaqus C3D8; PHASE<n> element sets identify clusters",
                "rve_gmsh.msh": "Gmsh 2.2 hexahedra; PHASE_n physical groups identify clusters",
            },
            "analysis_setup": "Mesh exports do not include constitutive material properties, sections, loads or boundary conditions.",
            "stl": "One surface mesh per assigned cluster; coordinates are local to the RVE origin",
        }
        (directory / "metadata.json").write_text(
            json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
        )
        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(directory.iterdir()):
                archive.write(path, arcname=path.name)
    return output_path


def export_rve_volume(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
    labels: np.ndarray,
    output_zip: str | Path,
    *,
    length_unit: str,
    fill_unassigned: bool = False,
    clustering_method: str = "unspecified",
    feature_set: str = "unspecified",
    input_source: str = "unspecified",
) -> Path:
    """Export a regular XYZ label volume using voxel-centre coordinate axes.

    All axes must be increasing, uniform and expressed in the same length unit.
    Labels must have shape (len(x), len(y), len(z)). Missing labels (0/NaN)
    are rejected unless nearest-assigned filling is explicitly requested.
    The source volume and fill mask are retained; phase IDs are never reordered.
    """
    axes = [np.asarray(axis, dtype=float) for axis in (x, y, z)]
    for axis, name in zip(axes, ("X", "Y", "Z")):
        if axis.ndim != 1 or not np.isfinite(axis).all():
            raise ValueError(f"{name} must be a finite 1D voxel-centre axis.")
    spacing = [_uniform_spacing(axis, name) for axis, name in zip(axes, ("X", "Y", "Z"))]
    source = np.asarray(labels, dtype=float)
    if source.shape != tuple(len(axis) for axis in axes):
        raise ValueError("Labels must have shape (len(x), len(y), len(z)).")
    if source.size > 1_000_000:
        raise ValueError("The requested RVE exceeds the 1-million voxel export limit.")
    finite = np.isfinite(source)
    if (
        np.isinf(source).any()
        or np.any(source[finite] < 0)
        or np.any(source[finite] != np.floor(source[finite]))
        or np.any(source[finite] >= float(2**63))
    ):
        raise ValueError("Cluster labels must be nonnegative int64 integers or NaN.")
    if not isinstance(fill_unassigned, (bool, np.bool_)):
        raise ValueError("fill_unassigned must be boolean.")
    if not isinstance(length_unit, str) or not length_unit.strip() or length_unit == "unspecified":
        raise ValueError("An explicit common XYZ length_unit is required.")
    volume = np.where(finite, source, 0).astype(np.int64)
    missing = volume == 0
    if missing.all():
        raise ValueError("The phase volume has no assigned clusters to export.")
    if missing.any():
        if not fill_unassigned:
            raise ValueError("Unassigned voxels require explicit fill_unassigned=True or a complete volume.")
        nearest = distance_transform_edt(
            missing, sampling=spacing, return_distances=False, return_indices=True
        )
        volume[missing] = volume[tuple(nearest[:, missing])]
    phases = np.unique(volume)
    nx, ny, nz = volume.shape
    dx, dy, dz = spacing
    thickness = nz * dz
    edges = [np.arange(size + 1, dtype=float) * step
             for size, step in zip(volume.shape, spacing)]
    output_path = Path(output_zip)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tridimap_rve_") as temporary:
        directory = Path(temporary)
        _write_phase_stls(directory, volume, dx, dy, thickness, phases)
        _write_ansys_cdb(directory / "rve.cdb", volume, dx, dy, thickness)
        _write_abaqus_inp(directory / "rve_abaqus.inp", volume, dx, dy, thickness, phases)
        _write_gmsh_msh(directory / "rve_gmsh.msh", volume, dx, dy, thickness, phases)
        np.savez_compressed(
            directory / "rve_voxel_map.npz", labels=volume,
            source_labels=source, label_interpolated=missing,
            x_centers=axes[0], y_centers=axes[1], z_centers=axes[2],
            x_edges=edges[0], y_edges=edges[1], z_edges=edges[2],
        )
        with (directory / "cluster_volume.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("X", "Y", "Z", "Cluster", "LabelInterpolated"))
            for i, j, k in np.ndindex(volume.shape):
                writer.writerow((
                    *(f"{axes[d][index]:.17g}" for d, index in enumerate((i, j, k))),
                    int(volume[i, j, k]), int(missing[i, j, k]),
                ))
        metadata = {
            "format": "TriDiMap volumetric voxel RVE",
            "length_unit": length_unit,
            "grid_shape_xyz": [nx, ny, nz],
            "voxel_array_axes": ["X", "Y", "Z"],
            "voxel_spacing_xyz": spacing,
            "rve_size_xyz": [size * step for size, step in zip(volume.shape, spacing)],
            "source_xyz_first_center": [float(axis[0]) for axis in axes],
            "source_xyz_first_edge": [float(axis[0] - step / 2) for axis, step in zip(axes, spacing)],
            "cluster_ids": [int(phase) for phase in phases],
            "interpolated_voxels": int(np.count_nonzero(missing)),
            "label_interpolation_method": (
                "nearest assigned cluster in physical XYZ" if missing.any() else "not needed"
            ),
            "clustering_method": clustering_method,
            "feature_set": feature_set,
            "input_source": input_source,
            "mesh_coordinates": "Local origin at first voxel edge; units follow length_unit",
            "mesh_formats": {
                "rve.cdb": "ANSYS SOLID185; MAT IDs and PHASE<n> components identify clusters",
                "rve_abaqus.inp": "Abaqus C3D8; PHASE<n> element sets identify clusters",
                "rve_gmsh.msh": "Gmsh 2.2 hexahedra; PHASE_n physical groups identify clusters",
            },
            "analysis_setup": "Mesh only: supply constitutive properties, sections and boundary conditions.",
            "interpretation": "Depth-resolved indentation responses are not a validated 3D microstructure.",
        }
        (directory / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(directory.iterdir()):
                archive.write(path, arcname=path.name)
    return output_path


def _read_cluster_csv(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x, y, labels = [], [], []
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"X", "Y", "Cluster"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("Input CSV must have X, Y and Cluster columns.")
        for row in reader:
            try:
                x.append(float(row["X"]))
                y.append(float(row["Y"]))
                labels.append(float(row["Cluster"]))
            except (TypeError, ValueError) as error:
                raise ValueError("Input CSV contains a nonnumeric X, Y or Cluster value.") from error
    return np.asarray(x), np.asarray(y), np.asarray(labels)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="CSV with X,Y,Cluster columns")
    parser.add_argument("--output", required=True, type=Path, help="Output ZIP package")
    parser.add_argument("--thickness", required=True, type=float, help="RVE thickness in the map's length unit")
    parser.add_argument("--nz", type=int, choices=[1], default=1, help="One voxel layer through thickness")
    parser.add_argument("--unit", default="unspecified", help="Length unit used by the map")
    parser.add_argument("--method", default="unspecified", help="Clustering method")
    parser.add_argument("--features", default="unspecified", help="Clustering feature selection")
    parser.add_argument("--input-source", default="unspecified", help="Source map description")
    parser.add_argument(
        "--input-interpolated-positions",
        type=int,
        default=0,
        help="Number of input measurements spatially interpolated before clustering",
    )
    parser.add_argument(
        "--input-interpolation-method",
        default="none",
        help="Method used to interpolate input measurements before clustering",
    )
    args = parser.parse_args()
    try:
        x, y, labels = _read_cluster_csv(args.input)
        export_rve_bundle(
            x,
            y,
            labels,
            args.output,
            thickness=args.thickness,
            nz=args.nz,
            length_unit=args.unit,
            clustering_method=args.method,
            feature_set=args.features,
            input_source=args.input_source,
            input_interpolated_xy_positions=args.input_interpolated_positions,
            input_interpolation_method=args.input_interpolation_method,
        )
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
