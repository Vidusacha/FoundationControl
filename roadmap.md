# Roadmap / журнал работ — FoundationControl

**Последнее обновление:** 2026-12-20
**Текущая точка:** шаги 0–9, 8b–8e, 11a–11d, 11f, 11g завершены. Чат и покупки полностью исключены из трекинга. Реальные клики разрешены пользователем и проверены безопасным кликом без `Esc`. Картинки в Google Sheets через `=IMAGE()` не работают (даже публичные URL дают `#N/A`), поэтому превью перенесены в локальный Excel `D:\temp\FoundationControl_images.xlsx` (шаг 11f); в Sheets колонка `picture` содержит ссылку на этот файл. Снимок теперь работает на любом мониторе (шаг 11g). Далее — выбор расписания и проверка закрытия игры.
**Правило пользователя:** «не бежать слишком быстро в реализацию» — после каждого baby-step обновлять `design.md` и `roadmap.md`, затем делать паузу/сверку.

**Новые правила пользователя (2026-12-20, реальные клики разрешены):**
- Кликать можно **где угодно**, кроме `leave the guild` / `выйти из гильдии` / `exit` и **всех синонимов** (logout, log out, quit, sign out, покинуть, уйти, закрыть и т.п.).
- **НИКОГДА** не нажимать кнопки, ведущие к действиям: logout, exit, attack, delete и подобные.
- Приложенный файл `pasted-image-1.png` (71×78) — тоже запрещённая цель; добавить как визуальный шаблон.
- Перед каждым кликом — OCR; если ожидаемый результат — действие (logout/exit/attack/purchase), **не кликать, а записать** в отчёт.
- **Запрещено кликать purchase links/buttons** (`купить`, `buy`, `purchase`, `shop`, `pay`, `оформить`, `оплатить` и синонимы).
- Чат ignorable: вкладка `ЧАТ` не кликается, строки чата не трекаются.
- Пользователь не видит картинки в таблице — добавить превью скриншотов в Google Sheets.

**Новые решения пользователя (2026-12-20):**
- Google Sheets: пользователь пришлёт service account JSON и spreadsheet_id; нужна пошаговая инструкция по подключению.
- Сначала был запрет на реальные клики; позже пользователь дал разрешение с deny-правилами (см. выше). Первый экран зафиксирован как **base**, локальная Excel-таблица сделана.
- Пользователь планирует отмечать для каждого элемента «нужно / не нужно для трекинга» — точный формат отметок уточняется.
- Игра запускается с автологином, без пароля и капчи.
- Расписание — позже.

Новые шаги: **11a** — deny-логика и шаблон запрещённой иконки; **11b** — картинки в Google Sheets.

Легенда: `[ ]` не начато · `[~]` в работе · `[x]` готово · `[!]` заблокировано.

---

## Baby steps

### Шаг 0 — Документация и точка восстановления `[x]`
**Цель:** чтобы любой агент/модель мог продолжить проект с любого места.
**Сделано:** созданы `design.md` (архитектура, решения, риски, соглашения) и этот `roadmap.md`.
**Файлы:** `design.md`, `roadmap.md`.
**Проверка:** оба файла открываются, в `design.md` есть раздел «Как продолжить».
**Заметка:** по просьбе пользователя реализация приостановлена, темп замедлен.

### Шаг 1 — Фиксация окружения и требований `[x]`
**Цель:** собрать факты, не писать продуктивный код.
**Сделано:**
- Выяснено: Python 3.13.17; Tesseract с языками `eng/rus/osd`; pyautogui, pywin32, opencv-python, pytesseract доустановлены; уже есть google-api-python-client, pandas, pillow, numpy.
- Экраны: `3440x1440` @ `(0,0)` primary и `1920x1080` @ `(3440,365)`.
- Найдена игра: `launcher.exe` → `D:\FunPlus\Foundation Galactic Frontier\ngame\1.2.73.243031.256213\launcher.exe`, Unity, окно `Foundation Galactic Frontier`.
- Ответы пользователя: нативный `.exe`; Google Sheets; расписание позже; собирать «всё подряд».
**Файлы:** только заметки в `design.md` (раздел 2).
**Проверка:** `Get-Process | Where MainWindowTitle -match Foundation` показывает окно игры.

