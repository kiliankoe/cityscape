# Cityscape

A 3D-printed relief of Dresden for my wall built from the city's available open data.

![First test print: the Altstadt around the Frauenkirche with the Elbe in blue](img/altstadt.jpeg)

I tried this before with [Touch Mapper](https://touch-mapper.org/en/), which builds tiles from OpenStreetMap. That gave me flat ground, simplified buildings and roads sticking out as extra geometry. That's pretty cool, but I always wanted it to be closer to reality and also have height data. Dresden's pretty flat, but being closer to reality is awesome. Combine that with correct building heights, roof geometry, bridges, and trees (!) and it starts to look pretty damn awesome.

## The map

Scale 1:7500, 48 tiles of 200 mm in an 8 x 6 grid. Planned as 160 x 120 cm on the wall and 12 x 9 km on the ground, from the Flügelwegbrücke to the Blaues Wunder and from Coschütz to the Albertstadt barracks.

![The whole grid with tile names](docs/img/overview-grid.jpg)

The print is white with blue water for the Elbe, the Weißeritz and ponds. Smaller streams like the Prießnitz are unfortunately too narrow to print, mostly obscured by trees anyway, and the data for its exact geometry appears absent from the data sources.

## How it works

1. Start with the terrain.
2. Write the roof heights of the building model into it.
3. Add trees and bridges from the surface model.
4. Cut out the water.
5. Turn each tile into a closed solid and write it as 3MF.

A tile with water is one object with two parts, the land with a pocket and a 1.2 mm water inlay, so the slicer can give the water its own color.

![Buildings on terrain, the combined grid, and the raw surface model](docs/img/poc-lod2-combined-dom1-neumarkt.jpg)

Left is terrain with buildings only, right is the raw surface model, which has the trees but also noisy building edges and ships. The cleaned up data which looks best printed is the one in the middle.

## Building tiles

The development shell comes from `flake.nix`. Run `direnv allow` once, or use `nix develop`.

```sh
# tiles by column x and row y
python -m cityscape x3y2 x7y2

# the tile that contains a coordinate (latitude,longitude)
python -m cityscape --at 51.0379,13.7061

# all 48 tiles
python -m cityscape --all

# a 100 mm test piece around a coordinate
python -m cityscape --center 51.0519,13.7416 --size 100
```

Files end up in `out/`: `tile_x3y2_water.3mf` for a tile with water, `tile_x4y4.3mf` for one without.

`--one-color` writes a single body with the water recessed by 0.4 mm, and `--no-trees` leaves out the trees, but flat parks and roadsides just look _off_.

## Data

The data is not part of the repository, it's about 11 GB. The pipeline expects it under `data/dresden/`:

- `lod2/citygml/` with the 98 sheets of the building model
- `dgm1/DGM1.tif` and `dom1/DOM1.tif`, the terrain and surface model
- `vector/elbe.json`, `vector/standing_water.json` and `vector/streams.json` from the city's map server
- `vector/osm_bridges.json` with bridge lines from OpenStreetMap, only needed for `--no-trees`

[docs/data-sources.md](docs/data-sources.md) has the download links and the `curl` commands. Please be aware that the files in `docs/` were written by AI and exist mostly as reference for other agents.

## Attribution

- Datenquelle: Landeshauptstadt Dresden, dl-de/by-2-0, opendata.dresden.de
- Quelle: GeoSN, dl-de/by-2-0
- © OpenStreetMap contributors, for tiles built with `--no-trees`

The license also asks for a note when the data was changed. The images in this repository are derived from the city's data under that license and were changed: clipped, combined and rendered with shading.
