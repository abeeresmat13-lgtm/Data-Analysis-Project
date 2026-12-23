# DataLens Studio — Automated Data Analysis & Visualization Platform

A Streamlit web app that analyses **any** CSV or Excel dataset without changing the source code.
Every column list, chart option and statistic is derived from the uploaded file.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Works offline after installation. Excel workbooks with several sheets (e.g. *Data*, *Data description*,
*questions for answering*) show a sheet selector; the sheet called *Data* is picked by default.

## Project structure (modular)

```
app.py                      entry point: page config, sidebar (upload, navigation, filters, undo), routing
.streamlit/config.toml      colour theme
modules/
  config.py                 palette, section registry, constants
  theme.py                  CSS + Plotly template (one visual identity)
  ui.py                     KPI cards, tables, charts, error guard (@guarded)
  state.py                  session state, undo history, change log, memoisation
  loader.py                 CSV / TSV / Excel reading, encoding + delimiter detection, sheet list
  typing_utils.py           automatic data-type detection and wrong-type suggestions
  profiling.py              df.info, column summary, automatic data-quality report
  cleaning.py               missing values, duplicates, dtypes, IQR outliers, text cleaning
  eda.py                    statistics, frequencies, group-by, correlation, column relationships
  viz.py                    figure builders for the 7 chart types
  preprocessing.py          label encoding, one-hot encoding, StandardScaler, MinMaxScaler
  filters.py                interactive filters (numeric, category, date, text)
  reports.py                CSV / Excel / PDF / HTML / ZIP exports
  sections/                 one file per page: dashboard, explorer, cleaning_page, eda_page,
                            viz_page, preprocessing_page, export_page
```

All data functions are pure (they return new DataFrames), so they can be tested without Streamlit.

## Requirements checklist

| Requirement | Where |
|---|---|
| Upload CSV / Excel | Sidebar uploader (CSV, TSV, XLSX, XLS, sheet selector) |
| Dimensions, columns + dtypes, first/last rows, numeric & categorical columns, descriptive statistics | **Data Explorer** |
| Detect missing values | Data Cleaning › Missing Values; Dashboard |
| Handle missing values with different strategies | Smart, mean, median, mode, constant, ffill, bfill, interpolate, drop rows, drop columns |
| Detect and remove duplicates | Data Cleaning › Duplicates (all columns or a subset; keep first / last / none) |
| Convert data types | Data Cleaning › Data Types (manual + automatic suggestions) |
| Detect outliers with the IQR method | Data Cleaning › Outliers (IQR): table, box plot, remove / cap / set to missing |
| User selects cleaning operations | Data Cleaning › Quick Clean (tick the operations, run together) |
| Mean, median, mode, std, min, max | EDA › Descriptive statistics |
| Frequency distributions | EDA › Frequency distributions (bins for numbers, multi-answer splitting) |
| Group-by and aggregation | EDA › Group-by & aggregation (CSV download) |
| Correlation analysis | EDA › Correlation analysis (Pearson / Spearman, heatmap, ranked pairs) |
| Relationships between selected columns | EDA › Column relationships (Pearson/Spearman, ANOVA/Kruskal, chi-square + Cramér's V) |
| Histogram, Bar, Pie, Box, Scatter, Line, Correlation Heatmap | **Visualization** (user picks chart type and columns) |
| Label Encoding, One-Hot Encoding, StandardScaler, MinMaxScaler | **Data Preprocessing** (configurable, with before/after preview) |
| Sections: Dashboard, Data Explorer, Data Cleaning, EDA, Visualization, Preprocessing, Export | Sidebar navigation |
| Download cleaned data as CSV / Excel | Export & Download |
| Export an analysis report | Export & Download (PDF and HTML) |
| Download generated visualizations | HTML per chart, PNG (if Kaleido is available), ZIP of the gallery |

### Bonus features
- **Automatic data-quality report** with a 0–100 score (Dashboard and report).
- **PDF report generation.**
- **Advanced interactive filtering** (sidebar; affects Explorer, EDA, Visualization, Dashboard, Export).
- **Modular code architecture** (see above).
- **Automatic data-type detection** (numbers, dates and yes/no stored as text).
- **Improved error handling**: every page is wrapped in `@guarded`; bad input shows a message instead of a crash.
- Extras: undo history, change log, multi-answer column splitting (`A;B;C` survey answers).

## How the app stays dynamic
- Column groups (numeric / categorical / datetime / text-id) are inferred from dtypes and value counts.
- Widgets are built from those groups; pages that cannot work (e.g. no numeric columns) show a hint.
- Encoding, delimiter and sheet are detected; duplicate or blank column names are repaired.
- Large files: scatter and line charts are sampled, heavy results are cached per dataset version.

## Notes
- PNG export uses Kaleido, which needs Chrome (`plotly_get_chrome`). Without it, HTML downloads and the PDF
  (tables only) still work.
- `.xls` files need `xlrd` (included in `requirements.txt`).
- The PDF uses built-in fonts, so non-Latin characters are replaced by `?` there (CSV / Excel / HTML are unaffected).
