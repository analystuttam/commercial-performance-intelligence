# Data

The raw data is **not committed** to this repository (it is 45 MB, and the source should be cited at its origin).

## Source
Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
Licence: Creative Commons Attribution 4.0 International (CC BY 4.0).

The data comes from a UK-based online retailer of giftware. Many of its customers are wholesalers. **It is not Nestlé or Nespresso data.**

## Setup
1. Download the zip from https://archive.ics.uci.edu/dataset/502/online+retail+ii
2. Unzip it and place the file here: `data/raw/online_retail_II.xlsx`
3. Run `notebooks/01_data_cleaning_and_exploration.ipynb`

## Folders
| Folder | Contents | In Git? |
|---|---|---|
| `raw/` | Original Excel file, never edited | No |
| `interim/` | Parquet cache of the stacked raw sheets (speed only) | No |
| `processed/` | Clean analytical tables produced by the notebook (Phase 3) | No (reproducible) |
