3D KAMM and volumetric RVE from tomography
============================================

Unlike the :doc:`2D RVE extrusion <rve_export>`, this workflow retains
depth-varying mechanical clusters from an aligned :doc:`tomography` stack.
The Python API and MATLAB numerical routines support 3D KAMM and joint
clustering. Volumetric mesh export is a standalone Python API; the MATLAB
GUI still exports only a single-layer extrusion of its 2D clustering result.

Input conventions
-----------------

* Supply co-located E and H arrays in **GPa**. For the Python example below,
  their shape is **(Y, X, Z)**, extending the Python raster row/column
  convention with depth as the last axis.
* Supply increasing 1D ``x``, ``y`` and ``z`` voxel-centre coordinate axes,
  with at least two positions per axis. Z is the common indentation-depth
  grid, not AFM surface height. Confirm spatial ordering/registration before
  stacking; acquisition order is not a spatial axis.
* All three coordinate axes must use **the same length unit**. For example,
  convert depths in nm to micrometres when XY is in micrometres.
* Export requires uniform spacing per axis, but spacing may differ between
  X, Y and Z. Nonuniform depths are rejected; any deliberate resampling
  must be performed and documented upstream.

Voxel spacing, measurement interaction volume and KAMM neighbourhood size
are distinct. A 1-micrometre depth interval does not imply that indentation
resolves an isolated 1-micrometre layer: contact and substrate effects may
mix responses over a larger volume. Report measurement resolution separately
from the grid spacing and selected shell.

3D KAMM and joint clustering
----------------------------

``kamm_maps(E, H, order=1)`` accepts either 2D or 3D arrays. Its five
:doc:`descriptor formulas <kamm>` are unchanged. In a volume the Manhattan
shell has six possible neighbours for order 1, or 18 for order 2; order 2
does not include the inner shell. The centre contributes a zero mismatch
and participates in the denominator. Boundaries and invalid/nonpositive
E-H pairs reduce the neighbour count; invalid centres retain NaN.

.. figure:: _pictures/kamm_2d_3d_neighbourhoods.png
   :width: 100%
   :align: center
   :alt: Reference pixels and voxels, and exact first and second Manhattan shells in 2D and 3D.

   *Exact shells, not cumulative balls: 4/8 neighbours in 2D and 6/18
   neighbours in 3D, plus the reference centre. The blue centre is included
   in the denominator even though its self-difference is zero.*

These are grid-index shells, not physical-distance kernels. In particular,
closely spaced CSM depths do not have the same physical separation as the
usual lateral indentation spacing. No distance weighting or change in
measurement resolution is implied.
For a complete interior 3D shell, including the centre makes KAMM ``6/7``
of the neighbour-only mean for order 1 and ``18/19`` for order 2. Boundaries
and missing measurements change these factors. A valid centre with no valid
shell neighbours has zero mismatch under this convention; this does not
establish a homogeneous neighbourhood. A coverage indicator can distinguish
these cases: ``(valid shell neighbours) / 6`` for order 1, or ``/ 18`` for
order 2. Coverage is undefined for an invalid centre and is not included in
the current clustering features.

Five volumetric descriptors
~~~~~~~~~~~~~~~~~~~~~~~~~~~

All five descriptors are implemented for volumes in both Python
``kamm_maps`` and MATLAB ``TriDiMap_kamm``. Let :math:`D_i^{(r)}` contain the
valid centre :math:`i` and all positive finite E/H voxels on the exact
Manhattan shell of order :math:`r`. Define

.. math::

   \langle f_{ij}\rangle_i =
   \frac{1}{|D_i^{(r)}|}\sum_{j\in D_i^{(r)}} f_{ij},
   \qquad
   \Delta E_{ij}=E_i-E_j,\quad \Delta H_{ij}=H_i-H_j.

.. list-table:: Descriptor definitions in a 3D neighbourhood
   :header-rows: 1
   :widths: 23 54 23

   * - Feature
     - Definition
     - Units
   * - ``KAMM``
     - :math:`\langle |E_iH_i-E_jH_j|\rangle_i`
     - GPa squared
   * - ``KAEM``
     - :math:`\langle |\Delta E_{ij}|\rangle_i`
     - GPa
   * - ``KAPM``
     - :math:`\langle |\Delta H_{ij}|\rangle_i`
     - GPa
   * - ``KAMM_RATIO``
     - :math:`\langle |\Delta E_{ij}/(\Delta H_{ij}+10^{-6})|\rangle_i`
     - Dimensionless
   * - ``KAMM_NORMPROD``
     - :math:`\langle (\Delta E_{ij}/\sigma_E)(\Delta H_{ij}/\sigma_H)\rangle_i`
     - Signed, dimensionless