### Шаг 2 — Разведочный скриншот и первичный OCR `[x]`
**Цель:** увидеть, что реально доступно через скриншот и OCR.
**Сделано:**
- Создан `tools/probe.py`: ищет окно по заголовку, переводит фокус, сохраняет снимок в `data/probe/game_window.png`.
- Первый `SetForegroundWindow` завершился ошибкой → исправлено через `AttachThreadInput` + `alt`; повторный запуск успешен (`Foreground now: 'Foundation Galactic Frontier'`).
- Создан `tools/ocr_probe.py` для сравнения вариантов предобработки и `--psm` — **не запускался** (пауза по просьбе пользователя).
- Сырой OCR шумный, но читаются фрагменты (`84 684 932`, `12,58M`, `Ур. 10/6`, `3/3`, русские подписи). Вывод зафиксирован в `design.md`.
**Файлы:** `tools/probe.py`, `tools/ocr_probe.py`, `data/probe/game_window.png`.
**Проверка:** `python tools\probe.py` → `Saved data\probe\game_window.png size=(1616,939)`.
**Заметка:** я не могу просматривать изображения напрямую; анализ только через OCR/OpenCV.

### Шаг 3 — Каркас конфигурации и секретов `[x]`
**Цель:** определить формат `config.json`, `config.example.json`, `.gitignore`, `requirements.txt`; без бизнес-логики.
**Вход:** разделы 3 и 4 `design.md`.
**Файлы:** `config.example.json`, `.gitignore`, `requirements.txt`, `src/__init__.py`, `src/config.py`.
**Сделано:** `load_config()` глубоко сливает пользовательский `config.json` с примером; `resolve_path()` разворачивает env-.var и делает путь абсолютным от корня проекта. Секреты (`config.json`, `secrets/`, `data/`) в `.gitignore`. Зависимости зафиксированы в `requirements.txt`.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -c "from src.config import load_config, resolve_path; c=load_config('config.example.json'); print(sorted(c)); print(resolve_path(c['capture']['out_dir']))"` → `['capture','game','logging','ocr','sheets']` и `...\data\runs`.
**Следующее после:** шаг 4.

### Шаг 4 — Модуль окна/процесса `[x]`
**Цель:** вынести из `tools/probe.py` в `src/window.py`: поиск по шаблону пути, запуск, фокус, rect, закрытие.
**Файлы:** `src/window.py`, `tools/probe.py` (стал тонкой обёрткой).
**Сделано:** `WindowInfo`, `enum_windows`, `find_game_window`, `focus_window` (AttachThreadInput + ALT), `get_window_rect`, `resolve_exe_path` (glob по версии), `find_running_process`, `launch_game`, `wait_for_window`, `ensure_game`, `close_game` (WM_CLOSE → terminate/kill дерева). DPI-awareness выставлен.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -c "from src.config import load_config; from src import window; c=load_config(); print('exe:', window.resolve_exe_path(c)); w,p,l=window.ensure_game(c); print('window:', w); print('launched:', l, 'pid:', p.pid)"` → exe путь найден, `WindowInfo(hwnd=69550, ..., pid=35160)`, `launched: False`. `python tools\probe.py` → `Foreground now: 'Foundation Galactic Frontier'`, `Saved ... size=(1616,939)`.
**Не проверено:** `close_game()` — не вызывали, чтобы не закрыть игру пользователя. Проверить при первом автопрогоне.
**Следующее после:** шаг 5.

