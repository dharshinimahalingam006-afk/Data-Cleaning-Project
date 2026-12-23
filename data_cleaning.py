import pandas as pd

INPUT_FILE = "messy-orders-sample.csv"
CLEAN_FILE = "orders_clean.csv"
REPORT_FILE = "cleaning_report.txt"

def clean_column_names(df):
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
    )
    return df

def clean_dates(df):
    # Handles ISO, DD/MM/YYYY and written month formats in this supplied file.
    df["order_date"] = pd.to_datetime(
        df["order_date"], format="mixed", dayfirst=True, errors="coerce"
    )
    return df

def clean_cities(df):
    df["city"] = df["city"].astype("string").str.strip().str.title()
    return df

def clean_prices(df):
    # Remove rupee symbols and thousands separators before numeric conversion.
    cleaned = (
        df["unit_price_inr"].astype("string")
        .str.replace(r"[₹,\s]", "", regex=True)
    )
    df["unit_price_inr"] = pd.to_numeric(cleaned, errors="coerce")
    return df

def clean_quantities(df):
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    missing_count = int(df["quantity"].isna().sum())
    # Missing quantities are set to 0 so revenue is not invented or overstated.
    df["quantity"] = df["quantity"].fillna(0)
    return df, missing_count

def clean_statuses(df):
    status_map = {
        "delivered": "Delivered",
        "shipped": "Shipped",
        "returned": "Returned",
        "cancelled": "Cancelled",
        "canceled": "Cancelled",
    }
    df["status"] = (
        df["status"].astype("string").str.strip().str.lower()
        .map(status_map).fillna(df["status"].astype("string").str.strip().str.title())
    )
    return df

def main():
    df = pd.read_csv(INPUT_FILE)
    rows_before = len(df)

    df = clean_column_names(df)

    # Trim whitespace in text fields.
    for column in df.select_dtypes(include=["object", "string"]).columns:
        df[column] = df[column].astype("string").str.strip()

    df = clean_dates(df)
    df = clean_cities(df)
    df = clean_prices(df)
    df, missing_quantities_fixed = clean_quantities(df)
    df = clean_statuses(df)

    duplicates_removed = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    rows_after = len(df)

    df.to_csv(CLEAN_FILE, index=False, date_format="%Y-%m-%d")

    delivered = df[df["status"] == "Delivered"].copy()
    delivered["revenue_inr"] = (
        delivered["quantity"] * delivered["unit_price_inr"]
    )
    revenue_by_city = (
        delivered.groupby("city", dropna=False)["revenue_inr"]
        .sum().sort_values(ascending=False)
    )

    report_lines = [
        "DATA CLEANING REPORT",
        "====================",
        f"Rows before cleaning: {rows_before}",
        f"Rows after cleaning: {rows_after}",
        f"Exact duplicate rows removed: {duplicates_removed}",
        f"Missing quantities replaced with 0: {missing_quantities_fixed}",
        "Changes made:",
        "- Standardized column names and trimmed text whitespace.",
        "- Converted order_date to YYYY-MM-DD date values.",
        "- Standardized city names using title case.",
        "- Converted unit_price_inr to numeric values (removed ₹ and commas).",
        "- Converted quantity to numeric; missing quantities set to 0.",
        "- Standardized order statuses; canceled/cancelled -> Cancelled.",
        "",
        "Revenue by city for Delivered orders (INR):",
    ]
    for city, revenue in revenue_by_city.items():
        report_lines.append(f"{city}: {revenue:.2f}")

    report = "\\n".join(report_lines)
    print(report)
    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        file.write(report + "\\n")

    print(f"\\nSaved: {CLEAN_FILE} and {REPORT_FILE}")

if __name__ == "__main__":
    main()
