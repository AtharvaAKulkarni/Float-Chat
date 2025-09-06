# FloatChat Backend

This repository contains the backend for the **FloatChat** project, built with **FastAPI**.  
Follow the steps below to set up and run the server locally.

---

## Prerequisites

Make sure you have the following installed:

- [Python 3.12+](https://www.python.org/downloads/)
- [pip](https://pip.pypa.io/en/stable/installation/)
- [Conda](https://docs.conda.io/en/latest/miniconda.html) *(optional, if you're using Conda)*

---

## Setup Instructions

### 1. Deactivate Conda (if active)
If you are currently inside a Conda environment, deactivate it:

```bash
conda deactivate
```

### 2. Create a Virtual Environment
Create a virtual environment named backend inside the project root:

```bash
python -m venv backend
```

### 3. Activate the Virtual Environment
Windows (Command Prompt or PowerShell):

```bash
.\backend\Scripts\activate
```

### 4. Install Required Packages
Install dependencies from requirements.txt:

```bash
pip install -r requirements.txt
```

### 5. Run the FastAPI Server
Start the FastAPI server using Uvicorn:

```bash
uvicorn app.main:app --reload
```
--reload enables automatic reloading when you make changes to the code.

By default, the server will run at:
http://127.0.0.1:8000
```bash
FLOATCHAT/
│
├── backend/                # Virtual environment
│
├── app/
│   └── main.py              # FastAPI application entry point
│
├── intent_classifi/
│   ├── __init__.py
│   └── classifier.py        # Intent classification logic
│
├── sql_generator/
│   ├── __init__.py
│   └── sql_gen.py           # SQL generation logic
│
└── requirements.txt       # List of dependencies
```

## Summary of Commands
```bash
conda deactivate
python -m venv backend
.\backend\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