The ratio regularizer is in GPa; this descriptor is **not** a difference
between E/H ratios. A denominator near zero can create a large or nonfinite
feature. Nonfinite selected feature vectors are excluded from clustering.
For NORMPROD, population standard deviations are evaluated over all valid
E/H voxels in the volume, each floored at ``1e-12`` GPa. Unlike the other
four descriptors, NORMPROD can be negative and is not an absolute mismatch.

``feature_set="kamm"`` fits H,E,KAMM. To include **all five** descriptors
together with H, E, H/E and H cubed / E squared, select
``feature_set="all"`` (nine standardized features). MATLAB's equivalent
is feature mode 4. Every result contains all five descriptor arrays
regardless of which feature set was selected for clustering.

Python numerical use
~~~~~~~~~~~~~~~~~~~~

From a Python session with the repository's ``python`` directory on the
import path::

    import numpy as np
    from tridimap_ml import cluster_map
    from rve_exporter import export_rve_volume

    with np.load("tomography.npz", allow_pickle=False) as data:
        E, H = data["E"], data["H"]  # (Y, X, Z), GPa
        x, y, z = data["x"], data["y"], data["z"]  # common length unit

    result = cluster_map(
        E, H, n_clusters=3, feature_set="kamm",
        method="kmeans", order=1,
    )
    export_rve_volume(
        x, y, z, result.labels.transpose(1, 0, 2), "tomography_rve.zip",
        length_unit="um", clustering_method="kmeans",
        feature_set="H,E,KAMM; 3D shell 1", input_source="tomography.npz",
    )

For all nine features, use
``cluster_map(E, H, n_clusters=3, feature_set="all", order=1)``.

The clustering model and feature scaler are fitted **once across all valid
voxels**, not independently for each depth. Labels 1..K are ordered by
increasing global mean hardness; zero means unassigned, not a phase or pore.
``result.descriptors`` and ``result.labels`` keep the input shape.
K-means, GMM and ISOMAP + K-means accept volumes; the existing 2000-sample
ISOMAP limit still applies to the whole volume.

The exporter explicitly uses **(X, Y, Z)** labels, so the transpose above is
required for the example's (Y, X, Z) convention. Numerical KAMM/clustering
also work directly on MATLAB-style (X, Y, Z) arrays; in that case do not
transpose the resulting labels for export.

MATLAB numerical use
--------------------

With the toolbox on the MATLAB path, use aligned X-by-Y-by-depth arrays::

    maps = TriDiMap_kamm(E_xyz, H_xyz, 1);
    result = TriDiMap_mlCluster(E_xyz, H_xyz, 2, 1, 1, 3);
    labels_xyz = result.labels;

Here feature mode 2 selects H,E,KAMM, method 1 selects base-MATLAB K-means,
the next argument is shell order and the final argument is phase count.
Use ``TriDiMap_mlCluster(E_xyz, H_xyz, 4, 1, 1, 3)`` to include all five
volumetric descriptors alongside the four mechanical features.
The existing numerical GMM, ISOMAP and SOM choices remain available.
This does not change GUI depth rendering, slice preparation or GUI export.
Prepare both E/H channels at identical depths rather than reusing the
renderer cache for the currently selected property.

Volumetric bundle and missing data
------------------------------------

``export_rve_volume(x, y, z, labels_xyz, output, length_unit=...)`` writes:

* Per-phase STL surfaces, including interfaces between different depth labels.
* Shared-node hexahedral meshes: ANSYS SOLID185 CDB, Abaqus/CalculiX C3D8
  INP and Gmsh 2.2 MSH. Phase IDs are retained as material IDs, element sets
  or physical groups.
* ``rve_voxel_map.npz`` with exported labels, original source labels,
  label-interpolation mask, source centre axes and local voxel-edge axes.
