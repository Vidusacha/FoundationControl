

### 3.7. Развертывание и эксплуатация

#### Процесс развертывания
Для развертывания используется `deploy.py`, который:
1. Создает необходимую структуру каталогов (`data/runs`, `data/logs`, и т.д.).
2. Настраивает конфигурационные файлы.
3. Устанавливает зависимости из `requirements.txt`.
4. Создает виртуальное окружение.

#### Эксплуатация и мониторинг
Система спроектирована для работы в фоновом режиме. Основные компоненты мониторинга:
- **Health Check**: Активная проверка внешних API.
- **Log Analysis**: Пассивный анализ логов на предмет ошибок.
- **Alerting**: Оповещение через логи, вебхуки и CSV файлы для последующего анализа.
- **Recovery**: Автоматическое восстановление при обнаружении проблем.
- **Performance Profiling**: Сбор метрик (CPU, RAM, Disk IO) через `PerformanceProfiler` для выявления узких мест в OCR и циклах `ScannerEngine`/`Crawler`.

### 3.8. Performance Profiling and Optimization
Для оптимизации производительности используется модуль `src/profiler.py`. Он позволяет:
1. Собирать метрики использования ресурсов в процессе работы.
2. Идентифицировать узкие места в OCR (preprocessing, Tesseract) и в работе `ScannerEngine`/`Crawler`.
3. Проводить долгосрочный анализ для минимизации нагрузки на систему.

#### Долгосрочный мониторинг и оптимизация (Long-term Monitoring)
Для выявления скрытых утечек памяти и корреляции нагрузки с этапами конвейера внедрены следующие механизмы:
- **Автономный цикл мониторинга**: Скрипты в `scripts/` позволяют запускать конвейер в цикле на длительный период.
- **Агрегация данных**: Инструменты в `src/analysis_utils.py` позволяют объединять метрики из множества запусков для статистического анализа.
- **Стратегия оптимизации**:
    - **Memory Pooling**: Использование пула буферов для предотвращения фрагментации памяти при работе с изображениями.
    - **Adaptive OCR**: Снижение частоты OCR-запросов при обнаружении высокого CPU/RAM использования.
    - **Batch Logging**: Группировка записей логов для снижения нагрузки на Disk IO.

### 3.9. Maintenance and Handoff

#### Maintenance
Routine maintenance includes:
- **Dependency Management**: Monthly check for updates and running `deploy.py`.
- **Data Cleanup**: Weekly rotation of logs and archiving of old run data in `data/runs/`.
- **Health Audits**: Monthly execution of the system audit tool.

#### Handoff Procedure
When transitioning the system to a new operator:
1. **Documentation Review**: Ensure the new operator has read `design.md`, `docs/OPERATIONAL_GUIDE.md`, and `docs/MAINTENANCE_GUIDE.md`.
2. **Environment Verification**: Run the deployment script `deploy.py` and the full test suite to ensure the environment is correctly configured.
3. **Credential Handover**: Securely transfer all necessary credentials (Google Cloud, Ollama, etc.) via the appropriate secret management system.
4. **Initial Run Observation**: Observe the first automated cycle to ensure the system behaves as expected in the new environment.