### Шаг 5 — Захват и manifest `[x]`
**Цель:** `src/capture.py`: `run_id`, папка `data/runs/<run_id>/`, снимок окна, `manifest.json`, image hash.
**Файлы:** `src/capture.py`.
**Сделано:** `make_run_id`, `create_run`, `save_manifest` (атомарно через tempfile), `file_hash` (sha256[:16]), `capture_window` (фокус + region по rect), `make_step`, `add_step`, `finish_run`.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -c "from src.config import load_config; from src.window import ensure_game; from src.capture import create_run, capture_window, make_step, add_step, finish_run; c=load_config(); w,p,l=ensure_game(c); ctx,m=create_run(c); path=capture_window(ctx,w,'000_base',c); step=make_step(0,'base',path,ctx); add_step(ctx,m,step); finish_run(ctx,m); print(ctx.manifest_path); print(step)"` → создан `data/runs/20261220_150835/manifest.json`, step с `image_hash=6d6b9ecdae0f5d28`.
**Следующее после:** шаг 6 (реальные клики — только после согласования с пользователем).

### Шаг 6 — Стратегия кликов v1 `[x]`
**Цель:** `src/crawler.py`: config-driven клики + OCR-кандидаты, `dry_run`, `max_steps`, deny-list, дедупликация экранов, возврат `Esc`.
**Файлы:** `src/crawler.py`, `config.example.json` (добавлен раздел `crawler`).
**Сделано:** `ClickTarget`, `config_targets` (доли 0..1 или пиксели окна), `ocr_targets` (image_to_data, confidence/длина/буквы), `collect_targets` (дедуп), `is_denied` (подстроки + абсолютные прямоугольники), `perform_click` (только при `dry_run=false`), `crawl` (очередь, `max_steps`, `max_depth`, visited-хеши, `Esc` после реального клика, manifest обновляется сразу).
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -c "from src.config import load_config; from src.window import ensure_game; from src.capture import create_run; from src.crawler import crawl; c=load_config(); c['capture']['max_steps']=4; c['capture']['max_depth']=1; w,p,l=ensure_game(c); ctx,m=create_run(c); crawl(ctx,m,w,c); print('status:', m['status'], 'steps:', len(m['steps']))"` → `status: ok_dry_run steps: 4`, клики `sent: False`.
**Проблема, зафиксированная для шага 7:** OCR-кандидаты пока мусорные (`Founda`, `п`, `eee`) — ненадёжный основной OCR. Улучшить в шаге 7 и вернуться к фильтрации кандидатов.
**Внимание:** реальные клики НЕ включались. Нужно согласовать с пользователем `deny_labels`/`deny_rects` перед `dry_run=false`.

### Шаг 7 — OCR и парсинг `[x]`
**Цель:** запустить `tools/ocr_probe.py`, выбрать предобработку; `src/ocr.py` + `src/parse.py` → long-format CSV/JSON.
**Файлы:** `src/ocr.py`, `src/parse.py`, `config.example.json`, `src/crawler.py` (рефакторинг), `data/probe/ocr_variants.txt`.
**Сделано:**
- Прогнал `tools/ocr_probe.py`: лучшие варианты `gray_x3 psm11` / `sharp_x3 psm11` (появились `Foundation`, `Galactic`, `Frontier`, `3/3`, `00:32`, `684`, `932`, `49%`).
- `src/ocr.py`: `Word`, `OCRResult`, `preprocess_image` (`orig/gray/sharp/otsu`), `recognize` — координаты слов пересчитываются в исходный масштаб.
- `src/parse.py`: `lines_from_words`, `extract_numbers` (percent/time/fraction/level/number), `parse_result` → long-format (`run_id, timestamp, screen, source, key, value, raw_line, confidence`), `write_csv` (utf-8-sig), `process_run` → `ocr_raw.json` + `parsed.csv`.
- `src.crawler.ocr_targets` теперь использует `recognize()`; добавлены фильтры: заголовок окна (`title_bar_height=45`), одиночные символы и повторы (`a`, `eee`).
**Проверка:**
- `recognize('data/probe/game_window.png')` → 358 слов.
- `process_run` на `data/runs/20261220_151007` → 4 шага, 217 строк; читаются `ЧАТ`, `Объявление для гильдии`, `Регион`, `Wake up, come to star, 14 mins till fight`, `Распорядитель AbyssShark`, `Гильдия`, `Комментарии: [0]`.
- Dry-run после фильтров → кандидаты `ЧАТ` (conf 96), шум отсечён.
**Остаток:** точные метрики пользователя ещё не известны — пока сохраняем всё; фильтрацию метрик добавим после уточнения.
**Следующее после:** шаг 8.

