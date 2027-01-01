# GEO BRAIN Open

Open-source AI and geostatistical research for mineral exploration.

## Mission

Make reproducible geological modeling and exploration research more accessible to geologists, researchers and students, especially in settings with limited connectivity or computing resources.

## Research scope

- Synthetic 3D mineral deposits and heterogeneous gold mineralization.
- Geostatistics, spatial validation and uncertainty quantification.
- Competing geological hypotheses: structural controls, lithological contacts and overlapping mineralization.
- Exploration targeting and drilling optimization.
- Offline-capable workflows and optional AI assistance.

## Project status

Early-stage research and development. These are research objectives, not a claim that all features are implemented or validated. Synthetic experiments do not establish performance on real deposits. The project is not yet a validated production resource-estimation tool.

## Reproducibility and data policy

The public project is intended to use synthetic or explicitly authorized public data only. Research contributions should document assumptions, random seeds, evaluation metrics, limitations and negative results. Confidential operational data must not be committed.

## Development priorities

1. Reproducible benchmarks and automated tests.
2. Documented geological modeling and uncertainty workflows.
3. Portable Windows distribution and reliable release automation.
4. Optional local and API-based AI providers with explicit data-sharing controls.

## Open-source maintenance

The project welcomes constructive issues and contributions. Priorities include code review, test coverage, documentation, dependency security and reproducible releases. AI coding assistance, including Codex, could help the maintainer carry out these tasks.

## Contributing

Use GitHub Issues to propose improvements or report problems. Include reproducible steps and synthetic examples where possible. Do not upload confidential geological data.

## Quick start (research demo)

From the repository root with Python 3.10 or newer:

```sh
python -m research.demo --output demo.csv --spacing 8 --seed 42
python -m unittest discover -s tests -v
```

The demo uses only the Python standard library and exports a synthetic **2D** section, not a 3D resource model. Choose spacing 6, 8 or 10 m. Existing output files are never overwritten. The CSV contains x, depth and gold grade in g/t. No network or API key is required. Windows executable packaging remains a development goal.
