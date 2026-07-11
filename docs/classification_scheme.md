# Visual classification scheme

This scheme is for quick human inspection of the SPHERE/IRDIS Herbig atlas products. It is intentionally visual and source-level: one representative epoch per star is shown to reduce duplication and keep the web app light.

## Products shown

For the morphology question, the app shows a central crop of:

- I_total
- Q_phi
- PI = sqrt(Q^2 + U^2)

For the companion question, the app shows the full frame, not a crop.

## Primary morphology

Choose one dominant class:

| Class | Use when |
|---|---|
| Spiral | One or more coherent spiral arms dominate the disk morphology. Examples motivating the class include HD 100453, MWC 758, HD 34700A, CQ Tau, and AB Aur. |
| Ring | One or more annular structures dominate. Examples include HD 97048, HD 169142, HD 163296, and MWC 480. |
| Rim | A bright transition-disk cavity wall or outer edge dominates, without secure spiral/ring classification. HD 142527-like horseshoe cavity edges and HD 139614-like rim disks belong here. |
| Faint | The disk is detected but smooth, weak, low contrast, or too marginal for stronger structural classification. |
| Inclined | Projection or high inclination dominates the visual appearance, including edge-on/near-edge-on systems and strong near/far-side asymmetry. |
| Giant/Ambient | Extended envelope, streamer, reflection nebula, outflow-related material, or ambient cloud emission is visually important. Examples include R CrA, Z CMa, and Orion ambient-emission cases. |
| Unclear/Other | Use when artifacts dominate or none of the above is defensible. |

## Display-channel preference

After choosing the morphology, select which product is most visually useful or appealing:

- I_total
- Q_phi
- PI = sqrt(Q^2 + U^2)
- Tie/similar
- None useful

This is not a scientific flux measurement. It is a human-facing image-quality/display judgement.

## Companion-visible question

The second step asks whether a companion-like point source is visible in the full field:

- Yes
- No
- Uncertain
- Likely artifact/background

Use notes for position, confidence, artifacts, or background-source concerns.

## References used to define the labels

- Garufi et al. 2018, "Evolution of protoplanetary disks from their taxonomy in scattered light: spirals, rings, cavities, and shadows", A&A 620, A94, DOI: 10.1051/0004-6361/201833872.
- Ren et al. 2023, "Protoplanetary disks in Ks-band total intensity and polarized light", A&A 680, A114, DOI: 10.1051/0004-6361/202347353.

