import base64
import requests

from flask import Blueprint, jsonify, current_app, request
from flask_login import login_required, current_user

from app import db
from app.models import Order, Payment

payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


def get_paypal_base_url():
    if current_app.config["PAYPAL_MODE"] == "live":
        return "https://api-m.paypal.com"

    return "https://api-m.sandbox.paypal.com"


def get_paypal_access_token():
    client_id = current_app.config["PAYPAL_CLIENT_ID"]
    client_secret = current_app.config["PAYPAL_CLIENT_SECRET"]

    auth = f"{client_id}:{client_secret}"
    auth = base64.b64encode(auth.encode()).decode()

    url = f"{get_paypal_base_url()}/v1/oauth2/token"

    headers = {
        "Authorization": f"Basic {auth}",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    data = {
        "grant_type": "client_credentials"
    }

    response = requests.post(url, headers=headers, data=data)

    if response.status_code != 200:
        return None

    return response.json()["access_token"]


def convert_uah_to_usd(amount_uah):
    """
    Для навчального проєкту використовуємо простий фіксований курс.
    У реальному проєкті курс треба брати з API банку або платіжної системи.
    """
    rate = 40
    return round(amount_uah / rate, 2)


@payments_bp.route("/create-paypal-order/<int:order_id>", methods=["POST"])
@login_required
def create_paypal_order(order_id):
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    if order.status == "paid":
        return jsonify({"error": "Order already paid"}), 400

    access_token = get_paypal_access_token()

    if not access_token:
        return jsonify({"error": "Cannot get PayPal access token"}), 500

    amount_usd = convert_uah_to_usd(order.total_price)

    url = f"{get_paypal_base_url()}/v2/checkout/orders"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }

    payload = {
        "intent": "CAPTURE",
        "purchase_units": [
            {
                "reference_id": str(order.id),
                "description": f"ElectroShop order #{order.id}",
                "amount": {
                    "currency_code": current_app.config["PAYPAL_CURRENCY"],
                    "value": f"{amount_usd:.2f}"
                }
            }
        ]
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code not in [200, 201]:
        return jsonify({
            "error": "PayPal create order error",
            "details": response.json()
        }), 500

    paypal_data = response.json()
    paypal_order_id = paypal_data["id"]

    payment = Payment.query.filter_by(order_id=order.id).first()

    if not payment:
        payment = Payment(
            order_id=order.id,
            paypal_order_id=paypal_order_id,
            status="created"
        )
        db.session.add(payment)
    else:
        payment.paypal_order_id = paypal_order_id
        payment.status = "created"

    order.status = "payment_pending"

    db.session.commit()

    return jsonify({
        "id": paypal_order_id
    })


@payments_bp.route("/capture-paypal-order/<int:order_id>", methods=["POST"])
@login_required
def capture_paypal_order(order_id):
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        return jsonify({"error": "Access denied"}), 403

    payment = Payment.query.filter_by(order_id=order.id).first()

    if not payment:
        return jsonify({"error": "Payment not found"}), 404

    access_token = get_paypal_access_token()

    if not access_token:
        return jsonify({"error": "Cannot get PayPal access token"}), 500

    paypal_order_id = payment.paypal_order_id

    url = f"{get_paypal_base_url()}/v2/checkout/orders/{paypal_order_id}/capture"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {access_token}"
    }

    response = requests.post(url, headers=headers)

    if response.status_code not in [200, 201]:
        payment.status = "failed"
        order.status = "payment_failed"
        db.session.commit()

        return jsonify({
            "error": "PayPal capture error",
            "details": response.json()
        }), 500

    paypal_data = response.json()

    payment.status = "paid"
    order.status = "paid"

    db.session.commit()

    return jsonify({
        "status": "success",
        "paypal_response": paypal_data
    })
from flask import render_template


@payments_bp.route("/pay/<int:order_id>")
@login_required
def pay_order_page(order_id):
    order = Order.query.get_or_404(order_id)

    if order.user_id != current_user.id:
        return "Немає доступу", 403

    return render_template(
        "pay.html",
        order=order,
        paypal_client_id=current_app.config["PAYPAL_CLIENT_ID"],
        paypal_currency=current_app.config["PAYPAL_CURRENCY"]
    )