# Fatal-Crash Recall Under Regional and Temporal Shift

State-level road-accident severity prediction using MoRTH aggregate data from 2022–2024. The project evaluates models under random split, unseen-state, unseen-region and future-year protocols, includes a persistence baseline, a deployment-risk/failure predictor, and an exploratory intervention recommender.

## Folder structure
- `code/` — training code and optional data-extraction scripts
- `data/` — state-year dataset
- `results/` — result workbook and plots
- `paper/` — project paper
- `slides/` — presentation (PPTX and PDF)

## Setup
Python 3.9+ recommended. From the repository root run:
```bash
pip install -r requirements.txt
```

## Run the models
```bash
python code/train_models.py
```
The script reads the Excel dataset from `data/` and saves/updates the results workbook and three figures in `results/`.

## Main results
Random-split evaluation appears reasonably strong (R² roughly 0.28–0.49 for learned models), but learned models perform poorly on unseen states and regions. The persistence baseline using a state's own historical severity index achieves R² about 0.975. These results suggest random-split validation alone does not establish transferability to new states or regions. See the paper and `results/Model_Results.xlsx` for details.

## Data
The included data are aggregate state/year features based on Ministry of Road Transport and Highways reports. They are not individual crash records.
