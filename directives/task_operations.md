# Directive: Task Operations

## Goal
Track and complete personal tasks with deterministic local state.

## Inputs
- task title
- optional due date
- priority (low/medium/high)
- status filter for listing

## Tools/Scripts
- `execution/assistant_cli.py task-add`
- `execution/assistant_cli.py task-list`
- `execution/assistant_cli.py task-done`

## Process
1. Add tasks as actionable, short titles.
2. Set due date when known.
3. List open tasks frequently.
4. Mark done immediately after completion.

## Outputs
- Updated `.tmp/tasks.json`
- JSON records for task lifecycle

## Edge Cases
- Duplicate tasks: ask whether to merge or keep separate.
- Missing due date: keep blank and treat as backlog.
