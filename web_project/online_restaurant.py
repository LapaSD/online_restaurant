from datetime import datetime
import os
import uuid

from flask import Flask, render_template, request, session, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user, login_user, logout_user
from werkzeug.utils import secure_filename

from online_restaurant_db import Session, Users, Menu, Orders, Reservation, create_db
from sqlalchemy.orm import joinedload

TABLE_NUM = {
    "1-2": 5,
    "3-4": 5,
    "4+": 3
}


app = Flask(__name__)
app.secret_key = "secret_key"

create_db()

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    with Session() as cursor:
        return cursor.get(Users, int(user_id))


@app.before_request
def create_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = str(uuid.uuid4())


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        nickname = request.form["nickname"]
        email = request.form["email"]
        password = request.form["password"]

        with Session() as cursor:
            existing_user = cursor.query(Users).filter(
                (Users.nickname == nickname) | (Users.email == email)
            ).first()

            if existing_user:
                flash("Користувач з таким nickname або email вже існує")
                return redirect(url_for("register"))

            user = Users(nickname=nickname, email=email)
            user.set_password(password)

            cursor.add(user)
            cursor.commit()

        flash("Акаунт створено успішно")
        return redirect(url_for("login"))

    return render_template("register.html", csrf_token=session["csrf_token"])


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        nickname = request.form["nickname"]
        password = request.form["password"]

        with Session() as cursor:
            user = cursor.query(Users).filter_by(nickname=nickname).first()

            if user and user.check_password(password):
                login_user(user)
                flash("Вхід виконано успішно")
                return redirect(url_for("home"))

        flash("Неправильний nickname або пароль")

    return render_template("login.html", csrf_token=session["csrf_token"])


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Ви вийшли з акаунта")
    return redirect(url_for("home"))


@app.route("/add_position", methods=["GET", "POST"])
@login_required
def add_position():
    if current_user.nickname != "Admin":
        return redirect(url_for("home"))

    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        name = request.form["name"]
        file = request.files.get("img")
        ingredients = request.form["ingredients"]
        description = request.form["description"]
        price = int(request.form["price"])
        weight = request.form["weight"]

        if not file or not file.filename:
            return "Файл не вибрано або завантаження не вдалося"

        os.makedirs("static/menu", exist_ok=True)

        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{filename}"
        output_path = os.path.join("static", "menu", unique_filename)

        file.save(output_path)

        with Session() as cursor:
            new_position = Menu(
                name=name,
                ingredients=ingredients,
                description=description,
                price=price,
                weight=weight,
                file_name=unique_filename
            )

            cursor.add(new_position)
            cursor.commit()

        flash("Позицію додано успішно!")
        return redirect(url_for("menu"))

    return render_template("add_position.html", csrf_token=session["csrf_token"])


@app.route("/menu")
def menu():
    with Session() as cursor:
        all_positions = cursor.query(Menu).filter_by(active=True).all()

    return render_template("menu.html", all_positions=all_positions)


@app.route("/position/<name>", methods=["GET", "POST"])
def position(name):
    with Session() as cursor:
        us_position = cursor.query(Menu).filter_by(active=True, name=name).first()

    if us_position is None:
        return "Такої позиції не знайдено", 404

    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        position_name = request.form.get("name")
        position_num = request.form.get("num")

        basket = session.get("basket", {})
        basket[position_name] = position_num
        session["basket"] = basket
        session.modified = True

        flash("Позицію додано у кошик!")

    return render_template(
        "position.html",
        csrf_token=session["csrf_token"],
        position=us_position
    )


@app.route("/create_order", methods=["GET", "POST"])
def create_order():
    basket = session.get("basket", {})

    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        if not current_user.is_authenticated:
            flash("Для оформлення замовлення необхідно бути зареєстрованим")
            return redirect(url_for("login"))

        if not basket:
            flash("Ваш кошик порожній")
            return redirect(url_for("create_order"))

        with Session() as cursor:
            new_order = Orders(
                order_list=basket,
                order_time=datetime.now(),
                user_id=current_user.id
            )

            cursor.add(new_order)
            cursor.commit()
            cursor.refresh(new_order)

            session.pop("basket", None)
            session.modified = True

            return redirect(f"/my_order/{new_order.id}")

    return render_template(
        "create_order.html",
        csrf_token=session["csrf_token"],
        basket=basket
    )


@app.route("/my_orders")
@login_required
def my_orders():
    with Session() as cursor:
        us_orders = cursor.query(Orders).filter_by(user_id=current_user.id).all()

    return render_template("my_orders.html", us_orders=us_orders)


@app.route("/my_order/<int:id>")
@login_required
def my_order(id):
    with Session() as cursor:
        us_order = cursor.query(Orders).filter_by(id=id).first()

        if us_order is None:
            return "Замовлення не знайдено", 404

        total_price = 0

        for name, cnt in us_order.order_list.items():
            position = cursor.query(Menu).filter_by(name=name).first()

            if position:
                total_price += int(position.price) * int(cnt)

    return render_template(
        "my_order.html",
        order=us_order,
        total_price=total_price
    )


