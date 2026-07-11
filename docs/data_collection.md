# Collecting and compiling classifier responses

The GitHub Pages version of this app is static. That means it can display images and save responses in each viewer's browser, but it cannot safely write everyone else's classifications directly into the GitHub repository.

The current workflow is therefore:

1. The viewer opens the classifier website.
2. They read the welcome page.
3. They enter their name, or click **Use superhero name**.
4. The app starts a fresh blank session.
5. They classify sources.
6. They click **Export CSV**, or **Stop, it's boring now** if they do not want to finish all 63 sources.
7. They send the exported CSV to Arun.
8. Arun places all exported CSV files in:

```text
morphology_classifier/results/incoming/
```

9. Compile everything:

```bash
cd "/Volumes/Seagate Portabl/SPHERE_Herbig_FONDECYT/morphology_classifier"
python3 scripts/compile_classifier_exports.py
```

This writes:

```text
results/compiled/compiled_responses.csv
results/compiled/morphology_vote_summary.csv
results/compiled/display_channel_vote_summary.csv
results/compiled/companion_vote_summary.csv
results/compiled/reviewer_summary.csv
```

The `results/` folder is ignored by Git so private classifier responses are not accidentally published.

## Reviewer identity

Each exported row contains:

- `reviewer_id`
- `reviewer_name`
- `reviewer_type`

If a viewer does not want to give their real name, the app assigns one of these anonymous superhero-style names:

- Photon Falcon
- Nebula Knight
- Spiral Sentinel
- Ring Ranger
- Qphi Phantom
- Cosmic Comet
- Nova Guardian
- Atlas Arrow
- Polar Star
- Disk Defender
- Shadow Sparrow
- Rim Rider
- Orbit Owl
- Vega Vortex
- Infrared Ivy

The app also adds a short random token internally so two people can both be "Photon Falcon" without being merged by mistake.

## Partial classifications are valid

Viewers do not need to classify all 63 sources. If someone stops early, their CSV contains only the sources they saved. The compiler accepts partial files and counts however many classifications each reviewer completed.

## Fresh-session behavior

The site starts fresh every time it is opened. It does not reload old browser-saved answers or an old reviewer profile. This avoids accidentally mixing two people's classifications on the same computer.

Because the active run is only kept in the current page session, viewers should export their CSV before closing or refreshing the page.

## Later automatic collection option

If manual CSV collection becomes annoying, add a small backend later. Good options are:

- Google Form or Google Sheet endpoint
- Supabase table
- Cloudflare Worker + D1
- GitHub Issue submission through a server-side token

Do not put a GitHub personal access token in the browser app.
