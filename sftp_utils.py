"""Upload a file to a remote server over SFTP."""

import io

import paramiko

_KEY_CLASSES = (paramiko.RSAKey, paramiko.Ed25519Key, paramiko.ECDSAKey)


def _load_private_key(
    private_key_str: str | None = None,
    private_key_path: str | None = None,
    passphrase: str | None = None,
) -> paramiko.PKey:
    if private_key_str:
        source = lambda cls: cls.from_private_key(io.StringIO(private_key_str), password=passphrase)
    elif private_key_path:
        source = lambda cls: cls.from_private_key_file(private_key_path, password=passphrase)
    else:
        raise ValueError("Must provide either private_key_str or private_key_path")

    last_error = None
    for key_cls in _KEY_CLASSES:
        try:
            return source(key_cls)
        except paramiko.SSHException as exc:
            last_error = exc
    raise ValueError(f"Could not parse private key with any supported key type: {last_error}")


def _connect(
    host: str,
    username: str,
    port: int = 22,
    password: str | None = None,
    private_key_path: str | None = None,
    private_key_str: str | None = None,
    private_key_passphrase: str | None = None,
) -> paramiko.Transport:
    transport = paramiko.Transport((host, port))
    if private_key_path or private_key_str:
        pkey = _load_private_key(private_key_str, private_key_path, private_key_passphrase)
        transport.connect(username=username, pkey=pkey)
    else:
        transport.connect(username=username, password=password)
    return transport


def upload_file(
    local_path: str,
    remote_path: str,
    host: str,
    username: str,
    port: int = 22,
    password: str | None = None,
    private_key_path: str | None = None,
    private_key_str: str | None = None,
    private_key_passphrase: str | None = None,
) -> None:
    """Upload local_path to remote_path on host via SFTP.

    Provide password, private_key_path, or private_key_str (a key is
    preferred over a password for production use).
    """
    transport = _connect(
        host, username, port, password, private_key_path, private_key_str, private_key_passphrase
    )
    try:
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            sftp.put(local_path, remote_path)
        finally:
            sftp.close()
    finally:
        transport.close()


def upload_bytes(
    data: bytes,
    remote_path: str,
    host: str,
    username: str,
    port: int = 22,
    password: str | None = None,
    private_key_path: str | None = None,
    private_key_str: str | None = None,
    private_key_passphrase: str | None = None,
) -> None:
    """Same as upload_file but takes in-memory bytes instead of a local file."""
    transport = _connect(
        host, username, port, password, private_key_path, private_key_str, private_key_passphrase
    )
    try:
        sftp = paramiko.SFTPClient.from_transport(transport)
        try:
            sftp.putfo(io.BytesIO(data), remote_path)
        finally:
            sftp.close()
    finally:
        transport.close()
