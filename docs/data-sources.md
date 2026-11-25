# Data sources

This is an inventory of the geodata that covers Dresden and is useful for a printed relief. All of it was checked on 2026-11-23. "Verified" means a real request was made or a file was opened. "Read" means the fact comes from a web page or a PDF only.

Terms used here:

- DGM (Digitales Geländemodell): a height grid of the bare ground, without buildings and vegetation.
- DOM (Digitales Oberflächenmodell): a height grid of the surface as seen from above, with buildings, trees, bridges and vehicles.
- LoD1, LoD2, LoD3: levels of detail of building models. LoD1 is a block with a flat top, LoD2 adds a simplified roof shape, LoD3 is a detailed architecture model.
- CityGML: an XML format for city models.
- ALKIS: the official cadastre, which holds exact building footprints. ATKIS Basis-DLM is the coarser topographic landscape model.
- GeoSN: Landesamt für Geobasisinformation Sachsen, the state survey office.

All official data uses the coordinate system ETRS89 / UTM zone 33N (EPSG:25833) with heights in DHHN2016. Coordinates are meters, so no reprojection is needed between the datasets.

## Recommended set

| Purpose | Source | Why |
| --- | --- | --- |
| Buildings | City LoD2 CityGML | Cadastre footprints, manually classified roof shapes, updated to 2025 |
| Terrain | City DGM1 GeoTIFF | One file for the whole city, state laser scan of 2024 plus city updates |
| Bridges, optionally trees | City DOM1 GeoTIFF | The only open source that contains bridge decks. Which cells are bridges has to be derived, see [methods.md](methods.md). |
| Water, streets, rail, forest | City OGC API layers | Polygons and lines in the same coordinate system |

## City of Dresden, open data

The publisher is the Amt für Geodaten und Kataster. The license is Datenlizenz Deutschland Namensnennung 2.0 (dl-de/by-2-0). The required source note is "Datenquelle: Landeshauptstadt Dresden, dl-de/by-2-0, opendata.dresden.de". The portal is <https://opendata.dresden.de/>. `od3` is a command-line client for this portal that is installed on the machine this research ran on. It searches the portal, for example `od3 search Stadtmodell` and `od3 info <id>`. Everything it does is also possible with the URLs below.

### Whole-city downloads

All sizes and dates are verified.

| Dataset | Portal ID | URL | Size | File date |
| --- | --- | --- | --- | --- |
| LoD2 CityGML | `835C43A5-73DB-420F-AB87-D2C448B1368D` | <https://kommisdd.dresden.de/3d_stadtmodell/LOD2_citygml.zip> | 192 MB, 3.97 GB unpacked | 2026-01-23 |
| LoD2 DXF | same | <https://kommisdd.dresden.de/3d_stadtmodell/LOD2_dxf.zip> | 196 MB | 2025-12-18 |
| LoD2 Shape | same | <https://kommisdd.dresden.de/3d_stadtmodell/LOD2_shp.zip> | 149 MB | 2026-01-23 |
| LoD1 CityGML, DXF, Shape | `7EDEDF64-9C71-4DF8-8ED6-36DA8769A1AF` | `.../LOD1_citygml.zip`, `LOD1_dxf.zip`, `LOD1_shp.zip` | 74, 63, 38 MB | 2026-01-23 |
| DGM1 GeoTIFF | `9F7A6477-F638-40F7-91F7-CCD50C6CD9CF` | <https://kommisdd.dresden.de/3d_stadtmodell/DGM1_geotiff.zip> | 1.64 GB | 2026-05-18 |
| DOM1 GeoTIFF | `E2109764-55BA-4985-8071-87FEB46EF7F0` | <https://kommisdd.dresden.de/3d_stadtmodell/DOM1_geotiff.zip> | 1.76 GB | 2026-05-18 |

### LoD2 building model

Description: <https://opendata.dresden.de/SONST/DATEIEN/Datenbeschreibung_3D_Gebaeude_Dresden_OpenData.pdf>

