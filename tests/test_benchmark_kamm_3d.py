import unittest
from types import SimpleNamespace
from unittest.mock import patch

from mpl_toolkits.mplot3d import Axes3D
import numpy as np

from benchmark_kamm_3d import normalized_property_distance, physical_ball_kamm
from example_kamm_3d_figures import save_rve
from tridimap_ml import kamm_maps


class KammBenchmarkTests(unittest.TestCase):
    def test_physical_ball_uses_micrometre_spacing_not_index_shell(self):
        modulus = np.full((5, 5, 5), 10.0)
        hardness = np.ones_like(modulus)
        modulus[2, 2, 2] = 20.0
        physical = physical_ball_kamm(
            modulus, hardness, spacing_um=(2.0, 2.0, 1.0), radius_um=1.0
        )
        physical_two = physical_ball_kamm(
            modulus, hardness, spacing_um=(2.0, 2.0, 1.0), radius_um=2.0
        )
        index_shell = kamm_maps(modulus, hardness, order=1)["KAMM"]
        self.assertAlmostEqual(physical[2, 2, 2], 20 / 3)
        self.assertAlmostEqual(physical_two[2, 2, 2], 80 / 9)
        self.assertAlmostEqual(index_shell[2, 2, 2], 60 / 7)

    def test_normalized_distance_is_zero_on_constant_fields(self):
        modulus = np.full((3, 3, 3), 100.0)
        hardness = np.full_like(modulus, 5.0)
        descriptor = normalized_property_distance(modulus, hardness)
        np.testing.assert_array_equal(descriptor, np.zeros_like(modulus))

    def test_comparison_figure_labels_the_selected_order(self):
        axes = np.array([0.5, 1.5])
        labels = np.ones((2, 2, 2), dtype=int)
        result = SimpleNamespace(labels=labels)
        titles = []
        original_set_title = Axes3D.set_title

        def capture_title(axis, title, *args, **kwargs):
            titles.append(title)
            return original_set_title(axis, title, *args, **kwargs)

        with patch.object(Axes3D, "set_title", capture_title):
            with patch("example_kamm_3d_figures._save") as save:
                save_rve(None, axes, axes, axes, labels == 2, result, result, 2)
                import matplotlib.pyplot as plt
                plt.close(save.call_args.args[0])
        self.assertIn("E,H,KAMM, order 2\nquarter cutaway", titles)


if __name__ == "__main__":
    unittest.main()
