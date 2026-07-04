from online_restaurant_db import Session, Users

with Session() as cursor:
    admin = cursor.query(Users).filter_by(nickname="Admin").first()

    if admin:
        print("Адмін вже існує")
    else:
        admin = Users(
            nickname="Admin",
            email="admin@gmail.com"
        )
        admin.set_password("admin123")

        cursor.add(admin)
        cursor.commit()

        print("Адмін створений")