- The city maintains this model itself. Footprints come from ALKIS and are split into building parts where heights differ by more than 3 m. Roofs are modeled from laser scans, image-based surface models and stereo evaluation of aerial images. The stated height accuracy is better than 1 m.
- The archive holds 98 sheets of 2 x 2 km, named by their south-west corner in kilometers: `citygml/LoD2_33_410_5656_2_SN_dd.gml` covers E 410000 to 412000 and N 5656000 to 5658000. It also holds a sheet overview and an attribute description as PDF. The file names contain umlauts, which `unzip` on macOS fails on. `bsdtar -xf` works.
- The sheet overview gives a check date and a building count per sheet. Most sheets were checked in 2023 to 2025, the forest and the far east in 2017 to 2021. Demolished buildings are removed quickly city-wide. New buildings appear only after the next image flight.
- The format is CityGML 1.0 in the profile of the German survey administrations. Each building or building part has one `gml:Solid` whose faces are referenced from typed surfaces: `RoofSurface`, `WallSurface`, `GroundSurface`.
- Useful attributes are `measuredHeight`, `roofType`, `storeysAboveGround`, `function` (ALKIS building function), `H_DGM` (ground height), and per face `Z_MAX_ASL` and `Z_MIN_ASL` (heights above sea level).
- Most of the file size is attributes. The old-town sheet `410_5656` is 116 MB for 1,430 buildings with 2,950 solids, 15,770 roof faces and 33,540 wall faces.
- Landmarks are modeled well. The Frauenkirche dome, the towers of the Residenzschloss and the dome of the Kunstakademie are present as faceted roof geometry. See the comparison image in [methods.md](methods.md).
- The same model is offered as a 3D scene service (I3S): <https://tiles.arcgis.com/tiles/ORpvigFPJUhb8RDF/arcgis/rest/services/Gebaeude_LOD2/SceneServer>. The download is simpler to process.

The model contains buildings only. Bridges, monuments and walls are missing.

### DGM1 and DOM1

- Each archive contains one GeoTIFF for the whole city with overviews: 28,113 x 23,631 cells of 1 m, 32-bit float, LZW compressed. The extent is E 399922.5 to 428035.5 and N 5647201.5 to 5670832.5.
- Heights in the DGM1 range from 100.1 m to 383.7 m.
- The base is the state's laser scan flight of 27.11. to 28.12.2024. The metadata dates central Dresden to 2024-11-30. The city also updates the grids locally from its own yearly image flights.
- `info.txt` in the archive names 0 as the value for "no data", the GeoTIFF itself declares 3.4e38. The tile grid contains 6,491 cells with one of the two values. The pipeline treats both as missing and fills them from the nearest valid cell. Within the tile grid this only affects the north edge of tile `x1y5`, where a block of 200 x 167 m lies outside the city's rasters. The state's DGM1 and DOM1 tiles would cover it.
- Water surfaces in the DGM1 are flat. The Elbe lies at about 103 to 104 m in the old town.
- The DOM1 contains bridges, trees, ships and parked vehicles. It is not usable as the only source, but it fills the gaps of the other two.

### Vector layers

The city serves its layers through an OGC API Features endpoint, verified with real requests:

```sh
curl -o elbe.json 'https://kommisdd.dresden.de/net4/public/ogcapi/collections/L941/items?limit=100000&f=json&crs=http://www.opengis.net/def/crs/EPSG/0/25833'
curl -o standing_water.json 'https://kommisdd.dresden.de/net4/public/ogcapi/collections/L147/items?limit=100000&f=json&crs=http://www.opengis.net/def/crs/EPSG/0/25833'
curl -o streams.json 'https://kommisdd.dresden.de/net4/public/ogcapi/collections/L146/items?limit=100000&f=json&crs=http://www.opengis.net/def/crs/EPSG/0/25833'
```

These three files are the ones the pipeline reads.

The answer is GeoJSON. Without the `crs` parameter the coordinates are WGS84. With it, a `bbox` filter must also be given in UTM33. The server has no paging: it returns no `next` link and rejects `offset`. A result that hits the limit is cut off without notice, so the limit must be larger than the feature count, and the count should be checked. `limit=100000` works. The tree layer has more features than that and needs a higher limit or several `bbox` requests. `od3 fetch <id> GEOJSON --bbox ...` does the same by portal ID.

| Content | Layer | Geometry and notes |
| --- | --- | --- |
| Elbe | `L941` | One polygon, 3.9 km² |
| Standing water | `L147`, `L1033` | Polygons with names |
| Streams | `L146`, `L1032` | Lines, `L146` flags culverts. The Weißeritz has no usable polygon: the land-use layer `L1262` covers parts of its banks only. |
| Street areas | `L1564` | Polygons |
| Road network | `L123` (1:5000), `L125` (1:25000) | Lines |
| Rail | `L46` | Lines with operator |
| Tram tracks | `L80`, `L124` | Lines |
| Bridge edges | `L79` | 1,818 separate line segments of the map drawing. They do not close into areas: joining them gives 4 small polygons. Not usable as bridge areas. |
| Forest | `L574` | Polygons |
| Parks | `L569` | Polygons |
| Land use blocks | `L1262` water, `L1264` traffic, `L1266` green | Polygons |
| City boundary | `L2` | One line. Bounds: E 400423 to 427535, N 5647702 to 5670323 |
| Districts | `L137`, `L139` | Polygons |
| Street trees | `L1261` | 120,500 points with species, height and crown diameter |
| Buildings with heights, 2D | `L1512` "Gebäude als Schallhindernis" | Polygons with height and floors from the noise model, state of 2022. LoD2 is better. |

