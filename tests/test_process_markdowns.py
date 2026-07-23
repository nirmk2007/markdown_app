"""Simple end-to-end check of process_markdowns() against the sample file.

Run with: python -m tests.test_process_markdowns
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from create_sample_file import create_sample_file
from markdown_processor import process_markdowns

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def run():
    sample_path = create_sample_file(os.path.join(OUTPUT_DIR, "sample_input.xlsx"))
    clean_path = os.path.join(OUTPUT_DIR, "clean_markdowns.xlsx")
    exceptions_path = os.path.join(OUTPUT_DIR, "exceptions_report.xlsx")

    clean_df, exceptions_df = process_markdowns(sample_path, clean_path, exceptions_path)

    assert len(clean_df) == 6, f"expected 6 clean rows, got {len(clean_df)}"
    assert len(exceptions_df) == 6, f"expected 6 exception rows, got {len(exceptions_df)}"

    # every clean date should now match MM/DD/YYYY
    import re

    date_pattern = re.compile(r"^\d{2}/\d{2}/\d{4}$")
    for value in clean_df["date"]:
        assert date_pattern.match(value), f"date not normalized: {value!r}"

    expected_dates = [
        "01/05/2024",
        "01/06/2024",
        "01/07/2024",
        "01/08/2024",
        "01/09/2024",
        "01/14/2024",
    ]
    assert list(clean_df["date"]) == expected_dates, clean_df["date"].tolist()

    # markdown_value of 0 must NOT be treated as blank
    assert 107 in clean_df["store_number"].values

    # exceptions report should explain why each row was pulled out
    assert "exception_reason" in exceptions_df.columns
    assert all(exceptions_df["exception_reason"].str.len() > 0)

    # the garbled date row (store 108) should be flagged, not silently blanked
    garbled_row = exceptions_df[exceptions_df["store_number"] == 108].iloc[0]
    assert "unparseable date" in garbled_row["exception_reason"]

    # the blank date row (store 109) should also be flagged, not treated as valid
    blank_date_row = exceptions_df[exceptions_df["store_number"] == 109].iloc[0]
    assert "blank date" in blank_date_row["exception_reason"]

    print("All checks passed.")
    print(f"Clean rows: {len(clean_df)} -> {clean_path}")
    print(f"Exception rows: {len(exceptions_df)} -> {exceptions_path}")


if __name__ == "__main__":
    run()
