# Student clustering comparison

Operations Research final project — Faculty of Exact Sciences, UNICEN.

The project compares how **the same students are grouped by hierarchical clustering, K-Means and DBSCAN using the original academic features**. It examines group sizes, membership and academic profiles to identify preserved, split or merged groups and students classified as noise. Hierarchical labels are a comparison reference, not ground truth, and are never K-Means or DBSCAN input features.

## Current reference

The fixed analysis date is `2025-08-26`. The input contains 2,587 students and ten original features, including the dropout indicator; 1,579 students have `deserto=1`.

| Method | Reference settings | Groups | Noise | Silhouette |
|---|---|---:|---:|---:|
| Hierarchical | Euclidean distance, Ward, height 35 | 7 | 0 | 0.407122 |
| K-Means | k=7, 25 initializations, seed 123 | 7 | 0 | 0.431787 |
| DBSCAN | eps=1.5, min_samples=5 | 2 | 200 (7.7%) | 0.401193 over 2,387 non-noise students |

The hierarchical R-to-Python migration was verified for five analysis dates. At `2025-08-26`, the hierarchical clustering reproduces the cluster profiles published by Clementi and Salias, so all three methods receive the input of the original study. Explorations recorded in October 2026 used `2026-10-01`, where the fixed 2023 activity window marks 2,513 students as dropouts; pass `--date 2026-10-01` to reproduce them. DBSCAN exploration is complete without adopting it as the selected segmentation. K-Means experiments retain all original features and investigate parameter, initialization and sampling sensitivity. See the [research documentation](docs/README.md) and the [report draft](docs/referencias/informe.md).

## Setup and commands

Use Python 3.11 and uv. Original CSV files must be available locally under `data/`:

- `001_alumnos.csv`
- `002_regularidades.csv`
- `003_historia_academica.csv`
- `000_materias_planes.csv`

```bash
uv sync
uv run python main.py --date 2025-08-26 --output output
```

`--date` takes precedence over `ANALYSIS_DATE`, then defaults to `2025-08-26`. The original last-year activity indicator still refers to 2023; changing the analysis date does not shift that window.

