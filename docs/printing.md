# Printing and mounting

This document collects what matters once the meshes exist: which details survive, how to show water and roads, how tiles join, print settings, and how the relief gets on the wall. Most figures come from published projects, which are linked. Estimates of my own are marked.

## What survives at 1:7500

- The reliable minimum width for a printed feature is two nozzle lines, 0.8 mm with a 0.4 mm nozzle. That is 6 m of ground. A single line of about 0.4 mm is possible with the Arachne wall generator of current slicers, but less reliable.
- A detached house of 10 m becomes a bump of 1.3 mm. Gaps between buildings below 6 m close up. Perimeter blocks, the old town, industrial halls and large public buildings read well.
- Slicers drop features that are too thin without notice. The pipeline should filter instead: merge buildings that touch, then remove what is narrower than the minimum. A project at a similar scale kept 91% of the building area this way ([technicalgis.com](https://www.technicalgis.com/tutorials/3d-printed-city-model-osm-lidar/)).
- Most buildings are 1 to 3 mm tall in print, so the layer height matters as much as the nozzle. 0.12 to 0.16 mm keeps roof slopes visible.
- A 0.2 mm nozzle halves these limits and multiplies print time. No measured comparison was found.

## Water, roads, rail, green

The main limit for colors is the number of filament changes. Every change purges 0.3 to 0.5 g of filament. A color that varies across the tile, such as roads, needs a change on almost every layer. One project measured 283 g of purged filament per tile for colored roads, against 2 g for colors that change with height only ([Portland topo map](https://github.com/stuart-mckay-dev/portland-topo-map)).

Options from cheapest to most elaborate:

1. One color. Water is lowered by 0.4 to 0.6 mm so that the Elbe, which is 13 mm wide and more at 1:7500, shows as a step. Main roads and rail can be engraved 0.2 to 0.4 mm deep.
2. One color, painted. Engraved water and roads are filled with paint after printing.
3. Water as a thin inlay in a second color. The inlay should be a cap of 1.2 to 1.6 mm depth instead of a column down to the bed, which reduced the second filament from 59 to 4.9 cm³ in the tutorial linked above. The base under the water must be thicker than the cap. Color changes are then limited to the few layers at water level. Only tiles with water need the second color.
4. Buildings in a second color. Because the terrain slopes, buildings start at different heights, so changes spread over many layers in hilly tiles. This needs a test slice of a flat and a hilly tile before a decision.
5. Color by height. A filament swap at a fixed layer works on any printer, but on sloping terrain it draws elevation bands, not features.

Polygons for water, street areas, rail and forest are listed in [data-sources.md](data-sources.md). Most roads are below 2 mm wide at 1:7500, so only main roads and rail are worth engraving.

Vegetation comes from the surface model, see [methods.md](methods.md). A tree crown of 8 m is about 1 mm wide and 1.5 to 3 mm tall at 1:7500. Single trees print as small bumps and groups as a rough surface. Tree-lined streets become narrower in print, and some will close up.

## Tile joints

- Clearance: about 0.1 mm per side. The first layers of a print spread slightly ("elephant's foot"), which holds tiles apart. Slicer compensation or a small chamfer on the bottom edge prevents this.
- Alignment with filament pins: holes of 1.9 mm diameter and 10 mm depth in the tile edges take pieces of 1.75 mm filament as dowels. The base must be about 5 mm thick at the edge for this.
- Alignment with jigsaw knobs works as well but costs bed space and shows in the surface.
- With a backing board, joints are optional. Tiles can be aligned against each other while they are fixed.

## Print settings

These are starting points from the linked projects and forum reports, not measured for this model.

- PLA warps least. Large flat tiles still lift at the corners. A brim or corner ears, a draft-free printer, and gyroid infill help. PLA softens at 55 to 60 °C, so the relief should not hang in direct sun behind glass or above a radiator.
- 10 to 15% infill, 2 walls, 4 to 5 top layers so that infill does not show through thin terrain.
- One filament batch for all tiles, since shades differ between batches.
- Print one dense old-town tile and one hilly tile first, and check detail, warping and fit before the series.

Filament and time: the earlier Touch Mapper tile of 15 cm took 42 g and 3 h 15 min. The test tile of this project has a volume of 134 cm³ at 200 mm, which would be 166 g if printed solid. My estimate for a valley tile with infill is 80 to 150 g and 6 to 12 hours, and more for the thick tiles on the slopes. For 48 tiles this is roughly 5 to 8 kg and 300 to 600 hours. Slicing real tiles will replace this estimate.

Print lessons from other projects:

- [London Rising](http://www.aeracode.org/2016/5/16/hello-london-rising), 48 tiles from laser scan data: more than 20 prints were thrown away, and tiles came out slightly rhombic, so gaps could not be avoided. Larger tiles would have reduced the alignment work.
- [Portland topo map](https://github.com/stuart-mckay-dev/portland-topo-map): heights were normalized over the whole project and every stage checks the meshes for defects, after several silent errors.

## Mounting

- Do not glue tiles to each other. Mount each tile on a backing board with double-sided foam tape and keep the small gap from the tile clearance, so that thermal movement does not bow the grid ([mapsto3d](https://blog.mapsto3d.com/split-maps-into-tiles.html)).
- Backing: 6 mm plywood or MDF, or 3 mm aluminum composite panel, which stays flatter. A board smaller than the grid makes the relief float in front of the wall.
- My weight estimate is 5 to 8 kg of prints plus 7 to 9 kg for a board of 160 x 120 cm. A French cleat, screwed into masonry or studs, carries this. Two or three partial boards are easier to handle than one.
- Tiles of different thickness need a flat common back, which the shared height reference of [tiling.md](tiling.md) provides.

## Attribution on the object

The license asks for a source note when the work is published. A small engraved line on one edge tile covers photos of the finished piece. The text is in the [README](../README.md).

## Alternatives to filament printing

- Resin printing resolves much finer detail and is used commercially at 1:1000 to 1:2000. Ordering the tiles from a service is an open option. Three things change with resin:
  - Resin printers resolve about 0.05 mm, which is 0.4 m of ground at 1:7500. The 1 m cells of the grid are 0.13 mm and become visible as steps on walls and roof slopes. The solid pipeline (option E in [methods.md](methods.md)) or a finer grid for buildings gains value.
  - Services charge by volume and bounding box. Tiles should be thin shells or hollow, and the thick hillside tiles need a stepped underside.
  - The maximum part size of the service decides whether 200 mm tiles are possible. Sizes and prices were not checked.
- CNC milling the terrain and printing the buildings is a known method in model making. No hobby write-up was found.
- Prices of German print services for city models were not found.
