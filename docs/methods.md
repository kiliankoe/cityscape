# Methods

This document compares the ways to turn the data from [data-sources.md](data-sources.md) into printable tiles, and describes the recommended pipeline and the test that backs it.

A printable tile is a *closed solid*: a mesh without holes whose surface separates inside from outside everywhere. Slicers repair small defects, but a city tile with thousands of buildings needs meshes that are closed by construction.

## What the printer can resolve

At 1:7500 a 0.4 mm nozzle draws a line that covers 3 m of ground, and a layer of 0.12 mm covers 0.9 m of height. The 1 m grids and the LoD2 roofs are therefore already finer than the print. This decides the method: precision beyond 1 m is invisible, so the simplest method that keeps 1 m of detail wins.

## Options

### A. Browser tools and services

- [TerraPrinter](https://terraprinter.com/) is a free browser tool that was not tried here. According to its website it uses official 3D building models for Germany on areas up to about 4 km, accepts a local elevation GeoTIFF, makes tile grids with a shared scale and base, and writes 3MF with colors. Whether it includes Saxony's LoD2 and how it handles 48 tiles is not verified. It costs nothing to try on one tile as a reference.
- [microcitys.de](https://microcitys.de/3d-stadtmodell-selber-drucken/) sells print files made from German LoD2 and DGM1. A tile of 20 x 20 cm at 1:4500 costs 14.90 EUR, so a whole city is expensive, and there is no control over the result.

These tools give no control over bridges, water, tile joints or the choice of the city's better LoD2.

### B. Height grid with TouchTerrain

[TouchTerrain](https://github.com/ChHarding/TouchTerrain_for_CAGEO) turns a local GeoTIFF into tiled STL files with a base. It is configured by a JSON file and maintained. It knows nothing about buildings, so the roofs must be written into the grid first. That preparation is most of the work of option D, and TouchTerrain then only writes single-color STL. An open issue reports misaligned tiles.

### C. City4CFD

[City4CFD](https://github.com/tudelft3d/City4CFD) from TU Delft builds a closed terrain with buildings from point clouds and footprints, and can import existing building models. It is made for flow simulation. Its output is a simulation domain that would need stripping and a new base, seams between separately computed tiles are not guaranteed to match, and it is not packaged in nixpkgs. It was not tested here.

### D. Own pipeline on a height grid (recommended)

A script builds a height grid per tile:

1. Start with the DGM1.
2. Write the height of the LoD2 roof faces into every cell under a roof.
3. Write the DOM1 height into cells that belong to a bridge.
4. Write the DOM1 height into cells with vegetation. Optionally lower water.
5. Turn each tile of the grid into a closed solid with a flat underside.

The result is closed by construction, because a grid with one height per cell cannot have holes. Neighboring tiles match exactly, because the cells on their shared edge are computed from the same data with the same rules.

The drawbacks are small at this scale. Walls are ramps one cell wide instead of vertical, which is 0.13 mm at 1:7500. Overhangs and bridge arches cannot be represented, so bridges become solid walls. The meshes are large before simplification, see [tiling.md](tiling.md).

### E. Own pipeline with solids

Instead of a grid, the script unions the LoD2 solids with a terrain solid, using the library [manifold3d](https://github.com/elalish/manifold), whose boolean operations always return closed solids.

This gives exactly vertical walls and far fewer triangles. It requires every LoD2 solid to be closed. In the test, 3 to 6% of the solids in the old-town sheet were not, so a repair or fallback step is needed. Bridges and trees still need the grid.

The tutorial series at [technicalgis.com](https://www.technicalgis.com/tutorials/3d-printed-city-model-osm-lidar/) shows a mix of D and E for another city with the same libraries. It is the closest existing template, including [tile joints](https://www.technicalgis.com/tutorials/tile-large-3d-print-terrain/) and [multi-color output](https://www.technicalgis.com/tutorials/multi-colour-3d-print-terrain/).

### F. Manual work in Blender or QGIS

Blender add-ons import CityGML (the most current one is from [virtualcitySYSTEMS](https://github.com/virtualcitySYSTEMS/blender-citygml-importer-exporter)) and terrain (BlenderGIS). The QGIS plugin DEMto3D writes terrain STL with tiles. This is the route of the earlier attempt with `DEMtoPrint`. It handles terrain well, but merging 140,000 buildings into the terrain by hand for 48 tiles does not scale, and Blender's boolean operations give no guarantee of closed results.

### Comparison

A was judged from its website and C from its documentation. Neither was run.

| | A. TerraPrinter | B. TouchTerrain | C. City4CFD | D. Grid pipeline | E. Solid pipeline |
| --- | --- | --- | --- | --- | --- |
| Uses the city's LoD2 | No | Yes, after own preparation | Yes, after conversion | Yes | Yes |
| Closed solids | Claimed | Yes | Yes | Yes, by construction | Yes, after repairing 3 to 6% of buildings |
| Bridges | Probably not | With the grid preparation of D | No | Yes, from DOM1 | Only with the grid of D |
| Exact tile grid with matching seams | Claimed | Yes, one open issue | No | Yes | Yes |
| Separate bodies for colors | Yes | No | No | Yes | Yes |
| Code to write | None | Grid preparation | Glue and cleanup | Whole pipeline, small | Whole pipeline, larger |

## Recommendation

Build option D. Its code is small, it does not depend on the quality of single buildings, and bridges, water and trees are all changes to the same grid. A separate body for a building color can be derived from the grid as the part above the terrain. Option E remains a later refinement if the walls of D turn out too soft in print.

More ambitious alternatives exist. The tool [roofer](https://github.com/3DBAG/roofer) reconstructs roofs from laser scan points and footprints. It would only pay off if the city's LoD2 were poor, which it is not, and the state's point clouds are offline at the moment. Printing at 1:5000 with a 0.2 mm nozzle makes a line cover 1 m of ground instead of 3 m, at several times the print time. On 160 x 120 cm it shows 8 x 6 km, which is less than the built-up core.

## Test

A throwaway script tested option D and the precondition of option E on real data on 2026-11-23. It used the city's LoD2 sheet `410_5656` and the city's DGM1, for a tile of 1500 x 1500 m with its south-west corner at E 410500, N 5656200. At 1:7500 this is a 200 mm tile.

| Step | Result |
| --- | --- |
| Parse the 116 MB CityGML sheet with `lxml` | 1.7 s, 52,520 faces, 2,950 solids |
| Check the LoD2 solids | 2,762 of 2,950 (94%) closed and consistently oriented according to `trimesh`. `manifold3d` accepted 2,868 (97%). The test ignored the holes of 33 faces, which explains part of the failures. |
| Write roof faces into the grid | 3.5 s. Buildings cover 19.4% of the tile. |
| Turn the grid into a solid | Valid according to `manifold3d` and `trimesh`, 2.2 s |
| Size of the tile | 200 x 200 mm, 2 mm base, highest point 15.0 mm, volume 134 cm³ |

The whole run took about a minute, most of it for starting the environment. Simplification, joint features and file export were not part of it, so the time for 48 finished tiles is unknown.

Roofs were sampled at 0.5 m and reduced to 1 m by taking the highest value per cell. Averaging instead would lower ridges and eaves.

### LoD2 roofs compared with the surface model

![Neumarkt area, LoD2 on terrain left, DOM1 right](img/poc-lod2-vs-dom1-neumarkt.jpg)

The left half shows DGM1 with LoD2 roofs, the right half the DOM1, for the area around Neumarkt, Residenzschloss and Brühlsche Terrasse. The LoD2 model has clean roof planes and already contains the domes and towers. The DOM1 adds trees, ships on the Elbe and noise at the building edges. LoD2 is the better source for buildings.

![Marienbrücke, LoD2 on terrain left, DOM1 right](img/poc-lod2-vs-dom1-marienbruecke.jpg)

The same comparison at the Marienbrücke. The bridges exist only in the DOM1. The pipeline therefore takes DOM1 heights for bridge cells.

### Trees

![Neumarkt area: LoD2 on terrain, combined grid, DOM1](img/poc-lod2-combined-dom1-neumarkt.jpg)

The middle panel shows the combined grid that the pipeline aims for, between the two sources. It takes the DOM1 wherever the surface is more than 2 m above the terrain and the cell is neither a building nor water. The mask is cleaned with a 2 x 2 opening and the DOM1 is smoothed with a 3 x 3 median, which removes poles and single noisy cells. In the test tile 13.6% of the cells are vegetation and 19.4% are buildings.

The result keeps the clean LoD2 roofs and adds the trees along streets, in courtyards and in parks. The 2 m threshold drops cars. Ships disappear because water cells are excluded. What remains besides trees are other tall objects such as cranes, masts and market stalls.

Using the DOM1 alone would be the simplest pipeline of all. It is not recommended, because its building edges are noisy and tree crowns hang over roofs and streets. A print of the same tile from the combined grid and from the DOM1 alone would show whether that difference survives printing.

### Finding bridge cells

No open dataset gives bridge areas directly, see [data-sources.md](data-sources.md). A second test derived them from the grids: a cell is a bridge candidate if it lies inside the Elbe polygon (layer `L941`) and the DOM1 is more than 2 m above the DGM1. In the test tile this marked both decks of the Marienbrücke and the Augustusbrücke as connected areas of 3,500 to 4,300 cells. It also marked ships at the Terrassenufer as areas below 1,400 cells. Keeping only areas that separate two stretches of open water tells the two apart.

This covers bridges over water. Bridges over roads and rail lines are raised objects on land like trees, so the combined grid contains them anyway. A grid without trees needs to know where they are, and takes that from the bridge lines of OpenStreetMap.

## Pipeline

The pipeline is the package `cityscape`. It builds one tile at a time. The city's data is in EPSG:25833, so it is never resampled.

1. Read the DGM1 and DOM1 for the tile plus a margin of 300 m, and fill missing cells (values 0 and 3.4e38) from the nearest valid cell. The margin gives the filters their neighborhood and shows both sides of a bridge.
2. Read the roof faces of the LoD2 sheets that overlap this area and rasterize them. Each cell is sampled at four points and gets the highest roof height found. Holes in roof faces, such as courtyards, stay open.
3. Rasterize the water polygons (`L941`, `L147`) and add the Weißeritz. The city has the Weißeritz as a line only (`L146`). The terrain model is flat on water, so its area is the terrain within 25 m of the line that lies within 0.5 m of the heights of the line up to 5 m up and down the river, which carries the area across weirs, and is connected to it, without parts narrower than 3 m.
4. Combine: buildings take the higher of roof and terrain. Cells more than 2 m above the terrain outside buildings and water take the DOM1, after a 2 x 2 opening of the mask and a 3 x 3 median. Bridges over water take the DOM1 in the same way. Bridges over roads and rail lines are raised cells like trees and come from the DOM1 with them. Everything else is terrain.
5. Crop to the tile and convert to print millimeters. All tiles share the scale, a datum of 100 m and a base of 3 mm, so the Elbe lies about 3.4 mm above the underside.
6. Build the closed solids: top surface, four side walls, flat bottom. A tile with water becomes the land with a pocket of 1.2 mm and the water inlay that fills it, as two parts of one object. Water areas narrower than 3 m are treated as land, because they are too narrow to print.
7. Shrink the solids by 0.1 mm per side, merge triangles that deviate less than 0.01 mm from a common plane, check that they are valid, and write 3MF.

For a print in one color, `--one-color` writes a single body with open water lowered by 0.4 mm.

A raised area in the water counts as a bridge if it separates two regions of open water of at least 500 cells each. Ships touch only one region. Smaller regions count as part of the raised area around them, so that bridges close to each other are found, such as the two parallel bridges at the entrance of the Alberthafen. Tree crowns that enclose such a small region next to a bridge are kept with it. Bridges are taken as they stood during the flight in late 2024, which includes the two spans of the Carolabrücke that were still standing then.

With `--no-trees`, step 4 takes the DOM1 on land only within 10 m of a bridge line from OpenStreetMap. Trees, stalls and vehicles disappear, bridges stay. Lamp posts and trees right next to a bridge remain as small bumps. Paths, tracks and steps are left out, because footbridges in the woods are lower than 2 m and their surroundings would only add tree crowns. Razed bridges are left out as well.

The libraries are `rasterio` and `numpy` for the grids, `lxml` for the CityGML, `scipy` for the filters, and `manifold3d` for the solids. The 3MF files are written by the package itself, because the two bodies of a tile have to be parts of one object.

### Not implemented

- The print filter that removes buildings narrower than two nozzle lines. The slicer decides what it prints of them.
- Tile joints such as pin holes, and a label on the underside.
- A stepped or hollow underside for the thick hillside tiles.

## Not verified

- No tile has been sliced or printed yet.
- Whether slicers show the two bodies of a water tile as one object with two parts.
- The water inlay thins out to nothing along its rim, and some of its pieces touch along single edges. Slicers usually accept this, but it was not tried.
- TerraPrinter and City4CFD were not tried.
