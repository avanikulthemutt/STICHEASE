import os
import smtplib
import mysql.connector
import secrets

from email.message import EmailMessage

from datetime import date, time, datetime, timedelta
from dotenv import load_dotenv
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()

app = Flask(__name__)

# ====================================================
#                  WEBSITE PAGE ROUTES
# ====================================================


def ensure_fabric_purchase_column():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SHOW COLUMNS FROM custom_orders LIKE 'fabric_purchased'")
    if not cur.fetchone():
        cur.execute("ALTER TABLE custom_orders ADD COLUMN fabric_purchased TINYINT(1) NOT NULL DEFAULT 0")
        conn.commit()
    cur.close()
    conn.close()


@app.route("/")
def customer_home():
    return send_from_directory(app.root_path, "index.html")


@app.route("/customer")
def customer_dashboard():
    return send_from_directory(app.root_path, "index.html")


@app.route("/about")
def about_page():
    return send_from_directory(app.root_path, "about.html")


@app.route("/support")
def support_home():
    return send_from_directory(app.root_path, "support.html")


@app.route("/support.js")
def support_javascript():
    return send_from_directory(app.root_path, "support.js")


@app.route("/admin")
def admin_home():
    return send_from_directory(app.root_path, "admin.html")


@app.route("/chatbot")
def chatbot_home():
    return send_from_directory(app.root_path, "chatbot.html")


@app.route("/style.css")
def website_css():
    return send_from_directory(app.root_path, "style.css")


@app.route("/script.js")
def customer_javascript():
    return send_from_directory(app.root_path, "script.js")


@app.route("/admin.js")
def admin_javascript():
    return send_from_directory(app.root_path, "admin.js")


@app.route("/about-tailoring.jpg..jpg")
def tailoring_image():
    return send_from_directory(app.root_path, "about-tailoring.jpg..jpg")


# ====================================================
#                 EXPLORE FASHION ROUTES
# ====================================================

@app.route("/explore-fashion")
def explore_fashion():
    return send_from_directory(app.root_path, "explore-fashion.html")


@app.route("/explore-fashion.css")
def explore_fashion_css():
    return send_from_directory(app.root_path, "explore-fashion.css")


@app.route("/explore-fashion.js")
def explore_fashion_javascript():
    return send_from_directory(app.root_path, "explore-fashion.js")


@app.route("/images/<path:filename>")
def serve_images(filename):
    return send_from_directory(
        os.path.join(app.root_path, "images"),
        filename
    )


# ====================================================
#                  SESSION CONFIGURATION
# ====================================================

app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False
)

CORS(app, supports_credentials=True)


# ====================================================
#                   DATABASE CONNECTION
# ====================================================

def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.environ["STITCH_DB_PASSWORD"],
        database=os.getenv("DB_NAME", "stitchease")
    )


def close_db(cursor=None, connection=None):
    if cursor:
        cursor.close()

    if connection and connection.is_connected():
        connection.close()


def admin_required():
    return session.get("admin_id") is not None


def send_payment_confirmation_email(customer_email, customer_name, order):
    """Send a payment confirmation after an administrator verifies payment."""
    mail_username = os.getenv("MAIL_USERNAME", "").strip()
    mail_password = os.getenv("MAIL_PASSWORD", "").strip()
    mail_sender = os.getenv("MAIL_DEFAULT_SENDER", mail_username).strip()
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com").strip()
    mail_port = int(os.getenv("MAIL_PORT", "587"))

    if not mail_username or not mail_password or not mail_sender:
        raise RuntimeError(
            "Gmail is not configured. Set MAIL_USERNAME, MAIL_PASSWORD "
            "and MAIL_DEFAULT_SENDER in your .env file."
        )

    if not customer_email:
        raise RuntimeError("The customer does not have an email address on their account.")

    amount = order.get("estimated_price")
    try:
        amount_text = f"₹{float(amount):,.2f}"
    except (TypeError, ValueError):
        amount_text = str(amount or "Not available")

    message = EmailMessage()
    message["Subject"] = f"Payment Confirmation – Stitchease Order #{order['id']}"
    message["From"] = mail_sender
    message["To"] = customer_email
    message.set_content(
        f"Dear {customer_name or 'Customer'},\n\n"
        "Your payment has been verified successfully by the Stitchease boutique.\n\n"
        f"Order ID: #{order['id']}\n"
        f"Outfit: {order.get('outfit_type') or 'Custom outfit'}\n"
        f"Payment amount: {amount_text}\n"
        f"Payment method: {order.get('payment_mode') or 'Not specified'}\n"
        f"UPI transaction reference: {order.get('payment_reference') or 'Not provided'}\n"
        "Payment status: PAID\n\n"
        "Thank you for choosing Stitchease!\n"
        "Your Style, Your Way.\n\n"
        "Stitchease Team"
    )

    with smtplib.SMTP(mail_server, mail_port, timeout=20) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(mail_username, mail_password)
        smtp.send_message(message)


# ====================================================
#             ADMIN MODULE DATABASE TABLES
# ====================================================

