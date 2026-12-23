# DataLens Studio: Project Documentation

Automated Data Analysis & Visualization Platform, built with Python and Streamlit.

## 1. Overview

DataLens Studio is a web application that analyses **any** CSV or Excel dataset without changing the source code. Every list of columns, every chart option and every statistic is derived from the uploaded file. The user moves through seven sections: upload, explore, clean, analyse, visualize, preprocess and export.

**Author:** [Your name]  **Course:** [Course name]  **Instructor:** [Instructor]

## 2. Installation and running

Requirements: Python 3.10 or newer.

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens in the browser. Upload a file from the sidebar to begin.

Optional: put a photo named `profile.jpg` (or png, jpeg, webp) in the `assets/` folder and set `OWNER_NAME` and `OWNER_ROLE` at the top of `app.py` to show a profile card in the sidebar.

## 3. Libraries

| Library | Used for |
|---|---|
| streamlit | Web interface, navigation, widgets, downloads |
| pandas, numpy | Data loading and manipulation |
| plotly | Interactive charts |
| scikit-learn | LabelEncoder, StandardScaler, MinMaxScaler |
| scipy | Statistical tests (ANOVA, Kruskal, chi-square) |
| openpyxl, xlrd | Reading and writing Excel files |
| fpdf2 | PDF report |
| kaleido | PNG chart export (optional, needs Chrome) |

## 4. Project structure

```
app.py                      Entry point: page setup, sidebar, routing
.streamlit/config.toml      Colour theme
assets/                     Optional profile photo
modules/
  config.py                 Palette, section registry, constants
  theme.py                  CSS and Plotly template
  ui.py                     KPI cards, tables, charts, error guard
  state.py                  Session state, undo history, change log, caching
  loader.py                 CSV / TSV / Excel reading
  typing_utils.py           Column groups and data-type detection
  profiling.py              Column summary and data-quality report
  cleaning.py               Missing values, duplicates, dtypes, IQR outliers
  eda.py                    Statistics, frequencies, group-by, correlation
  viz.py                    Figure builders for the 7 chart types
  preprocessing.py          Label / one-hot encoding, scaling
  filters.py                Interactive filters
  reports.py                CSV, Excel, PDF, HTML and ZIP exports
  sections/                 One file per page (dashboard, explorer, cleaning_page,
                            eda_page, viz_page, preprocessing_page, export_page)
```

Design rules: `app.py` only wires things together; data functions are pure (they return a new DataFrame), so they can be tested without Streamlit; each page lives in its own file.

## 5. Features by section

### 5.1 Upload
- CSV, TSV, XLSX, XLSM and XLS files.
- Excel workbooks show a sheet selector. The sheet named "Data" is selected by default.
- Encoding (UTF-8 or Latin-1) and delimiter are detected. Blank or duplicate column names are repaired. Fully empty rows and columns are dropped.

### 5.2 Dashboard
Key numbers (rows, columns, numeric and categorical columns, missing cells, duplicates, memory), a column-type chart, and a data-quality score.

### 5.3 Data Explorer
Dimensions, column names and data types, first and last rows, numeric and categorical column lists, and descriptive statistics.

### 5.4 Data Cleaning
- **Missing values:** detection table and strategies: smart, mean, median, mode, constant, forward fill, backward fill, interpolate, drop rows, drop columns.
- **Duplicates:** count, preview and removal on all columns or a subset, keeping the first, the last or none.
- **Data types:** convert any column, with automatic suggestions for numbers, dates and yes/no values stored as text.
- **Outliers (IQR):** bounds are Q1 - k·IQR and Q3 + k·IQR (k = 1.5 by default). Shown as a table and box plot. The user can remove the rows, cap values to the bounds, or set them to missing.
- **Quick Clean:** tick several operations and run them together.

### 5.5 Exploratory Data Analysis
- Descriptive statistics: mean, median, mode, standard deviation, minimum, maximum.
- Frequency distributions, with bins for numeric columns.
- Group-by and aggregation, downloadable as CSV.
- Correlation analysis: Pearson or Spearman, heatmap, ranked pairs.
- Relationships between selected columns: numeric vs numeric, category vs number (ANOVA or Kruskal), category vs category (chi-square and Cramér's V).

### 5.6 Visualization
Histogram, bar, pie, box, scatter, line and correlation heatmap. The user picks the chart type and the columns. Large scatter and line charts are sampled. Each chart can be downloaded.

### 5.7 Data Preprocessing
Missing-data handling, Label Encoding, One-Hot Encoding (with a category limit), StandardScaler and MinMaxScaler (with a custom range). Each step previews the result before it is applied.

### 5.8 Export & Download
Cleaned dataset as CSV or Excel, analysis report (HTML and PDF), individual charts as HTML, and a ZIP of all generated charts.

## 6. How the app adapts to any dataset

1. Columns are grouped into numeric, categorical, datetime and text/id from their dtypes and number of distinct values.
2. Widgets are built from those groups. A page that cannot work shows a hint, for example when there are no numeric columns.
3. Widget state is cleared when the set of columns changes.
4. Heavy results are cached per dataset version, and large plots are sampled.

## 7. Error handling

Every page is wrapped in a guard, so invalid input shows a message instead of crashing the app. File-reading errors are reported in the sidebar.

## 8. Bonus features

Automatic data-quality report with a score, PDF report generation, interactive filtering, modular architecture, automatic data-type detection, and improved error handling. Additional: undo history and change log.

## 9. Limitations

- PNG export needs Kaleido and Chrome. HTML export always works.
- The PDF report uses built-in fonts, so non-Latin characters appear as `?`.
- Data is held in memory, so very large files depend on the available RAM.

## 10. Dataset

The dataset from the assignment (Stack Overflow Developer Survey, Excel with the sheets Data, Data description and questions for answering) is placed in `data/`. [Add the file to this folder before submitting.]
