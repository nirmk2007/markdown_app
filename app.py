"""Streamlit app: upload a markdown Excel file, clean it, and download results."""

import io

import streamlit as st

from markdown_processor import MissingColumnsError, process_markdowns

st.set_page_config(page_title="Markdown Cleaner", page_icon="🧹")

st.title("Markdown Cleaner")
st.write(
    "Upload an Excel file with `store_number`, `date`, and `markdown_value` "
    "columns. Dates are normalized to MM/DD/YYYY, and any row with a blank "
    "store number or blank markdown value is pulled into a separate "
    "exceptions report."
)

uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx", "xls"])

if uploaded_file is not None:
    clean_buffer = io.BytesIO()
    exceptions_buffer = io.BytesIO()

    try:
        clean_df, exceptions_df = process_markdowns(
            uploaded_file, clean_buffer, exceptions_buffer
        )
    except MissingColumnsError as exc:
        st.error(
            "This file is missing one or more required columns: "
            f"{', '.join(exc.missing_columns)}. "
            "Please check the column headers and try again."
        )
    except Exception:
        st.error(
            "Something went wrong reading this file. Make sure it's a valid "
            "Excel file (.xlsx or .xls) with the expected columns and try again."
        )
    else:
        total_rows = len(clean_df) + len(exceptions_df)

        st.subheader("Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("Total rows processed", total_rows)
        col2.metric("Clean rows", len(clean_df))
        col3.metric("Exception rows", len(exceptions_df))

        st.download_button(
            "Download clean_markdowns.xlsx",
            data=clean_buffer.getvalue(),
            file_name="clean_markdowns.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.download_button(
            "Download exceptions_report.xlsx",
            data=exceptions_buffer.getvalue(),
            file_name="exceptions_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