A classic WFS and WMS exist as well. Their node IDs differ from the layer IDs, and the portal entry of each dataset links the right one.

## City of Dresden, not open

### Products on order

The city sells further parts of its 3D model through its Geoservice (<geoservice@dresden.de>). Prices are net and were read from the price list of 2026-01-01: <https://www.dresden.de/media/pdf/vermessung/Festlegung_6-4_Entgelt-Kosten.pdf>.

- LoD3 single buildings cost 28 EUR each, in 3DS or CityGML. The layer has 792 objects, among them Frauenkirche, Zwinger, Semperoper, Hofkirche, Kreuzkirche, Japanisches Palais and Hauptbahnhof.
- Bridges and monuments exist as 3D models (959 objects, 859 of them bridges, including all Elbe bridges). They have no fixed price and are billed by time, with a minimum of 28 EUR.
- DGM and DOM at 0.25 m cost 65 EUR per km². The free 1 m grids are finer than the printer can reproduce, so this adds nothing.
- Free samples exist for testing a conversion: <https://www.dresden.de/media/pdf/vermessung/zip/LOD3.zip> holds one textured LoD3 building, `LOD2.zip` and `3D_Sonderanfertigung.zip` hold further examples.

### Viewers

Two public viewers show the complete model including LoD3, bridges and trees. Their data endpoints answer without login.

- "Dresden 3D Basisdaten" runs on ArcGIS Online. Its terms allow private viewing and state that downloading the data is not permitted: <https://www.dresden.de/media/pdf/vermessung/Nutzungsbedingungen_ArcgisOnline_Daten_Dresden.pdf>. Only the LoD1 and LoD2 layers carry the open license.
- The digital twin at <https://digitaler-zwilling.dresden.de/> serves Cesium 3D Tiles, including tilesets for bridges and monuments. Its terms of use could not be found, so it must be treated as not openly licensed.

Extracting LoD3 or bridge models from these viewers is therefore not a clean option. Asking the Geoservice whether a private print is acceptable costs one email.

The city has no photogrammetric mesh of the whole city. Its flights are vertical only.

## State of Saxony (GeoSN)

The state publishes the same kinds of data for all of Saxony in tiles of 2 x 2 km. The license is dl-de/by-2-0 with the source note "Quelle: GeoSN, dl-de/by-2-0". Download pages: <https://www.geodaten.sachsen.de/downloadbereich-digitale-hoehenmodelle-4851.html> and <https://www.geodaten.sachsen.de/downloadbereich-digitale-3d-stadtmodelle-4875.html>.

Tiles are addressed by the south-west corner in kilometers. The URL pattern, verified for the tile with Hauptbahnhof and Rathaus:

```text
https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/<share>/<product>_33<E>_<N>_2_sn_<format>.zip
https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/JCcXyifaNdLDnxZ/dgm1_33410_5654_2_sn_tiff.zip
```

| Product | Share ID | File name pattern | Size for Dresden (117 tiles) |
| --- | --- | --- | --- |
| DGM1 | `JCcXyifaNdLDnxZ` | `dgm1_33<E>_<N>_2_sn_tiff.zip` | 1.69 GB |
| DOM1 | `S6wwnFwX7882sZm` | `dom1_33<E>_<N>_2_sn_tiff.zip` | 1.76 GB |
| LoD2 CityGML | `AyJqXpJAZJXomCb` | `lod2_33<E>_<N>_2_sn_citygml.zip` | 595 MB |
| LoD2 Shape | `zFnkkAX9tmL2P7R` | `lod2_33<E>_<N>_2_sn_shape.zip` | 100 MB |
| LoD1 CityGML | `f6p5WLkLtJFef9b` | `lod1_33<E>_<N>_2_sn_citygml.zip` | 86 MB |
| Orthophoto 20 cm, RGB | `QQFLq6nkoSnqB5g` | `dop20rgb_33<E>_<N>_2_sn_tiff.zip` | 29.7 GB |

The batch page <https://www.geodaten.sachsen.de/batch-download-4719.html> produces a URL list per municipality. The server answers `HEAD` with 401 and answers `Range: bytes=0-0` with the whole file. `curl -r 0-9` reads a size without downloading.

### How the state data compares with the city data

- The DGM1 and DOM1 come from the same flight. The city's version is one file and includes the city's later updates, so the state tiles are only needed for areas outside the city boundary.
- The state LoD2 is produced automatically. Footprints come from ATKIS Basis-DLM instead of ALKIS, and the roofs in central Dresden still rest on the laser scan of 2016. In the central tile, 633 of 3,762 building parts (17%) have roof type 9999, which means a block with a standard height. The city's old-town sheet has no such part. The city model is the better one.
- The state LoD2 includes "Bauwerke" since 2021: bridges, towers, masts, walls, mostly as flat-topped blocks. They are encoded as buildings with a function code that does not start with `31001`. The central tile has 12 objects with the code `53001_1800`, which should mean bridge in the ALKIS catalog. This was not confirmed from the code list. Their footprints are a possible source for bridge areas.

