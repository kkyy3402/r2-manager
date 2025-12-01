# R3 Manager - Cloudflare R2 Storage Client

A modern PyQt6-based desktop application for managing Cloudflare R2 Storage buckets.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![PyQt6](https://img.shields.io/badge/PyQt6-6.5+-green.svg)

## Features

- 🔐 **Secure Connection Management** - Store multiple R2 connections locally
- 📁 **File Browser** - Navigate through your bucket with an intuitive UI
- 📤 **Upload Files** - Upload single or multiple files to your bucket
- 📥 **Download Files** - Download files individually or as ZIP archives
- 📁 **Folder Management** - Create and delete folders
- 🗑️ **Delete Operations** - Delete files and folders with confirmation
- 🎨 **Modern Dark Theme** - Beautiful, eye-friendly interface

## Installation

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Setup

1. Clone or download this repository:
```bash
cd r3-manager
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
# or
.\venv\Scripts\activate  # On Windows
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

1. Run the application:
```bash
python main.py
```

2. Click **"+ New"** to add a new R2 connection

3. Enter your Cloudflare R2 credentials:
   - **Connection Name**: A friendly name for this connection
   - **Account ID**: Your Cloudflare Account ID
   - **Access Key ID**: R2 API Access Key ID
   - **Secret Access Key**: R2 API Secret Access Key
   - **Bucket Name**: The name of your R2 bucket
   - **Endpoint URL** (optional): Custom endpoint URL

4. Click **"Test Connection"** to verify your credentials

5. Save the connection and click **"Connect"**

## Getting R2 API Credentials

1. Log in to your [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. Go to **R2 Object Storage**
3. Click **Manage R2 API Tokens**
4. Create a new API token with appropriate permissions
5. Copy your **Access Key ID** and **Secret Access Key**
6. Your **Account ID** can be found in the Cloudflare dashboard URL or in the R2 overview page

## Keyboard Shortcuts

- **Double-click** folder: Navigate into folder
- **Right-click**: Context menu for download/delete

## Data Storage

Connection credentials are stored locally in:
- macOS/Linux: `~/.r3-manager/connections.db`
- Windows: `%USERPROFILE%\.r3-manager\connections.db`

## Security Note

Credentials are stored in a local SQLite database. While convenient, ensure your computer is secure as credentials are not encrypted at rest.

## License

MIT License
