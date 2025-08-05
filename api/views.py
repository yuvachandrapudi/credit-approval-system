from django.shortcuts import render

# Create your views here.
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import CustomerSerializer,LoanSerializer
import pandas as pd
from .models import Customer, Loan
import math
from datetime import datetime
from datetime import  timedelta
from django.db.models import Sum
import math


@api_view(['POST'])
def register_customer(request):
    serializer = CustomerSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





@api_view(['POST'])
def check_eligibility(request):
    try:
        customer_id = request.data.get("customer_id")
        loan_amount = float(request.data.get("loan_amount"))
        interest_rate = float(request.data.get("interest_rate"))
        tenure = int(request.data.get("tenure"))

        customer = Customer.objects.get(customer_id=customer_id)
        approved_limit = customer.approved_limit
        monthly_salary = customer.monthly_income

        # Load historical loan data
        df = pd.read_excel("loan_data.xlsx")

        # Filter data for this customer
        customer_loans = df[df["Customer ID"] == customer_id]

        # ---------- CREDIT SCORE COMPONENTS ----------
        credit_score = 100

        # (i) Past Loans Paid on Time
        on_time_loans = customer_loans["EMIs paid on Time"].sum()
        total_loans = len(customer_loans)
        if total_loans > 0:
            on_time_ratio = on_time_loans / total_loans
            credit_score *= on_time_ratio

        # (ii) Number of past loans → penalize low activity
        if total_loans < 2:
            credit_score -= 10
        elif total_loans < 5:
            credit_score -= 5

        # (iii) Loan activity in current year
        current_year = datetime.now().year
        current_year_loans = customer_loans[
            pd.to_datetime(customer_loans["Date of Approval"]).dt.year == current_year
        ]
        credit_score += len(current_year_loans) * 2  # small boost

        # (iv) Loan approved volume
        approved_volume = customer_loans["Loan Amount"].sum()
        credit_score += approved_volume / 100000  # boost by volume scale

        # (v) Check if current total loan > approved limit
        current_debt = customer.current_debt
        if current_debt + loan_amount > approved_limit:
            credit_score = 0

        credit_score = round(min(credit_score, 100), 2)  # Cap at 100

        # ---------- EMI CALCULATION ----------
        monthly_interest = interest_rate / (12 * 100)
        emi = loan_amount * monthly_interest * (1 + monthly_interest) ** tenure / ((1 + monthly_interest) ** tenure - 1)

        # ---------- EMI to Salary Check ----------
        existing_loans = Loan.objects.filter(customer_id=customer_id)
        existing_monthly_repayments = sum([
            loan.monthly_repayment for loan in existing_loans
        ])
        total_monthly_repayment = existing_monthly_repayments + emi

        if total_monthly_repayment > 0.5 * monthly_salary:
            return Response({
                "eligible": False,
                "reason": "Total monthly repayment exceeds 50% of salary",
                "credit_score": credit_score
            }, status=status.HTTP_200_OK)

        # ---------- INTEREST RATE CORRECTION ----------
        corrected_interest_rate = interest_rate
        if credit_score > 50:
            eligible = True
        elif 30 < credit_score <= 50:
            eligible = True
            if interest_rate <= 12:
                corrected_interest_rate = 13
        elif 10 < credit_score <= 30:
            eligible = True
            if interest_rate <= 16:
                corrected_interest_rate = 17
        else:
            eligible = False

        response_data = {
            "customer_id": customer_id,
            "approval": eligible,
            "interest_rate": interest_rate,
            "corrected_interest_rate": corrected_interest_rate,
            "tenure": tenure,
            "monthly_installment": round(emi, 2)
        }

        return Response(response_data, status=status.HTTP_200_OK)

    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)





