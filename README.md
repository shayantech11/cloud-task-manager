# Cloud Task Manager

A small Flask task manager (users, tasks, categories) used to demonstrate
CI/CD to Microsoft Azure with Jenkins and GitHub Actions.

## Features
- Register and log in
- Add, complete and delete tasks
- Group tasks by category
- `/health` endpoint that reports the app version

## Run locally
    python -m venv venv
    .\venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    python -m pytest
    python -m flask --app wsgi run

Then open http://127.0.0.1:5000.

## Tech stack
Python, Flask, SQLite, Docker, GitHub Actions, Jenkins, Azure App Service.

## Author
Muhammad Shayan Younas