# Tiling

This document covers the choice of scale and extent, how the area is cut into tiles, and how large the resulting meshes are.

## Scale and extent

The scale fixes how much ground fits on the wall and what remains visible. The earlier plan was 1:7500 with 200 mm tiles on a wall area of at most 160 x 120 cm.

| Scale | Ground per 200 mm tile | Ground on 160 x 120 cm | A 10 m wide house | 0.4 mm line covers |
| --- | --- | --- | --- | --- |
| 1:5000 | 1000 m | 8 x 6 km | 2.0 mm | 2 m |
| 1:7500 | 1500 m | 12 x 9 km | 1.3 mm | 3 m |
| 1:10000 | 2000 m | 16 x 12 km | 1.0 mm | 4 m |
| 1:19000 | 3800 m | 30 x 23 km | 0.5 mm | 7.6 m |

The municipality measures 27.1 x 22.6 km. It fits 160 x 120 cm only at about 1:19000, where single houses fall below the reliable print width and only blocks and large buildings remain. At 1:7500 the whole municipality would be 3.6 x 3.0 m.

The built-up core from Flügelwegbrücke to Blaues Wunder and from Altcoschütz to the Albertstadt barracks measures 11.3 x 8.8 km. The southern edge cuts through the district of Coschütz and Gittersee. The earlier bounding box for it was 13.66622, 51.01359 to 13.82612, 51.09123 in longitude and latitude, which is E 406440 to 417790 and N 5652000 to 5660800 in UTM33. The grid starts 500 m north of that southern edge, so that the old town and the Elbe at the Augustusbrücke share one tile.

## Recommended grid

Scale 1:7500, tiles of 200 mm, which is 1500 m of ground. The grid has 8 columns and 6 rows, 48 tiles, and measures 160 x 120 cm.

- South-west corner: E 406000, N 5652500
- North-east corner: E 418000, N 5661500
- Tile `x<column>y<row>`, with the column `x` from 0 to 7, west to east, and the row `y` from 0 to 5, south to north: E from `406000 + 1500 x`, N from `5652500 + 1500 y`

The grid follows the UTM coordinate lines for three reasons. The data needs no resampling. Tile edges fall on whole meters. The LoD2 sheets are 2 km squares on the same lines.

UTM grid north differs from true north by about 1° in Dresden, and the map scale of the projection is off by 0.03%. Neither is visible on the wall.

A 200 mm tile fits the common printers: Bambu printers have a 256 x 256 mm bed, the Prusa MK4 250 x 210 mm, which leaves 5 mm per side for a brim. Larger tiles do not divide 160 x 120 cm as well at this scale.

### Variants

- 7 rows extend the grid by 1.5 km, for 56 tiles on 160 x 140 cm. This matches the last entry of the old notes.
- Tiles that contain only forest or fields at the corners can be left out for an irregular outline, which also suits a mounting that floats in front of the wall.
- An outline that follows the city boundary is possible at 1:19000. The boundary is available as a line (layer `L2`).

## Heights

All tiles must share one height reference and one vertical scale. Otherwise neighbors do not meet at the seams.

The DGM1 within the recommended grid ranges from 101 m to 274 m. At 1:7500 without exaggeration this is 23 mm of relief. Lowest and highest terrain per tile in meters, north at the top:

```text
101-117  103-127  107-147  107-172  109-194  118-213  134-257  197-257
102-152  102-121  103-116  104-122  110-167  114-187  145-246  204-255
102-184  103-128  103-131  104-121  105-130  105-150  105-217  111-250
122-204  110-145  109-128  104-123  104-121  108-117  106-120  106-257
144-257  122-210  111-141  107-139  110-129  112-119  111-122  106-211
148-274  125-236  130-222  125-207  116-180  112-135  108-124  109-143
```

The Elbe valley is flat. The slopes rise in the south-west towards Coschütz and Gompitz and in the north-east at Loschwitz and Weißer Hirsch.

Consequences:

- With a shared flat back, the tiles in the south-west and north-east are solid blocks up to 25 mm thick, while valley tiles are 2 to 5 mm thick. Infill keeps the cost of thick tiles moderate. The alternative is a stepped or hollowed underside with spacers, which saves filament and adds design work.
- Vertical exaggeration is not needed. 23 mm of relief reads well on a wall, and buildings of 15 to 25 m are 2 to 3.3 mm tall. If exaggeration is used, it must apply to terrain and buildings alike, because roof slopes and sloping streets look wrong otherwise.
- The pipeline uses a datum of 100 m and a base of 3 mm. The lowest terrain of the grid (101 m) is then 3.1 mm above the underside, and a water inlay of 1.2 mm leaves about 2.2 mm below the Elbe. The thickest sample tile is 26.6 mm. Pin holes in the edges would need about 5 mm, see [printing.md](printing.md), so the base is open until the joints are decided.

## Seams

- Build every tile from the same rasters with the same rules, scale and datum. Two neighbors then share the same row of height values along their common edge.
- The cell centers of the city's grids lie on whole meters, because the raster extent ends on half meters. A tile of 1500 m therefore uses 1501 x 1501 height values, with the outer row and column exactly on the tile edge. Neighbors share that row or column.
- Leave a gap of about 0.1 mm per side, so that printing tolerances do not push the grid apart. The pipeline shrinks each tile by 0.1% for this, which keeps the edge profiles of neighbors identical. The tile pitch stays 200 mm. Buildings that cross a tile edge are cut by the edge and continue on the neighbor.
- Mark every tile with its column and row on the underside.

## Mesh size

A grid of 1 m cells gives 4.5 million triangles for the top surface of one tile, about 225 MB as binary STL. The test wrote 9 million triangles and 450 MB because it also gave the flat bottom a full grid.

Slicers handle such files slowly. Two ways to reduce them:

- A grid of 2 m, reduced by taking the highest value per block, gives 1.1 million triangles and about 56 MB. The printer line covers 3 m, so little is lost, but roof edges shift by up to 1 m.
- Simplifying the 1 m mesh keeps edges exact and removes triangles on flat ground and roof planes.

The pipeline simplifies. It merges triangles that deviate less than 0.01 mm from a common plane, which leaves 2 to 3 million triangles and 3MF files of 20 to 30 MB for the sample tiles. Trees account for most of what remains: a tile without trees has about a fifth fewer triangles, and a forest tile reaches more than 4 million. Whether slicers handle these files comfortably is not tested.

## Reading the data

The pipeline reads per tile, with a margin of 300 m on each side:

- a window of 2,101 x 2,101 cells from `DGM1.tif` and `DOM1.tif`. GeoTIFF supports reading windows without loading the whole file.
- the LoD2 sheets whose squares overlap that window, at most four. The grid as a whole overlaps the sheet squares E 406 to 416 and N 5652 to 5660. The archive has a file for 29 of these 30, because sheet `416_5658` lies in the Dresdner Heide and has no buildings. A building belongs to one sheet even if it crosses the sheet line, and the margin makes sure such buildings are read.
- the water polygons, the stream lines and, for a tile without trees, the bridge lines, which are small enough to read whole.

## Test pieces

`--center LAT,LON` builds a square piece around a coordinate, independent of the grid, with `--size` as its edge length in millimeters (default 100). It uses the scale, datum and base of the grid tiles, so a test piece shows the same detail as the final tile. A 100 mm piece has a quarter of the area of a tile. Like a tile, it is 0.2 mm smaller than its nominal size because of the clearance.
