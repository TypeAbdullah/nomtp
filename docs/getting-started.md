# Quick Start Guide

This guide walks you through launching a NOMTP transfer server, uploading files, verifying integrity, and handling resumes.

---

## 1. Running the Server

Start an instance of the NOMTP server listening on port 9000:

```bash
nomtp server ./my_storage --host 0.0.0.0 --port 9000 --token my_secure_token
```

Output:
```text
NOMTP Server v1.0.0
Listening on: 0.0.0.0:9000
Storage root: C:\...\my_storage
TLS: Disabled
Auth: Token configured
```

---

## 2. Uploading Data

Transfer any file or directory artifact using the CLI:

```bash
nomtp upload dataset.tar.gz --host 127.0.0.1 --port 9000 --token my_secure_token --parallel 4
```

NOMTP slices `dataset.tar.gz` into adaptive chunks (e.g. 1 MB each) and streams them concurrently across 4 logical streams.

---

## 3. Downloading Data

Retrieve the file back:

```bash
nomtp download dataset.tar.gz ./restored_dataset.tar.gz --host 127.0.0.1 --port 9000 --token my_secure_token
```

---

## 4. Metadata Operations

Check remote file existence, size, and directory trees:

```bash
# Stat remote object
nomtp stat dataset.tar.gz --token my_secure_token

# List remote storage namespace
nomtp list --token my_secure_token
```
