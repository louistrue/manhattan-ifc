# Manhattan facade typology

`classify(name, color, height)` takes the name and base sRGB hex from a `blocks` packet, plus ground-relative building height in metres. Use the shell's Z span or a roof height with the ground datum subtracted. The SQLite `geometry.height` column holds a top elevation in the V2 writer. The classifier uses only the supplied values and the tables in `typology.py`. It loads no datasets and generates no geometry.

| Output | Meaning |
| --- | --- |
| `style` | Descriptive facade family |
| `pitch`, `bay` | Typical floor-to-floor and horizontal opening centre spacing in metres |
| `glass` | Ordered dark-to-light sRGB hex swatches for the same glazing family |
| `trim`, `frame` | sRGB hex for major facade trim and window sash or mullions |
| `storefront` | Ground-floor display frontage is a plausible default on a street-facing side |
| `crown` | An articulated top is plausible, ranging from a cornice to a tower crown |
| `window_ratio` | Opening width divided by bay width |
| `evidence` | Decision cue, available packet context and inference status |

## Inputs and precedence

- [`city.py`](../../city.py) emits `name | BIN n | doitt_id | survey/footprint`. Its three base palettes encode rough roof height and construction-year bands. The color within each band comes from the city ID. NYC's [Building Footprints metadata](https://github.com/CityOfNewYork/nyc-geo-metadata/blob/master/Metadata/Metadata_BuildingFootprints.md) describes BIN, the roof-height field and construction year.
- [`V2/shells.py`](../shells.py) appends available address, LPC building name, primary material, primary style and year. Empty fields are omitted and the result is truncated at 248 characters. It prefers LPC's date, then PLUTO's year, then the footprint year. The classifier recognizes an isolated four-digit year at the end of the V2 suffix and uses vocabulary to identify material and style. Designation data describes buildings within its survey scope. PLUTO represents tax lots, which can contain multiple buildings. [LPC historic district building database](https://data.cityofnewyork.us/d/gpmc-yuvp) · [PLUTO data dictionary](https://www.nyc.gov/assets/planning/download/pdf/data-maps/open-data/pluto_datadictionary.pdf)
- A small lookup uses a corroborated BIN or a whole landmark name field. Building-use names and recognizable LPC material/style cues come next, then date, shell height and palette family. Other BINs identify the evidence record. A BIN's numerical value and the survey/footprint flag carry no style signal.
- Base color has limited weight. Original stone and warm palettes reflect broad height/date classes. V2 brick, buff, stone and modern palettes can come from seeded choices, and the glass palette can come from inferred height, era and lot use. Exact palette membership informs ambiguous packets. Unrecognized colors leave the decision to the other fields. Unknown heights and years are allowed. A generic undated block gets a conservative masonry profile.
- Retail area, office area and storey count are available upstream in V2's lot and wall data. They are absent from the block packet and therefore unavailable through this interface. Use street frontage and independently available retail evidence when placing storefronts.

## Architectural references

| Family | Source basis and rule |
| --- | --- |
| Federal and Greek Revival, brownstone rows, tenements and prewar apartments | Sullivan–Thompson documents early brick rowhouses, later tenements and storefront alterations. Narrow sash bays and differentiated stone or brownstone trim are representative defaults. Recognized Federal and Greek Revival descriptions take priority over date-based rowhouse and tenement profiles. [LPC Sullivan–Thompson](https://s-media.nyc.gov/agencies/lpc/lp/2590.pdf) |
| Cast iron, masonry lofts and industrial buildings | SoHo documents painted cast-iron fronts and masonry lofts from the same era. The iron and commercial loft profiles use broader openings and allow storefronts. Warehouses and service buildings use lower glazing fractions. Haughwout is tied to BIN 1007227. The Battery Maritime Building uses a separate painted metal profile without storefronts. [LPC SoHo report](https://s-media.nyc.gov/agencies/lpc/arch_reports/1798.pdf) · [LPC Haughwout](https://s-media.nyc.gov/agencies/lpc/lp/0017.pdf) · [V2 Haughwout notes](../References/street-detail.md) · [Battery Maritime restoration](https://evergreene.com/projects/battery-maritime-building/) |
| Ecclesiastical and civic masonry | Trinity at Broadway and Wall Street documents Gothic brownstone and the courthouse at Foley Square documents monumental classical masonry. The profiles use wider horizontal spacing and sparse openings. Their pitches express a typical facade rhythm. [LPC Trinity Church](https://s-media.nyc.gov/agencies/lpc/lp/0048.pdf) · [LPC New York County Courthouse](https://s-media.nyc.gov/agencies/lpc/lp/0083.pdf) |
| Early skyscrapers, setback-era towers and Art Deco | The Equitable Building documents the pre-1916 lot-line massing that preceded the setback era. The Woolworth, Chrysler and Empire State designations distinguish Gothic terra-cotta articulation and Deco masonry shafts and crowns. An interwar date plus tower height selects an era-level masonry profile. The Deco label follows style or landmark evidence. [LPC Equitable](https://www.nyc.gov/assets/lpc/downloads/pdf/reports/equitable.pdf) · [LPC Woolworth](https://s-media.nyc.gov/agencies/lpc/lp/1273.pdf) · [LPC Chrysler](https://s-media.nyc.gov/agencies/lpc/lp/0992.pdf) · [LPC Empire State](https://s-media.nyc.gov/agencies/lpc/lp/2000.pdf) |
| Postwar apartments, ribbon windows and concrete grids | Manhattan House illustrates white-brick apartment construction. NYCHA's guide describes postwar repeated slab and tower forms. University Village documents exposed concrete and recessed horizontal bays. Punched windows are the generic apartment default, with separate ribbon and exposed-concrete profiles. [Village Preservation, Manhattan House](https://villagepreservation.org/2011/07/15/recladding-reevaluating/) · [NYCHA Connected Communities Guidebook](https://designguidelines.nycha.info/wp-content/uploads/2023/12/Connected_Communities_Guidebook.pdf#page=14) · [LPC University Village](https://media.villagepreservation.org/wp-content/uploads/2020/03/15122436/University-Village-NYC-LPC-Designation-Report.pdf) |
| International Style curtain wall | Lever House documents a stainless-steel mullion grid and green glazing. Seagram uses bronze and tinted glass. Both favor closely spaced modules with a high opening fraction. [LPC Lever House](https://s-media.nyc.gov/agencies/lpc/lp/1277.pdf) · [LPC Seagram](https://s-media.nyc.gov/agencies/lpc/lp/1664.pdf) |
| Postmodern and contemporary infill and towers | 550 Madison documents a granite facade and prominent pediment. One57 uses a glazed aluminum facade with tonal changes. V2's 53 West 53 notes describe a tower with expressed concrete and glazing. These references motivate articulated masonry, glass-dominant and expressed-pier profiles. Recent low and midrise records without a strong glazing cue get punched or panel defaults. [LPC 550 Madison](https://www.nyc.gov/site/lpc/about/pr2018/073118.page) · [One57 facade contractor](https://www.permasteelisagroup.com/historic-project/one57/) · [V2 53 West 53 notes](../LandmarkSources/west53.md) |

All numeric parameters and hex swatches are inferred visual defaults, including for named landmarks. They describe typical facade zones and can vary from grade, mechanical storeys, setback transitions and secondary elevations. The era boundaries are operational bands. Landmarks, surveyed drawings and existing detailed facade layers carry stronger evidence where available.

## Packet spot checks

Bounded read-only samples from the original and V2 SQLite databases showed the following input forms.

| Packet name or identifying fields | Cue and expected family |
| --- | --- |
| Original Battery Maritime Building, BIN 1000003, `#b78e75`, 19.4 m | BIN lookup identifies a metal ferry terminal despite the original warm palette |
| Original 1 New York Plaza, BIN 1000005, `#506874`, 205.6 m | Glass-family high-rise default with no exact era in the packet |
| V2 94 Greenwich Street, BIN 1001058, Flemish-Bond Brick, Federal, 1799 | Federal rowhouse |
| V2 Trinity Church, BIN 1001028, Brownstone, Gothic Revival, 1839 | Ecclesiastical masonry |
| V2 Greene Street, BIN 1007673, Cast Iron, neo-Grec, 1881 | Cast-iron commercial frontage |
| V2 140 Carder Road, BIN 1086280, `#cbbfac`, 1900, 3.8 m | Low shell with a service-scale default despite the lot date |