* ``cluster_volume.csv`` with source XYZ centres, exported cluster IDs and
  label-interpolation flags, and ``metadata.json`` with units, spacing,
  dimensions, source origin and workflow provenance.

Coordinates in the mesh start at the first voxel edge, at local (0,0,0).
Each source centre has a half-spacing margin on each side, so N depth
centres produce N voxels and thickness ``N * dz``, not ``(N-1) * dz``.
The source first edge is recorded for mapping local coordinates back to
the source frame. No phase interfaces are smoothed. Export is limited to
one million voxels.

By default, **zero/NaN labels cause an error**, preventing unreviewed
fabrication of depth structure. Set ``fill_unassigned=True`` only after
review to fill them with the nearest assigned cluster using physical XYZ
distances. The original source labels and fill mask remain in the bundle.
Filling labels does not fill the measured E/H arrays, and the bundle cannot
recover interpolation already performed upstream.

These are meshes, not ready-to-run simulations. Supply constitutive
properties, sections, loads and boundary conditions in the solver.
Indentation-depth slices measure interacting, depth-dependent contact
responses, not isolated material voxels. A statistical cluster volume is
neither a validated phase reconstruction nor automatically a representative
volume for homogenization.

Runnable example
----------------

From the repository root, after installing ``python/requirements.txt``::

    python python/example_rve_tomography.py --unit um --output tomography_rve.zip

This generates a small **synthetic**, aligned depth stack with depth-varying
phase boundaries, fits H,E,KAMM jointly, and exports all mesh formats. It is
an illustration, not an experimental reconstruction or validation.

For real data, save ``E``, ``H`` with shape (Y,X,Z) and ``x``, ``y``, ``z``
in an NPZ file, then run::

    python python/example_rve_tomography.py --input tomography.npz --unit um --clusters 3 --order 2 --output tomography_rve.zip

The script does not read raw CSM workbooks or the existing MATLAB curve
cache directly. Both property channels must already have been sampled and
aligned at the same depths. Use ``--fill-unassigned`` only for intentional,
recorded nearest-cluster filling; ``--method gmm`` selects GMM.
Add ``--feature-set all`` to cluster with all five volumetric descriptors
and four mechanical features. ``--feature-set eh``, ``kamm`` (default)
and ``mechanical`` expose the other existing feature groups.

Illustrated synthetic volumetric-map example
--------------------------------------------

The following figures share one reproducible **24-by-24-by-16** synthetic
volume in (Y,X,Z) array order. Voxel centres are ``x,y = 1, 3, ..., 47``
and ``z = 0.5, 1.5, ..., 15.5`` micrometres. The cell-edge extent is
48-by-48-by-16 micrometres; the centre-to-centre span is 46-by-46-by-15.
Fifteen seeded spheres define a nominal binary particle geometry. The E/H
fields have diffuse interfaces, independent Gaussian perturbations and depth
trends. They are **not an indentation forward model or a reconstruction
from measured tomography**. Spheres can overlap or intersect the boundary.

The generator applies ``scipy.ndimage.gaussian_filter`` to the binary mask
with ``sigma=(0.55, 0.55, 1.1)`` voxels in (Y,X,Z) order,
``mode="reflect"`` and ``truncate=4.0``. This corresponds to a 1.1-micrometre
standard deviation in each physical direction, not a model of instrument
resolution. Physical depth ``z`` is measured in micrometres from the first
cell edge. The depth coefficients are 0.015 GPa per micrometre for H and
0.2 GPa per micrometre for E. Base noise standard deviations are 0.10 GPa
for H and 2 GPa for E; the benchmark scales both by the noise factor.
The overview compares the nominal geometry, E/H baseline and E/H/KAMM
clustering. Other descriptors are displayed, not added to that fit.

.. figure:: _pictures/tomography_particle_rve.png
   :width: 100%
   :align: center
   :alt: Nominal synthetic spheres beside E,H and E,H,KAMM cluster cutaways.

   *Left: nominal sphere geometry. Centre: E/H baseline. Right: E/H/KAMM
   clustering. The cluster panels use the same standardization and
   two-cluster K-means settings; quarter-volume cutaways are rendering
   choices. The sphere mask is a synthetic comparison target, not a
   measured phase map or proof of phase identity.*