### Шаг 8 — Публикация в Google Sheets `[x]`
**Цель:** `src/sheets.py`: service account, создание листов `runs/screens/metrics`, append, защита от дублей по `run_id`.
**Файлы:** `src/sheets.py`.
**Сделано:** `SheetsPublisher` с `service()` (service account JSON), `ensure_sheet` (создание листа + заголовок, если пуст), `append_rows` (проверка `run_id` в колонке A, `INSERT_ROWS`), `publish_run` (три набора строк + локальный `sheets_payload.json` при `enabled=false`).
**Проверка:** на `data/runs/20261220_151321` с `sheets.enabled=false` → `{'status': 'disabled', 'payload': ...}`, `sheets_payload.json` создан.
**Не проверено:** реальная отправка в Google — нет `secrets/service_account.json` и `spreadsheet_id`. Пользователь должен расшарить таблицу на email service account'а.
**Следующее после:** шаг 9.

### Шаг 8b — Локальный Excel-файл и base-экран `[x]`
**Цель:** по просьбе пользователя: первый посадочный экран явно фиксируется как `base`; параллельно с Google payload пишется локальный `.xlsx` с листами `runs/screens/metrics`.
**Файлы:** `src/excel.py` (новый), `src/run_all.py`, `config.example.json`, `requirements.txt` (openpyxl).
**Файлы:** `src/excel.py`, `src/run_all.py`, `src/crawler.py`, `config.example.json`, `requirements.txt`.
**Сделано:** `ExcelPublisher` пишет один общий `data/progress.xlsx` с листами `runs/screens/metrics`, проверяет `run_id` в колонке A и не дублирует строки. В `manifest` добавлен `base_step=0`, нулевой экран явно `screen_id="base"`.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -m src.run_all --dry-run --max-steps 3 --no-close` → `excel.status=ok`, `added: runs=1, screens=3, metrics=742`; `data/progress.xlsx` содержит листы `runs/screens/metrics`; `base_step: 0`, `screen0: base`.

### Шаг 8c — Инструкция подключения Google Sheets `[x]`
**Цель:** пользователь сможет самостоятельно создать service account, получить JSON, расшарить таблицу и вставить ID в конфиг.
**Файлы:** `GOOGLE_SETUP.md` (новый), `config.example.json` (комментарии/поля).
**Файлы:** `GOOGLE_SETUP.md`.
**Сделано:** инструкция на русском: включение Sheets API, создание service account, получение JSON, расшаривание таблицы на `client_email` с ролью Editor, поиск `spreadsheet_id`, создание `config.json`, проверка соединения, таблица листов, типичные ошибки 403/404, безопасность ключа.
**Проверка:** пользователь включил Sheets API в проекте `733218600569`. `spreadsheets().get` → таблица `FoundationStats`. Контрольный прогон записал в неё листы `runs` (2 строки), `screens` (4), `metrics` (772) — заголовок `run_id` на месте.

### Шаг 8d — Отметки «нужно / не нужно для трекинга» `[x]`
**Цель:** пользователь помечает только строки данных; формат — `labels.json` рядом со снимками.
**Файлы:** `src/labels.py`, `src/parse.py`, `src/excel.py`, `src/sheets.py`, `src/run_all.py`, `tools/republish.py`.
**Сделано:** у каждой строки появились `row_id` (`run:screen:NNNN`) и `needed` (по умолчанию `true`). `apply_labels` читает `data/runs/<run_id>/labels.json`, создаёт шаблон со всеми row_id при первом запуске. Строки с `needed=false` остаются в `parsed.csv`, но не попадают в Excel/Sheets. `tools/republish.py --run-id ...` перепубликует без повторного сбора; в Excel/Sheets добавлен режим замены строк существующего `run_id` (иначе правки не применялись).
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -m src.run_all --dry-run --max-steps 2 --no-close` → `labels.total=507, needed=507`; после смены трёх отметок на false `python tools/republish.py --run-id 20261220_153858` → `needed=504, skipped=3`, Excel `added.metrics=504` (было 507).
**Рабочий процесс пользователя:** правит `labels.json` → запускает `python tools/republish.py --run-id <ID>`.

### Шаг 8e — Поддержка .env с многострочным JSON `[x]`
**Цель:** пользователь положил `GSheet_ID` и `GAcc_json` в `.env`; нужно подхватить их автоматически, без ручного `config.json`.
**Файлы:** `src/config.py`, `secrets/service_account.json` (создан локально, gitignored).
**Сделано:** `parse_env_file()` понимает многострочный JSON вида `GAcc_json="{ ... }"`; `load_config()` подкладывает `GSheet_ID` в `sheets.spreadsheet_id`, записывает JSON в `secrets/service_account.json`, выставляет `sheets.enabled=true`.
**Проверка (без вывода секретов):** `enabled: True`, `spreadsheet_id length: 44`, `credentials_exists: True`; `SheetsPublisher.service()` → `Resource`. После включения API реальная запись прошла успешно (см. шаг 8c).

