import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np

from example_rve_tomography import main as tomography_main
from rve_exporter import export_rve_bundle, export_rve_volume, main
from tridimap_ml import cluster_map


class RveExporterTests(unittest.TestCase):
    def test_volume_meshes_preserve_depth_phases_geometry_and_interfaces(self):
        labels = np.empty((2, 3, 2), dtype=int)
        labels[:, :, 0] = 2
        labels[:, :, 1] = 7
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "volume.zip"
            export_rve_volume(
                [10, 12], [20, 23, 26], [.1, .35], labels, output,
                length_unit="um", input_source="aligned indentation depth slices",
            )
            with zipfile.ZipFile(output) as archive:
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(metadata["grid_shape_xyz"], [2, 3, 2])
                np.testing.assert_allclose(metadata["rve_size_xyz"], [4, 9, .5])
                self.assertEqual(metadata["cluster_ids"], [2, 7])
                self.assertEqual(metadata["voxel_array_axes"], ["X", "Y", "Z"])
                with np.load(io.BytesIO(archive.read("rve_voxel_map.npz"))) as voxels:
                    np.testing.assert_array_equal(voxels["labels"], labels)
                    np.testing.assert_array_equal(voxels["source_labels"], labels)
                    np.testing.assert_allclose(voxels["z_edges"], [0, .25, .5])
                    self.assertFalse(voxels["label_interpolated"].any())
                rows = list(csv.DictReader(io.StringIO(archive.read("cluster_volume.csv").decode())))
                self.assertEqual(len(rows), 12)
                self.assertEqual([int(row["Cluster"]) for row in rows], labels.ravel().tolist())
                msh = archive.read("rve_gmsh.msh").decode()
                nodes_text = msh.split("$Nodes\n")[1].split("$EndNodes")[0].splitlines()
                nodes = {int(row.split()[0]): np.array(row.split()[1:], dtype=float)
                         for row in nodes_text[1:]}
                self.assertEqual(len(nodes), 36)
                elements = msh.split("$Elements\n")[1].split("$EndElements")[0].splitlines()
                self.assertEqual(elements[0], "12")
                for index, row in enumerate(elements[1:]):
                    values = list(map(int, row.split()))
                    self.assertEqual(values[3], 2 if index < 6 else 7)
                    corners = [nodes[node] for node in values[5:]]
                    jacobian = np.stack((corners[1] - corners[0], corners[3] - corners[0],
                                         corners[4] - corners[0]))
                    self.assertAlmostEqual(np.linalg.det(jacobian), 1.5)
                cdb = archive.read("rve.cdb").decode()
                self.assertIn("EBLOCK,8,185,12,12", cdb)
                cdb_elements = cdb.split("(1I9,1I9,1I9,1I9,8I9)\n")[1].split("E,\n")[0].splitlines()
                self.assertEqual(
                    [int(row.split()[1]) for row in cdb_elements], [2] * 6 + [7] * 6
                )
                inp = archive.read("rve_abaqus.inp").decode()
                self.assertIn("*ELSET, ELSET=PHASE2\n1, 2, 3, 4, 5, 6\n", inp)
                self.assertIn("*ELSET, ELSET=PHASE7\n7, 8, 9, 10, 11, 12\n", inp)
                for phase, z_bounds in ((2, (0, .25)), (7, (.25, .5))):
                    stl = archive.read(f"rve_phase_{phase}.stl").decode()
                    self.assertEqual(stl.count("facet normal"), 44)
                    heights = [float(line.split()[-1]) for line in stl.splitlines()
                               if line.strip().startswith("vertex")]
                    np.testing.assert_allclose([min(heights), max(heights)], z_bounds)
                    self.assertIn("facet normal 0 0 1", stl)
                    self.assertIn("facet normal 0 0 -1", stl)

    def test_volume_holes_require_opt_in_and_use_physical_distance(self):
        labels = np.full((2, 2, 2), 2.)
        labels[0, 0, 0] = np.nan
        labels[0, 0, 1] = 7
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "volume.zip"
            args = ([0, 2], [0, 3], [.1, .2], labels, output)
            with self.assertRaisesRegex(ValueError, "fill_unassigned"):
                export_rve_volume(*args, length_unit="um")
            self.assertFalse(output.exists())
            export_rve_volume(*args, length_unit="um", fill_unassigned=True)
            self.assertTrue(np.isnan(labels[0, 0, 0]))
            with zipfile.ZipFile(output) as archive:
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(metadata["interpolated_voxels"], 1)
                with np.load(io.BytesIO(archive.read("rve_voxel_map.npz"))) as voxels:
                    self.assertEqual(voxels["labels"][0, 0, 0], 7)
                    self.assertTrue(np.isnan(voxels["source_labels"][0, 0, 0]))
                    self.assertEqual(voxels["label_interpolated"].sum(), 1)

    def test_volume_rejects_bad_axes_labels_and_units(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "volume.zip"
            cases = (
                ([0, 1], [0, 1], [0, .1, .3], np.ones((2, 2, 3)), "um", "uniformly"),
                ([0, 1], [0, 1], [0], np.ones((2, 2, 1)), "um", "at least two"),
                ([0, 1], [0, 1], [.2, .1], np.ones((2, 2, 2)), "um", "uniformly"),
                ([0, 1], [0, 1], [0, np.nan], np.ones((2, 2, 2)), "um", "finite 1D"),
                ([0, 1], [0, 1], [0, 1], np.ones((2, 3, 2)), "um", "shape"),
                ([0, 1], [0, 1], [0, 1], np.full((2, 2, 2), -1), "um", "nonnegative"),
                ([0, 1], [0, 1], [0, 1], np.full((2, 2, 2), 1.5), "um", "integers"),
                ([0, 1], [0, 1], [0, 1], np.full((2, 2, 2), np.inf), "um", "integers"),
                ([0, 1], [0, 1], [0, 1], np.zeros((2, 2, 2)), "um", "no assigned"),
                ([0, 1], [0, 1], [0, 1], np.ones((2, 2, 2)), "", "length_unit"),
            )
            for x, y, z, labels, unit, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    export_rve_volume(x, y, z, labels, output, length_unit=unit)
            with self.assertRaisesRegex(ValueError, "1-million"):
                export_rve_volume(
                    np.arange(101), np.arange(101), np.arange(101),
                    np.ones((101, 101, 101)), output, length_unit="um",
                )
            self.assertFalse(output.exists())

    def test_tomography_cli_clusters_aligned_npz_without_swapping_xy(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_path = Path(temporary) / "tomography.npz"
            output = Path(temporary) / "volume.zip"
            h = np.ones((2, 3, 2))
            h[:, :, 1] = 5
            np.savez(input_path, E=20*h, H=h, x=[10, 12, 14], y=[20, 23], z=[.1, .2])
            with patch.object(sys, "argv", [
                "example_rve_tomography.py", "--input", str(input_path),
                "--output", str(output), "--unit", "um", "--feature-set", "all",
            ]):
                self.assertEqual(tomography_main(), 0)
            with zipfile.ZipFile(output) as archive:
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(
                    metadata["feature_set"],
                    "H,E,H/E,H^3/E^2,KAMM,KAEM,KAPM,KAMM_RATIO,KAMM_NORMPROD; 3D shell 1",
                )
                with np.load(io.BytesIO(archive.read("rve_voxel_map.npz"))) as voxels:
                    expected = cluster_map(20*h, h, n_clusters=2, feature_set="all").labels
                    np.testing.assert_array_equal(voxels["labels"], expected.transpose(1, 0, 2))
                    np.testing.assert_array_equal(voxels["x_centers"], [10, 12, 14])
                    np.testing.assert_array_equal(voxels["y_centers"], [20, 23])

    def test_exports_extruded_labels_stls_and_material_tagged_cdb(self):
        x = np.repeat([10.0, 12.0], 2)
        y = np.tile([20.0, 23.0], 2)
        labels = np.array([1, 0, 2, 2])
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rve.zip"
            export_rve_bundle(
                x, y, labels, output, thickness=4,
                length_unit="um", clustering_method="kmeans",
                feature_set="H,E,KAMM", input_source="raw",
            )
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertEqual(
                    names,
                    {
                        "cluster_map.csv", "metadata.json", "rve.cdb",
                        "rve_abaqus.inp", "rve_gmsh.msh",
                        "rve_phase_1.stl", "rve_phase_2.stl", "rve_voxel_map.npz",
                    },
                )
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(metadata["grid_shape_xyz"], [2, 2, 1])
                self.assertEqual(metadata["rve_size_xyz"], [4.0, 6.0, 4.0])
                self.assertEqual(metadata["cluster_ids"], [1, 2])
                self.assertEqual(metadata["interpolated_xy_positions"], 1)
                self.assertEqual(metadata["unassigned_xy_positions"], 0)
                self.assertEqual(
                    metadata["label_interpolation_method"],
                    "nearest assigned cluster in XY",
                )
                self.assertIn("Abaqus C3D8", metadata["mesh_formats"]["rve_abaqus.inp"])
                self.assertIn("Gmsh 2.2", metadata["mesh_formats"]["rve_gmsh.msh"])

                with tempfile.TemporaryDirectory() as extracted:
                    archive.extract("rve_voxel_map.npz", extracted)
                    with np.load(Path(extracted) / "rve_voxel_map.npz") as voxel_map:
                        np.testing.assert_array_equal(
                            voxel_map["labels"],
                            np.array([[[1], [2]], [[2], [2]]]),
                        )
                        np.testing.assert_array_equal(
                            voxel_map["label_interpolated"],
                            np.array([[False, True], [False, False]]),
                        )

                cdb = archive.read("rve.cdb").decode("ascii")
                self.assertIn("EBLOCK,8,185,4,4", cdb)
                self.assertIn("CM,PHASE1,ELEM", cdb)
                self.assertIn("CM,PHASE2,ELEM", cdb)
                abaqus = archive.read("rve_abaqus.inp").decode("ascii")
                self.assertIn("*ELEMENT, TYPE=C3D8", abaqus)
                self.assertIn("*ELSET, ELSET=PHASE1", abaqus)
                self.assertIn("*ELSET, ELSET=PHASE2", abaqus)
                gmsh = archive.read("rve_gmsh.msh").decode("ascii")
                self.assertIn('$PhysicalNames\n2\n3 1 "PHASE_1"', gmsh)
                self.assertIn("$Elements\n4\n", gmsh)
                self.assertIn(" 5 2 1 1 ", gmsh)
                stl = archive.read("rve_phase_1.stl").decode("ascii")
                self.assertIn("solid phase_1", stl)
                self.assertIn("facet normal", stl)
                normals = {
                    tuple(float(value) for value in line.split()[-3:])
                    for line in stl.splitlines()
                    if line.strip().startswith("facet normal")
                }
                self.assertEqual(normals, {
                    (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0),
                    (0.0, -1.0, 0.0), (0.0, 1.0, 0.0),
                    (0.0, 0.0, -1.0), (0.0, 0.0, 1.0),
                })

    def test_csv_export_rows_preserve_cluster_assignments(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rve.zip"
            export_rve_bundle(
                [0, 0, 1, 1], [0, 1, 0, 1], [1, 2, 2, 1],
                output, thickness=1,
                input_interpolated_mask=[False, True, False, False],
            )
            with zipfile.ZipFile(output) as archive:
                with archive.open("cluster_map.csv") as stream:
                    rows = list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8")))
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(metadata["input_interpolated_xy_positions"], 1)
            self.assertEqual([int(row["Cluster"]) for row in rows], [1, 2, 2, 1])
            self.assertTrue(all(row["LabelInterpolated"] == "0" for row in rows))
            self.assertEqual(
                [row["InputInterpolated"] for row in rows], ["0", "1", "0", "0"]
            )

    def test_nan_cluster_label_is_interpolated_and_recorded(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rve.zip"
            export_rve_bundle(
                [0, 0, 1, 1], [0, 1, 0, 1], [1, np.nan, 2, 2],
                output, thickness=1,
            )
            with zipfile.ZipFile(output) as archive:
                metadata = json.loads(archive.read("metadata.json"))
                self.assertEqual(metadata["interpolated_xy_positions"], 1)
                with tempfile.TemporaryDirectory() as extracted:
                    archive.extract("rve_voxel_map.npz", extracted)
                    with np.load(Path(extracted) / "rve_voxel_map.npz") as voxel_map:
                        self.assertTrue(np.isfinite(voxel_map["labels"]).all())
                        self.assertFalse(np.any(voxel_map["labels"] == 0))

    def test_command_line_exports_matlab_style_cluster_csv(self):
        with tempfile.TemporaryDirectory() as temporary:
            input_path = Path(temporary) / "map.csv"
            output_path = Path(temporary) / "rve.zip"
            input_path.write_text(
                "X,Y,Cluster\n0,0,1\n0,1,1\n1,0,2\n1,1,2\n",
                encoding="ascii",
            )
            arguments = [
                "rve_exporter.py", "--input", str(input_path), "--output",
                str(output_path), "--thickness", "3", "--nz", "1",
                "--unit", "um", "--method", "K-means", "--features", "H,E",
            ]
            with patch.object(sys, "argv", arguments):
                self.assertEqual(main(), 0)
            self.assertTrue(output_path.is_file())

    def test_rejects_nonuniform_incomplete_and_invalid_grids(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "rve.zip"
            cases = (
                (
                    [0, 0, 0, 1, 1, 1], [0, 1, 3, 0, 1, 3],
                    [1, 1, 2, 1, 2, 2], 1, "uniformly spaced",
                ),
                ([0, 0, 1], [0, 1, 0], [1, 1, 2], 1, "complete rectangular raster"),
                ([0, 0, 1, 1], [0, 0, 0, 1], [1, 1, 2, 2], 1, "duplicate"),
                ([0, 0, 1, 1], [0, 1, 0, 1], [1, -1, 2, 2], 1, "nonnegative"),
                ([0, 0, 1, 1], [0, 1, 0, 1], [1, 1, 2, 2], 0, "positive"),
            )
            for x, y, labels, thickness, message in cases:
                with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                    export_rve_bundle(
                        x, y, labels, output, thickness=thickness,
                    )
            with self.assertRaisesRegex(ValueError, "one Z layer"):
                export_rve_bundle(
                    [0, 0, 1, 1], [0, 1, 0, 1], [1, 1, 2, 2],
                    output, thickness=1, nz=2,
                )


if __name__ == "__main__":
    unittest.main()
