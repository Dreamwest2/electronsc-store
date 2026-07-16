from app import create_app, db
from app.models import Category, Product, ProductSpec

app = create_app()

with app.app_context():
    db.create_all()

    if Product.query.first():
        print("Товари вже є в базі. Повторно не додаємо.")
        exit()

    tv_category = Category(name="Телевізори")
    laptop_category = Category(name="Ноутбуки")
    phone_category = Category(name="Смартфони")

    db.session.add_all([tv_category, laptop_category, phone_category])
    db.session.commit()

    tv = Product(
        name="Samsung Smart TV 55",
        short_description="Смарт-телевізор 55 дюймів з 4K UHD",
        full_description="Сучасний телевізор Samsung з підтримкою Smart TV, Wi-Fi, HDMI та високою якістю зображення.",
        price=24999,
        quantity=10,
        category_id=tv_category.id
    )

    laptop = Product(
        name="Lenovo IdeaPad Gaming 3",
        short_description="Ігровий ноутбук з потужним процесором",
        full_description="Ноутбук для навчання, роботи та ігор. Має швидкий SSD, дискретну відеокарту та якісний екран.",
        price=32999,
        quantity=6,
        category_id=laptop_category.id
    )

    phone = Product(
        name="iPhone 14",
        short_description="Смартфон Apple з якісною камерою",
        full_description="Смартфон Apple iPhone 14 з OLED-дисплеєм, швидким процесором і підтримкою сучасних технологій.",
        price=35999,
        quantity=8,
        category_id=phone_category.id
    )

    db.session.add_all([tv, laptop, phone])
    db.session.commit()

    specs = [
        ProductSpec(product_id=tv.id, spec_name="Діагональ", spec_value="55 дюймів"),
        ProductSpec(product_id=tv.id, spec_name="Роздільна здатність", spec_value="3840x2160 4K UHD"),
        ProductSpec(product_id=tv.id, spec_name="Smart TV", spec_value="Так"),

        ProductSpec(product_id=laptop.id, spec_name="Процесор", spec_value="AMD Ryzen 5"),
        ProductSpec(product_id=laptop.id, spec_name="Оперативна пам'ять", spec_value="16 GB"),
        ProductSpec(product_id=laptop.id, spec_name="Накопичувач", spec_value="512 GB SSD"),

        ProductSpec(product_id=phone.id, spec_name="Екран", spec_value="6.1 OLED"),
        ProductSpec(product_id=phone.id, spec_name="Пам'ять", spec_value="128 GB"),
        ProductSpec(product_id=phone.id, spec_name="Камера", spec_value="12 MP"),
    ]

    db.session.add_all(specs)
    db.session.commit()

    print("Тестові товари додано. Користувачі не видалені.")