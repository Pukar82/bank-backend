from flask import Flask, jsonify, request
from flask_cors import CORS
import mysql.connector
import os
from dotenv import load_dotenv

app = Flask(__name__)
CORS(app)

load_dotenv()  # loads variables from .env

app = Flask(__name__)

db_config = {
    "host": os.getenv("DB_HOST"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME")
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**db_config)
        return conn
    except Exception as e:
        print("DB connection error:", e)
        return None

@app.route("/")
def home():
    return "Bank Backend Running"

# =========================
# CUSTOMER CRUD
# =========================
@app.route("/customers", methods=["GET","POST"])
def customers():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "GET":
        cursor.execute("SELECT * FROM customer")
        data = cursor.fetchall()
    else:
        customer = request.json
        cursor.execute("""
            INSERT INTO customer
            (customer_id, customer_name, phone, email, dob, address_id)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (
            customer["customer_id"],
            customer["customer_name"],
            customer["phone"],
            customer["email"],
            customer["dob"],
            customer["address_id"]
        ))
        conn.commit()
        data = {"message":"Customer added"}

    cursor.close()
    conn.close()
    return jsonify(data)

@app.route("/customers/<int:customer_id>", methods=["GET","PUT","DELETE"])
def customer_detail(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "GET":
        cursor.execute("SELECT * FROM customer WHERE customer_id=%s", (customer_id,))
        data = cursor.fetchone()
    elif request.method == "PUT":
        customer = request.json
        cursor.execute("""
            UPDATE customer
            SET customer_name=%s, phone=%s, email=%s, dob=%s, address_id=%s
            WHERE customer_id=%s
        """, (
            customer["customer_name"],
            customer["phone"],
            customer["email"],
            customer["dob"],
            customer["address_id"],
            customer_id
        ))
        conn.commit()
        data = {"message":"Customer updated"}
    else:
        cursor.execute("DELETE FROM customer WHERE customer_id=%s", (customer_id,))
        conn.commit()
        data = {"message":"Customer deleted"}

    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# ACCOUNT CRUD
# =========================
@app.route("/accounts", methods=["GET","POST"])
def accounts():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "GET":
        cursor.execute("""
            SELECT a.account_no, a.customer_name, at.type_name, a.balance, a.open_date
            FROM account a
            JOIN account_type at ON a.type_id = at.type_id
        """)
        data = cursor.fetchall()
    else:
        acc = request.json
        cursor.execute("""
            INSERT INTO account
            (account_no, customer_name, type_id, balance, open_date)
            VALUES (%s,%s,%s,%s,%s)
        """, (
            acc["account_no"],
            acc["customer_name"],
            acc["type_id"],
            acc["balance"],
            acc["open_date"]
        ))
        conn.commit()
        data = {"message":"Account created"}

    cursor.close()
    conn.close()
    return jsonify(data)

@app.route("/accounts/<int:account_no>", methods=["GET","PUT","DELETE"])
def account_detail(account_no):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == "GET":
        cursor.execute("SELECT * FROM account WHERE account_no=%s", (account_no,))
        data = cursor.fetchone()
    elif request.method == "PUT":
        acc = request.json
        cursor.execute("""
            UPDATE account
            SET customer_name=%s, type_id=%s, balance=%s, open_date=%s
            WHERE account_no=%s
        """, (
            acc["customer_name"],
            acc["type_id"],
            acc["balance"],
            acc["open_date"],
            account_no
        ))
        conn.commit()
        data = {"message":"Account updated"}
    else:
        cursor.execute("DELETE FROM account WHERE account_no=%s", (account_no,))
        conn.commit()
        data = {"message":"Account deleted"}

    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# DEPOSIT
# =========================
@app.route("/deposit", methods=["POST"])
def deposit():
    data = request.json
    acc_no = int(data["account_no"])
    amount = float(data["amount"])

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        # Update account balance
        cursor.execute("""
            UPDATE account
            SET balance = balance + %s
            WHERE account_no = %s
        """, (amount, acc_no))

        # Insert transaction (transaction_id is auto-generated)
        cursor.execute("""
            INSERT INTO transactions
            (account_no, type_id, amount, transaction_date)
            VALUES (%s, 1, %s, CURDATE())
        """, (acc_no, amount))

        conn.commit()
        return jsonify({"message": "Deposit successful"})

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)})

    finally:
        cursor.close()
        conn.close()

# =========================
# WITHDRAW
# =========================
@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.json
    acc_no = int(data["account_no"])
    amount = float(data["amount"])

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        # Check if balance is enough
        cursor.execute("SELECT balance FROM account WHERE account_no = %s", (acc_no,))
        balance = cursor.fetchone()[0]
        if balance < amount:
            return jsonify({"error": "Insufficient balance"})

        # Update account balance
        cursor.execute("""
            UPDATE account
            SET balance = balance - %s
            WHERE account_no = %s
        """, (amount, acc_no))

        # Insert transaction (transaction_id is auto-generated)
        cursor.execute("""
            INSERT INTO transactions
            (account_no, type_id, amount, transaction_date)
            VALUES (%s, 2, %s, CURDATE())
        """, (acc_no, amount))

        conn.commit()
        return jsonify({"message": "Withdraw successful"})

    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)})

    finally:
        cursor.close()
        conn.close()
# =========================
# TOTAL BANK BALANCE
# =========================
@app.route("/bank-total")
def total_balance():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT SUM(balance) AS total_balance FROM account")
    data = cursor.fetchone()
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# RICHEST ACCOUNT
# =========================
@app.route("/richest-account")
def richest_account():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM account WHERE balance=(SELECT MAX(balance) FROM account)")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# ACCOUNT LOGS
# =========================
@app.route("/account-logs")
def account_logs():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM account_log")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# LOANS CRUD
# =========================
@app.route("/loans", methods=["GET","POST"])
def loans():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == "GET":
        cursor.execute("""
            SELECT l.loan_id, l.customer_name, lt.loan_type_name, l.amount, l.interest_rate, e.emp_name
            FROM loan l
            JOIN loan_type lt ON l.loan_type_id = lt.loan_type_id
            JOIN employee e ON l.emp_id = e.emp_id
        """)
        data = cursor.fetchall()
    else:
        loan = request.json
        cursor.execute("""
            INSERT INTO loan (loan_id, customer_name, loan_type_id, amount, interest_rate, emp_id)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (
            loan["loan_id"],
            loan["customer_name"],
            loan["loan_type_id"],
            loan["amount"],
            loan["interest_rate"],
            loan["emp_id"]
        ))
        conn.commit()
        data = {"message":"Loan created"}
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# HIGH LOANS VIEW
# =========================
@app.route("/high-loans")
def high_loans():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM high_loans")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# KATHMANDU CUSTOMERS VIEW
# =========================
@app.route("/kathmandu-customers")
def kathmandu_customers():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM kathmandu_customers")
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(data)

# =========================
# RUN SERVER
# =========================
if __name__ == "__main__":
    app.run(debug=True)