.. figure:: _pictures/tomography_mechanical_slices.png
   :width: 100%
   :align: center
   :alt: Hardness and modulus maps at three common depths in the synthetic volume.

   *Co-located hardness and modulus at depths 4.5, 8.5 and 12.5 micrometres.
   Each property uses the same color limits at all depths.*

.. figure:: _pictures/tomography_kamm_descriptors.png
   :width: 100%
   :align: center
   :alt: All five volumetric KAMM-family descriptors at the same three depth slices.

   *All five descriptors, computed with the full 3D order-1 neighbourhood,
   not as independent 2D slice calculations. Each row shares a
   whole-volume color scale across depths. Upper limits saturate at the
   99th percentile (absolute values for NORMPROD); the ratio uses a log
   color scale between its 1st and 99th percentiles. Colorbar extensions
   mark saturation. Stored descriptor values are unchanged.*

.. figure:: _pictures/tomography_kamm_scatter_matrix.png
   :width: 100%
   :align: center
   :alt: Pairwise scatter plots of H, E and all five 3D descriptors, colored by statistical cluster.

   *Pairwise feature relationships for 1,500 reproducibly selected voxels,
   colored by joint H,E,KAMM cluster. Diagonals show within-cluster
   probability densities, not phase fractions. Only the ratio axis is
   transformed to log10(1 + KAMM_RATIO) to make its long tail readable;
   this display transform is not used for clustering.*

Regenerate all five documentation figures from the repository root::

    python python/example_kamm_3d_figures.py

Use ``--output-directory <folder>`` to write elsewhere, or ``--order 2``
to illustrate exact order-2 volumetric descriptors. The particle geometry,
noise and scatter sample use fixed seeds. The script reuses the numerical
KAMM/clustering implementation and does not alter its descriptor formulas.

Replicated synthetic benchmark
------------------------------

The comparison uses identical valid voxels, two-cluster K-means,
per-volume standardization and random state. It compares E/H with exact
KAMM shells 1 and 2, a normalized E/H distance on shell 1, and an
unweighted 2-micrometre physical-ball mismatch. The physical ball has eight
neighbours versus six for a complete order-1 shell, changing both geometry
and count; it is not the TriDiMap index-shell descriptor. For the normalized
comparator each contribution is
:math:`\sqrt{((E_i-E_j)/s_E)^2+((H_i-H_j)/s_H)^2}`, where the scales are
population standard deviations over the volume's valid E/H measurements.
Both comparator averages include the zero self-difference in the denominator.

Adjusted Rand index (ARI) and particle Dice are evaluated against the
synthetic sphere mask, not experimental phase truth. The table shows
mean and sample standard deviation over five paired seeds at noise scale 1:

.. list-table:: High-contrast synthetic comparison
   :header-rows: 1
   :widths: 42 29 29

   * - Features / local descriptor
     - ARI (mean +/- SD)
     - Particle Dice (mean +/- SD)
   * - E, H baseline
     - 0.9793 +/- 0.0047
     - 0.9883 +/- 0.0028
   * - E, H, KAMM exact shell 1
     - 0.8370 +/- 0.0119
     - 0.9096 +/- 0.0088
   * - E, H, KAMM exact shell 2
     - 0.8680 +/- 0.0083
     - 0.9267 +/- 0.0057
   * - E, H, normalized E/H distance, shell 1
     - 0.8095 +/- 0.0146
     - 0.8947 +/- 0.0106
   * - E, H, KAMM in 2-micrometre physical ball
     - 0.8302 +/- 0.0105
     - 0.9060 +/- 0.0078

For this high-contrast generator, the baseline has higher mean ARI and Dice
than the augmented feature sets at each tested noise scale (0.5, 1 and 2).
This does not establish general performance: the two properties depend on
the same filtered mask and favour the baseline. Complete per-volume scores
and software versions are available in
:download:`kamm_3d_benchmark.csv <_downloads/kamm_3d_benchmark.csv>`.

Run the benchmark and its focused tests from the repository root::

    python python/benchmark_kamm_3d.py
    python -m unittest discover -s python -p "test_benchmark_kamm_3d.py"

Run Python regressions with
``python -m unittest discover -s python -p "test_*.py"``. MATLAB
``test_kamm`` includes volumetric shells and depth-clustering checks.
