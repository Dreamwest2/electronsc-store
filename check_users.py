from app import create_app
from app.models import User

app = create_app()

with app.app_context():
    users = User.query.all()

    if not users:
        print("Користувачів у базі немає.")
    else:
        print("Користувачі в базі:")
        for user in users:
            print(user.id, user.full_name, user.email)