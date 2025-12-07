🌟 Overview

A REST API built with FastAPI for managing a ToDo list.

Key Technologies:

Data Validation: Pydantic

Database: SQLAlchemy (ORM) with Alembic for migrations

Security: JSON Web Tokens (JWT) and Password Hashing (Bcrypt)

⚙️ Setup and Installation

This guide assumes you have Python and Git installed.

1. Clone the Repository

git clone <Your Repository URL>
cd ToDoApp


2. Create and Activate Virtual Environment

# Create env
python -m venv .venv
# Activate env (Windows CMD/PowerShell)
.\.venv\Scripts\activate


3. Database Setup and Migration

This project uses Alembic to manage database schema updates. SQLite is the default development database.

Install Dependencies: Please ensure all dependencies, including alembic, sqlalchemy, and database drivers, are installed from the separate requirements.txt file.

Initialize Alembic (First time):

alembic init alembic


Run Migrations: Creates/updates all required tables (users, todos, etc.).

alembic upgrade head


🚀 Running the API Server

Start the API server in development mode.

# Runs on [http://127.0.0.1:8000](http://127.0.0.1:8000)
uvicorn main:app --reload


Accessing Endpoints

Swagger UI: http://127.0.0.1:8000/docs

ReDoc: http://127.0.0.1:8000/redoc