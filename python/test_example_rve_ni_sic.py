import unittest

import numpy as np

from example_rve_ni_sic import interpolate_missing_properties


class NiSiCInterpolationTests(unittest.TestCase):
    def test_interpolates_missing_properties_without_changing_measurements(self):
        x_axis = np.array([0.0, 1.0, 2.0])
        y_axis = np.array([0.0, 1.0, 2.0])
        modulus = 10 + np.add.outer(x_axis, y_axis)
        hardness = 2 * modulus
        missing = np.array([[True, False, False], [False, True, False], [False, False, False]])
        modulus[missing] = np.nan
        hardness[missing] = np.nan
        measured_modulus = modulus.copy()
        measured_hardness = hardness.copy()

        filled_modulus, filled_hardness, interpolated = interpolate_missing_properties(
            x_axis, y_axis, modulus, hardness
        )

        self.assertEqual(np.count_nonzero(interpolated), 2)
        np.testing.assert_array_equal(interpolated, missing)
        self.assertTrue(np.isfinite(filled_modulus).all())
        self.assertTrue(np.isfinite(filled_hardness).all())
        self.assertAlmostEqual(filled_modulus[1, 1], 12.0)
        np.testing.assert_array_equal(
            filled_modulus[~missing], measured_modulus[~missing]
        )
        np.testing.assert_array_equal(
            filled_hardness[~missing], measured_hardness[~missing]
        )


if __name__ == "__main__":
    unittest.main()
