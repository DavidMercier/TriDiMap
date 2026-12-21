import unittest

import numpy as np

from example_kamm_3d_figures import synthetic_particle_volume
from tridimap_ml import DESCRIPTORS, cluster_map


class SyntheticTomographyTests(unittest.TestCase):
    def test_synthetic_volume_is_reproducible_spatial_and_compatible_with_all_features(self):
        x, y, z, e, h, particles = synthetic_particle_volume()
        repeated = synthetic_particle_volume()
        for first, second in zip((x, y, z, e, h, particles), repeated):
            np.testing.assert_array_equal(first, second)
        self.assertEqual(e.shape, (y.size, x.size, z.size))
        self.assertTrue(np.all(e > 0) and np.all(h > 0))
        self.assertTrue(particles.any() and (~particles).any())
        self.assertTrue(np.any(particles[:, :, 1:] != particles[:, :, :-1]))
        for order in (1, 2):
            result = cluster_map(e, h, n_clusters=2, feature_set="all", order=order)
            self.assertEqual(result.labels.shape, particles.shape)
            self.assertEqual(result.features.shape, (e.size, 9))
            self.assertTrue(result.valid.all())
            for name in DESCRIPTORS:
                self.assertEqual(result.descriptors[name].shape, e.shape)
                self.assertTrue(np.isfinite(result.descriptors[name]).all())
            self.assertLess(h[result.labels == 1].mean(), h[result.labels == 2].mean())


if __name__ == "__main__":
    unittest.main()
