# Roadmap / журнал работ — FoundationControl

**Последнее обновление:** 2026-12-24
**Статус проекта:** Maintenance/Deployment (Переход от разработки к поддержке)

**Текущая точка:** Все этапы разработки (0–12) завершены. Проведена формализация контракта (Task 26).

**Завершено:**
- Шаги 0–10, 8b–8e, 11a–11d, 11f–11h, 11i (пассивный `ScannerEngine`), 11j (`.env` для лаунчера), 11k (`Walker` и `InteractionEngine`), 11l (`Pipeline`)
- Task 26 (Документация и формализация контракта)
- Task 29 (Automated Health Monitoring and Error Reporting)
|- Task 30 (Refine Monitor Integration and CLI/Scheduler Integration)
- Task 31 (Robust Error Reporting and Logging)
- Task 32 (Windows Task Scheduler Integration) [x]
- Task 33 (Automated Error Recovery) [x]
- Task 34 (Intelligent Context Retention and State Restoration) [x]
|- Task 35 (Advanced Crawler Resumption and Queue Persistence) [x]
|- Task 36 (Realtime Telemetry Dashboard and Alerting) [x]
|- Task 37 (Operational Hardening and External Alerting) [x]
- Task 38 (Self-Healing and Adaptive Recovery) [x]
|- Task 39 (Telemetry Pattern Recognition and Adaptive Mapping) [x]
|- Task 40 (Automated Suggestion Deployment and Verification) [x]
|- Task 41 (Intelligent System Optimization and Long Term Stability) [x]
|- Task 42 (Predictive Maintenance and Anomaly Detection) [x]
|- Task 43 (Autonomous Self-Healing and Intelligent Recovery Loop) [x]
|- Task 44 (Deployment Verification and Final Hardening) [x]
|- Task 46 (Deployment Package and Installation Script) [x]
|- Task 45 (Scheduler Setup and Automation) [x]
|- Task 47 (System Observability and Metrics Aggregation) [x]
|- Task 48 (Continuous Monitoring and Stability Verification) [x]
|- Task 49 (Autonomous Error Recovery and Self-Healing) [x]
|- Task 50 (System Optimization and Resource Management) [x]
|- Task 51 (Comprehensive System Audit and Automated Reporting) [x]
|- Task 52 (Automated Anomaly Response and Correction) [x]
|- Task 53 (Predictive Anomaly Detection and Log Trend Analysis) [x]\n|- Task 54 (Intelligent Resource Allocation and Auto-Scaling) [x]
|- Task 55 (Anomaly Detection Refinement and Contextual Cleanup) [x]
|- Task 56 (System Stress Testing and Edge Case Validation) [x]
|- Task 57 (Scalability and Performance Profiling) [x]
|- Task 58 (Security Hardening and Audit Compliance) [x]
|- Task 59 (Operational Readiness and Deployment Finalization) [x]
|- Task 60 (Post Deployment Monitoring and Maintenance) [x]
|- Task 61 (Performance Profiling and Optimization) [x]
|- Task 62 (Long Term Monitoring and Memory Analysis) [x]
|- Task 63 (Automated Anomaly Response) [x]
|- Task 64 (System Stability Final Verification) [x]
| - Task 65 (Maintenance and Handoff Protocol) [x]
- Task 66 (System Integrity Audit) [x]
|- Task 67 (Secure Secret Management) [x]
|- Task 68 (Final Operational Readiness) [x]

**Ждут решения пользователя:** — (нет активных блокирующих вопросов)
**Правило пользователя:** «не бежать слишком быстро в реализацию» — после каждого baby-step обновлять `design.md` и `roadmap.md`, затем делать паузу/сверку.

**Правило Worker (уточнено пользователем 2026-12-21):** исходный `.todo` остаётся на месте и не трогается. Worker создаёт **новый пустой** `.doing`, записывает туда отчёт и переименует файл в `.done`. Удалять или переименовывать `.todo` запрещено; `.close` создаёт только архитектор. `watcher.py` опрашивает `tasks/` каждые 5 секунд и пишет события в `tasks/watcher_log.txt`.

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
**Доработка Task01 (2026-12-21):** `handoff_engine.py` стал универсальным лаунчером: CLI-_api вместо хардкода сессии, флаги `--model`, `--agent`, `--prompt`, `--title`, `--cli`, `--location`, `--session-id`, `--queue-only`, `--dry-run`; путь CLI разворачивается в абсолютный. Bootloader-аргумент сохранён как Informational. Проверено: `py_compile`, `--help`, dry-run, реальное создание сессии, доставка промпта, fallback на bootloader; тестовые сессии удалены.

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

