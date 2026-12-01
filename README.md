# Alcohol consumption and use of healthcare services (ESS rounds 7 and 11)

DATA3800 Introduction to Data Science with Scripting, OsloMet, autumn 2026. Group 1.

## Research question

How does alcohol consumption relate to the use of healthcare services, when controlling for gender and age?

## Data

European Social Survey, two rounds. Both have the same alcohol and health questions, with the same variable names and missing-value codes:

| Round | Fieldwork | File |
|---|---|---|
| 7 | 2014–15 | `ESS7e02_3.csv` |
| 11 | 2023–24 | `ESS11e04_2.csv` |

The data is **not** included in this repository. ESS conditions of use do not allow redistribution, and the files are too large for git.

1. Download ESS round 7 and round 11 (CSV) from the [ESS Data Portal](https://ess.sikt.no/).
2. Unzip them and put `ESS7e02_3.csv` and `ESS11e04_2.csv` in `data/raw/`.
3. Each zip comes with a codebook (`... codebook.html`). Keep it next to its CSV.

### Countries

To compare the rounds, the cleaning keeps only the 19 countries that took part in both:
AT, BE, CH, DE, EE, ES, FI, FR, GB, HU, IE, IL, LT, NL, NO, PL, PT, SE, SI.

- Dropped from round 7: CZ, DK
- Dropped from round 11: BG, CY, GR, HR, IS, IT, LV, ME, RS, SK, UA

This leaves only Spain and Portugal in the "Sør" (South) region. Israel is kept but is outside the European region comparison.

## Project structure

```
data/raw/          original ESS files, never edited (not in git)
data/processed/    cleaned data produced by the code (not in git)
src/               pipeline code (loading, cleaning, analysis)
notebooks/         exploration
figures/           figures produced by the code
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running the pipeline

Run from the project folder (`data3800G1/`):

```bash
python src/3_innlesing.py           # inspect missing-value codes in round 11 (changes nothing)
python src/4_rensing.py             # clean both rounds and keep shared countries
python src/5_utforsking.py          # tables -> figures/*.csv
python src/6_visualisering.py       # figure: GP visits by age and alcohol use
python src/6_visualisering_land.py  # figure: drinkers vs non-drinkers per country
```

`4_rensing.py` writes three files to `data/processed/`:

| File | Contents |
|---|---|
| `ess7_renset.csv` | Round 7, cleaned, shared countries |
| `ess11_renset.csv` | Round 11, cleaned, shared countries |
| `ess_renset.csv` | Both rounds combined, with an `essround` column (7 or 11) |

The exploration and figure scripts read `ess_renset.csv`, so they use both rounds together unless you filter on `essround`.

## Models and API

Run `notebooks/02_modelling.ipynb` to train the models. It saves all ten trained pipelines (five models × two feature sets) to `models/`, plus `models/manifest.json` with their validation scores. `models/` is not in git, so each person runs the notebook once.

Start the API from the project folder:

```bash
uvicorn src.service.app:app --reload
```

Interactive docs are at http://127.0.0.1:8000/docs.

| Endpoint | What it does |
|---|---|
| `GET /health` | status and number of loaded models |
| `GET /models` | all models with validation scores, and which one is best |
| `GET /models/{id}` | one model |
| `POST /predict?model={id}` | predict for one person (default: best model) |
| `POST /predict/batch?model={id}` | predict for a list of people |
| `POST /predict/compare` | run one person through every model |

Example body: `{"agea": 45, "gndr": 2, "cntry": "NO", "alcfreq": 4, "alcbnge": 4, "alcwkdy": 0, "alcwknd": 24}`. The alcohol fields are optional.

### Running the API in Docker

The image contains only the API code and the trained models, so run the notebook first. The models are copied in at build time, so rebuild after retraining.

```bash
docker compose up --build -d     # build and start on http://localhost:8000
docker compose logs -f           # follow the logs
docker compose down              # stop
```

`src/service/requirements.txt` pins the package versions inside the container. scikit-learn, numpy, scipy and joblib must match the versions the models were trained with (`sklearn_version` in `models/manifest.json`). If you train with newer versions, update the pins.

## Workflow

- Work on your own branch and merge into `main` with a pull request.
- Shared code goes in `src/`. Notebooks are personal, so name them after yourself or the task to avoid merge conflicts.
- Never commit anything in `data/`.

## Group

- Andreas Morgan Ermesjø
- Øyvind Runde
- Jonas Haugedal
- Jesper Østervold