@api_view(['POST'])
def create_loan(request):
    try:
        customer_id = request.data.get('customer_id')
        loan_amount = float(request.data.get('loan_amount'))
        interest_rate = float(request.data.get('interest_rate'))
        tenure = int(request.data.get('tenure'))

        if not all([customer_id, loan_amount, interest_rate, tenure]):
            return Response({"error": "Missing required fields"}, status=400)

        customer = Customer.objects.get(customer_id=customer_id)

        # Load loan history
        loan_data = pd.read_excel("loan_data.xlsx")
        customer_loans = loan_data[loan_data["Customer ID"] == customer_id]

        # Calculate credit score
        credit_score = 0
        if not customer_loans.empty:
            on_time = customer_loans["EMIs paid on Time"].sum()
            total_loans = len(customer_loans)
            current_year_loans = (pd.to_datetime(customer_loans['Date of Approval']).dt.year == datetime.now().year).sum()
            approved_volume = customer_loans['Loan Amount'].sum()

            credit_score += (on_time / total_loans) * 30 if total_loans else 0
            credit_score += min(total_loans, 10) * 3
            credit_score += min(current_year_loans * 10, 20)
            credit_score += min(approved_volume / 100000, 20)

        existing_loans_sum = Loan.objects.filter(customer=customer).aggregate(
            total_loan=Sum('loan_amount')
        )['total_loan'] or 0

        if existing_loans_sum + loan_amount > customer.approved_limit:
            credit_score = 0

        # Calculate EMI
        monthly_rate = interest_rate / 12 / 100
        monthly_payment = (
            loan_amount * monthly_rate * math.pow(1 + monthly_rate, tenure)
        ) / (math.pow(1 + monthly_rate, tenure) - 1)

        total_emi = Loan.objects.filter(customer=customer).aggregate(
            total_emi=Sum('monthly_repayment')
        )['total_emi'] or 0
        total_emi += monthly_payment

        approval = True
        if credit_score <= 10 or total_emi > (customer.monthly_income * 0.5):
            approval = False
            message = "Loan not approved due to low credit score or high EMI burden."
        elif credit_score <= 30 and interest_rate < 16:
            approval = False
            message = "Loan interest rate too low for this credit score."
        elif credit_score <= 50 and interest_rate < 12:
            approval = False
            message = "Loan interest rate too low for this credit score."
        else:
            message = "Loan approved successfully."

        if not approval:
            return Response({
                "loan_id": None,
                "customer_id": customer_id,
                "loan_approved": False,
                "message": message,
                "monthly_installment": round(monthly_payment, 2)
            }, status=200)

        # Save and serialize loan
        loan = Loan.objects.create(
            customer=customer,
            loan_amount=loan_amount,
            interest_rate=interest_rate,
            tenure=tenure,
            monthly_repayment=monthly_payment,
            emis_paid_on_time=0,
            start_date=datetime.now().date(),
            end_date=(datetime.now() + timedelta(days=30 * tenure)).date(),
        )

        serialized = LoanSerializer(loan)

        response_data = {
            "loan_id": serialized.data['loan_id'],
            "customer_id": serialized.data['customer'],
            "loan_approved": True,
            "message": message,
            "monthly_installment": round(monthly_payment, 2)
        }

        return Response(response_data, status=201)

    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=404)
    except Exception as e:
        return Response({"error": str(e)}, status=400)
    

@api_view(['GET'])
def view_loan(request, loan_id):
    try:
        loan = Loan.objects.select_related('customer').get(loan_id=loan_id)
        customer = loan.customer

        response_data = {
            "loan_id": loan.loan_id,
            "customer": {
                "id": customer.customer_id,
                "first_name": customer.first_name,
                "last_name": customer.last_name,
                "phone_number": customer.phone_number,
                "age": customer.age
            },
            "loan_amount": loan.loan_amount,
            "interest_rate": loan.interest_rate,
            "monthly_installment": round(loan.monthly_repayment, 2),
            "tenure": loan.tenure
        }

        return Response(response_data, status=200)

    except Loan.DoesNotExist:
        return Response({"error": "Loan not found"}, status=404)


@api_view(['GET'])
def view_loans_by_customer(request, customer_id):
    try:
        customer = Customer.objects.get(customer_id=customer_id)
        loans = Loan.objects.filter(customer=customer)

        result = []
        for loan in loans:
            repayments_left = loan.tenure - loan.emis_paid_on_time
            result.append({
                "loan_id": loan.loan_id,
                "loan_amount": loan.loan_amount,
                "interest_rate": loan.interest_rate,
                "monthly_installment": round(loan.monthly_repayment, 2),
                "repayments_left": repayments_left
            })

        return Response(result, status=status.HTTP_200_OK)

    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)
