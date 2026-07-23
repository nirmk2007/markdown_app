"""Clean uploaded markdown Excel files and split out exception rows."""

import argparse

import pandas as pd

REQUIRED_COLUMNS = ["store_number", "date", "markdown_value"]
DATE_OUTPUT_FORMAT = "%m/%d/%Y"


class MissingColumnsError(ValueError):
    """Raised when the uploaded file is missing one or more required columns."""

    def __init__(self, missing_columns):
        self.missing_columns = missing_columns
        super().__init__(f"Input file is missing required columns: {missing_columns}")


def _is_blank(value) -> bool:
    if pd.isna(value):
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def process_markdowns(
    input_path: str,
    clean_output_path: str = "clean_markdowns.xlsx",
    exceptions_output_path: str = "exceptions_report.xlsx",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read an uploaded markdown Excel file, fix date formatting, and split
    rows with a blank store_number, blank markdown_value, blank date, or
    unparseable date into an exceptions report.

    Writes clean_output_path and exceptions_output_path, and returns the
    (clean_df, exceptions_df) pair for easy testing/inspection.
    """
    df = pd.read_excel(input_path, dtype={"store_number": object})

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        raise MissingColumnsError(missing_columns)

    parsed_dates = pd.to_datetime(df["date"], format="mixed", errors="coerce")
    blank_date = df["date"].apply(_is_blank)
    invalid_date = parsed_dates.isna()  # covers both blank and unparseable dates

    blank_store = df["store_number"].apply(_is_blank)
    blank_markdown = df["markdown_value"].apply(_is_blank)
    is_exception = blank_store | blank_markdown | invalid_date

    clean_df = df.loc[~is_exception].copy()
    exceptions_df = df.loc[is_exception].copy()

    clean_df["date"] = parsed_dates.loc[clean_df.index].dt.strftime(DATE_OUTPUT_FORMAT)

    if not exceptions_df.empty:
        exceptions_df["date"] = parsed_dates.loc[exceptions_df.index].dt.strftime(
            DATE_OUTPUT_FORMAT
        )
        reasons = []
        for idx, row in exceptions_df.iterrows():
            row_reasons = []
            if _is_blank(row["store_number"]):
                row_reasons.append("blank store_number")
            if _is_blank(row["markdown_value"]):
                row_reasons.append("blank markdown_value")
            if blank_date.loc[idx]:
                row_reasons.append("blank date")
            elif invalid_date.loc[idx]:
                row_reasons.append("unparseable date")
            reasons.append("; ".join(row_reasons))
        exceptions_df["exception_reason"] = reasons

    clean_df.to_excel(clean_output_path, index=False, engine="openpyxl")
    exceptions_df.to_excel(exceptions_output_path, index=False, engine="openpyxl")

    return clean_df, exceptions_df


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_path", help="Path to the uploaded Excel file")
    parser.add_argument(
        "--clean-output",
        default="clean_markdowns.xlsx",
        help="Path to write the cleaned Excel file (default: clean_markdowns.xlsx)",
    )
    parser.add_argument(
        "--exceptions-output",
        default="exceptions_report.xlsx",
        help="Path to write the exceptions report (default: exceptions_report.xlsx)",
    )
    args = parser.parse_args()

    clean_df, exceptions_df = process_markdowns(
        args.input_path, args.clean_output, args.exceptions_output
    )
    print(f"Wrote {len(clean_df)} clean rows to {args.clean_output}")
    print(f"Wrote {len(exceptions_df)} exception rows to {args.exceptions_output}")


if __name__ == "__main__":
    main()