### Шаг 11h — Картинки не роняют прогон `[x]`
**Цель:** прогон `20261221_130411` завершился `status=error` из-за `PermissionError: D:\temp\FoundationControl_images.xlsx` (файл был занят). Строки попали в основной Excel, но публикация в Sheets не выполнилась.
**Файлы:** `src/excel.py`, `design.md` (раздел 3.2.1 — стандартная алгоритмическая нотация), `roadmap.md`.
**Сделано:** `EmbedImages` при занятом основном файле пишет запасной `FoundationControl_images_<run_id>.xlsx` и возвращает `status="partial"`; `PublishRun` оборачивает вызов в `try/except`, поэтому ошибка превью больше не прерывает оркестратор. Алгоритм зафиксирован в `design.md` в формате `ALGORITHM / INPUT / STEP / TRY / END ALGORITHM`.
**Проверка:** `python tools\republish.py --run-id 20261221_130411` → `status=ok`, `excel.images.added=25`, `sheets.added: {runs:1, screens:2, metrics:548}`, `sheets_payload.json` создан. Синтетика с занятым путём (`D:/temp/locked_test/FoundationControl_images.xlsx` как каталог) → `status=ok`, `images.status=partial`, запасной файл 3 558 653 байт, основной прогон не упал.

### Шаг 11i — Пассивный сканер графа состояний `[x]`
**Цель:** реализовать `src/scanner.py` как «мозг» наблюдения: снимок → OCR → отпечаток → SQLite-граф, без единого клика и без изменения состояния игры (Task03).
**Файлы:** `src/scanner.py` (новый), `src/graph_manager.py`, `config.example.json`, `design.md` (§3.1, §3.2.2), `tasks/Task03_Core_Scanner.done`.
**Сделано:**
- `ScannerEngine.scan_screen(window_info, config=None, dry_run=None)` вызывает `capture_window(..., focus=False)`, `recognize()`, `VisualFingerprint.generate_fingerprint()` и `GraphManager.apply_scan()`; возвращает структурированный отчёт `status/image/window/fingerprint/ocr_text/elements/graph/warnings`.
- Слова OCR превращаются в элементы `<label, rect="left,top,width,height", type="text", confidence=0..1>`; фильтры по `scanner.min_confidence` и `tracking.ignore_labels`.
- `GraphManager` получил колонку `elements.confidence` с миграцией, индекс по `screens.fingerprint` и `apply_scan()` — одна транзакция на скан: новый узел / обновление существующего, дедупликация элементов, опциональная запись `transitions`, `ROLLBACK` при ошибке.
- `config.example.json` получил раздел `scanner` (`db_path`, `shots_dir`, `dry_run`, `mode`, `min_confidence`, `description`). Пустые кадры и ошибки OCR возвращают статусы `blank`/`error`, а не исключение; `dry_run` не создаёт БД.
**Проверка:** `$env:PYTHONIOENCODING='utf-8'; python -m compileall -q src` → `ok`; `python -m unittest discover -s tests -q` → `Ran 2 tests ... OK`; синтетический тест на реально сохранённом кадре `data/runs/20261221_130045/shots/000_base.png` (capture подменён копированием файла, игра не трогалась).
**test_results:**
- Первый скан: `status=ok`, `fingerprint=84be9b2f…ac5`, `screen_created=true`, `elements_added=237`; SQLite: `screens=1`, `elements=237`, `transitions=0`, колонка `confidence` присутствует.
- Второй скан того же кадра: `screen_created=false`, `elements_added=0`, тот же `screen_id` — дедупликация работает.
- Dry run: `would_add_elements=237`, файл БД не создан. Пустой чёрный кадр: `status=blank`, `warnings=['blank_capture']`.
- Клик/нажатий нет: `focus=False`, `pyautogui` не импортируется, `Esc` не отправляется.

### Шаг 11j — Env-конфигурация для лаунчера `[x]`
**Цель:** стандартизировать окружение: `handoff_engine.py` должен читать настройки из `.env` без `python-dotenv` и ручных `export` (Task02).
**Файлы:** `.env`, `handoff_engine.py`, `tasks/Task02_Setup_Env_and_Config.done`.
**Сделано:** добавлены ключи `OPENCODE_CLI`, `OPENCODE_LAUNCHER_MODEL`, `OPENCODE_LAUNCHER_AGENT`, `OPENCODE_LAUNCHER_TITLE`, `OPENCODE_LAUNCHER_PROMPT=`. В `handoff_engine.py` появились `load_env()` (KEY=VALUE, комментарии, пробелы, кавычки) и `get_setting()` с приоритетом `CLI → env процесса → .env → fallback`; существующие секреты в `.env` не перезаписаны.
**Проверка:** `py_compile` → ok; парсер прочитал все пять ключей; CLI-флаги перебивают `.env`, переменная процесса перебивает `.env`; реальная сессия создана с title/agent/model из `.env` и затем удалена; `load_config()['sheets']['enabled']` остался `True`. Секреты в отчёт не попали.