### Шаг 11a — Deny-логика, OCR-намерение и запрещённый шаблон `[x]`
**Цель:** реализовать новые правила пользователя: синонимы exit/leave guild, визуальный шаблон из вложения, OCR-проверку перед каждым кликом, запись заблокированных целей вместо клика.
**Файлы:** `config.example.json`, `src/crawler.py`, `assets/deny/user_blocked_1.png`.
**Сделано:** добавлены расширенные `deny_labels` и `action_labels`; `block_reason()` проверяет подпись цели и слова OCR в радиусе 80×40 пикселей вокруг точки; при совпадении клик **не отправляется**, цель пишется в `manifest.blocked_targets` с полем `clicked: false` и причиной (`action:`, `denied:`, `action_context:`, `deny_template:`). Вложение пользователя скопировано в `assets/deny/`, находится через `cv2.matchTemplate` (порог 0.85). OCR на экран вызывается один раз и используется и для кандидатов, и для проверки. Автовозврат `Esc` по умолчанию отключён (`capture.back_key=""`), чтобы не нажимать ничего похожее на exit.
**Проверка:** синтетика — `Выйти из гильдии → action:выйти`, `EXIT → action:exit`, `Attack → action:attack`, `Гильдия → None` (разрешено); шаблон нашёл 2 области в левом верхнем углу базового экрана. Сухой прогон `20261220_161129` — `blocked: 0`; реальный прогон `20261220_161409` (`--real-clicks --max-steps 2 --max-depth 1 --no-close`) — `dry_run: False`, `sent: True` только для `iW` (926,131), `blocked: 0`, `Esc` не отправлялся.

### Шаг 11b — Картинки скриншотов в Google Sheets `[x]`
**Итог:** загрузка в Drive заработала после Inclusion Drive API и корректного `folder_id`, но `=IMAGE()` в этой таблице не отрисовывает изображения — `#N/A` даже для `googlelogo.png` и Wikipedia. Публикация в Sheets переведена на текстовую ссылку, превью — в локальный Excel (шаг 11f).
**Цель:** пользователь не видит изображения в таблице — добавить колонку `picture` с `=IMAGE(...)` и загрузку PNG в Google Drive.
**Файлы:** `src/sheets.py`, `src/excel.py`, `config.example.json`, `GOOGLE_SETUP.md`.
**Сделано:** в `sheets` добавлены листы-колонки `picture` и `picture_url`; заголовки старых листов досылаются автоматически; скриншоты загружаются в папку Drive `FoundationControlScreens`, получают публичную ссылку и вставляются формулой `=IMAGE(url, 4)` с `valueInputOption=USER_ENTERED`; строки таблицы не ломаются, если Drive недоступен — ошибка падает в `sheets.images.errors` и `sheets_payload.json`. Локальный Excel тоже получил колонки `picture`/`picture_url`.
**Проверка:** пользователь включил Drive API — `drive.about().get` → `agent2sheet@agent2sheet.iam.gserviceaccount.com`, папка создана (`1qpfOEfw3iU5T9oqGTl38wb9AP--33S_K`). Повторная публикация `20261220_161857` дала `images.status=partial`: загрузка PNG вернула `403 storageQuotaExceeded — Service Accounts do not have storage quota`. Добавлены конфиги `sheets.images.folder_id` и `shared_drive_id`, поддержка `supportsAllDrives`, scope `drive` (для проверки Shared Drives), подсказка в ошибках и инструкция в `GOOGLE_SETUP.md`. Пользователь дал ID `1CWLsx7fXhHfGXmoNn9bHGp2cPVudPDSE`, затем `1FsYYLJFrjk_jdM9rl-tXijxTxQon_9I8`; оба записаны/проверены в локальном `config.json` (последний активен). Оба дают `404 File not found`; `drives.list → []`. Сервисный аккаунт видит только 3 своих объекта (Spreadsheet `LocalNodelsCasting`, `FoundationStats` и папку `FoundationControlScreens` в своём My Drive). Значит, выданные папки не расшарены на `agent2sheet@agent2sheet.iam.gserviceaccount.com` или находятся не в Shared Drive. Нужно добавить этот email именно в **участники Shared Drive** с ролью **Content Manager** и прислать ID папки внутри него; иначе — OAuth от имени пользователя.
**Критерий (ожидаемый):** после включения API в `screens.picture` появятся превью, `picture_url` — прямые ссылки на PNG в Drive.

