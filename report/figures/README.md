# Figure map

The number in the file name is the figure number printed in the confirmed report
(`experiment/report_runs/FINAL_20261221/report.md`). The registry key in
`scripts/71_report_figures.py` and the generating function use the same number.
Regenerate all with `..\.venv\Scripts\python.exe -I scripts\71_report_figures.py`,
or one with its key, e.g. `... 71_report_figures.py f9`.

| No. | File | Section | Function (registry key) | Description |
|---|---|---|---|---|
| F1 | F1_study_overview.png | 1.1 | `f1_study_overview` (f1) | Study overview: two substance groups, gene layer, outcome |
| F2 | F2_coverage_by_database.png | 2.1 | `f2_coverage_by_database` (f2) | Records per substance and source database, by substance class |
| F3 | F3_identifier_link_map.png | 2.2 | `f3_identifier_link_map` (f3) | Identifiers used for each join between data types |
| F4 | F4_db_relation_histogram.png | 2.3 | `f4_db_relation_histogram` (f4) | Record counts per database by relation type and evidence grade |
| F5 | F5_cross_grid.png | 3.1 | `f5_cross_grid` (f5) | Shared genes per cross pair across the grid |
| F6 | F6_convergence_level.png | 4.2 | `f6_convergence_level` (f6) | Structural similarity by pair type; gene-family membership by side |
| F7 | F7_neuro_targets.png | 4.2 | `f7_neuro_targets` (f7) | Target-set overlap between depressant classes; records per target |
| F8 | F8_cyp_bridge.png | 4.3 | `f8_cyp_bridge` (f8) | Records per cytochrome isoform and per drug by species |
| F9 | F9_aop_links.png | 4.4 | `f9_aop_links` (f9) | Substance-pathway links per side; nervous-system share of shared key events |
| F10 | F10_concentration_addition.png | 4.5 | `f10_concentration_addition` (f10) | Activity thresholds per insecticide vs depressant range; potency ratios |
| F11 | F11_assay_bias.png | 4.6 | `f11_assay_bias` (f11) | Assay results and active share, all targets vs shared targets |
| F12 | F12_psych_individual.png | 4.7 | `f12_psych_individual` (f12) | Reporting odds ratios by reaction; outcome mention by patient covariate |
| F13 | F13_database_scale.png | 2.1 | `f13_database_scale` (f13) | Usable records per database, evidence-carrying vs queried-only |
| F14 | F14_claim_requirements.png | 5 | `f14_claim_requirements` (f14) | What a synergy claim requires, and what these data reach |

The renderer (`scripts/70_render_report.py`) renumbers captions by order of appearance;
the numbers above are the identifiers in the confirmed report, taken from the FIGURES
registry in `skill/neuro-mixture-toxicity-report/scripts/build_inputs.py`.