@app.route("/cancel_order/<int:id>", methods=["POST"])
@login_required
def cancel_order(id):
    with Session() as cursor:
        order = cursor.query(Orders).filter_by(id=id).first()

        if order is None:
            return "Замовлення не знайдено", 404

        if order.user_id != current_user.id and current_user.nickname != "Admin":
            return "Немає доступу", 403

        cursor.delete(order)
        cursor.commit()

    flash("Замовлення скасовано")
    return redirect(url_for("my_orders"))


@app.route("/reserved", methods=["GET", "POST"])
@login_required
def reserved():
    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        table_type = request.form["table_type"]

        # Перетворюємо рядок у datetime
        reserved_time_start = datetime.fromisoformat(request.form["time"])

        with Session() as cursor:
            reserved_check = cursor.query(Reservation).filter_by(
                type_table=table_type
            ).count()

            user_reserved_check = cursor.query(Reservation).filter_by(
                user_id=current_user.id
            ).first()

            if reserved_check < TABLE_NUM[table_type] and not user_reserved_check:

                new_reserved = Reservation(
                    type_table=table_type,
                    time_start=reserved_time_start,
                    user_id=current_user.id
                )

                cursor.add(new_reserved)
                cursor.commit()

                message = (
                    f"Бронювання на "
                    f"{reserved_time_start.strftime('%d.%m.%Y %H:%M')} "
                    f"успішно створено!"
                )

            elif user_reserved_check:
                message = "У вас вже є активне бронювання."

            else:
                message = "На жаль, вільних столиків цього типу немає."

        return render_template(
            "reserved.html",
            csrf_token=session["csrf_token"],
            message=message
        )

    return render_template(
        "reserved.html",
        csrf_token=session["csrf_token"]
    )


@app.route('/reservations_check', methods=['GET', 'POST'])
@login_required
def reservations_check():
    if current_user.nickname != 'Admin':
        return redirect(url_for('home'))

    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        reserv_id = request.form["reserv_id"]

        with Session() as cursor:
            reservation = cursor.query(Reservation).filter_by(id=reserv_id).first()

            if reservation:
                cursor.delete(reservation)
                cursor.commit()

        return redirect(url_for("reservations_check"))

    with Session() as cursor:
        all_reservations = (
            cursor.query(Reservation)
            .options(joinedload(Reservation.user))
            .all()
        )

    return render_template(
        "reservations_check.html",
        all_reservations=all_reservations,
        csrf_token=session["csrf_token"]
    )


@app.route("/edit_reservation", methods=["GET", "POST"])
@login_required
def edit_reservation():
    with Session() as cursor:
        reservation = cursor.query(Reservation).filter_by(
            user_id=current_user.id
        ).first()

        if reservation is None:
            flash("У вас немає активного бронювання.")
            return redirect(url_for("reserved"))

        if request.method == "POST":
            if request.form.get("csrf_token") != session["csrf_token"]:
                return "Запит заблоковано!", 403

            new_table = request.form["table_type"]
            new_time = datetime.fromisoformat(request.form["time"])

            reserved_count = cursor.query(Reservation).filter(
                Reservation.type_table == new_table,
                Reservation.id != reservation.id
            ).count()

            if reserved_count >= TABLE_NUM[new_table]:
                flash("На жаль, столики цього типу вже зайняті.")
            else:
                reservation.type_table = new_table
                reservation.time_start = new_time

                cursor.commit()

                flash("Бронювання успішно оновлено!")

                return redirect(url_for("reserved"))

    return render_template(
        "edit_reservation.html",
        reservation=reservation,
        csrf_token=session["csrf_token"]
    )


@app.route("/all_users")
@login_required
def all_users():
    if current_user.nickname != "Admin":
        return redirect(url_for("home"))

    with Session() as cursor:
        users = cursor.query(Users).all()

    return render_template(
        "all_users.html",
        users=users
    )


@app.route("/menu_check", methods=["GET", "POST"])
@login_required
def menu_check():
    if current_user.nickname != "Admin":
        return redirect(url_for("home"))

    if request.method == "POST":
        if request.form.get("csrf_token") != session["csrf_token"]:
            return "Запит заблоковано!", 403

        position_id = request.form["position_id"]
        action = request.form["action"]

        with Session() as cursor:
            position = cursor.query(Menu).filter_by(id=position_id).first()

            if position:
                if action == "toggle":
                    position.active = not position.active

                elif action == "delete":
                    cursor.delete(position)

                cursor.commit()

        return redirect(url_for("menu_check"))

    with Session() as cursor:
        all_positions = cursor.query(Menu).all()

    return render_template(
        "menu_check.html",
        all_positions=all_positions,
        csrf_token=session["csrf_token"]
    )


if __name__ == "__main__":
    app.run(debug=True)