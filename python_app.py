#!/usr/bin/env python3
#
# Script to sync blobs from Azure Blob Storage to a local file share, archive them, and log all actions.
#

# Standard library imports
import os
import sys
import time
import logging

# Azure SDK imports
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient

# Enable concise Azure SDK HTTP logging (method, URL, status code only)
# Set to WARNING to suppress response headers and only log essential info
logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(logging.WARNING)

# Log file configuration
LOG_DIR = "/var/log/sync-blobs-to-share"
LOG_FILE = os.path.join(LOG_DIR, "script.log")
# Ensure log directory exists
os.makedirs(LOG_DIR, exist_ok=True)
# Configure logging to file
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

# Azure Storage configuration (replace with your values)
STORAGE_ACCOUNT = "<your_storage_account>"  # Azure Storage account name
CONTAINER = "<your_container>"              # Blob container name
PREFIX = "<your_prefix>/"                   # Only process blobs with this prefix
DEST_DIR = "<your_destination_dir>"         # Local destination directory for downloads

# Create credential that uses system-assigned managed identity
credential = ManagedIdentityCredential()

# Build the Blob service client
account_url = f"https://{STORAGE_ACCOUNT}.blob.core.windows.net"
client = BlobServiceClient(account_url=account_url, credential=credential)

# Get container client
container_client = client.get_container_client(CONTAINER)

# List blobs with the specified prefix
blobs = list(container_client.list_blobs(name_starts_with=PREFIX))
count = len(blobs)


# Exit if no blobs to process
if count == 0:
    logging.info(f"No blobs to process under {CONTAINER}/{PREFIX}!")
    sys.exit(0)
else:
    logging.info(f"Found {count} blob(s) under {CONTAINER}/{PREFIX}!")
    # Check if destination directory exists, otherwise exit with error because it is a mounted patgh that should be available
    if not os.path.isdir(DEST_DIR):
        logging.error(f"Destination directory does not exist: {DEST_DIR}!")
        sys.exit(1)

    # Create a new BlobServiceClient for operations
    blob_service = BlobServiceClient(
        account_url=f"https://{STORAGE_ACCOUNT}.blob.core.windows.net",
        credential=credential
    )
    container = blob_service.get_container_client(CONTAINER)

    # Process all blobs under the prefix
    for blob in container.list_blobs(name_starts_with=PREFIX):
        # Build local destination path for the blob
        dest_path = os.path.join(DEST_DIR, os.path.basename(blob.name))
        logging.info(f"Downloading {blob.name} -> {dest_path} ...")

        # Download blob data
        data = container.download_blob(blob.name).readall()

        # Write blob data to local file
        with open(dest_path, "wb") as f:
            f.write(data)

        logging.info(f"Downloaded {blob.name} to {dest_path}!")

        # Prepare archive path (filename only, under 'archive/')
        archive_name = f"archive/{os.path.basename(blob.name)}"
        archive_blob = container.get_blob_client(archive_name)

        logging.info(f"Archiving {blob.name} -> {archive_name} ...")

        # Start server-side copy to archive
        source_url = container.get_blob_client(blob.name).url
        archive_blob.start_copy_from_url(source_url)

        # Wait for copy to complete (poll status)
        while True:
            props = archive_blob.get_blob_properties()
            status = props.copy.status
            if status == "success":
                logging.info(f"Copy succeeded for {blob.name}!")
                break
            elif status == "failed":
                logging.error(f"Copy failed for {blob.name}!")
                sys.exit(1)
            logging.info(f"Waiting for copy of {blob.name} ...")
            time.sleep(1)

        # Delete original blob after successful archive
        container.delete_blob(blob.name)
        logging.info(f"Archived and deleted {blob.name}!")

    # Exit as success
    sys.exit(0)