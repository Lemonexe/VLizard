## Literary references

Following literature sources were used for creation of this software:

- Thermodynamic consistency tests
  - Slope, Redlich-Kister, Herington: [Wisniak 2017](https://doi.org/10.1016/j.jct.2016.10.038)
  - Fredenslund: [Fredenslund 1977](https://doi.org/10.1016/B978-0-444-41621-6.X5001-7)
  - van Ness: [van Ness 1995](https://doi.org/10.1351/pac199567060859)
  - Gamma offset: [Zbytovský 2025](https://doi.org/10.1021/acsomega.5c04650)
- Thermodynamic models
  - Wagner: [Wagner 1973](https://doi.org/10.1016/0011-2275(73)90003-9) \* 
  - Antoine: C. Antoine 1888 \*
  - NRTL: [Renon 1968](https://doi.org/10.1002/aic.690140124) \*
  - UNIQUAC: [Abrams 1975](https://dx.doi.org/10.1002/aic.690210115) \*
  - van Laar, Margules: Perry's Chemical Engineers' Handbook 8th edition, 4th book
- Demo VLE data
  - VLE data for EtOH–H2O: [Voutsas 2011](https://doi.org/10.1016/j.fluid.2011.06.009), [Kamihama 2012](https://dx.doi.org/10.1021/je2008704)
  - Antoine params for EtOH, H2O: [Aspen Plus v14.5](https://www.aspentech.com/products/engineering/aspen-plus)
- Data used in automated scientific tests
  - MeOH–H2O at 101.3 kPa (`Kurihara1993.tsv`): Kurihara, Nakamichi, and Kojima, *Journal of Chemical & Engineering Data* 38 (1993), 446–449, Table II. [Kurihara 1993](https://doi.org/10.1021/je00011a031)
  - MeOH–H2O (`Bredig1927.tsv`): Bredig and Bayer, *Die Dampfdrücke des binären Systems Methylalkohol-Wasser*, *Zeitschrift für Physikalische Chemie* 130 (1927), 1–14. [Bredig 1927](https://digital.sciencehistory.org/works/uawgd9o)
  - MeOH extended Antoine parameters (`AntoineExt.tsv`): [Aspen Plus v14.5](https://www.aspentech.com/products/engineering/aspen-plus)
  - EtOH–H2O regression reuses the demo VLE datasets and vapor-pressure parameters listed above.

\* _Note: the specific form of the equation adheres to [Aspen Plus](https://www.aspentech.com/products/engineering/aspen-plus) documentation_

## Software resources

- Python packages in [pyproject.toml](../../appPy/pyproject.toml), specifics in [uv.lock](../../appPy/uv.lock)
- npm packages in [package.json](https://github.com/Lemonexe/VLizard/blob/master/appUI/package.json)
- npm packages for the github pages lifecycle script [package.json](https://github.com/Lemonexe/VLizard/blob/master/docs/site/package.json)
- [Open Sans font](https://fonts.google.com/specimen/Open+Sans)
- [Icon](../../appUI/public/icon.png) generated using [Stable Diffusion](https://stablediffusionweb.com/) and [Pixel It](https://giventofly.github.io/pixelit/)
- Excerpts used from the wonderful template [vite-electron-builder](https://github.com/cawa-93/vite-electron-builder/)
- Using [Citation File Format](https://citation-file-format.github.io)
