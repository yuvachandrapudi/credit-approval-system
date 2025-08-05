
# Credit Approval System

A Django-based backend system for managing customer and loan data, checking loan eligibility, and automating loan approval using business rules and historical data.

## 📌 Project Overview

This project is designed to simulate a **credit approval system** that processes customer registrations, evaluates creditworthiness using historical data, and manages loan lifecycle through REST APIs. It also uses **Redis** and **Celery** for handling background tasks such as processing Excel files.

## 🚀 Features

- 📄 Register new customers
- 💳 Check loan eligibility using business logic and credit score
- ✅ Create a new loan based on eligibility
- 🔍 View loan details by loan ID
- 📋 View all loans by customer ID
- ⏱️ Background processing of uploaded Excel data using Celery and Redis
- 🐳 Dockerized for containerized deployment

## 🛠️ Tech Stack

- **Backend**: Django, Django REST Framework
- **Database**: PostgreSQL
- **Asynchronous Tasks**: Celery + Redis
- **Containerization**: Docker & Docker Compose
- **Excel File Handling**: pandas + openpyxl

## 📁 Project Structure

```
credit-approval-system/
│
├── api/                        # Core Django app
│   ├── models.py               # Models for Customer & Loan
│   ├── views.py                # API views for endpoints
│   ├── serializers.py          # Serializers for request/response validation
│   ├── urls.py                 # URL routing
│
├── core/                       # Django project settings
│   ├── settings.py             # Configurations (Postgres, Redis, Celery)
│   ├── urls.py
│
├── loan_data.xlsx              # Historical loan data (for credit score)
│
├── celery.py                   # Celery app config
├── docker-compose.yml          # Docker orchestration file
├── Dockerfile                  # Image build instructions
├── requirements.txt            # Python dependencies
└── manage.py                   # Django CLI utility
```

## 📦 Installation

### 🧰 Prerequisites

- Docker & Docker Compose
- Git

### 🔧 Steps to Run

```bash
# Clone the repository
git clone https://github.com/yuvachandrapudi/credit-approval-system.git
cd credit-approval-system

# Start services
docker-compose up --build
```

## 🔁 API Endpoints

### 📌 `POST /register`

Registers a new customer.

### 📌 `POST /check-eligibility`

Evaluates if a customer is eligible for a loan using business logic & credit score derived from `loan_data.xlsx`.

### 📌 `POST /create-loan`

Creates a new loan if customer is eligible and stores the loan details.

### 📌 `GET /view-loan/<loan_id>`

Returns detailed info about a specific loan and its customer.

### 📌 `GET /view-loans/<customer_id>`

Returns a list of all loans taken by the customer, including EMI and repayment info.

## 🧪 Sample Request (via `curl`)

```bash
curl -X POST http://localhost:8000/check-eligibility   -H "Content-Type: application/json"   -d '{"customer_id": 1, "loan_amount": 50000, "interest_rate": 10.5, "tenure": 12}'
```

## 🔄 Background Task Example

- When an Excel file (`loan_data.xlsx`) is uploaded or processed, Celery handles the parsing in the background via Redis.
- This avoids blocking the main Django server thread.

## 🔐 Environment Variables

Make sure to configure environment variables (in `.env` file or docker-compose):

```env
POSTGRES_DB=creditdb
POSTGRES_USER=credituser
POSTGRES_PASSWORD=creditpass
```

```