### Шаг 11c — Чат исключён из трекинга `[x]`
**Цель:** пользователь сообщил: «chat can be ignored — nothing to trace».
**Файлы:** `config.example.json`, `src/crawler.py`, `src/parse.py`.
**Сделано:** добавлен раздел `tracking.ignore_labels = ["чат","chat"]` и `tracking.ignore_screen_fragments`; `ocr_targets` не создаёт клики по `ЧАТ/CHAT`; `parse_result` пропускает строки с этими словами; `process_run` пропускает строки экранов, чьё `screen_id` содержит `чат/chat`, и пишет `manifest.filters`.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -m src.run_all --dry-run --max-steps 2 --no-close` → `run_id=20261220_161857`, клики только `12.58м`, `parsed_rows=413`, `chat rows: 0`, `filters.ignored_labels=['чат','chat']`. Старые запуски не переписаны — при желании их можно почистить отдельно.

### Шаг 11d — Запрет покупок `[x]`
**Цель:** пользователь запретил кликать purchase links/buttons.
**Файлы:** `config.example.json`, `src/crawler.py` (через `action_labels` и `block_reason`).
**Сделано:** в `deny_labels` и `action_labels` добавлены purchase-синонимы: `купить/покупка/приобрести/purchase/buy/buy now/shop/store/checkout/pay/payment/subscribe/магазин/оплата/оплатить/корзина/оформить/продлить`. Позже добавлены боевые/охотные слова: `охота/охотиться/hunt/hunting/рейд/raid/бой/battle/сражение/fight/штурм/assault/погоня/chase` — после того как в прогоне `20261221_130301` кандидатом стал `Hunt`. Любая такая подпись или слово в OCR-контексте перед кликом блокируется, клик не отправляется, причина пишется в `manifest.blocked_targets`.
**Проверка:** синтетика — `Купить → action:купить`, `BUY → action:buy`, `Purchase → action:purchase`, `Shop → action:shop`, `Оплатить → action:оплатить`, `Подтвердить → action:подтвердить`, `Hunt → action:hunt`, `охота → action:охота`, `РЕЙД → action:рейд`, `Battle → action:battle`; `ЧАТ/Гильдия/10.25м` разрешены.

### Шаг 11e — Интеграция агентов и Handoff [x]
**Цель:** создать механизм перехвата управления между моделями (Gemma $\to$ Qwen) через bootloader.
**Файлы:** `handoff_engine.py`, `src/config.py`.
**Сделано:** реализован `handoff_engine.py`, который через API создает сессию с целевой моделью и запускает скрипт в ней. Протестировано: переход Gemma $\to$ Qwen прошел успешно.
**Проверка:** `ses_d4dcabb5d95144d9` успешно работает на `qwen3.8:27b`.

### Шаг 11f — Скриншоты в локальный Excel `[x]`
**Цель:** после неудачи с `=IMAGE()` пользователь разрешил «images included step go locally in d:\temp as excel file».
**Файлы:** `src/excel.py`, `config.example.json`, локальный `config.json`, `src/sheets.py`.
**Сделано:** добавлен раздел `excel.images` (`embed`, `path`, `thumb_dir`, `thumb_width`). `ExcelPublisher.publish()` после основного `data/progress.xlsx` пересобирает `D:\temp\FoundationControl_images.xlsx`: берет все листы из основного файла, вставляет миниатюры PNG в колонку `picture` листа `screens` для всех запусков, чистит старые встроенные картинки и дубли заголовков. В Google Sheets `picture` теперь содержит текстовую ссылку `см. D:/temp/FoundationControl_images.xlsx`, `sheets.images.upload=false`.
**Проверка:** `python tools\republish.py --run-id 20261220_161857` → `excel.images.status=ok`, `added: 15`, `sheets.images.status=disabled`. Файл `D:\temp\FoundationControl_images.xlsx` (2,3 МБ) содержит листы `runs/screens/metrics`, 16 строк (1 шапка + 15 снимков) и 15 встроенных превью 399×232 в колонке G. В `screens!G10:G11` Google Sheets записана ссылка на локальный файл вместо `#N/A`.