### Not available from the state

- Laser scan point clouds (LAZ) are advertised but not downloadable at the moment. The product is described at <https://www.geodaten.sachsen.de/digitale-hoehenmodelle-3994.html> and its format at <https://www.landesvermessung.sachsen.de/prod_dhm_stadt/liesmich_laz.txt>. The download share <https://geocloud.landesvermessung.sachsen.de/index.php/s/EpkzyJHScGb5ndd> is empty since 2026-10-20 and no notice explains it. The contact is <servicedesk@geosn.sachsen.de>. The points only distinguish ground from non-ground, without building or vegetation classes. The point density of the 2024 flight could not be confirmed. A tender of 2021 asked for at least 4 points per m².
- The DGM1 and DOM1 are computed from these points. The points would allow a finer surface grid of about 0.5 m and an own roof reconstruction. Neither is visible with a 0.4 mm nozzle at 1:7500. It could matter for resin prints, see [printing.md](printing.md).
- A height difference model (nDOM, 0.25 m) is delivered on request only. DOM1 minus DGM1 gives the same at 1 m.
- The state has no LoD3 and no 3D mesh.

### Vector data

- ALKIS as a WFS with building outlines and land use: `https://geodienste.sachsen.de/aaa/public_alkis/vereinf/wfs` (layers `ave:GebaeudeBauwerk`, `ave:Nutzung`).
- Building outlines for all of Saxony ("Hausumringe") as Shape, 229 MB: `https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/AcAqRn4k9Sz8ZZx/hu_sn_shape.zip`.
- ATKIS Basis-DLM for all of Saxony as Shape, 1.27 GB: `https://geocloud.landesvermessung.sachsen.de/public.php/dav/files/DtPWngtLEJP8K3k/basisdlm_sn_shape.zip`.

The city layers above cover the same content for Dresden with less effort.

## Third-party sources

| Source | Content | License | Assessment |
| --- | --- | --- | --- |
| OpenStreetMap | 168,236 buildings in the city, 6,519 building parts with 3D tags. Frauenkirche has 75 parts, Kreuzkirche 66, Zwinger 55, Semperoper 9. Roads, paths and rail lines on bridges are tagged `bridge=*`: 1,008 lines in and around the grid. | ODbL | The pipeline uses the bridge lines for tiles without trees, see below. Buildings are worse than LoD2. A print made with OSM data needs the note "© OpenStreetMap contributors". Publishing derived *data* files can fall under the share-alike rule of the ODbL. |
| Zenodo, IÖR and TU Dresden | Tree crown model of Dresden from the 2017 laser scan (<https://zenodo.org/records/7536562>), canopy height model (record 7536524) | CC-BY 4.0 | An option for trees. DOM1 minus DGM1 is newer. |
| Printables | Scans by user "openscan": historic center (83344), Frauenkirche (83353), Hofkirche (83347), Kreuzkirche (83348). Frauenkirche by "vandragon_de" (3593). | CC-BY-NC or CC-BY-NC-ND | Allowed for a private print. Could replace single landmarks, with manual fitting. |
| Mobilithek, project envVisio-GI | Dresden LoD2 and DGM1 of 2022 as Cesium tiles, 233 MB | dl-de/by-2-0 | Older than the originals and built for web viewers. Not useful. |
| BKG LoD2-DE | Federal repackaging of the state LoD2 | restricted | Adds nothing. |
| Google Photorealistic 3D Tiles | Photogrammetry mesh | Terms forbid extraction and derived content | Not usable. The mesh is also lumpy and includes trees and vehicles. |

The query covers the tile grid with its margin, not the whole municipality. The bridge lines come from the Overpass API and are saved as `data/dresden/vector/osm_bridges.json`. The main server was overloaded when this was tried, so the command names a mirror:

```sh
curl -o osm_bridges.json --data-urlencode 'data=[out:json][timeout:90];way[bridge][~"^(highway|railway)$"~"."](51.005,13.645,51.105,13.845);out geom;' https://overpass.private.coffee/api/interpreter
```

Touch Mapper, Blosm, CADMAPPER and similar services all build on OSM and share its limits: no terrain or coarse terrain, simplified buildings, extruded roads.

## Not confirmed

- Whether the city's terms for the digital twin allow any reuse.
- The meaning of the state's function code `53001_1800`.
- Whether the Carolabrücke, which collapsed in September 2024, appears in the DOM1 as a ruin, as a gap, or not at all. The area needs a look before bridges are taken from the DOM1.
- Printables entries for Semperoper, Zwinger and bridges were not searched.
