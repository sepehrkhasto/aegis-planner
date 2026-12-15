# Security policy

## Supported versions

Only the latest release receives security fixes.

## Reporting a vulnerability

Please do not open a public issue for a security problem. Use the **Security** tab of this repository and choose **Report a vulnerability**. Include the affected version, the steps to reproduce, and the impact you expect. I will respond as soon as I can; there is no guaranteed response time.

Do not attach a real vault, password or recovery key. A synthetic vault that reproduces the problem is enough.

## What the application protects

- The contents of the vault (tasks, notes, habits, goals, settings) at rest, in the vault file and in every backup, against someone who obtains the files but not the master password.
- The integrity of the ciphertext. AES-256-GCM authenticates every vault, so modified or truncated files are detected and rejected.
- Hostile or malformed vault and backup files must not crash the application, execute code, or write outside the data directory.

## Design

- **Key derivation:** Argon2id (RFC 9106: 64 MiB of memory, 3 passes, 4 lanes) with a random 16-byte salt. Vaults created before 3.2 use PBKDF2-HMAC-SHA256 with 600,000 iterations; they are converted to Argon2id on the first successful unlock, and only the key envelope changes.
- **Data key:** a random 256-bit key encrypts the vault with AES-256-GCM, using a fresh 12-byte random nonce for each save. The master password, and optionally a recovery key, wraps this key.
- **Password change:** rotates the data key and re-encrypts the vault and the backups.
- **Writes:** files are written atomically (temporary file, `fsync`, rename).
- **Secrets:** the master password and the keys are not written to disk, to the log, or to the preferences file.
- **Network:** none by default. The optional update check, which is off by default, sends one HTTPS request to the public GitHub API with a fixed `User-Agent`. It carries no vault data and no identifier, and only the version number and a link are read from the response.

## Known limits

- **Forgotten password.** Without the password or the recovery key the data cannot be recovered.
- **Compromised computer.** Malware, a keylogger, or anyone with access to an unlocked session can read the data. Memory is not reliably scrubbed, because Python and Qt copy buffers. Lock the vault when you leave.
- **Rollback.** The file header, including the revision number, is not part of the authenticated data. Someone who can replace files could substitute an older valid copy of the vault or of a backup.
- **Metadata.** File names, sizes, modification times and the number of backups are visible to anyone who can see the folder.
- **Sync tools.** Keeping the data folder in a cloud-sync folder works, but two running instances or a sync conflict can overwrite newer data with older data. Use a single instance and keep backups.
- **Unsigned binaries.** The release executables are not code-signed. Verify the SHA-256 hash shown on the release page.

## Dependencies

Cryptography comes from the `cryptography` package (OpenSSL) and the interface from PyQt6. Please report problems in those projects to their maintainers.
