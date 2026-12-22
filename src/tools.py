import csv
from pathlib import Path
import json
import uuid

EMPLOYEES_CSV = Path(__file__).resolve().parents[1] / "data" / "employees.csv"
ACCESS_TASKS_JSON = Path(__file__).resolve().parents[1] / "data" / "access_tasks.json"

def find_employee(employee_id:str) -> dict |None:
    """Return the matching employee CSV row, or None if it does not exist."""
    with open(EMPLOYEES_CSV, newline="", encoding="utf8") as f:
        for row in csv.DictReader(f):
            if row["employee_id"] == employee_id:
                return row
    return None

def create_access_task(action: dict) -> dict:
    """Saves a simulated access task to data/access_tasks.json"""
    task_id = str(uuid.uuid4())
    task = {
        **action, 
        "task_id": task_id, 
        "status": "created_simulated",
        "simulated": True
    }
    ACCESS_TASKS_JSON.parent.mkdir(parents=True, exist_ok=True)
    if ACCESS_TASKS_JSON.is_file():
        with open(ACCESS_TASKS_JSON, encoding="utf8") as f:
            tasks = json.load(f)
    else:
        tasks = []
    tasks.append(task)
    with open(ACCESS_TASKS_JSON, "w", encoding="utf8") as f:
        json.dump(tasks, f, indent=2)
    return task
    

