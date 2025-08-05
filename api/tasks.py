from celery import shared_task
import pandas as pd
from .models import Customer, Loan
from datetime import datetime

@shared_task
def ingest_customer_data():
    df = pd.read_excel('customer_data.xlsx')
    for _, row in df.iterrows():
        Customer.objects.update_or_create(
            customer_id=row['customer_id'],
            defaults={
                'first_name': row['first_name'],
                'last_name': row['last_name'],
                'phone_number': str(row['phone_number']),
                'monthly_salary': row['monthly_salary'],
                'approved_limit': row['approved_limit'],
                'current_debt': row['current_debt'],
            }
        )

@shared_task
def ingest_loan_data():
    df = pd.read_excel('loan_data.xlsx')
    for _, row in df.iterrows():
        Loan.objects.update_or_create(
            loan_id=row['loan_id'],
            defaults={
                'customer_id': row['customer_id'],
                'loan_amount': row['loan_amount'],
                'tenure': row['tenure'],
                'interest_rate': row['interest_rate'],
                'monthly_repayment': row['monthly_repayment'],
                'emis_paid_on_time': row['EMIs paid on time'],
                'start_date': datetime.strptime(str(row['start_date']), '%Y-%m-%d'),
                'end_date': datetime.strptime(str(row['end_date']), '%Y-%m-%d'),
            }
        )
