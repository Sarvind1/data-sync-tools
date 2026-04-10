# Data Sync Tools

A collection of Python utilities for syncing data between NetSuite, SharePoint, Excel, and DynamoDB. This toolkit enables automated data extraction, comparison, and synchronization across enterprise systems.

## Features

- **NetSuite Data Extraction**: Pull data from NetSuite saved searches using OAuth1 and REST API authentication
- **Excel Comparison & Sync**: Compare old and new Excel files to detect updates and additions, then sync to SharePoint via Power Automate
- **DynamoDB Integration**: Query and manage data in AWS DynamoDB with support for pagination and filtering
- **Multiple Data Formats**: Support for Excel (.xlsx), CSV, and JSON data formats

## Tech Stack

- **Python 3.x**
- **Dependencies**:
  - `pandas` - Data manipulation and analysis
  - `requests` - HTTP requests
  - `authlib` - OAuth1 authentication
  - `oauthlib` - OAuth utilities
  - `boto3` - AWS DynamoDB client

## Setup Instructions

### 1. Clone the Repository

```bash
git clone <repository-url>
cd data-sync-tools
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` and provide your:
- NetSuite account credentials (NETSUITE_ACCOUNT_ID, NETSUITE_EMAIL, NETSUITE_PASSWORD)
- NetSuite OAuth credentials (NETSUITE_CONSUMER_KEY, NETSUITE_CONSUMER_SECRET, NETSUITE_TOKEN_ID, NETSUITE_TOKEN_SECRET)
- AWS credentials (if using DynamoDB features)
- Power Automate webhook URL (if using SharePoint sync)

**Never commit `.env` to version control.**

## Usage

### NetSuite Data Extraction (OAuth)

```python
from pull_ss import main

# Fetch data from a NetSuite saved search
results_df = main(search_id="29899", search_type="customrecord_rg_automated_dto_plan")
```

### NetSuite Data Extraction (Basic Auth)

```python
from import_ss import fetch_netsuite_saved_search

# Fetch using basic authentication
results = fetch_netsuite_saved_search(
    account_id="YOUR_ACCOUNT_ID",
    email="YOUR_EMAIL",
    password="YOUR_PASSWORD",
    role="Integration Developer",
    search_id="29899",
    is_sandbox=False
)
```

### Excel Comparison & SharePoint Sync

```python
from compare_and_sync import load_excel, compare_and_sync_to_sharepoint

# Load Excel files
old_df = load_excel("old_data.xlsx")
new_df = load_excel("new_data.xlsx")

# Compare and sync changes
compare_and_sync_to_sharepoint(old_df, new_df)
```

### DynamoDB Operations

```python
from database_client import DynamoDBClient

# Initialize client
client = DynamoDBClient(table_name="my_table")

# Query data
results = client.query_data(
    key_condition_expression="pk = :pk",
    filter_expression="attribute_exists(status)"
)
```

## File Descriptions

- **pull_ss.py** - NetSuite client using OAuth1 authentication to fetch saved search results
- **import_ss.py** - Alternative NetSuite integration using basic authentication headers
- **compare_and_sync.py** - Compares Excel/CSV files and syncs changes to SharePoint via Power Automate
- **database_client.py** - DynamoDB client for querying and managing data
- **database_client_v2.py** - Enhanced DynamoDB client with pagination support

## Security

All sensitive credentials (API keys, passwords, tokens) should be stored in environment variables. The `.env` file is ignored by git and should never be committed to version control.

For production use:
- Use AWS IAM roles for DynamoDB access instead of access keys
- Use secure credential management systems (AWS Secrets Manager, HashiCorp Vault, etc.)
- Rotate credentials regularly
- Enable API request logging and monitoring

## License

Proprietary - All rights reserved
