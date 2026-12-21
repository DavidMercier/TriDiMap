Nanoindentation tomography
============================

.. include:: includes.rst

For an introduction to mechanical-property maps, including cross-sectional
gradients and depth-resolved information, see
:doc:`Mechanical property maps <mechanical_maps>`.

3D / 4D map
-------------

The instrumented indentation technique usually provides contact stiffness, indenter displacement, and applied load as functions of position (horizontal and vertical),
within the tested material volume when using dynamic mode (i.e., continuous stiffness measurement or CSM). Such experiments can provide precise and accurate mechanical-property gradients [#Tromas_2012]_ or tomograms [#Coy_2016]_ (i.e., volumetric information). Each indentation depth corresponds to a mechanical-property map (i.e., a slice).

By stacking the maps or slices, it is possible to generate a 3D representation of the indentation experiment. An example of a 3D map is available in the literature [#Wu_2021]_. Such maps are sometimes described as 4D maps [#Coy_2016]_, with the first and second dimensions representing indentation position,
the third dimension representing indentation depth, and the fourth dimension representing the mechanical-property value.

Indentation depth versus AFM surface height
-------------------------------------------

The meaning of the vertical coordinate is different in a nanoindentation
tomogram and an AFM topography map, even if both datasets can be described
using coordinates and mechanical properties:

* **Nanoindentation depth slices:** at each indentation position
  :math:`(x, y)`, CSM can provide modulus :math:`E` and hardness :math:`H`
  as functions of indentation depth :math:`h`. Selecting a common depth
  produces a conceptual table :math:`(x, y, h = \mathrm{constant}, E, H)`.
  Repeating this selection at several depths gives a stack of property maps.
  Maps from separate tests at different depths can also be compared, although
  they are not necessarily measurements along the same indentation curves.
  The depth is displacement into the sample relative to the local contact
  surface, not a measured surface height.
* **AFM topography and property channels:** a raster scan gives a surface
  height :math:`z(x, y)`, which generally varies between pixels. An AFM
  nanomechanical mode such as PeakForce QNM can also provide co-located,
  model-derived property channels, giving a conceptual table
  :math:`(x, y, z(x, y), E, \ldots)`. The available channels depend on the
  instrument and analysis. In particular, a modulus from a contact-model fit
  is not automatically a hardness measurement; include :math:`H` only when
  it has been independently and appropriately determined.

These are descriptions of the data, not supported file formats. A stack of
indentation slices is rendered at different depths, whereas AFM topography
can be displayed as a height surface colored by a property, or as separate
2D height and property maps. An indentation slice is a depth-dependent
contact response, not a direct measurement of an isolated material point at
that depth. Likewise, a single AFM topography map is not a stack of subsurface
property slices.

The co-located AFM channels can still be useful for other visualizations and
clustering, for example to compare height, modulus and adhesion or to examine
whether mechanical contrast follows topography. Account for units, scaling,
measurement artefacts and the physical meaning of each feature before
clustering; a cluster is not necessarily a material phase. Topography can
also be analyzed for surface roughness with `Gwyddion
<https://gwyddion.net/>`_, using appropriate leveling, filtering and units.
Roughness is calculated from surface height, not indentation depth.

See the `AFM-based nanomechanical mapping guide <afm_mapping.html>`_ for
measurement limitations and TriDiMap's supported import formats. In
particular, the existing tomography importer expects indentation slice data;
AFM height and property channels are not directly interchangeable with that
workflow.

Rendering indentation tomograms
-------------------------------

Some options are available for the graphical rendering of the tomographic visualization.
For example, it is possible to modify the "Z axis ratio" value, to increase or decrease the vertical over the horizontal scale ratio.
The higher this ratio, the lower the vertical expansion. Another option is transparency. You can
make the tomogram fully opaque (variable set to 1) or fully transparent (variable set to 0).

The |matlab| function used to generate 3D or 4D maps is: `slice.m <https://fr.mathworks.com/help/matlab/ref/slice.html>`_

..  warning::
    Rendering depth slices is not a 3D microstructure reconstruction. Slices
    sampled from the same indentation curves normally share the same XY
    positions. Independently acquired maps or serial sections must be
    registered before treating their pixels as volumetric neighbours.
    Indentation direction, contact detection and the sampled interaction
    volume also affect the interpretation of depth.

.. only:: html

    .. figure:: ./_pictures/gif_4Dmap/25x25pixels_25slices.gif
        :scale: 60 %
        :align: center
        
        *4D mapping of sample hardness obtained from indentation tests (25x25 pixels x25 slices)*
   
.. only:: latex

    .. figure:: ./_pictures/gif_4Dmap/MTS_example1_25x25.xls_3DSlice.mat_01.png
        :scale: 100 %
        :align: center
        
        *4D mapping of sample hardness obtained from indentation tests (25x25 pixels x25 slices)*

.. note::
    To generate a 4D map, you must load the raw *.xls files the first time. The imported data is saved as a *.mat file in the same folder, so next time you can load only this *.mat file to reduce loading time.

For spreadsheets with sheets named ``Test 001``, ``Test 002``, and so on,
curves are imported in test-number order, matching the results table rather
than the worksheet order. Numbered tests must be consecutive and match the
map's grid dimensions. A test missing the selected end segment keeps its grid
position as a missing value and generates a warning; the subsequent map
cleaning step may fill missing pixels. Re-import the workbook to regenerate
an older cached MAT file if its curves are in worksheet order.

Example of a .mat file: `MTS_example1_25x25.xls_3DSlice.mat <https://github.com/DavidMercier/TriDiMap/blob/master/data_indentation/MTS_example1_25x25.xls_3DSlice.mat>`_

From depth slices to 3D KAMM and RVE export
---------------------------------------------

The numerical workflow in :doc:`rve_3d` accepts co-located modulus and
hardness stacks sampled on common XY positions and common increasing
depths. It computes KAMM across both lateral and depth neighbours, fits one
clustering model to all valid voxels, and exports phase labels that can
vary with depth. This is separate from the existing GUI slice renderer
and its single-property, potentially cleaned ``slice_data_mat`` array.
Do not substitute that one array for both E and H.

Prepare both property channels in GPa on the same aligned grid; convert
indentation depths (often nm) and XY coordinates to a common length unit.
The voxel exporter requires uniform spacing along each axis and does not
silently resample nonuniform depths. Missing measurements remain unassigned
during KAMM/clustering. Review them before explicitly requesting label
filling at export.

The result is a mesh of depth-resolved mechanical response clusters, not
proof that each voxel is an isolated material point or that the volume is
statistically representative. CSM interaction volumes overlap, and
indentation size effects, substrate effects and depth-dependent contact
area can also produce apparent gradients.

Other 3D view
-------------

Using the TriDiMap toolbox and 'Powerpoint',
the following figure can be obtained by doing a combination of surface and in-depth indentation maps.

    .. figure:: ./_pictures/cs_map.png
        :scale: 100 %
        :align: center
        
        *View of a combination of surface and in-depth indentation maps*
		
References
-------------
.. [#Tromas_2012] `Tromas C. et al., "Hardness and elastic modulus gradients in plasma-nitrided 316L polycrystalline stainless steel investigated by nanoindentation tomography" (2012). <https://doi.org/10.1016/j.actamat.2011.12.012>`_
.. [#Coy_2016] `Coy E. et al., "Topographic reconstruction and mechanical analysis of atomic layer deposited Al2O3/TiO2 nanolaminates by nanoindentation" (2016). <https://doi.org/10.1016/j.matdes.2016.09.030>`_
.. [#Wu_2021] `Wu Y. et al., "Understanding the effect of extractives on the mechanical properties of the waterborne coating on wood surface by nanoindentation 3D mapping" (2021). <https://doi.org/10.1007/s10853-020-05347-2>`_

