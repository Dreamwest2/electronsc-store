from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app import db
from app.models import CartItem, Product, Order, OrderItem

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")


@orders_bp.route("/")
@login_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("orders.html", orders=user_orders)


@orders_bp.route("/cart")
@login_required
def cart():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()

    total = 0
    for item in cart_items:
        total += item.product.price * item.quantity

    return render_template("cart.html", cart_items=cart_items, total=total)


@orders_bp.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)

    if product.quantity <= 0:
        flash("Товару немає на складі.")
        return redirect(url_for("products.product_detail", product_id=product.id))

    cart_item = CartItem.query.filter_by(
        user_id=current_user.id,
        product_id=product.id
    ).first()

    if cart_item:
        if cart_item.quantity < product.quantity:
            cart_item.quantity += 1
        else:
            flash("Неможливо додати більше, ніж є на складі.")
            return redirect(url_for("orders.cart"))
    else:
        cart_item = CartItem(
            user_id=current_user.id,
            product_id=product.id,
            quantity=1
        )
        db.session.add(cart_item)

    db.session.commit()
    flash("Товар додано в кошик.")
    return redirect(url_for("orders.cart"))


@orders_bp.route("/cart/update/<int:item_id>", methods=["POST"])
@login_required
def update_cart(item_id):
    cart_item = CartItem.query.get_or_404(item_id)

    if cart_item.user_id != current_user.id:
        flash("Немає доступу.")
        return redirect(url_for("orders.cart"))

    quantity = int(request.form.get("quantity"))

    if quantity <= 0:
        db.session.delete(cart_item)
        db.session.commit()
        flash("Товар видалено з кошика.")
        return redirect(url_for("orders.cart"))

    if quantity > cart_item.product.quantity:
        flash("На складі немає такої кількості товару.")
        return redirect(url_for("orders.cart"))

    cart_item.quantity = quantity
    db.session.commit()

    flash("Кількість оновлено.")
    return redirect(url_for("orders.cart"))


@orders_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    cart_item = CartItem.query.get_or_404(item_id)

    if cart_item.user_id != current_user.id:
        flash("Немає доступу.")
        return redirect(url_for("orders.cart"))

    db.session.delete(cart_item)
    db.session.commit()

    flash("Товар видалено з кошика.")
    return redirect(url_for("orders.cart"))


@orders_bp.route("/checkout", methods=["POST"])
@login_required
def checkout():
    cart_items = CartItem.query.filter_by(user_id=current_user.id).all()

    if not cart_items:
        flash("Кошик порожній.")
        return redirect(url_for("orders.cart"))

    total = 0

    for item in cart_items:
        if item.quantity > item.product.quantity:
            flash(f"Недостатньо товару на складі: {item.product.name}")
            return redirect(url_for("orders.cart"))

        total += item.product.price * item.quantity

    order = Order(
        user_id=current_user.id,
        total_price=total,
        status="created"
    )

    db.session.add(order)
    db.session.commit()

    for item in cart_items:
        order_item = OrderItem(
            order_id=order.id,
            product_id=item.product_id,
            quantity=item.quantity,
            price=item.product.price
        )

        item.product.quantity -= item.quantity

        db.session.add(order_item)
        db.session.delete(item)

    db.session.commit()

    flash("Замовлення створено. Далі буде оплата через PayPal.")
    return redirect(url_for("orders.orders"))