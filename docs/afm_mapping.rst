AFM-based nanomechanical mapping
================================

Atomic force microscopy (AFM) can measure local mechanical response as well as
surface topography. In nanomechanical mapping, force curves or dynamic
measurements are acquired at locations across a surface, then interpreted to
produce spatial maps of quantities such as modulus, indentation, adhesion or
viscoelastic response.

For a broader introduction to mechanical maps and their applications, see
:doc:`Mechanical property maps <mechanical_maps>`.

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

Force curves and adhesion
~~~~~~~~~~~~~~~~~~~~~~~~~

A force-distance (or force-piezo displacement) curve records cantilever force
as the probe approaches and retracts from the surface. The approach branch
shows the repulsive contact response. On retraction, an attractive interaction
can pull the tip below the zero-force baseline before it detaches. Adhesion
force is commonly reported as the magnitude of this pull-off force relative
to the baseline. This is not the same quantity as work of adhesion, which
depends on the interaction energy over the separation path.

.. figure:: ./_pictures/afm_force_curve.png
   :alt: Schematic force curve showing approach, repulsive contact, retraction, and pull-off adhesion.
   :scale: 75 %
   :align: center

   *Schematic force curve. The plotted shape and displacement direction are
   illustrative; conventions and curve shape vary with instrument, sample,
   probe and acquisition settings.*

Adhesion can affect both the measured pull-off force and the contact mechanics
used to fit the loading branch. Hertz assumes no adhesion; DMT and JKR include
adhesive interactions under different contact conditions. Select the model
based on the material, probe and loading conditions rather than treating the
model choice as a software preference. Baseline choice and the pull-off
algorithm also influence the reported adhesion value. See the
`AZoNano force-curve AFM overview
<https://www.azonano.com/article.aspx?ArticleID=4749>`_ for discussion of
force-curve methods and calibration.

Modulus and hardness
~~~~~~~~~~~~~~~~~~~~

Elastic modulus describes resistance to elastic deformation; hardness describes
resistance to permanent indentation. They are related material properties but
are not interchangeable. A contact model fitted to the elastic part of an AFM
curve can estimate modulus, but that result alone does not provide hardness.

An indentation hardness estimate is based on peak normal load divided by the
projected contact area at that load:

.. math::

   H = \frac{F_{\mathrm{max}}}{A_{\mathrm{c}}}

Here :math:`F_{\mathrm{max}}` is the maximum applied load and
:math:`A_{\mathrm{c}}` is the contact area. For AFM, estimating that area
requires a calibrated tip shape or area function and a reliable contact depth
or indentation estimate. Indentation is inferred from relative tip-sample
motion after accounting for cantilever deflection and the contact point; it
is not simply the commanded piezo travel. The estimate is most meaningful
when plastic deformation is significant and the contact-area assumptions are
appropriate. On soft, mostly elastic or strongly adhesive samples, calling a
force-curve fit result "hardness" without validating the deformation regime
and contact area can be misleading. Keep the model, calibration and units with
the exported values.

PeakForce QNM
~~~~~~~~~~~~~

PeakForce QNM is a Bruker implementation built on PeakForce Tapping. During
raster imaging, the Z piezo applies repeated low-force approach/retract cycles;
the peak interaction force is controlled, and the force response at each
location is analyzed during acquisition. Depending on the instrument and
analysis settings, the resulting channels can include topography, deformation,
adhesion, energy dissipation and a model-derived modulus such as DMT modulus.
This provides force-curve-based mechanical contrast while scanning, rather
than requiring a separate slow force-volume curve at every location. The
`Bruker PeakForce QNM application note
<https://www.bruker.com/en/products-and-solutions/microscopes/materials-afm/resource-library/an-128-quantitative-mechanical-property-mapping-at-the-nanoscale-with-peakforce-qnm.html>`_
describes the force-curve channels and calibration approach.

The reported DMT modulus is model-dependent, not a direct hardness
measurement. Some systems can estimate hardness from deformation and contact
area, but this requires suitable tip geometry and calibration, and is most
defensible when plastic deformation dominates. Check the PeakForce QNM
calibration and model assumptions for the particular probe, sample and
instrument; manufacturer-calculated channels should not be assumed to be
directly comparable across settings or instruments. TriDiMap does not perform
PeakForce QNM force-curve analysis: export validated scalar maps from the AFM
software first.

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
or invent a hardness value. The `examples page <examples.html>`_ describes other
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
`KAMM and clustering guide <kamm.html>`_ for details.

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
* `Improved Accuracy for Nanomechanical Measurements with Force-Curve-Based
  AFM Techniques <https://www.azonano.com/article.aspx?ArticleID=4749>`_,
  AZoNano, 15 March 2018.
* Bruker, `Application Note #128: Quantitative Mechanical Property Mapping at
  the Nanoscale with PeakForce QNM
  <https://www.bruker.com/en/products-and-solutions/microscopes/materials-afm/resource-library/an-128-quantitative-mechanical-property-mapping-at-the-nanoscale-with-peakforce-qnm.html>`_.
