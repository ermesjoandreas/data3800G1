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
notebooks/         the pipeline: data, modelling, GenAI (run these)
src/               the same data steps as plain scripts
models/            trained model written by 02_modelling (not in git)
figures/           figures and tables produced by the code
```

## Environment

Tested with:

| Component | Version |
|---|---|
| Python | 3.12.14 |
| pandas | 3.0.6 |
| numpy | 2.5.4 |
| scikit-learn | 1.9.1 |
| requests | 2.34.2 |
| Ollama | 0.34.3, model `gemma4:e4b` |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

For the GenAI notebook, install [Ollama](https://ollama.com) and download the model once:

```bash
ollama pull gemma4:e4b
```

Ollama runs locally, so no API key or internet connection is needed. If Ollama is not running, `03_genai.ipynb` still runs and prints the model's numbers without the written explanation.

## Running the pipeline

Start Jupyter from the project folder (`data3800G1/`) and run the notebooks in order, each with **Restart & Run All**:

```bash
jupyter notebook
```

| Notebook | What it does | Reads | Writes |
|---|---|---|---|
| `01_data.ipynb` | Loads both ESS rounds, cleans them, keeps shared countries, explores alcohol and GP visits | `data/raw/*.csv` | `data/processed/ess*_renset.csv`, `figures/` |
| `02_modelling.ipynb` | Baseline against logistic regression, decision tree, random forest and k-NN, with and without alcohol features; confusion matrix and feature importance | `data/processed/ess_renset.csv` | `models/gp_visit_model.joblib`, `figures/` |
| `03_genai.ipynb` | Predicts for one person and has a local language model explain the prediction in plain language | `models/gp_visit_model.joblib` | nothing |

Each notebook depends on the one before it. The split into train, validation and test uses a fixed `random_state`, so the results are the same on every run.

### Running the data steps as scripts

The scripts in `src/` do the same as `01_data.ipynb`. Run from the project folder:

```bash
python src/3_innlesing.py           # inspect missing-value codes in round 11 (changes nothing)
python src/4_rensing.py             # clean both rounds and keep shared countries
python src/5_utforsking.py          # tables -> figures/*.csv
python src/6_visualisering.py       # figure: GP visits by age and alcohol use
python src/6_visualisering_land.py  # figure: drinkers vs non-drinkers per country
```

`4_rensing.py` and `01_data.ipynb` write the same three files to `data/processed/`:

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
- The numbered notebooks (`01_`, `02_`, `03_`) are the shared pipeline. Personal notebooks get your name or the task in the file name, to avoid merge conflicts.
- Never commit anything in `data/`.

## Group

- Andreas Morgan Ermesjø
- Øyvind Runde
- Jonas Haugedal
- Jesper Østervold
