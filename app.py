"""Streamlit app: upload a markdown Excel file, clean it, and download results."""

import io

import streamlit as st

from encrypt_utils import encrypt_bytes, import_public_key
from markdown_processor import MissingColumnsError, process_markdowns
from sftp_utils import upload_bytes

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

        st.subheader("Encrypt clean file")
        if "gpg" in st.secrets:
            if st.button("Encrypt clean_markdowns.xlsx"):
                try:
                    recipient_fingerprint = import_public_key(
                        st.secrets["gpg"]["recipient_public_key"]
                    )
                    encrypted_bytes = encrypt_bytes(
                        clean_buffer.getvalue(), recipient_fingerprint
                    )
                except Exception as exc:
                    st.error(f"Failed to encrypt the file: {exc}")
                else:
                    st.success("File encrypted. Download it below.")
                    st.download_button(
                        "Download clean_markdowns.xlsx.gpg",
                        data=encrypted_bytes,
                        file_name="clean_markdowns.xlsx.gpg",
                        mime="application/octet-stream",
                    )

                    if "sftp" in st.secrets:
                        sftp_conf = st.secrets["sftp"]
                        try:
                            upload_bytes(
                                encrypted_bytes,
                                remote_path=sftp_conf["remote_path"],
                                host=sftp_conf["host"],
                                username=sftp_conf["username"],
                                port=int(sftp_conf.get("port", 22)),
                                password=sftp_conf.get("password"),
                                private_key_str=sftp_conf.get("private_key"),
                                private_key_passphrase=sftp_conf.get(
                                    "private_key_passphrase"
                                ),
                            )
                        except Exception as exc:
                            st.error(f"Encrypted, but SFTP delivery failed: {exc}")
                        else:
                            st.success(
                                f"Also sent to {sftp_conf['host']}:{sftp_conf['remote_path']}"
                            )
        else:
            st.caption(
                "Encryption isn't configured. Add a `gpg` section to "
                ".streamlit/secrets.toml (see .streamlit/secrets.toml.example) "
                "with a recipient's public key to enable it."
            )
