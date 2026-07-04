from online_restaurant_db import Session, Menu


menu_items = [
    {
        "name": "Blackout Burger",
        "weight": "380",
        "ingredients": "синя булочка, яловича котлета, сир чеддер, бекон, салат айсберг, томат, маринований огірок, соус BBQ",
        "description": "Фірмовий бургер із синьою булочкою, соковитою яловичою котлетою та сиром чеддер.",
        "price": 299,
        "active": True,
        "file_name": "blackout_burger.jpg"
    },
    {
        "name": "Pizza Margherita",
        "weight": "450",
        "ingredients": "тісто, томатний соус, моцарела, свіжий базилік, оливкова олія",
        "description": "Класична італійська піца з томатним соусом, моцарелою та свіжим базиліком.",
        "price": 249,
        "active": True,
        "file_name": "margherita.jpg"
    },
    {
        "name": "Pizza Napoletana",
        "weight": "470",
        "ingredients": "неаполітанське тісто, томати Сан-Марцано, моцарела Fior di Latte, базилік, оливкова олія",
        "description": "Автентична неаполітанська піца на тонкому тісті з високими бортиками.",
        "price": 289,
        "active": True,
        "file_name": "napoletana.jpg"
    },
    {
        "name": "Blue Lagoon 2077",
        "weight": "350",
        "ingredients": "лимонад, сироп Blue Curaçao без алкоголю, газована вода, лід, лимон",
        "description": "Освіжаючий безалкогольний коктейль із неоново-блакитним кольором.",
        "price": 139,
        "active": True,
        "file_name": "blue_lagoon.jpg"
    },
    {
        "name": "Shirley Neon",
        "weight": "330",
        "ingredients": "Sprite, гренадин, коктейльна вишня, лід",
        "description": "Безалкогольний коктейль з рожевим відтінком і солодким вишневим смаком.",
        "price": 129,
        "active": True,
        "file_name": "shirley_neon.jpg"
    }
]


with Session() as cursor:
    for item in menu_items:
        existing_position = cursor.query(Menu).filter_by(name=item["name"]).first()

        if existing_position:
            print(f"Вже існує: {item['name']}")
        else:
            new_position = Menu(
                name=item["name"],
                weight=item["weight"],
                ingredients=item["ingredients"],
                description=item["description"],
                price=item["price"],
                active=item["active"],
                file_name=item["file_name"]
            )

            cursor.add(new_position)
            print(f"Додано: {item['name']}")

    cursor.commit()

print("Меню успішно додано!")