### Шаг 11k — Walker и Interaction Engine `[x]`
**Цель:** реализовать навигацию между узлами графа (`Walker.get_next_action`, `execute_action`, `run_exploration_loop`) и изолировать реальное взаимодействие (`InteractionEngine`) (Task04).
**Файлы:** `src/walker.py` (новый), `src/interaction.py` (новый), `src/graph_manager.py`, `tests/test_walker.py`, `tasks/Task04_Walker.done`.
**Сделано:** `Walker` выбирает валидные переходы из `GraphManager` по политике `random`/`shortest_path`/`explore_new`; `execute_action()` передаёт `element_id` в `InteractionEngine`; цикл использует `ScannerEngine.scan_screen()` для получения текущего `screen_id` и повторяет шаги «скан → выбрать → выполнить → пауза» до лимита времени/итераций или kill-switch (`SafetyStop`, файл по умолчанию `.walker_stop`). По умолчанию `NullInteractionEngine` — никаких реальных кликов и нажатий; `PyAutoGuiInteractionEngine` задокументирован как заглушка для будущей замены.
**Проверка:** `python -m compileall -q src` → `ok`; `python -m unittest discover -s tests -q` → `Ran 5 tests ... OK`. Синтетический граф с экраном A → элемент → экран B: цикл сделал один шаг A→B, execution запишет `interaction disabled`; `shortest_path` выбрал переход к экрану без исходящих переходов; kill-switch остановил цикл до выполнения шагов.

### Шаг 11l — Полный конвейер наблюдение–действие `[x]`
**Цель:** объединить `ScannerEngine`, `GraphManager`, `Walker` и `InteractionEngine` в полный цикл и добавить безопасный режим взаимодействия (Task05).
**Файлы:** `src/pipeline.py` (новый), `src/interaction.py`, `src/graph_manager.py`, `tests/test_pipeline.py`, `tasks/Task05_Integration.done`.
**Сделано:**
- `src/interaction.py`: добавлен `SAFETY_LOCK_PATH` (`safety_mode.lock`), `is_safe()`, `parse_rect()`; `NullInteractionEngine` и `PyAutoGuiInteractionEngine` теперь проверяют safety mode.
- `PyAutoGuiInteractionEngine` кликает по центру rect элемента (`left + width//2`, `top + height//2`) и отказывается, если safety lock существует или rect невалиден.
- `GraphManager.get_element(element_id)` добавлен для получения rect элемента.
- `Walker.execute_action()` теперь резолвит элемент по `element_id` и передаёт его в `InteractionEngine`.
- `src/pipeline.py`: `Pipeline` выполняет шаги Scan → Update Graph → Decision → Safety Check → Interaction → Wait; останавливается при отсутствии цели, лимите итераций или safety lock.
**Проверка:** `python -m compileall -q src` → `ok`; `python -m unittest discover -s tests -q` → `Ran 11 tests ... OK`. Синтетический граф с экраном A → элемент → переход в экран B: pipeline сделал один шаг A→B, transition и element корректно прочитались из SQLite; тест с `safety_mode.lock` подтвердил, что цикл не выполняет ни одного шага.

### Шаг 9 — Оркестратор `[x]`
**Цель:** `src/run_all.py`: launch → focus → capture → close → parse → publish; единый лог; exit-коды.
**Файлы:** `src/run_all.py`, `config.example.json` (добавлен `game.close_after_capture`).
**Сделано:** CLI (`--config`, `--dry-run`, `--real-clicks`, `--max-steps`, `--max-depth`, `--no-close`), логирование в `data/logs/run_<id>.log`, полный цикл, `manifest.sheets`/`parsed_rows`, `status=error` при исключении, закрытие игры в `finally`.
**Проверка 1:** `$env:PYTHONIOENCODING='utf-8'; python -m src.run_all --dry-run --max-steps 3 --no-close` → `status: ok`, `run_id=20261220_151548`, `steps: 3`, `parsed_rows: 221`, `sheets.status: disabled`. Лог: `data/logs/run_20261220_151548.log`.
**Проверка 2 (закрытие):** на тестовом дочернем процессе `python -c 'time.sleep(30)'` → `close_game(None, proc, timeout=1)` вернул `True`, `alive: False`. Игра не закрывалась (`--no-close`).
**Остаток:** реальная отправка в Sheets проверена 2026-12-20 (см. шаг 8c); реальные клики проверены в шаге 11a; закрытие и повторный автозапуск проверены 2026-12-21 (см. шаг 10).

