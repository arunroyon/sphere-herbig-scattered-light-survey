# SPHERE Herbig visual morphology classifier

This folder is intentionally separate from the science reduction tree. It only contains derived PNG images, a static web app, and classification/export files.

The app is designed for GitHub Pages or any simple static website host. It does not require a backend. Viewer classifications are saved in that viewer's browser and can be exported as CSV or JSON.

The app opens with a welcome page explaining the classification task. Before starting, each viewer must enter a name or use a random anonymous superhero alias. Starting always creates a fresh blank session; old browser-saved classifications are not reused. The reviewer ID is included in every exported row.

Viewers do not need to finish all 63 sources. The **Stop, it's boring now** button exports only the classifications saved so far. Because each start is fresh, viewers should export their CSV before closing or refreshing the page.

## Classification scheme

Primary morphology uses the scattered-light taxonomy style of Garufi et al. (2018), with the practical classes Arun listed for this survey:

- Spiral
- Ring
- Rim
- Faint
- Inclined
- Giant/Ambient
- Unclear/Other

The app then asks which display channel is most visually useful or appealing:

- I_total
- Q_phi
- PI = sqrt(Q^2 + U^2)
- tie/similar
- none useful

After that it shows the full-field images and asks whether a companion-like point source is visible in the field.

Reference PDFs used for the scheme:

- Garufi et al. 2018, A&A 620, A94, DOI: 10.1051/0004-6361/201833872
- Ren et al. 2023, A&A 680, A114, DOI: 10.1051/0004-6361/202347353

## Build/update the image assets

The recommended lightweight mode is one representative epoch per source:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT"
MPLCONFIGDIR=morphology_classifier/.matplotlib-cache python3 morphology_classifier/scripts/build_morphology_assets.py --one-per-source
```

By default this chooses the latest atlas visit for each star. To prefer H/K filters over date, use:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT"
MPLCONFIGDIR=morphology_classifier/.matplotlib-cache python3 morphology_classifier/scripts/build_morphology_assets.py --one-per-source --representative-strategy preferred_filter
```

To build every atlas epoch instead:

From the project root:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT"
MPLCONFIGDIR=morphology_classifier/.matplotlib-cache python3 morphology_classifier/scripts/build_morphology_assets.py
```

For a quick test with only a few visits:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT"
MPLCONFIGDIR=morphology_classifier/.matplotlib-cache python3 morphology_classifier/scripts/build_morphology_assets.py --limit 5 --overwrite
```

The builder reads:

```text
output/pdf/Herbig_Qphi_PI_atlas_no-star.csv
```

and writes:

```text
morphology_classifier/data/manifest.json
morphology_classifier/data/manifest.csv
morphology_classifier/data/<source>/<visit_id>/morphology/{itot,qphi,pi}.png
morphology_classifier/data/<source>/<visit_id>/full/{itot,qphi,pi}.png
```

For public hosting, `manifest.json` does not include absolute local FITS paths. If you need a private local manifest with FITS provenance paths, add:

```bash
--include-local-fits-paths
```

## Run locally

Open through a local web server, not by double-clicking `index.html`, because browsers usually block `fetch()` from `file://`.

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT/morphology_classifier"
python3 -m http.server 8787
```

Then open:

```text
http://localhost:8787
```

## Host on GitHub Pages

Copy or commit the whole `morphology_classifier/` folder into a GitHub repository and enable GitHub Pages for that folder or branch. The app is static, so no server setup is needed.

For multiple human classifiers, ask each viewer to export their CSV after finishing. Those CSV files can later be combined.

Compile exported CSV files with:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT/morphology_classifier"
mkdir -p results/incoming
# copy exported CSV files into results/incoming/
python3 scripts/compile_classifier_exports.py
```

See:

```text
docs/data_collection.md
```
