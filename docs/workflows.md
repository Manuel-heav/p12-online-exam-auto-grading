# Four project workflows

These source diagrams are reviewable in Markdown viewers that support Mermaid. The UML component diagram with provided and required ball interfaces is in `component-diagram.puml`.

## 1. Business process: question to result

```mermaid
flowchart LR
    A[Instructor signs in] --> B[Creates questions]
    B --> C[Schedules exam]
    C --> D[Student signs in]
    D --> E[Starts timed attempt]
    E --> F[Autosaves answers]
    F --> G[Submits]
    G --> H[Automatic grade]
    H --> I[Result notification]
    I --> J[Report and PDF export]
```

## 2. Component interaction: submit an attempt

```mermaid
sequenceDiagram
    actor Student
    participant UI as Web UI
    participant Auth as Authentication
    participant Exam as Exam component
    participant Grade as Grading
    participant Bank as Question Bank
    participant Reports as Reports
    participant Notice as Notifications
    Student->>UI: Submit exam
    UI->>Exam: POST /attempts/{id}/submit
    Exam->>Auth: GET /verify (Bearer token)
    Exam->>Grade: POST /internal/grade
    Grade->>Bank: POST /internal/questions
    Bank-->>Grade: Server-side answer keys
    Grade-->>Exam: Score and question details
    Exam->>Reports: POST /internal/results
    Exam->>Notice: POST /internal/notify
    Exam-->>UI: Final grade
```

## 3. Data flow: analysis and export

```mermaid
flowchart LR
    A[Student answer choices] --> B[Exam SQLite store]
    B --> C[Auto-grading]
    C --> D[Reports SQLite store]
    D --> E[Filtered report API]
    E --> F[Instructor browser]
    E --> G[PDF export]
    H[Synthetic demo generator] --> I[pandas / NumPy analysis]
    I --> J[CSV and Excel outputs]
```

## 4. Deployment and CI

```mermaid
flowchart LR
    A[Member feature branch] --> B[Pull request and review]
    B --> C[GitHub Actions tests]
    C --> D[Merge to main]
    D --> E[Docker Compose build]
    E --> F[Six service containers + Nginx]
    F --> G[Live demo on localhost:8080]
```
