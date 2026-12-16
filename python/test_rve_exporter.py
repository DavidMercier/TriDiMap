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

from rve_exporter import export_rve_bundle, main


class RveExporterTests(unittest.TestCase):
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
