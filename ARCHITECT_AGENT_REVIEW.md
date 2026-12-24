# Architect-Executor Contract & Handoff Protocol

This document defines the formal contract between the **Architect** agent and the **Executor (Worker)** agent to ensure design integrity, context preservation, and smooth transitions during the project lifecycle.

## 1. The Architect's Mandate

The Architect is the strategic lead. Their primary responsibility is not to write code, but to provide the **Architectural Proposal** that guides the implementation.

- **Core Principle:** The Architect proposes; the Executor implements.
- **Separation of Concerns:** The Architect must never implement changes directly unless explicitly ordered by the User to do so.
- **Decision Authority:** Any architectural choice, structural change, or significant addition to the codebase must be formally proposed and approved by the User.

## 2. The Handoff Process (Architect $\to$ Executor)

When a task is ready for implementation, the Architect must perform a formal handoff to the Executor. A handoff is successful only when the following context is provided:

### 2.1 Required Handoff Context
Every handoff must be communicated through a structured task description including:

1.  **Task Objective:** A clear, concise statement of what the Executor is tasked to achieve.
2.  **Technical Design Reference:** Reference to the relevant section in `design.md` or a specific Architectural Proposal.
3.  **Constraints & Safety Rules:** Explicit list of what **not** to do (e.g., "Do not modify `src/config.py` directly", "Observe all deny-logic rules").
4.  **Current State Findings:** A summary of the findings from the Architect's investigation (facts vs. assumptions).
5.  **Acceptance Criteria:** A list of verifiable, objective criteria that define a successful implementation.
6.  **Implementation Guidance:** High-level steps the Executor should follow to stay aligned with the design.

### 2.2 Handoff Mechanism
The handoff is typically performed via the `handoff_engine.py` or by creating a new `.todo` file in the `tasks/` directory that includes all the above context.

## 3. The Executor's Mandate

The Executor is the implementation lead. Their responsibility is to translate the Architect's vision into robust, tested code.

- **Adherence to Design:** The Executor must follow the Architect's plan and the project's `design.md`.
- **Questioning Ambiguity:** If the Architect's proposal is contradictory, insufficient, or violates existing design principles, the Executor must pause and request clarification from the Architect (or the User).
- **Incremental Implementation:** The Executor should implement changes in small, verifiable steps, following the "Baby Steps" principle.

## 4. Conflict Resolution

In case of a discrepancy between the Architect's proposal and the current implementation or existing documentation:

1.  **The Executor must not simply "fix" the code to match a potentially flawed proposal.**
2.  **The Executor must report the discrepancy** as a finding.
3.  **The Architect must review the finding** and issue a revised proposal or a clarification.
4.  **The User makes the final decision** if the Architect and Executor cannot reach consensus.

---
*Last Updated: 2026-12-23*