def ensure_admin_module_tables(cursor):
    """
    Automatically creates the Fabrics, Tailors and
    Tailor Order Assignment tables if they do not exist.
    """

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fabrics (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            fabric_type VARCHAR(100) NOT NULL,
            quantity INT NOT NULL DEFAULT 0,
            low_stock_threshold INT NOT NULL DEFAULT 5,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tailors (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(150) NOT NULL,
            phone VARCHAR(30),
            email VARCHAR(150),
            specialisation VARCHAR(150),
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tailor_orders (
            id INT AUTO_INCREMENT PRIMARY KEY,
            tailor_id INT NOT NULL,
            order_id INT NOT NULL,
            assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE KEY unique_order_assignment (order_id),
            CONSTRAINT fk_tailor_orders_tailor
                FOREIGN KEY (tailor_id)
                REFERENCES tailors(id)
                ON DELETE CASCADE,
            CONSTRAINT fk_tailor_orders_order
                FOREIGN KEY (order_id)
                REFERENCES custom_orders(id)
                ON DELETE CASCADE
        )
    """)


# ====================================================
#                 DATE/TIME CONVERSION
# ====================================================

def convert_dates(record):
    if not record:
        return record

    for key, value in record.items():

        if isinstance(value, timedelta):
            total_seconds = int(value.total_seconds())
            sign = "-" if total_seconds < 0 else ""

            hours, remainder = divmod(abs(total_seconds), 3600)
            minutes, seconds = divmod(remainder, 60)

            record[key] = (
                f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"
            )

        elif isinstance(value, (date, time, datetime)):
            record[key] = value.isoformat()

        elif key == "estimated_price" and value is not None:
            record[key] = float(value)

        elif value is not None and hasattr(value, "as_integer_ratio"):
            if key.endswith("_cm"):
                record[key] = float(value)

    return record


# ====================================================
#                    DATABASE TEST
# ====================================================

@app.route("/api/test", methods=["GET"])
def test_database():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]

        return jsonify({
            "message": "Stitchease database connected!",
            "tables": tables
        })

    except Exception:
        app.logger.exception("Database connection failed")

        return jsonify({
            "error": "Database connection failed. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                     CUSTOMER APIs
# ====================================================

# ---------------- CUSTOMER REGISTRATION ----------------

@app.route("/api/register", methods=["POST"])
def register_customer():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "Please fill all the fields."}), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        password_hash = generate_password_hash(
            password,
            method="pbkdf2:sha256"
        )

        cursor.execute("""
            INSERT INTO customers (name, email, password_hash)
            VALUES (%s, %s, %s)
        """, (name, email, password_hash))

        connection.commit()

        return jsonify({
            "message": "Registration successful! Now login."
        }), 201

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "This email may already be registered."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Customer registration failed")

        return jsonify({
            "error": "Registration failed. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ---------------- CUSTOMER LOGIN ----------------

@app.route("/api/login", methods=["POST"])
def login_customer():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Please enter email and password."
        }), 400

    if not isinstance(password, str):
        return jsonify({"error": "Invalid password."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, name, email, password_hash
            FROM customers
            WHERE email = %s
        """, (email,))

        customer = cursor.fetchone()

        if not customer or not check_password_hash(
            customer["password_hash"], password
        ):
            return jsonify({
                "error": "Invalid email or password."
            }), 401

        return jsonify({
            "message": "Login successful!",
            "customer": {
                "id": customer["id"],
                "name": customer["name"],
                "email": customer["email"]
            }
        })

    except Exception:
        app.logger.exception("Customer login failed")

        return jsonify({
            "error": "Login failed. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ---------------- GET CUSTOMER PROFILE ----------------

@app.route("/api/profile/<int:customer_id>", methods=["GET"])
def get_customer_profile(customer_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                c.id, c.name, c.email,
                m.phone, m.address,
                m.height_cm, m.shoulder_cm,
                m.bust_cm, m.waist_cm, m.hip_cm,
                m.sleeve_cm, m.dress_length_cm
            FROM customers c
            LEFT JOIN measurements m
                ON c.id = m.customer_id
            WHERE c.id = %s
        """, (customer_id,))

        profile = cursor.fetchone()

        if not profile:
            return jsonify({"error": "Customer not found."}), 404

        for key, value in profile.items():
            if value is not None and key.endswith("_cm"):
                profile[key] = float(value)

        return jsonify(profile)

    except Exception:
        app.logger.exception("Loading customer profile failed")

        return jsonify({"error": "Could not load profile."}), 500

    finally:
        close_db(cursor, connection)


# ---------------- SAVE CUSTOMER PROFILE ----------------

@app.route("/api/profile/<int:customer_id>", methods=["POST"])
def save_customer_profile(customer_id):
    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()

    if not name or not email:
        return jsonify({
            "error": "Name and email are required."
        }), 400

    def measurement_value(key):
        value = data.get(key)

        if value is None or str(value).strip() == "":
            return None

        number = float(value)

        if number <= 0:
            raise ValueError("Measurements must be positive.")

        return number

    try:
        measurements = (
            measurement_value("height"),
            measurement_value("shoulder"),
            measurement_value("bust"),
            measurement_value("waist"),
            measurement_value("hip"),
            measurement_value("sleeve"),
            measurement_value("dressLength")
        )

    except (ValueError, TypeError):
        return jsonify({
            "error": "Enter valid positive numbers for measurements."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM customers WHERE id = %s",
            (customer_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Customer not found."}), 404

        cursor.execute("""
            UPDATE customers
            SET name = %s, email = %s
            WHERE id = %s
        """, (name, email, customer_id))

        cursor.execute("""
            INSERT INTO measurements (
                customer_id, phone, address,
                height_cm, shoulder_cm, bust_cm,
                waist_cm, hip_cm, sleeve_cm,
                dress_length_cm
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)

            ON DUPLICATE KEY UPDATE
                phone = VALUES(phone),
                address = VALUES(address),
                height_cm = VALUES(height_cm),
                shoulder_cm = VALUES(shoulder_cm),
                bust_cm = VALUES(bust_cm),
                waist_cm = VALUES(waist_cm),
                hip_cm = VALUES(hip_cm),
                sleeve_cm = VALUES(sleeve_cm),
                dress_length_cm = VALUES(dress_length_cm)
        """, (
            customer_id,
            str(data.get("phone") or "").strip(),
            str(data.get("address") or "").strip(),
            *measurements
        ))

        connection.commit()

        return jsonify({
            "message": "Profile and measurements saved successfully!"
        })

    except mysql.connector.IntegrityError:
        if connection:
            connection.rollback()

        return jsonify({
            "error": "This email may already belong to another customer."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Saving customer profile failed")

        return jsonify({
            "error": "Could not save profile. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ---------------- CUSTOMER APPOINTMENTS ----------------

@app.route("/api/appointments", methods=["POST"])
def book_customer_appointment():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data.get("customer_id"))
        appointment_date = datetime.strptime(
            str(data.get("date") or "").strip(),
            "%Y-%m-%d"
        ).date()

        time_value = str(data.get("time") or "").strip()
        appointment_time = None

        for time_format in ("%H:%M", "%H:%M:%S", "%I:%M %p", "%I:%M%p"):
            try:
                appointment_time = datetime.strptime(
                    time_value, time_format
                ).time()
                break
            except ValueError:
                continue

        if appointment_time is None:
            raise ValueError("Invalid appointment time")

    except (ValueError, TypeError):
        return jsonify({
            "error": "Please select a valid appointment date and time."
        }), 400

    purpose = str(data.get("purpose") or "").strip()
    notes = str(data.get("notes") or "").strip()

    if not purpose:
        return jsonify({
            "error": "Please enter the appointment purpose."
        }), 400

    if appointment_date < date.today():
        return jsonify({
            "error": "Please choose today or a future date."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM customers WHERE id = %s",
            (customer_id,)
        )

        if not cursor.fetchone():
            return jsonify({
                "error": "Customer account not found. Please log in again."
            }), 404

        cursor.execute("""
            INSERT INTO appointments (
                customer_id, appointment_date, appointment_time,
                purpose, notes, status
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            customer_id,
            appointment_date,
            appointment_time,
            purpose,
            notes,
            "Requested"
        ))

        appointment_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Your appointment request has been saved successfully!",
            "appointment_id": appointment_id
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Booking customer appointment failed")

        return jsonify({
            "error": "Could not book appointment. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/appointments/<int:customer_id>", methods=["GET"])
def get_customer_appointments(customer_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                id, customer_id, appointment_date, appointment_time,
                purpose, notes, status, created_at
            FROM appointments
            WHERE customer_id = %s
            ORDER BY appointment_date DESC, appointment_time DESC
        """, (customer_id,))

        appointments = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        return jsonify({"appointments": appointments})

    except Exception:
        app.logger.exception("Loading customer appointments failed")

        return jsonify({
            "error": "Could not load appointments. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                 CUSTOMER CUSTOM ORDERS
# ====================================================

ORDER_BASE_PRICES = {
    "Kurti": 1000,
    "Saree Blouse": 1200,
    "Lehenga": 3500,
    "Gown": 2800,
    "Dress": 1500,
    "Other": 1500
}

FABRIC_EXTRA_PRICES = {
    "cotton": 0,
    "rayon": 100,
    "linen": 150,
    "crepe": 150,
    "georgette": 200,
    "chiffon": 200,
    "net": 150,
    "satin": 250,
    "velvet": 400,
    "silk": 300,
    "banarasi": 500
}


def detect_design_complexity(description):
    value = str(description or "").lower()

    heavy_words = [
        "heavy", "bridal", "zari", "embroidery", "embroidered",
        "mirror work", "stone work", "stones", "sequins", "sequence",
        "beads", "handwork", "kundan", "maggam", "cutdana"
    ]

    moderate_words = [
        "lace", "piping", "pleats", "frill", "ruffle", "border",
        "cutwork", "lining", "gathering", "moderate"
    ]

    if any(word in value for word in heavy_words):
        return "heavy"

    if any(word in value for word in moderate_words):
        return "moderate"

    return "simple"


def calculate_custom_order_price(outfit_type, fabric, description, duration):
    base_price = ORDER_BASE_PRICES.get(outfit_type, 1000)

    fabric_value = str(fabric or "").lower()
    fabric_extra = 100 if fabric_value else 0

    for fabric_name, extra in FABRIC_EXTRA_PRICES.items():
        if fabric_name in fabric_value:
            fabric_extra = extra
            break

    complexity = detect_design_complexity(description)

    design_extra = {
        "simple": 0,
        "moderate": 400,
        "heavy": 900
    }[complexity]

    rush_extra = max(0, 7 - int(duration)) * 25

    return int(base_price + fabric_extra + design_extra + rush_extra)


@app.route("/api/orders", methods=["POST"])
def create_custom_order():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data.get("customer_id"))
        outfit_type = str(data.get("outfit_type") or "").strip()
        colour = str(data.get("colour") or "").strip()
        fabric = str(data.get("fabric") or "").strip()
        occasion = str(data.get("occasion") or "").strip()
        description = str(data.get("description") or "").strip()
        duration = int(data.get("duration_days") or 5)
        payment_mode = str(data.get("payment_mode") or "").strip()

    except (TypeError, ValueError):
        return jsonify({
            "error": "Please enter valid order details."
        }), 400

    if not outfit_type or not colour or not fabric or not payment_mode:
        return jsonify({
            "error": "Please complete the required order details."
        }), 400

    if duration not in (3, 5, 7, 10, 14):
        return jsonify({
            "error": "Please choose a valid customization duration."
        }), 400

    estimated_price = calculate_custom_order_price(
        outfit_type, fabric, description, duration
    )

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM customers WHERE id = %s",
            (customer_id,)
        )

        if not cursor.fetchone():
            return jsonify({
                "error": "Customer account not found. Please log in again."
            }), 404

        cursor.execute("""
            INSERT INTO custom_orders (
                customer_id, outfit_type, colour, fabric, occasion,
                description, duration_days, payment_mode,
                estimated_price, status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            customer_id, outfit_type, colour, fabric, occasion,
            description, duration, payment_mode,
            estimated_price, "Placed"
        ))

        order_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Your custom order has been placed successfully!",
            "order_id": order_id,
            "estimated_price": estimated_price
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Creating custom order failed")

        return jsonify({
            "error": "Could not place order. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/orders/<int:customer_id>", methods=["GET"])
def get_customer_custom_orders(customer_id):
    ensure_fabric_purchase_column()
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Ensure payment status exists for customer order cards.
        cursor.execute("SHOW COLUMNS FROM custom_orders LIKE 'payment_status'")
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE custom_orders
                ADD COLUMN payment_status VARCHAR(30) NOT NULL DEFAULT 'Pending'
            """)

        cursor.execute("SHOW COLUMNS FROM custom_orders LIKE 'payment_reference'")
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE custom_orders
                ADD COLUMN payment_reference VARCHAR(100) NULL
            """)

        cursor.execute("""
            SELECT
                id, customer_id, outfit_type, colour, fabric,
                occasion, description, duration_days, payment_mode,
                estimated_price, status, payment_status,
                payment_reference, delivery_person_name,
                delivery_person_phone, delivery_status, fabric_purchased, created_at
            FROM custom_orders
            WHERE customer_id = %s
            ORDER BY created_at DESC
        """, (customer_id,))

        orders = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        return jsonify({"orders": orders})

    except Exception:
        app.logger.exception("Loading customer orders failed")

        return jsonify({
            "error": "Could not load your orders."
        }), 500

    finally:
        close_db(cursor, connection)




@app.route("/api/orders/<int:order_id>/payment-reference", methods=["POST"])
def submit_payment_reference(order_id):
    data = request.get_json(silent=True) or {}
    customer_id = data.get("customer_id")
    reference = str(data.get("payment_reference") or "").strip()

    if not customer_id or not reference:
        return jsonify({"error": "Please enter your UPI transaction reference."}), 400

    if len(reference) < 6 or len(reference) > 50 or any(ch.isspace() for ch in reference):
        return jsonify({"error": "Please enter a valid transaction reference."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, payment_status FROM custom_orders WHERE id = %s AND customer_id = %s",
            (order_id, customer_id)
        )
        order = cursor.fetchone()

        if not order:
            return jsonify({"error": "Order not found for this customer."}), 404

        if str(order.get("payment_status") or "Pending").lower() == "paid":
            return jsonify({"error": "This order is already marked as paid."}), 400

        cursor.execute(
            "UPDATE custom_orders SET payment_reference = %s WHERE id = %s",
            (reference, order_id)
        )
        connection.commit()

        return jsonify({
            "message": "Transaction reference submitted. The boutique will verify your payment.",
            "payment_reference": reference
        })

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Saving payment reference failed")
        return jsonify({"error": "Could not submit the transaction reference."}), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                     ADMIN AUTHENTICATION
# ====================================================

@app.route("/api/admin/register", methods=["POST"])
def register_admin():
    data = request.get_json(silent=True) or {}

    name = str(
        data.get("name") or data.get("full_name") or ""
    ).strip()

    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "Please fill all the fields."}), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM admins")
        admin_count = cursor.fetchone()["total"]

        if admin_count > 0 and not admin_required():
            return jsonify({
                "error": "Admin registration is restricted. Please log in as an administrator."
            }), 403

        password_hash = generate_password_hash(
            password,
            method="pbkdf2:sha256"
        )

        cursor.execute("""
            INSERT INTO admins (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """, (name, email, password_hash))

        connection.commit()

        return jsonify({
            "message": "Admin registration successful. Please log in."
        }), 201

    except mysql.connector.IntegrityError:
        return jsonify({
            "error": "This admin email is already registered."
        }), 409

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Admin registration failed")

        return jsonify({
            "error": "Admin registration failed. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/login", methods=["POST"])
def login_admin():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Please enter your admin email and password."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, full_name, email, password_hash
            FROM admins
            WHERE email = %s
        """, (email,))

        admin = cursor.fetchone()

        if not admin or not check_password_hash(
            admin["password_hash"], password
        ):
            return jsonify({
                "error": "Invalid admin email or password."
            }), 401

        session.clear()
        session["admin_id"] = admin["id"]

        return jsonify({
            "message": "Admin login successful!",
            "admin": {
                "id": admin["id"],
                "name": admin["full_name"],
                "email": admin["email"]
            }
        })

    except Exception:
        app.logger.exception("Admin login failed")

        return jsonify({
            "error": "Admin login failed. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/me", methods=["GET"])
def current_admin():
    if not admin_required():
        return jsonify({
            "error": "Please log in as an administrator."
        }), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, full_name, email
            FROM admins
            WHERE id = %s
        """, (session["admin_id"],))

        admin = cursor.fetchone()

        if not admin:
            session.clear()
            return jsonify({"error": "Admin account not found."}), 404

        return jsonify({
            "admin": {
                "id": admin["id"],
                "name": admin["full_name"],
                "email": admin["email"]
            }
        })

    except Exception:
        app.logger.exception("Loading admin session failed")

        return jsonify({
            "error": "Could not verify admin session."
        }), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/logout", methods=["POST"])
def logout_admin():
    session.clear()
    return jsonify({"message": "Logged out successfully."})


# ====================================================
#                   ADMIN DASHBOARD
# ====================================================

@app.route("/api/admin/dashboard", methods=["GET"])
def admin_dashboard():
    if not admin_required():
        return jsonify({
            "error": "Please log in to access the dashboard."
        }), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        ensure_reviews_table(cursor)

        # Add payment tracking column safely if it does not exist.
        cursor.execute("SHOW COLUMNS FROM custom_orders LIKE 'payment_status'")
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE custom_orders
                ADD COLUMN payment_status VARCHAR(30)
                NOT NULL DEFAULT 'Pending'
            """)

        cursor.execute("SHOW COLUMNS FROM custom_orders LIKE 'payment_reference'")
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE custom_orders
                ADD COLUMN payment_reference VARCHAR(100) NULL
            """)

        cursor.execute("""
            SELECT
                co.id, co.customer_id, c.name AS customer_name,
                co.outfit_type, co.colour, co.fabric, co.occasion,
                co.description, co.duration_days, co.payment_mode,
                co.estimated_price, co.payment_status,
                co.payment_reference, co.status,
                co.delivery_person_name, co.delivery_person_phone,
                co.delivery_status, co.created_at
            FROM custom_orders co
            LEFT JOIN customers c ON co.customer_id = c.id
            ORDER BY co.created_at DESC
        """)

        orders = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT
                a.id, a.customer_id, c.name AS customer_name,
                c.email, a.appointment_date, a.appointment_time,
                a.purpose, a.notes, a.status, a.created_at
            FROM appointments a
            LEFT JOIN customers c ON a.customer_id = c.id
            ORDER BY a.appointment_date DESC, a.appointment_time DESC
        """)

        appointments = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT
                c.id, c.name, c.email, m.phone, c.created_at
            FROM customers c
            LEFT JOIN measurements m ON c.id = m.customer_id
            ORDER BY c.created_at DESC
        """)

        customers = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        cursor.execute("""
            SELECT
                r.id, r.customer_id, c.name AS customer_name,
                c.email, r.rating, r.review_text, r.created_at
            FROM reviews r
            LEFT JOIN customers c ON r.customer_id = c.id
            ORDER BY r.created_at DESC
        """)

        reviews = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        average_rating = (
            round(sum(int(review["rating"]) for review in reviews) / len(reviews), 1)
            if reviews else 0
        )

        pending_orders = sum(
            1 for order in orders
            if str(order.get("status") or "").lower()
            not in ("completed", "cancelled", "delivered")
        )

        return jsonify({
            "message": "Dashboard data loaded successfully.",
            "dashboard": {
                "orders": orders,
                "appointments": appointments,
                "customers": customers,
                "reviews": reviews,
                "total_reviews": len(reviews),
                "average_rating": average_rating,
                "total_customers": len(customers),
                "total_appointments": len(appointments),
                "total_orders": len(orders),
                "pending_orders": pending_orders
            }
        })

    except Exception:
        app.logger.exception("Admin dashboard loading failed")

        return jsonify({
            "error": "Could not load dashboard data. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)




# ====================================================
#                 ADMIN PAYMENT MANAGEMENT
# ====================================================

@app.route("/api/admin/payments/<int:order_id>", methods=["PATCH"])
def update_admin_payment(order_id):
    if not admin_required():
        return jsonify({
            "error": "Please log in as an administrator."
        }), 401

    data = request.get_json(silent=True) or {}
    payment_status = str(data.get("payment_status") or "").strip()

    allowed_statuses = [
        "Pending",
        "Paid",
        "Partially Paid",
        "Refunded"
    ]

    if payment_status not in allowed_statuses:
        return jsonify({"error": "Invalid payment status."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Add the email-sent marker to older databases without disturbing data.
        cursor.execute(
            "SHOW COLUMNS FROM custom_orders LIKE 'payment_confirmation_sent_at'"
        )
        if not cursor.fetchone():
            cursor.execute("""
                ALTER TABLE custom_orders
                ADD COLUMN payment_confirmation_sent_at DATETIME NULL
            """)

        # Lock this order while its payment status and email are processed.
        cursor.execute("""
            SELECT
                co.id, co.customer_id, co.outfit_type, co.payment_mode,
                co.estimated_price, co.payment_status, co.payment_reference,
                co.payment_confirmation_sent_at,
                c.name AS customer_name, c.email AS customer_email
            FROM custom_orders co
            LEFT JOIN customers c ON c.id = co.customer_id
            WHERE co.id = %s
            FOR UPDATE
        """, (order_id,))
        order = cursor.fetchone()

        if not order:
            connection.rollback()
            return jsonify({"error": "Custom order not found."}), 404

        cursor.execute("""
            UPDATE custom_orders
            SET payment_status = %s
            WHERE id = %s
        """, (payment_status, order_id))

        email_sent = False
        email_already_sent = bool(order.get("payment_confirmation_sent_at"))
        email_error = None

        # Send only on a Paid status, and only once per order.
        if payment_status == "Paid" and not email_already_sent:
            try:
                send_payment_confirmation_email(
                    order.get("customer_email"),
                    order.get("customer_name"),
                    order
                )
                cursor.execute("""
                    UPDATE custom_orders
                    SET payment_confirmation_sent_at = NOW()
                    WHERE id = %s
                """, (order_id,))
                email_sent = True
            except Exception as mail_exception:
                # Payment verification is still saved even if email delivery fails.
                email_error = str(mail_exception)
                app.logger.exception(
                    "Payment was marked Paid, but confirmation email failed for order %s",
                    order_id
                )

        connection.commit()

        if payment_status == "Paid" and email_sent:
            message = "Payment marked Paid. Confirmation email sent to the customer."
        elif payment_status == "Paid" and email_already_sent:
            message = "Payment is Paid. Confirmation email was already sent."
        elif payment_status == "Paid":
            message = "Payment marked Paid, but the confirmation email could not be sent. Check Gmail settings and retry by changing the status to Pending, then Paid."
        else:
            message = "Payment status updated successfully."

        response = {
            "message": message,
            "payment_status": payment_status,
            "email_sent": email_sent,
            "email_already_sent": email_already_sent
        }
        if email_error:
            response["email_error"] = email_error

        return jsonify(response)

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating payment status failed")

        return jsonify({
            "error": "Could not update payment status. Check the Flask terminal."
        }), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                 ADMIN ORDER MANAGEMENT
# ====================================================

@app.route("/api/admin/orders/<int:order_id>", methods=["PATCH"])
def update_admin_order(order_id):
    if not admin_required():
        return jsonify({
            "error": "Please log in as an administrator."
        }), 401

    data = request.get_json(silent=True) or {}
    status = str(data.get("status") or "").strip()

    allowed_statuses = [
        "Placed",
        "Confirmed",
        "Measured",
        "In Progress",
        "Trial",
        "Ready",
        "Completed",
        "Cancelled"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid order status."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE custom_orders
            SET status = %s
            WHERE id = %s
        """, (status, order_id))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM custom_orders WHERE id = %s",
                (order_id,)
            )

            if not cursor.fetchone():
                return jsonify({
                    "error": "Custom order not found."
                }), 404

        connection.commit()

        return jsonify({
            "message": "Custom order status updated successfully."
        })

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating custom order failed")

        return jsonify({
            "error": "Could not update order status."
        }), 500

    finally:
        close_db(cursor, connection)



@app.route("/api/admin/orders/<int:order_id>/fabric-purchased", methods=["PATCH"])
def mark_order_fabric_purchased(order_id):
    auth = admin_required()
    if auth:
        return auth
    conn = None
    cur = None
    try:
        ensure_fabric_purchase_column()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE custom_orders SET fabric_purchased = 1 WHERE id = %s", (order_id,))
        if cur.rowcount == 0:
            conn.rollback()
            return jsonify({"success": False, "error": "Order not found"}), 404
        conn.commit()
        return jsonify({"success": True, "fabric_purchased": True, "message": "Fabric marked as purchased"})
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"success": False, "error": str(e)}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.route("/api/admin/orders/<int:order_id>/delivery", methods=["PATCH"])
def update_admin_order_delivery(order_id):
    if not admin_required():
        return jsonify({
            "error": "Please log in as an administrator."
        }), 401

    data = request.get_json(silent=True) or {}

    name = str(data.get("delivery_person_name") or "").strip()
    phone = str(data.get("delivery_person_phone") or "").strip()
    delivery_status = str(data.get("delivery_status") or "").strip()

    allowed_delivery_statuses = [
        "Not Assigned",
        "Assigned",
        "Out for Delivery",
        "Delivered"
    ]

    if delivery_status not in allowed_delivery_statuses:
        return jsonify({"error": "Invalid delivery status."}), 400

    if delivery_status == "Not Assigned":
        name = None
        phone = None
    elif not name or not phone or len(phone) < 7 or len(phone) > 30:
        return jsonify({
            "error": "Enter the delivery person's name and a valid phone number."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE custom_orders
            SET delivery_person_name = %s,
                delivery_person_phone = %s,
                delivery_status = %s
            WHERE id = %s
        """, (name, phone, delivery_status, order_id))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM custom_orders WHERE id = %s",
                (order_id,)
            )
            if not cursor.fetchone():
                return jsonify({"error": "Custom order not found."}), 404

        connection.commit()

        return jsonify({
            "message": "Delivery details updated successfully."
        })

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating delivery assignment failed")
        return jsonify({
            "error": "Could not update delivery details."
        }), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#              ADMIN APPOINTMENT MANAGEMENT
# ====================================================

@app.route("/api/admin/appointments/<int:appointment_id>", methods=["PATCH"])
def update_admin_appointment(appointment_id):
    if not admin_required():
        return jsonify({
            "error": "Please log in as an administrator."
        }), 401

    data = request.get_json(silent=True) or {}
    status = str(data.get("status") or "").strip()

    allowed_statuses = [
        "Booked",
        "Requested",
        "Confirmed",
        "Completed",
        "Cancelled"
    ]

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid appointment status."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE appointments
            SET status = %s
            WHERE id = %s
        """, (status, appointment_id))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM appointments WHERE id = %s",
                (appointment_id,)
            )

            if not cursor.fetchone():
                return jsonify({
                    "error": "Appointment not found."
                }), 404

        connection.commit()

        return jsonify({
            "message": "Appointment status updated successfully."
        })

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating appointment failed")

        return jsonify({
            "error": "Could not update appointment status."
        }), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                  FABRICS & STOCK
# ====================================================

@app.route("/api/admin/fabrics", methods=["GET"])
def get_admin_fabrics():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            SELECT id, name, fabric_type, quantity,
                   low_stock_threshold, created_at, updated_at
            FROM fabrics
            ORDER BY name ASC
        """)

        fabrics = [convert_dates(row) for row in cursor.fetchall()]

        for fabric in fabrics:
            quantity = int(fabric["quantity"])
            threshold = int(fabric["low_stock_threshold"])

            if quantity <= 0:
                fabric["stock_status"] = "Out of Stock"
            elif quantity <= threshold:
                fabric["stock_status"] = "Low Stock"
            else:
                fabric["stock_status"] = "Available"

        connection.commit()
        return jsonify({"fabrics": fabrics})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Loading fabrics failed")
        return jsonify({"error": "Could not load fabrics."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/fabrics", methods=["POST"])
def add_admin_fabric():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    fabric_type = str(data.get("fabric_type") or "").strip()

    try:
        quantity = int(data.get("quantity", 0))
        threshold = int(data.get("low_stock_threshold", 5))

        if quantity < 0 or threshold < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({
            "error": "Quantity and low-stock threshold must be zero or greater."
        }), 400

    if not name or not fabric_type:
        return jsonify({
            "error": "Fabric name and type are required."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            INSERT INTO fabrics (name, fabric_type, quantity, low_stock_threshold)
            VALUES (%s, %s, %s, %s)
        """, (name, fabric_type, quantity, threshold))

        fabric_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Fabric added successfully.",
            "id": fabric_id
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Adding fabric failed")
        return jsonify({"error": "Could not add fabric."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/fabrics/<int:fabric_id>", methods=["PATCH"])
def update_admin_fabric(fabric_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    fabric_type = str(data.get("fabric_type") or "").strip()

    try:
        quantity = int(data.get("quantity"))
        threshold = int(data.get("low_stock_threshold", 5))

        if quantity < 0 or threshold < 0:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({
            "error": "Enter valid non-negative stock quantities."
        }), 400

    if not name or not fabric_type:
        return jsonify({
            "error": "Fabric name and type are required."
        }), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            UPDATE fabrics
            SET name = %s, fabric_type = %s,
                quantity = %s, low_stock_threshold = %s
            WHERE id = %s
        """, (name, fabric_type, quantity, threshold, fabric_id))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM fabrics WHERE id = %s",
                (fabric_id,)
            )
            if not cursor.fetchone():
                return jsonify({"error": "Fabric not found."}), 404

        connection.commit()
        return jsonify({"message": "Fabric updated successfully."})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating fabric failed")
        return jsonify({"error": "Could not update fabric."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/fabrics/<int:fabric_id>", methods=["DELETE"])
def delete_admin_fabric(fabric_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute(
            "DELETE FROM fabrics WHERE id = %s",
            (fabric_id,)
        )

        if cursor.rowcount == 0:
            return jsonify({"error": "Fabric not found."}), 404

        connection.commit()
        return jsonify({"message": "Fabric deleted successfully."})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Deleting fabric failed")
        return jsonify({"error": "Could not delete fabric."}), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                    MEASUREMENTS
# ====================================================

@app.route("/api/admin/measurements", methods=["GET"])
def get_admin_measurements():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                c.id AS customer_id,
                c.name AS customer_name,
                c.email,
                m.phone,
                m.address,
                m.height_cm,
                m.shoulder_cm,
                m.bust_cm,
                m.waist_cm,
                m.hip_cm,
                m.sleeve_cm,
                m.dress_length_cm
            FROM customers c
            INNER JOIN measurements m
                ON c.id = m.customer_id
            ORDER BY c.name ASC
        """)

        measurements = cursor.fetchall()

        for row in measurements:
            for key, value in row.items():
                if value is not None and key.endswith("_cm"):
                    row[key] = float(value)

        return jsonify({"measurements": measurements})

    except Exception:
        app.logger.exception("Loading admin measurements failed")
        return jsonify({"error": "Could not load customer measurements."}), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                       TAILORS
# ====================================================

@app.route("/api/admin/tailors", methods=["GET"])
def get_admin_tailors():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            SELECT
                t.id,
                t.name,
                t.phone,
                t.email,
                t.specialisation,
                t.notes,
                t.created_at,
                COUNT(toa.id) AS assigned_order_count
            FROM tailors t
            LEFT JOIN tailor_orders toa
                ON t.id = toa.tailor_id
            GROUP BY
                t.id, t.name, t.phone, t.email,
                t.specialisation, t.notes, t.created_at
            ORDER BY t.name ASC
        """)

        tailors = [
            convert_dates(row)
            for row in cursor.fetchall()
        ]

        for tailor in tailors:
            tailor["assigned_orders"] = int(
                tailor["assigned_order_count"]
            )

        connection.commit()
        return jsonify({"tailors": tailors})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Loading tailors failed")
        return jsonify({"error": "Could not load tailors."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/tailors", methods=["POST"])
def add_admin_tailor():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    phone = str(data.get("phone") or "").strip()
    email = str(data.get("email") or "").strip()
    specialisation = str(
        data.get("specialisation") or ""
    ).strip()
    notes = str(data.get("notes") or "").strip()

    if not name:
        return jsonify({"error": "Tailor name is required."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            INSERT INTO tailors (
                name, phone, email, specialisation, notes
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (name, phone, email, specialisation, notes))

        tailor_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Tailor added successfully.",
            "id": tailor_id
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Adding tailor failed")
        return jsonify({"error": "Could not add tailor."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/tailors/<int:tailor_id>", methods=["PATCH"])
def update_admin_tailor(tailor_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    data = request.get_json(silent=True) or {}

    name = str(data.get("name") or "").strip()
    phone = str(data.get("phone") or "").strip()
    email = str(data.get("email") or "").strip()
    specialisation = str(
        data.get("specialisation") or ""
    ).strip()
    notes = str(data.get("notes") or "").strip()

    if not name:
        return jsonify({"error": "Tailor name is required."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute("""
            UPDATE tailors
            SET name = %s, phone = %s, email = %s,
                specialisation = %s, notes = %s
            WHERE id = %s
        """, (
            name, phone, email, specialisation, notes, tailor_id
        ))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM tailors WHERE id = %s",
                (tailor_id,)
            )
            if not cursor.fetchone():
                return jsonify({"error": "Tailor not found."}), 404

        connection.commit()
        return jsonify({"message": "Tailor updated successfully."})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Updating tailor failed")
        return jsonify({"error": "Could not update tailor."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/tailors/<int:tailor_id>", methods=["DELETE"])
def delete_admin_tailor(tailor_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_admin_module_tables(cursor)

        cursor.execute(
            "DELETE FROM tailors WHERE id = %s",
            (tailor_id,)
        )

        if cursor.rowcount == 0:
            return jsonify({"error": "Tailor not found."}), 404

        connection.commit()
        return jsonify({"message": "Tailor deleted successfully."})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Deleting tailor failed")
        return jsonify({"error": "Could not delete tailor."}), 500

    finally:
        close_db(cursor, connection)


# ====================================================
#                 TAILOR ORDER ASSIGNMENT
# ====================================================

@app.route("/api/admin/tailors/<int:tailor_id>/assign", methods=["POST"])
def assign_order_to_tailor(tailor_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    data = request.get_json(silent=True) or {}

    try:
        order_id = int(data.get("order_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Please select a valid order."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        ensure_admin_module_tables(cursor)

        cursor.execute(
            "SELECT id FROM tailors WHERE id = %s",
            (tailor_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Tailor not found."}), 404

        cursor.execute(
            "SELECT id FROM custom_orders WHERE id = %s",
            (order_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Custom order not found."}), 404

        cursor.execute("""
            INSERT INTO tailor_orders (tailor_id, order_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                tailor_id = VALUES(tailor_id),
                assigned_at = CURRENT_TIMESTAMP
        """, (tailor_id, order_id))

        connection.commit()

        return jsonify({
            "message": "Order assigned to tailor successfully."
        })

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Assigning order to tailor failed")
        return jsonify({"error": "Could not assign order to tailor."}), 500

    finally:
        close_db(cursor, connection)




# ====================================================
#                    CUSTOMER REVIEWS
# ====================================================

def ensure_reviews_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT NOT NULL,
            rating TINYINT NOT NULL,
            review_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_reviews_customer
                FOREIGN KEY (customer_id)
                REFERENCES customers(id)
                ON DELETE CASCADE
        )
    """)



# ====================================================
#                 OFFERS MANAGEMENT API
# ====================================================

def ensure_offers_table(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS offers (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(150) NOT NULL,
            coupon_code VARCHAR(40) NOT NULL UNIQUE,
            description VARCHAR(500) DEFAULT '',
            discount_type VARCHAR(20) NOT NULL,
            discount_value DECIMAL(10,2) NOT NULL DEFAULT 0,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)


def validate_offer_data(data):
    title = str(data.get("title") or "").strip()
    code = str(data.get("coupon_code") or "").strip().upper()
    description = str(data.get("description") or "").strip()
    discount_type = str(data.get("discount_type") or "").strip()
    allowed_types = ("percentage", "fixed", "free_delivery")

    if not title or not code:
        raise ValueError("Offer title and coupon code are required.")

    if len(title) > 150 or len(code) > 40 or len(description) > 500:
        raise ValueError("One or more fields exceed the allowed length.")

    if not code.replace("_", "").replace("-", "").isalnum():
        raise ValueError("Coupon code can contain only letters, numbers, _ and -.")

    if discount_type not in allowed_types:
        raise ValueError("Choose a valid discount type.")

    try:
        value = float(data.get("discount_value", 0))
        start = date.fromisoformat(str(data.get("start_date") or ""))
        end = date.fromisoformat(str(data.get("end_date") or ""))
    except (TypeError, ValueError):
        raise ValueError("Enter a valid discount value and both dates.")

    if value < 0 or (discount_type == "percentage" and not 0 < value <= 100):
        raise ValueError("Percentage must be above 0 and at most 100.")

    if discount_type == "fixed" and value <= 0:
        raise ValueError("Fixed discount must be greater than zero.")

    if discount_type == "free_delivery":
        value = 0

    if end < start:
        raise ValueError("Expiry date cannot be before the start date.")

    return (
        title, code, description, discount_type, value,
        start, end, 1 if data.get("is_active", True) else 0
    )


@app.route("/api/admin/offers", methods=["GET"])
def get_admin_offers():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_offers_table(cursor)


        cursor.execute("""
            SELECT id, title, coupon_code, description, discount_type,
                   discount_value, start_date, end_date, is_active, created_at
            FROM offers
            ORDER BY created_at DESC, id DESC
        """)

        offers = [convert_dates(row) for row in cursor.fetchall()]
        connection.commit()
        return jsonify({"offers": offers})

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Loading offers failed")
        return jsonify({"error": "Could not load offers."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/admin/offers", methods=["POST"])
def add_admin_offer():
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    try:
        values = validate_offer_data(request.get_json(silent=True) or {})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_offers_table(cursor)

        cursor.execute("""
            INSERT INTO offers
                (title, coupon_code, description, discount_type,
                 discount_value, start_date, end_date, is_active)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, values)

        offer_id = cursor.lastrowid
        connection.commit()
        return jsonify({"message": "Offer added successfully.", "id": offer_id}), 201

    except mysql.connector.IntegrityError:
        if connection:
            connection.rollback()
        return jsonify({"error": "That coupon code already exists."}), 409
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Adding offer failed")
        return jsonify({"error": "Could not add offer."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/admin/offers/<int:offer_id>", methods=["PATCH"])
def update_admin_offer(offer_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    try:
        values = validate_offer_data(request.get_json(silent=True) or {})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_offers_table(cursor)

        cursor.execute("""
            UPDATE offers
            SET title=%s, coupon_code=%s, description=%s,
                discount_type=%s, discount_value=%s,
                start_date=%s, end_date=%s, is_active=%s
            WHERE id=%s
        """, (*values, offer_id))

        if cursor.rowcount == 0:
            cursor.execute("SELECT id FROM offers WHERE id=%s", (offer_id,))
            if not cursor.fetchone():
                return jsonify({"error": "Offer not found."}), 404

        connection.commit()
        return jsonify({"message": "Offer updated successfully."})

    except mysql.connector.IntegrityError:
        if connection:
            connection.rollback()
        return jsonify({"error": "That coupon code already exists."}), 409
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Updating offer failed")
        return jsonify({"error": "Could not update offer."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/admin/offers/<int:offer_id>", methods=["DELETE"])
def delete_admin_offer(offer_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_offers_table(cursor)

        cursor.execute("DELETE FROM offers WHERE id=%s", (offer_id,))
        if cursor.rowcount == 0:
            return jsonify({"error": "Offer not found."}), 404

        connection.commit()
        return jsonify({"message": "Offer deleted successfully."})

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Deleting offer failed")
        return jsonify({"error": "Could not delete offer."}), 500
    finally:
        close_db(cursor, connection)



@app.route("/api/reviews", methods=["POST"])
def submit_customer_review():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data.get("customer_id"))
        rating = int(data.get("rating"))
    except (TypeError, ValueError):
        return jsonify({"error": "Please select a valid rating and log in."}), 400

    review_text = str(data.get("review_text") or "").strip()

    if rating < 1 or rating > 5:
        return jsonify({"error": "Please select a rating between 1 and 5."}), 400

    if not review_text:
        return jsonify({"error": "Please write your feedback before submitting."}), 400

    if len(review_text) > 1000:
        return jsonify({"error": "Your review must be 1000 characters or fewer."}), 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        ensure_reviews_table(cursor)

        cursor.execute(
            "SELECT id FROM customers WHERE id = %s",
            (customer_id,)
        )

        if not cursor.fetchone():
            return jsonify({"error": "Customer account not found. Please log in again."}), 404

        cursor.execute("""
            INSERT INTO reviews (customer_id, rating, review_text)
            VALUES (%s, %s, %s)
        """, (customer_id, rating, review_text))

        connection.commit()

        return jsonify({
            "message": "Thank you! Your review has been submitted successfully."
        }), 201

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Customer review submission failed")
        return jsonify({"error": "Could not submit your review. Please try again."}), 500

    finally:
        close_db(cursor, connection)


@app.route("/api/admin/reviews/<int:review_id>", methods=["DELETE"])
def delete_admin_review(review_id):
    if not admin_required():
        return jsonify({"error": "Please log in as an administrator."}), 401

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        ensure_reviews_table(cursor)

        cursor.execute(
            "DELETE FROM reviews WHERE id = %s",
            (review_id,)
        )

        if cursor.rowcount == 0:
            return jsonify({"error": "Review not found."}), 404

        connection.commit()

        return jsonify({"message": "Review deleted successfully."})

    except Exception:
        if connection:
            connection.rollback()

        app.logger.exception("Deleting customer review failed")
        return jsonify({"error": "Could not delete the review."}), 500

    finally:
        close_db(cursor, connection)




# ====================================================
#               CUSTOMER SUPPORT MODULE
# ====================================================

def support_required():
    return session.get("support_staff_id") is not None


def ensure_support_tables(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_staff (
            id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(150) NOT NULL,
            email VARCHAR(150) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_tickets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT NOT NULL,
            subject VARCHAR(200) NOT NULL,
            message TEXT NOT NULL,
            reply TEXT,
            status VARCHAR(30) NOT NULL DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_support_status (status),
            INDEX idx_support_customer (customer_id)
        )
    """)


    cursor.execute("SHOW COLUMNS FROM support_staff LIKE 'is_active'")
    if not cursor.fetchone():
        cursor.execute(
            "ALTER TABLE support_staff ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1"
        )
    cursor.execute("""
        INSERT INTO support_staff (full_name, email, password_hash)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE
        full_name = VALUES(full_name),
        password_hash = VALUES(password_hash)
    """, (
        "Nisarga",
        "nisarga@stitchease.com",
        "pbkdf2:sha256:600000$QYU9HwSqxZTnw2Kg$82e186d9255a4d8f568de9f9c423664db80ee7805e940976379ccb7947db7402"
    ))
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_customer_verification (
            customer_id INT PRIMARY KEY,
            verification_status VARCHAR(30) NOT NULL DEFAULT 'Needs Review',
            verification_note TEXT,
            reviewed_by INT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP
        )
    """)
    # NISARGA_SUPPORT_SAMPLE_TICKETS
    cursor.execute("""
        INSERT INTO support_tickets (customer_id, subject, message, reply, status)
        SELECT c.id, d.subject, d.message, d.reply, d.status
        FROM (SELECT id FROM customers ORDER BY id LIMIT 1) c
        CROSS JOIN (
            SELECT 'DEMO - Order delivery update' subject,
                   'Customer requested an update on order delivery.' message,
                   'Our team is checking the delivery status.' reply, 'Open' status
            UNION ALL
            SELECT 'DEMO - Measurement confirmation',
                   'Customer requested confirmation of stitching measurements.',
                   'Measurements are being reviewed by our team.', 'In Progress'
            UNION ALL
            SELECT 'DEMO - Fabric selection assistance',
                   'Customer requested help choosing a fabric.',
                   'Fabric suggestions have been shared.', 'Resolved'
        ) d
        WHERE NOT EXISTS (SELECT 1 FROM support_tickets t
                          WHERE t.customer_id = c.id AND t.subject = d.subject)
    """)


# ADMIN: CREATE SUPPORT STAFF ACCOUNT
@app.route("/api/admin/support-staff", methods=["POST"])
def create_support_staff():
    if not admin_required():
        return jsonify({"error": "Administrator login required."}), 401

    data = request.get_json(silent=True) or {}
    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not isinstance(password, str):
        return jsonify({"error": "Name, email and password are required."}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must contain at least 8 characters."}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_support_tables(cursor)

        password_hash = generate_password_hash(
            password, method="pbkdf2:sha256"
        )

        cursor.execute("""
            INSERT INTO support_staff (full_name, email, password_hash)
            VALUES (%s, %s, %s)
        """, (name, email, password_hash))

        connection.commit()
        return jsonify({"message": "Support staff account created successfully."}), 201

    except mysql.connector.IntegrityError:
        return jsonify({"error": "A support account with this email already exists."}), 409
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Creating support staff failed")
        return jsonify({"error": "Could not create support staff account."}), 500
    finally:
        close_db(cursor, connection)


# SUPPORT STAFF LOGIN


@app.route("/api/admin/support-staff", methods=["GET"])
def list_support_staff():
    if not admin_required():
        return jsonify({"error": "Admin access required."}), 401

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)
        cursor.execute("""
            SELECT id, full_name, email, is_active, created_at
            FROM support_staff
            ORDER BY created_at DESC, id DESC
        """)
        staff = cursor.fetchall()
        return jsonify({"staff": staff})
    except Exception:
        app.logger.exception("Loading support staff failed")
        return jsonify({"error": "Could not load support staff."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/admin/support-staff/<int:staff_id>", methods=["PATCH"])
def update_support_staff_status(staff_id):
    if not admin_required():
        return jsonify({"error": "Admin access required."}), 401

    data = request.get_json(silent=True) or {}
    if "is_active" not in data:
        return jsonify({"error": "Account status is required."}), 400

    active = data.get("is_active")
    if not isinstance(active, bool):
        return jsonify({"error": "Invalid account status."}), 400

    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)

        cursor.execute(
            "UPDATE support_staff SET is_active = %s WHERE id = %s",
            (1 if active else 0, staff_id)
        )

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM support_staff WHERE id = %s",
                (staff_id,)
            )
            if not cursor.fetchone():
                return jsonify({"error": "Staff account not found."}), 404

        connection.commit()
        return jsonify({"message": "Staff account status updated."})
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Updating support staff status failed")
        return jsonify({"error": "Could not update staff account."}), 500
    finally:
        close_db(cursor, connection)

@app.route("/api/support/login", methods=["POST"])
def login_support_staff():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password", "")

    if not email or not isinstance(password, str) or not password:
        return jsonify({"error": "Enter your staff email and password."}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)
        # NISARGA_DEMO_TICKETS
        cursor.execute("""
            INSERT INTO support_tickets
            (customer_id, subject, message, reply, status)
            SELECT c.id, samples.subject, samples.message, samples.reply, samples.status
            FROM (
                SELECT 'Order delivery update' AS subject,
                       'Customer would like an update on the expected delivery date.' AS message,
                       'We are checking the order status and will update you shortly.' AS reply,
                       'Open' AS status
                UNION ALL
                SELECT 'Measurement confirmation',
                       'Customer wants to confirm the measurements submitted for stitching.',
                       'Our team is reviewing the submitted measurements.',
                       'In Progress'
                UNION ALL
                SELECT 'Fabric selection assistance',
                       'Customer requested help choosing a suitable fabric.',
                       'Fabric suggestions have been shared with the customer.',
                       'Resolved'
            ) AS samples
            CROSS JOIN (SELECT id FROM customers ORDER BY id LIMIT 1) AS c
            WHERE NOT EXISTS (
                SELECT 1 FROM support_tickets t
                WHERE t.customer_id = c.id AND t.subject = samples.subject
            )
        """)
        connection.commit()

        cursor.execute("""
            SELECT id, full_name, email, password_hash
            FROM support_staff WHERE email = %s
        """, (email,))
        staff = cursor.fetchone()

        if not staff or not check_password_hash(staff["password_hash"], password):
            return jsonify({"error": "Invalid support email or password."}), 401

        session.clear()
        session["support_staff_id"] = staff["id"]

        return jsonify({
            "message": "Support login successful.",
            "staff": {
                "id": staff["id"],
                "name": staff["full_name"],
                "email": staff["email"]
            }
        })
    except Exception:
        app.logger.exception("Support login failed")
        return jsonify({"error": "Could not log in to Customer Support."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/support/me", methods=["GET"])
def current_support_staff():
    if not support_required():
        return jsonify({"error": "Please log in to Customer Support."}), 401

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)

        cursor.execute("""
            SELECT id, full_name, email
            FROM support_staff WHERE id = %s
        """, (session["support_staff_id"],))
        staff = cursor.fetchone()

        if not staff:
            session.clear()
            return jsonify({"error": "Support account not found."}), 404

        return jsonify({
            "staff": {
                "id": staff["id"],
                "name": staff["full_name"],
                "email": staff["email"]
            }
        })
    except Exception:
        app.logger.exception("Checking support session failed")
        return jsonify({"error": "Could not verify support session."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/support/logout", methods=["POST"])
def logout_support_staff():
    session.pop("support_staff_id", None)
    return jsonify({"message": "Logged out successfully."})


# CUSTOMER: SUBMIT A SUPPORT TICKET
@app.route("/api/support/tickets", methods=["POST"])
def create_support_ticket():
    data = request.get_json(silent=True) or {}

    try:
        customer_id = int(data.get("customer_id"))
    except (TypeError, ValueError):
        return jsonify({"error": "Please log in as a customer before contacting support."}), 400

    subject = str(data.get("subject") or "").strip()
    message = str(data.get("message") or "").strip()

    if not subject or not message:
        return jsonify({"error": "Please enter a subject and message."}), 400
    if len(subject) > 200 or len(message) > 5000:
        return jsonify({"error": "Subject or message is too long."}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)

        cursor.execute("SELECT id FROM customers WHERE id = %s", (customer_id,))
        if not cursor.fetchone():
            return jsonify({"error": "Customer account not found."}), 404

        cursor.execute("""
            INSERT INTO support_tickets (customer_id, subject, message)
            VALUES (%s, %s, %s)
        """, (customer_id, subject, message))

        ticket_id = cursor.lastrowid
        connection.commit()

        return jsonify({
            "message": "Your support ticket has been submitted.",
            "ticket_id": ticket_id
        }), 201

    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Creating support ticket failed")
        return jsonify({"error": "Could not submit your support ticket."}), 500
    finally:
        close_db(cursor, connection)


# SUPPORT STAFF: VIEW ALL TICKETS
@app.route("/api/support/tickets", methods=["GET"])
def get_support_tickets():
    if not support_required():
        return jsonify({"error": "Support staff login required."}), 401

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)

        cursor.execute("""
            SELECT t.id, t.customer_id, c.name AS customer_name,
                   c.email AS customer_email, t.subject, t.message,
                   t.reply, t.status, t.created_at, t.updated_at
            FROM support_tickets t
            LEFT JOIN customers c ON c.id = t.customer_id
            ORDER BY t.created_at DESC
        """)
        rows = cursor.fetchall()

        for row in rows:
            convert_dates(row)

        return jsonify({"tickets": rows})
    except Exception:
        app.logger.exception("Loading support tickets failed")
        return jsonify({"error": "Could not load support tickets."}), 500
    finally:
        close_db(cursor, connection)


# SUPPORT STAFF: UPDATE A TICKET
@app.route("/api/support/tickets/<int:ticket_id>", methods=["PATCH"])
def update_support_ticket(ticket_id):
    if not support_required():
        return jsonify({"error": "Support staff login required."}), 401

    data = request.get_json(silent=True) or {}
    reply = str(data.get("reply") or "").strip()
    status = str(data.get("status") or "").strip()

    if status not in ("Open", "In Progress", "Resolved"):
        return jsonify({"error": "Invalid ticket status."}), 400
    if len(reply) > 5000:
        return jsonify({"error": "Reply must be 5000 characters or fewer."}), 400

    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_support_tables(cursor)

        cursor.execute("""
            UPDATE support_tickets
            SET reply = %s, status = %s
            WHERE id = %s
        """, (reply, status, ticket_id))

        if cursor.rowcount == 0:
            cursor.execute(
                "SELECT id FROM support_tickets WHERE id = %s",
                (ticket_id,)
            )
            if not cursor.fetchone():
                return jsonify({"error": "Ticket not found."}), 404

        connection.commit()
        return jsonify({"message": "Support ticket updated successfully."})
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Updating support ticket failed")
        return jsonify({"error": "Could not update support ticket."}), 500
    finally:
        close_db(cursor, connection)



# SUPPORT: CUSTOMER SEARCH AND ORDER HISTORY
@app.route("/api/support/customers", methods=["GET"])
def support_search_customers():
    if not support_required():
        return jsonify({"error": "Support staff login required."}), 401
    q = str(request.args.get("q") or "").strip()
    if len(q) < 1:
        return jsonify({"customers": []})
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        ensure_support_tables(cursor)
        pattern = "%" + q + "%"
        cursor.execute("""
            SELECT c.id, c.name, c.email,
                   COALESCE(v.verification_status, 'Needs Review') AS verification_status,
                   v.verification_note
            FROM customers c
            LEFT JOIN support_customer_verification v ON v.customer_id = c.id
            WHERE CAST(c.id AS CHAR) LIKE %s
               OR c.name LIKE %s OR c.email LIKE %s
            ORDER BY c.id DESC LIMIT 50
        """, (pattern, pattern, pattern))
        return jsonify({"customers": cursor.fetchall()})
    except Exception:
        app.logger.exception("Support customer search failed")
        return jsonify({"error": "Could not search customers."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/support/customers/<int:customer_id>/verification", methods=["PATCH"])
def support_update_customer_verification(customer_id):
    if not support_required():
        return jsonify({"error": "Support staff login required."}), 401
    data = request.get_json(silent=True) or {}
    status = str(data.get("status") or "")
    note = str(data.get("note") or "").strip()
    if status not in ("Verified", "Needs Review", "Not Verified"):
        return jsonify({"error": "Invalid verification decision."}), 400
    if len(note) > 3000:
        return jsonify({"error": "Verification note is too long."}), 400
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        ensure_support_tables(cursor)
        cursor.execute("SELECT id FROM customers WHERE id = %s", (customer_id,))
        if not cursor.fetchone():
            return jsonify({"error": "Customer not found."}), 404
        cursor.execute("""
            INSERT INTO support_customer_verification
                (customer_id, verification_status, verification_note, reviewed_by)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                verification_status = VALUES(verification_status),
                verification_note = VALUES(verification_note),
                reviewed_by = VALUES(reviewed_by)
        """, (customer_id, status, note, session.get("support_staff_id")))
        connection.commit()
        return jsonify({"message": "Customer verification saved."})
    except Exception:
        if connection:
            connection.rollback()
        app.logger.exception("Saving customer verification failed")
        return jsonify({"error": "Could not save verification."}), 500
    finally:
        close_db(cursor, connection)


@app.route("/api/support/customers/<int:customer_id>/orders", methods=["GET"])
def support_customer_orders(customer_id):
    if not support_required():
        return jsonify({"error": "Support staff login required."}), 401
    connection = cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id FROM customers WHERE id = %s", (customer_id,))
        if not cursor.fetchone():
            return jsonify({"error": "Customer not found."}), 404
        cursor.execute("""
            SELECT * FROM custom_orders
            WHERE customer_id = %s
            ORDER BY id DESC LIMIT 100
        """, (customer_id,))
        rows = cursor.fetchall()
        for row in rows:
            convert_dates(row)
        return jsonify({"orders": rows})
    except Exception:
        app.logger.exception("Support order lookup failed")
        return jsonify({"error": "Could not load customer orders."}), 500
    finally:
        close_db(cursor, connection)


# ====================================================
#                    START FLASK SERVER
# ====================================================



@app.route("/admin.js")
def serve_admin_javascript():
    from flask import send_from_directory
    response = send_from_directory(app.root_path, "admin.js")
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    return response


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000)),
        debug=False
    )
