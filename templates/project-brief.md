# Project brief template

> Copy this file when describing a project. Keep statements factual and link each claim to something a reviewer can inspect.

## Snapshot

- **Project:**
- **Repository:**
- **Your role:**
- **Dates:**
- **One-line purpose:**

## User and problem

- Who uses it?
- What task or pain point does it address?
- What is the smallest end-to-end workflow?

## Architecture

```mermaid
flowchart LR
  User[User] --> UI[Interface]
  UI --> API[Application layer]
  API --> Data[(Data store)]
```

Replace the placeholder nodes with the actual components. Name the important boundaries and data movement.

## Contributions and evidence

| Claim | Evidence link (file, line, commit, demo) | What the evidence shows |
| --- | --- | --- |
|  |  |  |

## One important decision

- **Decision:**
- **Options considered:**
- **Reason for the choice:**
- **Trade-off or limitation:**
- **What you would change now:**

## Build and run

```text
Build command:
Run command:
Expected result:
```

## Reflection

- What did you learn from a failure or unexpected result?
- What would you test next?
- What would you extend if the constraints changed?
