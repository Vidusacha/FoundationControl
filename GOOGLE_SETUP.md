# Connecting Google Sheets — Step-by-Step Instructions

This is a one-time setup. After configuration, data will be sent to the same spreadsheet with every run.

## 1. Google Cloud: Enable APIs

1. Open [https://console.cloud.google.com/](https://console.cloud.google.com/) and log in with the same Google account that owns your spreadsheet.
2. Select or create a project, e.g., `FoundationControl`.
3. Go to **APIs & Services → Library**, find and **Enable** both APIs:
    - **Google Sheets API** — for writing data rows.
    - **Google Drive API** — for uploading screenshots and displaying images in the sheet.

Without the Drive API, rows will be published, but image uploads will be disabled. Previews will still be available in the local Excel file `D:\temp\FoundationControl_images.xlsx`, and the `screens.picture` column will contain a link to it.

### 1b. Where to store images (Required)

A Service Account **does not have its own storage quota**, so it cannot save PNGs to a regular "My Drive". You need a **Shared Drive** (available in Google Workspace; personal `@gmail.com` accounts cannot create them):

1. In Google Drive, create a Shared Drive, e.g., `FoundationControlMedia`.
2. Click the drive name → **Manage members**.
3. Add the email of the service account from your `.env` → `client_email` field. In the current project, it is:
   `agent2sheet@agent2sheet.iam.gserviceaccount.com`
4. Role: **Content Manager** (or Contributor — minimum required for uploading).
5. Inside the Shared Drive, create a folder named `FoundationControlScreens` and copy its ID from the URL:
   `https://drive.google.com/drive/folders/<FOLDER_ID>`.
6. In `config.json` (or `config.example.json` for testing), specify:

```json
"sheets": {
  "images": {
    "upload": true,
    "folder_id": "<FOLDER_ID>",
    "public": true
  }
}
```

Alternatively, you can specify `shared_drive_id` instead of `folder_id` — the `FoundationControlScreens` folder will be automatically created/found in the root of the Shared Drive.

If you have a personal Google account without a Shared Drive — let us know, and we can implement OAuth user login (images will be uploaded on your behalf).

## 2. Create Service Account and Download Key

1. **APIs & Services → Credentials**.
2. **+ CREATE CREDENTIALS → Service account**.
3. Enter a name, e.g., `foundationcontrol-writer`, and create it.
4. Click on the created account → **Keys** tab → **Add key → Create new key** → format **JSON** → **Create**.
5. Save the downloaded file here:

   ```
   G:\My Drive\Projects\FoundationControl\secrets\service_account.json
   ```

   The `secrets/` folder is already in `.gitignore` — the key will not be committed to the repository.

## 3. Grant Service Account Access to the Spreadsheet

1. Open `secrets/service_account.json` and copy the `client_email` field.
   Example: `foundationcontrol-writer@my-project.iam.gserviceaccount.com`.
2. Open your Google Spreadsheet → click **Share**.
3. Paste this `client_email` and grant the **Editor** role. Do not use your personal email, use the service account email!
4. Save.

## 4. Find the spreadsheet_id

From the spreadsheet URL:

```
https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz123456789/edit#gid=0
                                       └──────────────── spreadsheet_id ────────────────┘
```

## 5. Create Local config.json

Copy `config.example.json` to `config.json` and update the block:

```json
"sheets": {
  "enabled": true,
  "credentials_path": "secrets/service_account.json",
  "spreadsheet_id": "1AbCdEfGhIjKlMnOpQrStUvWxYz123456789",
  "worksheets": {
    "runs": "runs",
    "screens": "screens",
    "metrics": "metrics"
  }
}
```

`config.json` is also in `.gitignore`.

## 6. Test the Connection

In PowerShell from the project folder:

```powershell
$env:PYTHONIOENCODING='utf-8'
python -c "from src.config import load_config; from src.sheets import SheetsPublisher; c=load_config(); print(SheetsPublisher(c).service())"
```

If there are no errors, the connection is working. Then you can run a full cycle:

```powershell
python -m src.run_all --dry-run --max-steps 4 --no-close
```

## 7. What appears in the Spreadsheet

The system will create three sheets if they don't exist:

| Sheet | Contents |
|---|---|
| `runs` | one row per run: run_id, timestamp, status, screen count, dry_run, game window |
| `screens` | one screen: run_id, seq, screen_id, PNG path, hash, OCR preview |
| `metrics` | all recognized data: run_id, row_id, timestamp, screen, source, key, value, raw_line, confidence, needed |
| `screens.picture` | link `see D:/temp/FoundationControl_images.xlsx`. The `=IMAGE(...)` formula does not work in Sheets (#N/A), so previews are embedded in the local Excel file |

Subsequent runs will **not duplicate** rows with the same `run_id`.

## 8. Common Errors

| Symptom | Cause / Solution |
|---|---|
| `403 Forbidden: The caller does not have permission` | Spreadsheet is not shared with the `client_email` from the JSON, or the role is not Editor |
| `404 Not Found` | Incorrect `spreadsheet_id` |
| `Google Sheets API has not been used in project` | API not enabled in section 1 |
| `Google Drive API has not been used in project` | Enable **Drive API** in section 1 — otherwise images won't appear |
| In the `picture` cell, `#N/A` from `=IMAGE(...)` | This is a Google Sheets limitation in the current project: even public URLs are not rendered. Open `D:\temp\FoundationControl_images.xlsx` — previews are embedded in the `screens` sheet |
| `FileNotFoundError: secrets/service_account.json` | Key is not in the correct path |
| Cyrillic in the console is garbled | Run `$env:PYTHONIOENCODING='utf-8'` before the command |

## 9. Security

- Do not publish `service_account.json` or send it in chat/repository.
- If the key is lost — delete it in **IAM & Admin → Service Accounts → Keys** and create a new one.
- Grant the service account access ONLY to this specific spreadsheet.
