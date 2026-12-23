"""Global constants: names, colour palette and section registry."""

APP_NAME = "DataLens Studio"
TAGLINE = "Automated Data Analysis & Visualization Platform"

# --- Palette -----------------------------------------------------------------
INK = "#170B3B"      # deep indigo ink (text + sidebar)
MIST = "#F4F0FF"     # page canvas
PAPER = "#FFFFFF"    # cards
MUTED = "#5E5A8C"
LINE = "#DCD3FF"

VIOLET = "#7B2FFF"
TEAL = "#00C2C7"
PINK = "#FF2E93"
AMBER = "#FFB400"
BLUE = "#2D5BFF"
GREEN = "#00C46A"
CORAL = "#FF5A36"

# Chart colour cycle (same hues as the section colours, so charts feel part of the app)
PALETTE = [VIOLET, TEAL, PINK, AMBER, BLUE, GREEN, CORAL, "#B28CFF", "#6FE3E6", "#FF8FC7"]
DIVERGING = [[0.0, BLUE], [0.5, "#FFFFFF"], [1.0, CORAL]]
SEQUENTIAL = [[0.0, "#CFC5FF"], [1.0, VIOLET]]

# Every section owns one hue: buttons, tabs and accents switch to it on that page.
SECTIONS = {
    "Dashboard": ("🏠", VIOLET, "Dataset health, key numbers and the automatic quality report."),
    "Data Explorer": ("🔍", TEAL, "Dimensions, column types, first and last rows, descriptive statistics."),
    "Data Cleaning": ("🧼", AMBER, "Missing values, duplicates, data types and IQR outliers."),
    "Exploratory Data Analysis": ("📊", BLUE, "Statistics, frequencies, group-by, correlations and column relationships."),
    "Visualization": ("🎨", PINK, "Seven chart types, driven by the columns you pick."),
    "Data Preprocessing": ("⚙️", GREEN, "Missing data, label / one-hot encoding, standard and min-max scaling."),
    "Export & Download": ("📦", CORAL, "Cleaned data (CSV / Excel), analysis report and charts."),
}

MAX_HISTORY = 5          # undo steps kept in memory
MAX_PLOT_POINTS = 20000  # sample size for scatter / line charts
TYPE_TEXT = "text / id"
