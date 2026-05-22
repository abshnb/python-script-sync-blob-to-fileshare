# Sync Blobs to File Share

This script downloads blobs from an Azure Blob Storage container to a local file share, archives them in the container, and logs all actions.

## Features
- Authenticates using Azure Managed Identity
- Downloads blobs with a specific prefix to a local directory
- Archives blobs by copying them to an `archive/` folder in the same container
- Deletes the original blob after successful archiving
- Logs all actions and errors to `/var/log/sync-blobs-to-share/script.log`
- Logs Azure SDK requests and responses (method, URL, status code only)

## Requirements
- Python 3.7+
- Azure Managed Identity enabled on the host (e.g., VM, App Service)
- The following Python packages (see `requirements.txt`):
  - azure-identity
  - azure-storage-blob

## Usage
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Ensure the destination directory exists and is writable, this example was for a mounted path, otherwise you can ensure it is created from the code:
   ```bash
   sudo mkdir -p /media/share1
   sudo chown $(whoami) /media/share1
   ```
3. Ensure the log directory exists and is writable by the script:
   ```bash
   sudo mkdir -p /var/log/sync-blobs-to-share
   sudo chown $(whoami) /var/log/sync-blobs-to-share
   ```
4. Run the script:
   ```bash
   python3 python_app.py
   ```

## Configuration
- Edit the following variables in `python_app.py` as needed:
   - `STORAGE_ACCOUNT`: Azure Storage account name (e.g., "mystorageaccount")
   - `CONTAINER`: Blob container name (e.g., "mycontainer")
   - `PREFIX`: Only blobs with this prefix are processed (e.g., "inbound/")
   - `DEST_DIR`: Local directory for downloaded files (e.g., "/media/share1")

## Logging
- All actions and errors are logged to `/var/log/sync-blobs-to-share/script.log`.
- Azure SDK request/response lines are included (method, URL, status code only).

## Notes
- The script processes one blob per run and exits. To process all blobs, run the script repeatedly or modify the script to remove the `sys.exit(0)` inside the loop.
- Make sure the system-assigned managed identity has the necessary permissions on the storage account.

## License
Apache 2.0
