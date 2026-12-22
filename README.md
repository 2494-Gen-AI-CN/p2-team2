# Employee Access Assistant

A Streamlit assistant that answers employee access questions using company policy documents and helps prepare access requests. Requests are reviewed before a simulated action. **The app does not change real access.**

## Features

- Loads policy documents from `data/docs/` and indexes them in local Chroma.
- Answers policy questions from retrieved documents and shows source citations.
- Keeps conversation context within each conversation thread.
- Looks up employee records from `data/employees.csv`.
- Routes access requests through planning and review, with a limited retry loop.
- Pauses for human approval before creating a simulated access task.
- Returns readable errors when a request fails.
- Writes masked request records to `logs/requests.jsonl`.

## Graph workflow

```mermaid
flowchart TD
    docs["Policy documents in data/docs"] --> ingest["src/ingest.py<br/>split and embed"]
    ingest --> chroma[("Local Chroma collection")]

    start([START]) --> mask["mask_pii"]
    mask --> triage["triage"]

    triage -->|policy question| answer["answer_from_docs"]
    chroma -. retrieved context .-> answer
    answer --> finish1([END])

    triage -->|standard, contractor, or privileged request| lookup["lookup_employee"]
    triage -->|manager approval missing| manager["needs_manager_approval"]
    manager --> finish2([END])

    lookup -->|active account| planner["planner"]
    lookup -->|inactive account| blocked["blocked_account"]
    lookup -->|not found or failure| error["handle_error"]
    blocked --> finish3([END])

    planner --> reviewer["reviewer"]
    reviewer -->|rejected, retry available| planner
    reviewer -->|rejected at retry limit| escalate["escalate"]
    reviewer -->|approved draft| approval{{"human_approval"}}

    approval -->|approve| execute["execute_action<br/>(simulated)"]
    approval -->|reject| rejected["rejected"]
    execute --> finish4([END])
    rejected --> finish5([END])
    escalate --> finish6([END])
    error --> finish7([END])
```

## Scenario results summary

| Scenario | Route | Outcome | Result |
|---|---|---|---|
| S1 | `policy_question` | `answered` | Standard employee access answer; ACC-002 and HR-001 cited in the recorded run |
| S2 | `standard_employee` | `submitted_simulated` | Approved in Streamlit; simulated action only |
| S3 | `standard_employee` | `rejected_by_person` | Rejected in Streamlit; nothing submitted |
| S4 | `policy_question` | `unknown` | Returned “I do not know” |
| S5 | `standard_employee` | `submitted_simulated` | Reviewer retry passed; simulated action approved |
| S6a–S6b | `policy_question` | `answered` | Follow-up answered in the same conversation; S6b had empty `cited_ids` in the recorded run |
| S7 | `standard_employee` | `error` | Returned a readable error message |

See [scenarios.md](scenarios.md) for the inputs, expected results, actual results, and improvement notes.

## Project data

- `data/docs/`: policy documents used for retrieval
- `data/employees.csv`: sample employee records for access-request scenarios
- `chroma/`: local vector database created during ingestion
- `logs/requests.jsonl`: local request history; it is ignored by Git

## Requirements

- Python 3.12
- AWS credentials with Amazon Bedrock access in `us-east-1`
- An AWS profile named `rag-course` (the default in `src/config.py`)

The app uses Amazon Nova Lite for chat, Titan Text Embeddings for retrieval, and a local Chroma database stored in `chroma/`. Docker is not required by the current configuration.

## Models and cost

- AWS Region: `us-east-1`
- Chat model ID: `amazon.nova-lite-v1:0`
- Embedding model ID: `amazon.titan-embed-text-v2:0`
- AWS monthly budget usage shown so far: 0.04% of a $5 budget (displayed as $0.00). This is month-to-date account usage, not an isolated per-run measurement.

## Setup

Configure AWS credentials for the `rag-course` profile before running ingestion or the app. Do not add AWS keys to this repository.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### macOS or Linux

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Windows application control workaround

If Windows application control blocks the gRPC DLL, use a Conda environment with the Anaconda gRPC package:

```bash
conda create -n p2-team2-py312 python=3.12 grpcio=1.83.0 -c anaconda
conda activate p2-team2-py312
python -m pip install -r requirements.txt
```

## Ingest policy documents

Run this after adding or changing files in `data/docs/`:

```bash
python -m src.ingest
```

## Run the app

```bash
python -m streamlit run app.py
```

Enter an employee ID in the sidebar. The app displays retrieved policy sources, request status, and simulated approval actions.

## Detailed results

See [scenarios.md](scenarios.md) for the full scenario inputs and outcomes.
