"""Streamlit app: upload a markdown Excel file, clean it, and download results."""

import io

import streamlit as st

from encrypt_utils import decrypt_bytes, encrypt_bytes, import_public_key
from markdown_processor import MissingColumnsError, process_markdowns
from sftp_utils import upload_bytes

st.set_page_config(page_title="Markdown Cleaner", page_icon="🧹")

st.title("Markdown Cleaner")
st.write(
    "Upload an Excel file with `store_number`, `date`, and `markdown_value` "
    "columns. Dates are normalized to MM/DD/YYYY, and any row with a blank "
    "store number, blank markdown value, blank date, or unparseable date is "
    "pulled into a separate exceptions report."
)

uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx", "xls"])

if uploaded_file is not None:
    # Reset any previously encrypted result when a genuinely new file is
    # uploaded, so a stale download doesn't linger from the last file.
    if st.session_state.get("last_uploaded_file_id") != uploaded_file.file_id:
        st.session_state.encrypted_bytes = None
        st.session_state.last_uploaded_file_id = uploaded_file.file_id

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
                    st.session_state.encrypted_bytes = encrypt_bytes(
                        clean_buffer.getvalue(), recipient_fingerprint
                    )
                except Exception as exc:
                    st.error(f"Failed to encrypt the file: {exc}")
                    st.session_state.encrypted_bytes = None

            # Rendered outside the button block so the download button
            # (which itself triggers a rerun) doesn't vanish after one click.
            if st.session_state.get("encrypted_bytes"):
                st.success("File encrypted. Download it below.")
                st.download_button(
                    "Download clean_markdowns.xlsx.gpg",
                    data=st.session_state.encrypted_bytes,
                    file_name="clean_markdowns.xlsx.gpg",
                    mime="application/octet-stream",
                )

                if "sftp" in st.secrets and st.button("Send via SFTP"):
                    sftp_conf = st.secrets["sftp"]
                    try:
                        upload_bytes(
                            st.session_state.encrypted_bytes,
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
                        st.error(f"SFTP delivery failed: {exc}")
                    else:
                        st.success(
                            f"Sent to {sftp_conf['host']}:{sftp_conf['remote_path']}"
                        )
        else:
            st.caption(
                "Encryption isn't configured. Add a `gpg` section to "
                ".streamlit/secrets.toml (see .streamlit/secrets.toml.example) "
                "with a recipient's public key to enable it."
            )

st.subheader("Decrypt a file")
with st.expander("Decrypt an encrypted .gpg file"):
    st.caption(
        "For verifying that an encrypted file decrypts correctly. Your "
        "private key and passphrase are used once for this operation and "
        "are never stored."
    )
    encrypted_upload = st.file_uploader(
        "Upload .gpg file", type=["gpg"], key="decrypt_uploader"
    )
    private_key_text = st.text_area(
        "Private key (ASCII-armored)", height=150, key="decrypt_private_key"
    )
    decrypt_passphrase = st.text_input(
        "Passphrase", type="password", key="decrypt_passphrase"
    )

    if st.button("Decrypt"):
        if not encrypted_upload or not private_key_text:
            st.error("Please provide both the encrypted file and the private key.")
        else:
            try:
                st.session_state.decrypted_bytes = decrypt_bytes(
                    encrypted_upload.getvalue(), private_key_text, decrypt_passphrase
                )
                st.session_state.decrypted_file_name = (
                    encrypted_upload.name.removesuffix(".gpg")
                    if encrypted_upload.name.endswith(".gpg")
                    else f"decrypted_{encrypted_upload.name}"
                )
            except Exception as exc:
                st.error(f"Decryption failed: {exc}")
                st.session_state.decrypted_bytes = None

    if st.session_state.get("decrypted_bytes"):
        st.success("File decrypted. Download it below.")
        st.download_button(
            "Download decrypted file",
            data=st.session_state.decrypted_bytes,
            file_name=st.session_state.get("decrypted_file_name", "decrypted_output"),
            mime="application/octet-stream",
            key="download_decrypted",
        )
