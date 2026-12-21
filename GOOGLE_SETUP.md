# Подключение Google Sheets — пошаговая инструкция

Это нужно один раз. После настройки данные будут попадать в одну и ту же таблицу при каждом запуске.

## 1. Google Cloud: включить API

1. Откройте https://console.cloud.google.com/ и войдите в тот же Google-аккаунт, где лежит ваша таблица.
2. Сверху выберите/создайте проект, например `FoundationControl`.
3. Перейдите **APIs & Services → Library**, найдите и включите (**Enable**) оба API:
   - **Google Sheets API** — для строк с данными;
   - **Google Drive API** — для загрузки скриншотов и показа картинок в таблице.

Без Drive API строки публикуются, но загрузка PNG отключается. Превью всё равно доступны в локальном Excel `D:\temp\FoundationControl_images.xlsx`, а в `screens.picture` пишется ссылка на него.

### 1b. Куда класть картинки (обязательно)

Сервисный аккаунт **не имеет своего storage quota**, поэтому не может сохранять PNG в обычном «My Drive». Нужна **Shared Drive** (доступна в Google Workspace; личный `@gmail.com` её создать не может):

1. В Google Drive создайте общий диск, например `FoundationControlMedia`.
2. Нажмите название диска → **Manage members**.
3. Добавьте email сервисного аккаунта из `.env` → поле `client_email`. В текущем проекте это:
   `agent2sheet@agent2sheet.iam.gserviceaccount.com`
4. Роль: **Content Manager** (или Contributor — минимально достаточно для загрузки).
5. Внутри общего диска создайте папку `FoundationControlScreens` и скопируйте её ID из адреса:
   `https://drive.google.com/drive/folders/<FOLDER_ID>`.
6. В `config.json` (или в `config.example.json` для теста) укажите:

```json
"sheets": {
  "images": {
    "upload": true,
    "folder_id": "<FOLDER_ID>",
    "public": true
  }
}
```

Вместо `folder_id` можно задать `shared_drive_id` — тогда папка `FoundationControlScreens` будет создана/найдена автоматически в корне общего диска.

Если у вас личный Google-аккаунт без Shared Drive — скажите, сделаю вход через OAuth-пользователя (картинки будут загружаться от вашего имени).

## 2. Создать Service Account и скачать ключ

1. **APIs & Services → Credentials**.
2. **+ CREATE CREDENTIALS → Service account**.
3. Укажите имя, например `foundationcontrol-writer`, создайте.
4. Нажмите на созданный аккаунт → вкладка **Keys** → **Add key → Create new key** → формат **JSON** → **Create**.
5. Скачанный файл положите сюда:

   ```
   G:\My Drive\Projects\FoundationControl\secrets\service_account.json
   ```

   Папка `secrets/` уже в `.gitignore` — ключ не попадёт в репозиторий.

## 3. Дать сервисному аккаунту доступ к таблице

1. Откройте `secrets/service_account.json` и скопируйте поле `client_email`. Пример:
   `foundationcontrol-writer@my-project.iam.gserviceaccount.com`.
2. Откройте вашу Google-таблицу → кнопка **Share**.
3. Вставьте этот `client_email` и выдайте роль **Editor** (редактор). Не ваш личный email, а именно email сервисного аккаунта!
4. Сохраните.

## 4. Узнать spreadsheet_id

Из адреса таблицы:

```
https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz123456789/edit#gid=0
                                       └──────────────── spreadsheet_id ────────────────┘
```

## 5. Создать локальный config.json

Скопируйте `config.example.json` в `config.json` и измените блок:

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

`config.json` тоже в `.gitignore`.

## 6. Проверить соединение

В PowerShell из папки проекта:

```powershell
$env:PYTHONIOENCODING='utf-8'
python -c "from src.config import load_config; from src.sheets import SheetsPublisher; c=load_config(); print(SheetsPublisher(c).service())"
```

Если ошибки нет — подключение работает. Затем можно запустить полный прогон:

```powershell
python -m src.run_all --dry-run --max-steps 4 --no-close
```

## 7. Что появится в таблице

Система создаст три листа, если их нет:

| Лист | Что хранит |
|---|---|
| `runs` | одна строка на запуск: run_id, время, статус, число экранов, dry_run, окно игры |
| `screens` | один экран: run_id, seq, screen_id, путь к PNG, хеш, превью OCR |
| `metrics` | всё распознанное: run_id, row_id, время, экран, источник, ключ, значение, исходная строка, confidence, needed |
| `screens.picture` | ссылка `см. D:/temp/FoundationControl_images.xlsx`. Формула `=IMAGE(...)` в этом проекте не работает (#N/A), поэтому превью встроены в локальный Excel |

Повторный запуск **не дублирует** строки с тем же `run_id`.

## Частые ошибки

| Симптом | Причина / решение |
|---|---|
| `403 Forbidden: The caller does not have permission` | Таблица не расшарена на `client_email` из JSON или не роль Editor |
| `404 Not Found` | Неверный `spreadsheet_id` |
| `Google Sheets API has not been used in project` | API не включён в разделе 1 |
| `Google Drive API has not been used in project` | Включите **Drive API** в разделе 1 — иначе картинки не появятся |
| В ячейке `picture` `#N/A` от `=IMAGE(...)` | Это ограничение Google Sheets в текущем проекте: даже публичные URL не отрисовываются. Откройте `D:\temp\FoundationControl_images.xlsx` — там превью встроены в лист `screens` |
| `FileNotFoundError: secrets/service_account.json` | Ключ лежит не по тому пути |
| Кириллица в консоли «кракозябрами» | `$env:PYTHONIOENCODING='utf-8'` перед командой |

## Безопасность

- Не публикуйте `service_account.json` и не отправляйте его в чат/репозиторий.
- Если ключ утерян — удалите его в **IAM & Admin → Service Accounts → Keys** и создайте новый.
- Давайте сервисному аккаунту доступ только к этой таблице.