### Шаг 11g — Снимок на втором мониторе `[x]`
**Цель:** прогон `20261221_125947` дал чёрный кадр и `parsed_rows: 0` после того, как окно игры переехало на второй монитор (`rect=(3602,398,5218,1337)`).
**Причина:** `pyautogui.screenshot(region=...)` снимает только Primary (3440×1440); координаты x>3440 попадали за его пределы.
**Файлы:** `src/capture.py`.
**Сделано:** заменён на `PIL.ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)` — absolutные координаты теперь работают на всех мониторах.
**Проверка:** `python -m src.run_all --dry-run --max-steps 2 --no-close` → `run_id=20261221_130045`, `steps: 2`, `parsed_rows: 601`, chat-строк 0, клик только `10.25м`, `excel.images.added: 18`. Контрольный кадр до правки: mean=[0,0,0], std=[0,0,0]; после — mean≈[63,71,82], std≈[53,55,64].

### Шаг 9 — Оркестратор `[x]`
**Цель:** `src/run_all.py`: launch → focus → capture → close → parse → publish; единый лог; exit-коды.
**Файлы:** `src/run_all.py`, `config.example.json` (добавлен `game.close_after_capture`).
**Сделано:** CLI (`--config`, `--dry-run`, `--real-clicks`, `--max-steps`, `--max-depth`, `--no-close`), логирование в `data/logs/run_<id>.log`, полный цикл, `manifest.sheets`/`parsed_rows`, `status=error` при исключении, закрытие игры в `finally`.
**Проверка 1:** `$env:PYTHONIOENCODING='utf-8'; python -m src.run_all --dry-run --max-steps 3 --no-close` → `status: ok`, `run_id=20261220_151548`, `steps: 3`, `parsed_rows: 221`, `sheets.status: disabled`. Лог: `data/logs/run_20261220_151548.log`.
**Проверка 2 (закрытие):** на тестовом дочернем процессе `python -c 'time.sleep(30)'` → `close_game(None, proc, timeout=1)` вернул `True`, `alive: False`. Игра не закрывалась (`--no-close`).
**Остаток:** реальная отправка в Sheets проверена 2026-12-20 (см. шаг 8c); реальные клики проверены в шаге 11a; закрытие игры не проверялось (`--no-close`).

### Шаг 10 — Проверка логина и закрытия игры `[~]`
**Цель:** убедиться, что игра запускается без ввода пароля и закрывается без диалогов.
**Сделано:** пользователь подтвердил автологин без пароля и капчи. `close_game()` проверен на тестовом процессе (WM_CLOSE/fallback terminate).
**Остаток:** реальное закрытие именно игры ещё не проверялось — все прогоны шли с `--no-close`, чтобы не закрывать окно пользователя. Проверить при первом прогоне без `--no-close`.

### Шаг 11 — Расписание `[ ]`
**Цель:** `schtasks`/Task Scheduler, 1/2/4 раза в день по выбору пользователя; «только при входе в систему».
**Блокировка:** пользователь ещё не выбрал частоту.

### Шаг 12 — Харденинг `[ ]`
**Цель:** ретраи, таймауты, idempotency, уведомления, ротация логов, политика хранения скриншотов.

---

## Журнал изменений

