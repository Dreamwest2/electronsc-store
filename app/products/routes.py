from flask import Blueprint, render_template, request

from app.models import Product

products_bp = Blueprint("products", __name__)


@products_bp.route("/")
def index():
    products = Product.query.limit(8).all()
    return render_template("index.html", products=products)


@products_bp.route("/products")
def products_list():
    products = Product.query.all()
    return render_template("products.html", products=products)


@products_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    return render_template("product_detail.html", product=product)


@products_bp.route("/search")
def search_by_id():
    product_id = request.args.get("id")

    if not product_id:
        return render_template("products.html", products=[])

    if not product_id.isdigit():
        return render_template("products.html", products=[])

    product = Product.query.get(int(product_id))

    if product:
        return render_template("products.html", products=[product])

    return render_template("products.html", products=[])