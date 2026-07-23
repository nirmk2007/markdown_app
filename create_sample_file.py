"""Generate a messy sample Excel file for exercising process_markdowns()."""

from datetime import datetime

import pandas as pd

SAMPLE_ROWS = [
    # normal row, ISO date string
    {"store_number": 101, "date": "2024-01-05", "markdown_value": 15.5},
    # normal row, US-style slash date
    {"store_number": 102, "date": "01/06/2024", "markdown_value": 20.0},
    # real datetime object (as if typed via Excel's date picker)
    {"store_number": 103, "date": datetime(2024, 1, 7), "markdown_value": 12.25},
    # day-month-year text with month name
    {"store_number": 104, "date": "8-Jan-2024", "markdown_value": 9.99},
    # compact numeric date
    {"store_number": 105, "date": "20240109", "markdown_value": 5.0},
    # blank store_number -> should land in exceptions
    {"store_number": None, "date": "2024-01-10", "markdown_value": 7.5},
    # blank markdown_value -> should land in exceptions
    {"store_number": 106, "date": "2024-01-11", "markdown_value": None},
    # whitespace-only store_number -> should land in exceptions
    {"store_number": "   ", "date": "2024-01-12", "markdown_value": 3.0},
    # both blank -> should land in exceptions
    {"store_number": None, "date": "2024-01-13", "markdown_value": None},
    # markdown_value of 0 is a real value, not blank -> should stay clean
    {"store_number": 107, "date": "2024-01-14", "markdown_value": 0},
    # garbled, unparseable date -> should land in exceptions
    {"store_number": 108, "date": "not-a-real-date", "markdown_value": 4.5},
    # blank date -> should land in exceptions
    {"store_number": 109, "date": None, "markdown_value": 6.0},
]


def create_sample_file(output_path: str = "sample_input.xlsx") -> str:
    df = pd.DataFrame(SAMPLE_ROWS)
    df.to_excel(output_path, index=False, engine="openpyxl")
    return output_path


if __name__ == "__main__":
    path = create_sample_file()
    print(f"Wrote sample file to {path}")