The main pipeline runs all three reference methods and the five fixed DBSCAN cases. Add `--compare` to also produce the profile comparison between hierarchical and K-Means groups (see [Profile comparison](#profile-comparison)). To change the individual DBSCAN fit:

```bash
uv run python main.py --eps 0.8 --min-samples 10 --output output/local-comparison
```

These settings are exploratory. `min_samples` includes the observation itself; the fixed cases retain their own settings.

## Independent K-Means experiments

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 uv run python -m src.runs.kmeans_experiments --date 2025-08-26 --output output/k-means/exploration
```

The protocol tests k=5 through 9, 100 initializations and thirty fixed seeds: 123 and 0 through 28. If the minimum pairwise ARI for a k is below 0.95, it repeats those seeds with 200 initializations. The threshold controls repetition, not acceptance. Thread limits make runtime more predictable without changing the academic protocol.

For a smaller explicit experiment:

```bash
uv run python -m src.runs.kmeans_experiments --k 6 7 --seeds 123 0 1 --n-init 100 --n-init-control 200 --output output/k-means/local-experiment
```

Each k/n_init exports its lowest-inertia representative, breaking ties by declared seed order. No configuration is automatically selected as the academic winner. The main pipeline continues to use its original k=7/n_init=25/seed=123 reference.

Experiment outputs include `protocol.json`, `metrics.csv`, `stability.csv`, `seed_pairs.csv` and `all_assignments.csv`. Each representative directory contains assignments, means, distributions, quartiles, standardized centers, Silhouette diagnostics, intersection profiles, correspondence tables, fragmentation and merge tables, and profile persistence across seeds. Figures include `plots/correspondence.png`, with membership counts and percentages normalized within each hierarchical row.

Pairwise ARI measures overall initialization sensitivity. Group matching maximizes overlap before measuring retention and Jaccard; this avoids treating label numbers as identities. These experiments do not measure stability against changes in sample composition.

## Profile comparison

`--compare` adds a fifth stage to the main pipeline. It validates K-Means and explains, profile by profile, how students move between the hierarchical groups and the K-Means groups:

```bash
uv run python main.py --date 2025-08-26 --output output --compare
```

`--compare-k` selects the k values, separated by spaces or commas. The default `6 7` covers the two solutions studied: k=6 is the most stable K-Means solution and k=7 matches the hierarchical group count. For example:

```bash
uv run python main.py --date 2025-08-26 --output output --compare --compare-k 6,7,8
```

Each k is fitted with 200 initializations and 30 seeds, then refitted on 20 subsamples of 80 % of the students. On the development machine, the whole pipeline with `--compare` took 73 s for k=6 and 7, and 1 min 41 s for k=6, 7 and 8. Setting `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` keeps runtimes predictable without changing results. The stage writes:

- `output/k-means/validation/`: the validation run (assignments, seed and subsample stability, figures and an aggregate bundle).
- `output/comparison/`: shared tables:
  - `population.csv`: population totals and students nearer another hierarchical center than their own;
  - `hierarchical_profiles.csv`: hierarchical profiles;
  - `solutions.csv`: separation, stability and migration totals of each k;
  - `silhouette_by_k.csv`: Silhouette by number of groups for Ward and K-Means.
- `output/comparison/k<k>/`, for each k:
  - `kmeans_profiles.csv` and `correspondence.csv`: K-Means profiles and correspondence cells;
  - `flows.csv`: every hierarchical x K-Means flow, with feature means and the students already nearer another hierarchical center;
  - `balance_J1.csv`, `balance_J4.csv` and `balance_J7.csv`: who stays in, leaves or joins each studied profile;
  - `fragmentation_J<g>.csv`: destinations of hierarchical groups without a K-Means equivalent;
  - `contributions/`: per-feature contributions explaining each change of group, with figures in `plots/`.

A contribution is the mean of `(x_f − c_origin,f)² − (x_f − c_destination,f)²` over the students of a flow, using the K-Means standardized centers. Positive values pull students toward the destination. A K-Means group is linked to the hierarchical group with which it shares the most students; this one-to-one matching only names groups. Feature means keep original units, and the files contain group aggregates only.

To re-export the comparison from an existing validation run without refitting:

```bash
uv run python -m src.runs.profile_comparison --validation output/k-means/validation --output output/comparison
```

## English code and original data names

Identifiers, comments, docstrings, errors, CLI options, plot labels and generated output paths use English. Original CSV names, column names and categorical values remain unchanged so the original data can still be read and filtered correctly.

`src/data/constants.py` provides class attributes with English identifiers and original values:

```python
from src.data.constants import AcademicStatus, Columns

dropouts = students[
    students[Columns.ACADEMIC_STATUS] == AcademicStatus.DROPOUT
]
# Columns.ACADEMIC_STATUS refers to the original status column.
# AcademicStatus.DROPOUT contains the original administrative category.
```

`ClassVar[str]` marks these as class attributes. Uppercase names identify constants by convention; Python does not enforce runtime immutability. `Columns.DROPPED_OUT` identifies the computed dropout indicator, which is distinct from the administrative status category.

`src/data/schemas.py` defines the contracts and Pandera validation. English field identifiers use aliases to retain the original DataFrame column names, order, types and validation rules. Report CSV column names also retain their documented values through `CSV_REPORT_COLUMNS`. Original reference documents and historical research artifacts retain their original language and filenames.

The Python API uses English names:

```python
from src.data.preparation import prepare_input
from src.methods.kmeans import analyze
from main import main

entry = prepare_input(analysis_date="2025-08-26")
result = analyze(entry["matrix"], entry["original_values"])
comparison = main(date="2025-08-26", output="output")
```

`ClusteringInput` contains `original_values`, `matrix`, `student_ids` and `analysis_date`. Matrices use sample standardization (`ddof=1`); identifiers and cluster labels are excluded. The original dropout feature is always retained, so group dropout proportions describe membership and do not independently validate dropout prediction.

Method results include `labels`, `summary`, `silhouette`, `silhouette_mean`, `silhouette_population`, `silhouette_reason` and `parameters`, with method-specific diagnostics such as centers/inertia, linkage or neighbor distances. `main()` returns `entry`, `results` (with `hierarchical`, `kmeans`, `dbscan`) and `dbscan_cases`. Runs expose `run_cases(entry, directory)` and return `result` and `cases`.

## Output layout

```text
output/
├── hierarchical/
│   ├── cluster_summary.csv
│   └── plots/                    # PNG; PDF for internal dendrograms and zooms
├── k-means/
│   ├── plots/                    # Reference PNG figures
│   ├── exploration/              # Explicit independent experiments
│   │   ├── reference/
│   │   ├── k<k>_n<n_init>/
│   │   └── protocol.json
│   └── validation/               # --compare: seed and subsample validation
├── dbscan/
│   ├── plots/                    # Includes neighbors.png
│   └── experiments/
│       ├── <case>/plots/
│       └── plots/comparison.png
└── comparison/                   # --compare: hierarchical/K-Means profile comparison
    ├── population.csv
    ├── hierarchical_profiles.csv
    ├── solutions.csv
    ├── silhouette_by_k.csv
    ├── plots/
    └── k<k>/                     # Profiles, flows, balances, contributions, plots
```

`data/*.csv` and generated `output/` artifacts are ignored by Git because they contain original records and student identifiers. Regenerable figures and aggregate tables placed next to research documents (`docs/resultados/figuras/kmeans/` and the generated files in `docs/resultados/kmeans-validation/`) are also ignored. Only written documents are versioned; run the documented commands to recreate the evidence they reference.

## Source organization

```text
main.py                           # CLI for src.runs.comparison
src/
├── data/
│   ├── constants.py              # Original names and categories
│   ├── schemas.py                # Pandera and TypedDict contracts
│   ├── processing.py             # CSV loading, filters and indicators
│   └── preparation.py            # Identity, feature selection, standardization
├── methods/
│   ├── schemas.py                # Typed result contracts
│   ├── hierarchical.py
│   ├── kmeans.py
│   ├── dbscan.py
│   └── lasso.py
└── runs/
    ├── comparison.py             # Common input and method coordination
    ├── hierarchical.py
    ├── kmeans.py                 # Reference run
    ├── kmeans_experiments.py      # Explicit parameter/seed experiments
    ├── kmeans_validation.py       # Seed and subsample stability for k=6–8
    ├── kmeans_report.py           # Spanish validation report rendering
    ├── profile_comparison.py      # Hierarchical/K-Means flows and contributions
    ├── dbscan.py                  # Individual fit and fixed cases
    ├── lasso.py                   # Independent supervised baseline
    ├── schemas.py
    ├── _reporting.py
    └── visualization/
        ├── outputs.py            # Plot bundles and output selection
        ├── saving.py             # Export and close figures
        ├── schemas.py
        ├── correspondence.py
        ├── comparison.py         # Contributions and Silhouette by k
        ├── bars.py
        ├── profiles.py
        ├── silhouette.py
        ├── lines.py
        ├── dendrograms.py
        └── scatter.py
```

Plot functions return `Figure` objects. `save_figure` saves and closes them; output builders return `None`. Internal dendrograms and first-50-observation zooms are diagnostics and do not change the reference assignment. The hierarchical Silhouette curve for k=2 through 15 does not alter the fixed height-35 cut.

LASSO is a separate baseline; its coefficients do not select or weight clustering features:

```bash
ANALYSIS_DATE=2025-08-26 uv run --group antecedentes python -m src.runs.lasso
```

Original R scripts and migration notebooks remain under `Legacy/`.

## Verification

```bash
uv run ruff check main.py src tests
uv run pytest -q
```

Language refactoring must preserve original feature values, row identities, cluster membership and numerical diagnostics.
