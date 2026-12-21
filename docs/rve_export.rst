2D RVE: extrusion of clustered maps
=====================================

TriDiMap can export a clustered regular indentation map as a single-layer 3D
representative volume element (RVE). This is a general mesh-export step, not a
KAMM-specific feature: the selected clustering features can be H/E alone,
KAMM-assisted, or another supported combination. The resulting cluster IDs
define the voxel materials; they are statistical assignments and should not be
treated as validated physical phases without independent interpretation.

This chapter covers **2D-derived RVEs**, even though the mesh is 3D and the
GUI button is named **Export 3D RVE**. For depth-varying labels from an
aligned tomography stack rather than a single extruded map, see
:doc:`tomography` and :doc:`rve_3d`.

Workflow
--------

1. Load a regular indentation map with hardness and modulus in GPa.
2. Select **E vs H**, then **ML-assisted clustering**. Choose the clustering
   algorithm, features and phase count, and inspect the resulting cluster map.
3. Select **Export 3D RVE** and enter the extrusion thickness in the active
   TriDiMap length unit.
4. Inspect the exported bundle and the source cluster labels before using the
   mesh in a downstream solver.

Export requirements and contents
--------------------------------

The export uses the current clustering result and requires at least two
regularly spaced positions along both map axes. The ZIP bundle contains:

* One STL surface per assigned cluster.
* ANSYS CDB, Abaqus/CalculiX ``.inp`` and Gmsh 2.2 ``.msh`` hexahedral meshes.
* The voxel-label array, source cluster map, interpolation mask, CSV data and
  metadata.

Cluster IDs are preserved as ANSYS material/component IDs, Abaqus element sets
and Gmsh physical groups. The CDB includes a ``PHASE<n>`` component for each
cluster. The Abaqus/CalculiX deck contains C3D8 elements and phase element
sets; the Gmsh file uses tagged hexahedra. Mesh coordinates are local to the
RVE origin, and the package records the units.

The source map contains no measured through-thickness structure, so the export
uses one Z element layer. Its thickness is an extrusion assumption, not
measured sample thickness. Unassigned (zero or NaN) labels are filled with
the nearest assigned cluster in the map plane to avoid holes; those locations
are recorded in the bundle. This is not a representation of physical
porosity. Export is limited to one million voxels per bundle.

These are mesh exports, not complete analysis inputs. Add constitutive
materials/sections and solver boundary conditions as needed, and review
interpolated inputs and cluster assignments before simulation. Python with
NumPy and SciPy must be available to MATLAB; set
``TRIDIMAP_PYTHON_EXECUTABLE`` if ``python`` is not on PATH.

Example downstream use: composite homogenization
------------------------------------------------

One possible use is to take the exported mesh into a homogenization workflow,
for example in Ansys Material Designer, to estimate effective mechanical
properties of a composite microstructure. Assign physically justified
constitutive properties to each cluster/phase in the downstream tool, prepare
the user-defined RVE, and run its homogenization analysis. The cluster IDs in
the TriDiMap export only identify regions; they do not supply material
properties. In particular, do not treat indentation hardness and modulus
alone as a complete constitutive model. The resulting effective properties
depend on the phase properties, assigned geometry, and homogenization
assumptions and boundary conditions.

See the Ansys
`User Defined RVE tutorial <https://ansyshelp.ansys.com/public/Views/Secured/corp/v251/en/acp_md/acp_md_user_def_rve_tutorial.html>`_
for an example Material Designer workflow. TriDiMap's single-layer extrusion
is a 2D map extended through an assumed thickness, not a measured 3D
microstructure; assess whether this approximation is representative for the
composite and property of interest before using its homogenized results.

Ni-SiC worked example
---------------------

The example uses the repository's
`MTS_example1_25x25.xls dataset <https://github.com/DavidMercier/TriDiMap/blob/master/data_indentation/MTS_example1_25x25.xls>`_
and the reproducible
`RVE example script <https://github.com/DavidMercier/TriDiMap/blob/master/python/example_rve_ni_sic.py>`_.
The script interpolates 15 non-numeric E/H measurements, then clusters the
25-by-25 GPa map into two illustrative groups using K-means with H, E and
KAMM. It exports a 50-by-50-by-2 µm RVE, with one Z layer and the assumed
2 µm in-plane spacing. These groups are not validated Ni and SiC phase
identities.

.. figure:: ./_pictures/ni_sic_rve_example.png
   :width: 100%
   :align: center

   *Ni-SiC example: mechanical cluster map (left) and its complete, single-layer voxel RVE (right). The 15 invalid E/H measurements were spatially interpolated before clustering.*

The generated mesh bundle can be
:download:`downloaded here <_downloads/ni_sic_3d_rve.zip>`. Recreate the
figure and bundle from the repository root with::

    python -m pip install -r python/requirements.txt
    python python/example_rve_ni_sic.py