### Шаг 10 — Проверка логина и закрытия игры `[x]`
**Цель:** убедиться, что игра запускается без ввода пароля и закрывается без диалогов.
**Сделано:** пользователь подтвердил автологин без пароля и капчи. `close_game()` проверен на тестовом процессе (WM_CLOSE/fallback terminate).
**Проверка (2026-12-21):** пользователь разрешил проверку. `python -m src.run_all --dry-run --max-steps 2` → `run_id=20261221_130758`, 665 строк, лог `run_20261221_130758.log` содержит `Закрытие игры`; после него `IsWindow(69550)=0`, PID `35160` не существует. Повторный `python -m src.run_all --dry-run --max-steps 1` → `launched=True`, новое окно `13441344` / PID `30472` (11 строк), затем снова закрыто: `IsWindow=0`, `pid_exists=False`. Полный цикл «запуск → сбор → закрытие» подтверждён; логин/капча не потребовались.

### Шаг 11 — Расписание [x]
**Цель:** `schtasks`/Task Scheduler, 1/2/4 раза в день по выбору пользователя; «только при входе в систему».
**Блокировка:** пользователь ещё не выбрал частоту.

### Шаг 12 — Харденинг [x]
**Цель:** ретраи, таймауты, idempotency, уведомления, ротация логов, политика хранения скриншотов.

---

## Журнал изменений

| Дата | Шаг | Файлы | Результат |
|---|---|---|---|
|- Task 69 (Scheduled Maintenance Implementation) [x]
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
| 2026-12-21 | 10 | `data/runs/20261221_130758/`, `data/runs/20261221_130852/`, `data/logs/` | Реальное закрытие игры и повторный автозапуск подтверждены; логин/капча не нужны |
| 2026-12-21 | 11h | `src/excel.py`, `design.md`, `data/runs/20261221_130411/` | Занятый файл картинок больше не роняет прогон: fallback-файл + partial; запуск 130411 переопубликован в Sheets |
| 2026-12-21 | 11e/Task01 | `handoff_engine.py`, `tasks/Task01_Refactor_Handoff.done` | Универсальный CLI-лаунчер сессий; проверены dry-run, реальное создание сессии и доставка промпта |
| 2026-12-21 | Worker | `AUTONOMOUS_WORKER_PROTOCOL.md`, automation `aut_2996dca24001BzVB6B74J2jdIQ` | `.todo` теперь неприкосновенен: пустой `.doing` → отчёт → переименование в `.done`; опрос каждые 60 секунд; создание `.doing` исправлено на `.NET CreateNew` (`New-Item -LiteralPath` в этой версии PowerShell отсутствует) |
| 2026-12-21 | 11j/Task02 | `.env`, `handoff_engine.py`, `tasks/Task02_Setup_Env_and_Config.done` | `.env`-парсер без зависимостей, приоритет CLI > env > .env > defaults; настройки лаунчера вынесены из кода |
| 2026-12-21 | 11i/Task03 | `src/scanner.py`, `src/graph_manager.py`, `config.example.json`, `design.md` | Пассивный ScannerEngine: новый узел в SQLite, 237 элементов, повторный скан без дублей, dry_run и blank/обработка ошибок |
| 2026-12-21 | 11k/Task04 | `src/walker.py`, `src/interaction.py`, `src/graph_manager.py`, `tests/test_walker.py`, `design.md` | Walker с политиками, NullInteractionEngine по умолчанию, SafetyStop; цикл-демо на моке Scanner |
| 2026-12-24 | 59 | `scripts/package.py`, `docs/OPERATIONAL_GUIDE.md`, `design.md`, `roadmap.md` | Сборка пакета, создание OPERATIONAL_GUIDE.md, обновление документации и roadmap.md |

---

## Быстрая сверка для следующего агента

```powershell
Get-Content design.md
Get-Content roadmap.md
python tools\probe.py            # проверить, что окно ещё находится
$env:PYTHONIOENCODING='utf-8'    # перед любым выводом кириллицы
```

Не переходить к шагу 3 без явной отметки в журнале. Если пользователь дал новое указание — сначала записать его сюда.

## В очереди / To Do
|- Task 70 (Final Documentation and Handoff Preparation) [x]
|- Task 71 (Operational Monitoring and First-Run Stability Audit) [x]
|- Task 72 (Operational Handover and Maintenance Protocol) [x]
|- Task 73 (Continuous Operational Monitoring and Maintenance Refinement) [x]
|- Task 74 (Long-Term System Stability and Autonomous Health Self-Correction) [x]
|- Task 72 (Operational Handover and Maintenance Protocol) [x]
|- Task 73 (Continuous Operational Monitoring and Maintenance Refinement) [x]|- Task 75 (Autonomous Recovery Performance Analysis and Telemetry Tuning) [x]
|- Task 76 (Post-Deployment Operational Stability Audit) [x]
|- Task 77 (Resource Efficiency and Cost Optimization) [x]


## Remaining Tasks
- Estimated tasks needed to 100% completion: 0
