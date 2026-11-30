AFM-based nanomechanical mapping
================================

Atomic force microscopy (AFM) can measure local mechanical response as well as
surface topography. In nanomechanical mapping, force curves or dynamic
measurements are acquired at locations across a surface, then interpreted to
produce spatial maps of quantities such as modulus, indentation, adhesion or
viscoelastic response.

AFM is complementary to grid nanoindentation: its small probe contact can
resolve finer surface features, while the result depends strongly on probe
geometry, contact conditions and the model used to interpret the measurement.
The map is therefore a collection of model-derived measurements, not a direct
image of an intrinsic material constant.

Measurement and interpretation
------------------------------

Common approaches include force-volume measurements, in which a force curve is
recorded at each pixel, and dynamic or multifrequency methods, which infer
mechanical response from cantilever amplitude, phase or resonance. Force curves
can provide indentation and adhesion information; oscillatory measurements can
also be used to estimate storage and loss moduli or other viscoelastic
quantities.

For a spherical or paraboloidal probe, a Hertz-type elastic contact model is
often used:

.. math::

   F = \frac{4}{3} E^* \sqrt{R}\,\delta^{3/2}

where :math:`F` is force, :math:`R` is the probe radius, :math:`\delta` is
indentation and :math:`E^*` is the reduced modulus. Conical probes require a
different relation, such as a Sneddon model. The appropriate model depends on
probe shape, sample properties and measurement conditions; the reported
modulus should be interpreted with those assumptions in mind.

Quantitative maps require careful calibration of cantilever spring constant,
deflection sensitivity, probe geometry and displacement. Also consider
adhesion, surface roughness and slope, viscoelasticity, tip wear, and finite
sample thickness. For a thin or soft layer on a stiffer substrate, the
substrate can contribute to the measured response and make the apparent
modulus too high. Pixel spacing alone does not determine mechanical spatial
resolution: the contact area and indentation depth matter as well.

Using AFM results with TriDiMap
-------------------------------

TriDiMap is most useful after AFM instrument software or a separate analysis
step has converted the measurements into a manageable table of per-location
mechanical values. It does **not** import or fit raw AFM force curves, process
proprietary AFM files, or determine the contact point and contact-mechanics
model for you.

A practical workflow is:

#. Acquire topography and nanomechanical measurements over the same region.
#. Calibrate the probe and fit the curves or dynamic response using a model
   appropriate to the experiment.
#. Export the fitted value(s) at each location, together with coordinates,
   units and any quality flags. Keep the original curves and acquisition
   metadata separately.
#. Remove or flag measurements with failed contact, unstable fits or other
   known artefacts. Do not replace a missing property with a fabricated value.
#. Load a modest regular grid or supported XY point dataset into TriDiMap and
   inspect the map alongside its raw values and topography.
#. Use the available mapping and statistical tools, then compare any inferred
   populations with the underlying microstructure and measurement conditions.

TriDiMap's established workflows focus on modulus and hardness. For a
rectangular grid, its mapping GUI can plot supported spreadsheet layouts;
AFM-specific exports may need to be reshaped or the data importer adapted.
For irregularly positioned measurements, the **Irregular XY** import option
accepts a spreadsheet or CSV with these columns, in this order:

.. code-block:: text

   X (um), Y (um), Modulus (GPa), Hardness (GPa)

The third-column heading may instead be ``Reduced modulus (GPa)``. Coordinates
must be in micrometres, properties in GPa, and each XY pair must be unique.
Use numeric ``NaN`` for a missing property. The importer requires at least one
finite measurement in each property column. If an AFM export contains only a
modulus, adhesion, storage modulus or another non-hardness channel, adapt the
importer or analysis for that quantity; do not put it in the hardness column
or invent a hardness value. The [examples page](examples.html) describes other
supported data formats.

Once compatible data are loaded, TriDiMap can help visualize spatial
variation, inspect per-phase or overall statistics, compare modulus and
hardness where both are available, and explore candidate populations using
its mapping and analysis workflows. These analyses do not validate the AFM
calibration or establish that a statistical cluster is a physical phase.

Dataset size and limits
-----------------------

The size of the **exported property map** is the relevant consideration, not
the number of samples in the original force curves. A modest grid on the
order of the toolbox's usual examples (for instance, 25 by 25 locations) is a
reasonable starting point for map-based analysis. This is an example, not a
fixed size limit: there is no single point-count threshold that applies to
every TriDiMap operation or computer.

Large AFM maps can be slow to load, render or analyze, particularly when each
location has many depth or frequency samples. Start from fitted scalar
properties rather than the full force-curve stack; crop or reduce the dataset
only when justified by the analysis, and retain the original data. Interpolate
or smooth only for visualization or a clearly defined analysis purpose, since
these operations do not add independent measurements.

One specific limit applies to dense ISOMAP-assisted clustering: TriDiMap
limits this operation to 2,000 valid measurements. This is not a general
limit on map import, plotting or other clustering methods. See the
[KAMM and clustering guide](kamm.html) for details.

Depth-resolved AFM measurements can be scientifically useful, but TriDiMap's
existing tomography import expects indentation slice data. Converting AFM
force-curve or frequency stacks into that workflow is not a direct import;
it requires a compatible data-preparation or importer step.

References
----------

* Garcia, R. & Tejedor, J.R., `Advances in nanomechanical property mapping by
  atomic force microscopy <https://doi.org/10.1039/D5NA00702J>`_, *Nanoscale
  Advances* 7 (2025), 6286-6307.
* Coq Germanicus, R. et al., `Quantitative mapping of high modulus materials
  at the nanoscale: comparative study between atomic force microscopy and
  nanoindentation <https://doi.org/10.1111/jmi.12935>`_, *Journal of
  Microscopy* 280 (2020), 51-62.
* Garcia, R., `Nanomechanical mapping of soft materials with the atomic force
  microscope: methods, theory and applications
  <https://doi.org/10.1039/D0CS00318B>`_, *Chemical Society Reviews* 49
  (2020), 5850-5884.
* Schillers, H. et al., `Standardized nanomechanical atomic force microscopy
  procedure (SNAP) for measuring soft and biological samples
  <https://doi.org/10.1038/s41598-017-05383-0>`_, *Scientific Reports* 7
  (2017), 5117.