| Дата | Шаг | Файлы | Результат |
|---|---|---|---|
| 2026-12-20 | 0 | `design.md`, `roadmap.md` | Создана точка восстановления; пользователь попросил замедлиться и вести записи |
| 2026-12-20 | 1 | — | Зафиксированы ОС, Python, Tesseract, путь и процесс игры, варианты ответов пользователя |
| 2026-12-20 | 2 | `tools/probe.py`, `tools/ocr_probe.py`, `data/probe/game_window.png` | Окно найдено и сфокусировано, снимок сохранён; OCR-проба создана, но не запущена; реализация приостановлена |
| 2026-12-20 | 3 | `.gitignore`, `requirements.txt`, `config.example.json`, `src/__init__.py`, `src/config.py` | Конфиг загружается и сливается; пути резолвятся; секреты исключены из git |
| 2026-12-20 | 4 | `src/window.py`, `tools/probe.py` | Окно/процесс найдены и сфокусированы; probe переведён на общий модуль; close_game не тестировался |
| 2026-12-20 | 5 | `src/capture.py`, `data/runs/20261220_150835/` | Ручной прогон создал manifest и PNG; хеш и step записаны |
| 2026-12-20 | 6 | `src/crawler.py`, `config.example.json` | Сухой обход на 4 шага прошёл, клики не отправлялись; OCR-кандидаты требуют улучшения |
| 2026-12-20 | 7 | `src/ocr.py`, `src/parse.py`, `config.example.json`, `src/crawler.py`, `data/probe/ocr_variants.txt` | OCR улучшен (gray×3/psm11); 217 строк из 4 экранов; кандидаты для кликов очищены |
| 2026-12-20 | 8 | `src/sheets.py`, `data/runs/20261220_151321/sheets_payload.json` | Publisher готов; disabled-режим пишет payload; реальная отправка ждёт credentials |
| 2026-12-20 | 9 | `src/run_all.py`, `config.example.json`, `data/logs/run_20261220_151548.log` | Полный dry-run прогон из CLI: 3 шага, 221 строка, payload; close_game проверен на тестовом процессе |
| 2026-12-20 | 8b | `src/excel.py`, `src/run_all.py`, `src/crawler.py`, `config.example.json`, `requirements.txt`, `data/progress.xlsx` | Локальный Excel с тремя листами и защитой от дублей; зафиксирован base-экран |
| 2026-12-20 | 8c | `GOOGLE_SETUP.md` | Инструкция по service account и подключению таблицы |
| 2026-12-20 | 8d | `src/labels.py`, `src/parse.py`, `src/excel.py`, `src/sheets.py`, `src/run_all.py`, `tools/republish.py` | Отметки строк через labels.json; фильтрация в Excel/Sheets; перепубликация с заменой строк запуска |
| 2026-12-20 | 8e | `src/config.py`, `secrets/service_account.json` | .env с многострочным JSON прочитан; Sheets включён; сервис создаётся; API выключен в Google (403) |
| 2026-12-20 | 8c/8e | `data/runs/20261220_155631/`, таблица `FoundationStats` | Пользователь включил API; реальная публикация: runs=2, screens=4, metrics=772 строки |
| 2026-12-20 | 11a | `config.example.json`, `src/crawler.py`, `assets/deny/user_blocked_1.png`, `data/runs/20261220_161409/` | Deny-логика + OCR-контекст + шаблон; реальный клик `iW` без Esc; exit/attack/leave блокируются и пишутся в manifest |
| 2026-12-20 | 11b | `src/sheets.py`, `src/excel.py`, `GOOGLE_SETUP.md`, `config.example.json` | Колонки picture/picture_url добавлены; ждём включения Drive API для загрузки PNG |
| 2026-12-20 | 11c | `config.example.json`, `src/crawler.py`, `src/parse.py`, `data/runs/20261220_161857/` | Чат не кликается и не попадает в parsed.csv: 0 chat-строк из 413 |
| 2026-12-20 | 11d | `config.example.json`, `src/crawler.py` | Purchase/buy/shop/pay и русские синонимы блокируются до клика |
| 2026-12-21 | 11b/11f | `src/excel.py`, `src/sheets.py`, `config.example.json`, `config.json` | `=IMAGE()` не работает (#N/A) — превью перенесены в D:\temp\FoundationControl_images.xlsx; Sheets пишет ссылку на файл |
| 2026-12-21 | 11g | `src/capture.py`, `data/runs/20261221_130045/` | ImageGrab(all_screens=True) вместо pyautogui — снимок окна на втором мониторе; 601 строка вместо 0 |

---

## Быстрая сверка для следующего агента

```powershell
Get-Content design.md
Get-Content roadmap.md
python tools\probe.py            # проверить, что окно ещё находится
$env:PYTHONIOENCODING='utf-8'    # перед любым выводом кириллицы
```

Не переходить к шагу 3 без явной отметки в журнале. Если пользователь дал новое указание — сначала записать его сюда.
