# FoundationControl Project Flowchart

This document provides a high-level architectural overview of the FoundationControl system, illustrated through Mermaid diagrams.

## 1. End-to-End Execution Pipeline

This diagram describes the sequence of operations from initial game launch and environment setup to data capture, parsing, and final reporting.

```mermaid
flowchart TD
    Start([run_all.py]) --> EnsureGame[ensure_game (window.py)]
    EnsureGame --> CreateRun[create_run (capture.py)]
    CreateRun --> Crawl[crawl (crawler.py)]
    
    subgraph ExplorationLoop [Pipeline.run Loop]
        Scan[scanner.scan_screen (scanner.py)]
        GetAction[walker.get_next_action (walker.py)]
        Execute[walker.execute_action (walker.py)]
        
        Scan --> GetAction
        GetAction --> Execute
        Execute --> Scan
    end
    
    Crawl --> Pipeline[Pipeline (pipeline.py)]
    Pipeline --> Process[process_run (parse.py)]
    Process --> Labels[apply_labels (labels.py)]
    Labels --> Excel[ExcelPublisher (excel.py)]
    Labels --> Sheets[SheetsPublisher (sheets.py)]
    
    Excel --> Save[save_manifest (capture.py)]
    Sheets --> Save
```

## 2. Autonomous Self-Healing & Anomaly Response Loop

This diagram illustrates the two-tier autonomous response system: immediate remediation following health audits and trend-based response to evolving metrics.

```mermaid
flowchart TD
    subgraph IntegratedEngine [Self-Healing Engine Orchestration]
        SHE[SelfHealingEngine (self_healing_engine.py)] --> HealthMon[HealthMonitor.check_all (monitor_health.py)]
        HealthMon -- Unhealthy --> AuditRemediation
        HealthMon -- Healthy --> SHE
        SHE --> TrendResponse
    end

    subgraph AuditRemediation [Audit & Remediation Flow]
        direction TB
        Auditor[Auditor.run_audit (auditor.py)] --> Orchestrator[ActionOrchestrator.orchestrate (anomaly_orchestrator.py)]
        Orchestrator --> Cleanup[run_cleanup (cleanup.py)]
        Orchestrator --> ResourceMgr[ResourceManager.handle_predictive_anomalies (resource_manager.py)]
    end

    subgraph TrendResponse [Trend-based Response Flow]
        direction TB
        Agg[AnalysisUtils.aggregate_metrics (analysis_utils.py)] --> Trends[AnalysisUtils.analyze_trends (analysis_utils.py)]
        Trends --> Responder[AutomatedAnomalyResponder.evaluate_trends (automated_anomaly_responder.py)]
        Responder --> Recovery[RecoveryEngine.attempt_recovery (recovery.py)]
        Recovery --> Notify[NotificationManager.notify (notifications.py)]
    end
```

## 3. Maintenance & Reporting Architecture

This diagram outlines the specialized components responsible for system monitoring, maintenance tasks, and data dissemination.

```mermaid
flowchart LR
    subgraph Monitoring [Monitoring & Telemetry]
        TM[TelemetryClient (telemetry.py)] --> AM[AlertingManager (telemetry.py)]
        HM[HealthMonitor (monitor_health.py)]
    end

    subgraph Maintenance [Maintenance & Cleanup]
        direction TB
        AU[Auditor (auditor.py)]
        AO[ActionOrchestrator (anomaly_orchestrator.py)]
        SM[SchedulerManager (scheduler_manager.py)]
        RM[ResourceManager (resource_manager.py)]
        LR[LogRotator (maintenance/log_rotator.py)]
        CT[run_cleanup (cleanup.py)]
    end

    subgraph Reporting [Reporting Architecture]
        EP[ExcelPublisher (excel.py)]
        SP[SheetsPublisher (sheets.py)]
        RG[ReportGenerator (report_generator.py)]
    end
```
