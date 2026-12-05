from flask import Flask, render_template, request, redirect, url_for
from database import init_db, get_db_connection
from datetime import date, timedelta
from contextlib import closing
from ai_module import analyze_fault
import sqlite3
import math

app = Flask(__name__)

init_db()


# Мерзімдер мен хабарламаларды жаңарту

def update_statuses(conn):

    today = date.today().isoformat()
    upcoming = (date.today() + timedelta(days=7)).isoformat()

    conn.execute("""
        UPDATE maintenance
        SET status = 'Мерзімі өткен'
        WHERE planned_date < ?
        AND status = 'Жоспарланған'
    """, (today,))

    items = conn.execute("""
        SELECT m.*, v.mileage
        FROM maintenance m
        JOIN vehicles v ON m.vehicle_id = v.id
        WHERE m.status != 'Орындалған'
    """).fetchall()

    for item in items:

        messages = []

        if item["planned_date"] < today:
            messages.append("Қызмет көрсету мерзімі өтті")

        elif item["planned_date"] <= upcoming:
            messages.append("Қызмет көрсету мерзімі жақындады")

        if (
            item["planned_mileage"] is not None
            and item["mileage"] >= item["planned_mileage"]
        ):
            messages.append("Жоспарланған жүріс шегіне жетті")

        for message in messages:

            text = (
                f"ТҚК №{item['id']}: "
                f"{item['service_type']} — {message}"
            )

            exists = conn.execute("""
                SELECT id FROM notifications
                WHERE vehicle_id = ? AND message = ?
            """, (item["vehicle_id"], text)).fetchone()

            if not exists:

                conn.execute("""
                    INSERT INTO notifications
                    (vehicle_id, message, notification_date)
                    VALUES (?, ?, ?)
                """, (item["vehicle_id"], text, today))

    conn.commit()


# 1. Басқару панелі

@app.route("/")
def dashboard():

    with closing(get_db_connection()) as conn:

        update_statuses(conn)

        total_vehicles = conn.execute(
            "SELECT COUNT(*) FROM vehicles"
        ).fetchone()[0]

        planned_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Жоспарланған'
        """).fetchone()[0]

        completed_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Орындалған'
        """).fetchone()[0]

        overdue_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Мерзімі өткен'
        """).fetchone()[0]

        upcoming = conn.execute("""
            SELECT m.*, v.brand, v.model
            FROM maintenance m
            JOIN vehicles v ON m.vehicle_id = v.id
            WHERE m.status = 'Жоспарланған'
            ORDER BY m.planned_date
            LIMIT 5
        """).fetchall()

    return render_template(
        "index.html",
        total_vehicles=total_vehicles,
        planned_count=planned_count,
        completed_count=completed_count,
        overdue_count=overdue_count,
        upcoming=upcoming
    )


# 2. Автокөліктерді басқару

@app.route("/vehicles", methods=["GET", "POST"])
def vehicles():

    with closing(get_db_connection()) as conn:

        if request.method == "POST":

            try:

                brand = request.form["brand"].strip()
                model = request.form["model"].strip()
                year = int(request.form["year"])

                plate_number = request.form[
                    "plate_number"
                ].strip().upper()

                mileage = int(request.form["mileage"])
                owner = request.form["owner"].strip()

                if not all([
                    brand, model, plate_number, owner
                ]):
                    raise ValueError()

                if mileage < 0 or not 1900 <= year <= date.today().year + 1:
                    raise ValueError()

                conn.execute("""
                    INSERT INTO vehicles
                    (brand, model, year, plate_number,
                     mileage, owner)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    brand,
                    model,
                    year,
                    plate_number,
                    mileage,
                    owner
                ))

                conn.commit()

            except sqlite3.IntegrityError:

                return "Бұл мемлекеттік нөмір тіркелген!", 400

            except (ValueError, KeyError):

                return "Мәліметтерді дұрыс енгізіңіз!", 400

            return redirect(url_for("vehicles"))

        vehicle_list = conn.execute("""
            SELECT * FROM vehicles
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "vehicles.html",
        vehicles=vehicle_list
    )


# 3. Техникалық қызмет көрсету жоспары

@app.route("/maintenance", methods=["GET", "POST"])
def maintenance():

    with closing(get_db_connection()) as conn:

        if request.method == "POST":

            try:

                vehicle_id = int(request.form["vehicle_id"])

                service_type = request.form[
                    "service_type"
                ].strip()

                planned_date = date.fromisoformat(
                    request.form["planned_date"]
                ).isoformat()

                mileage_value = request.form.get(
                    "planned_mileage", ""
                )

                planned_mileage = (
                    int(mileage_value)
                    if mileage_value else None
                )

                cost = float(
                    request.form.get("cost") or 0
                )

                description = request.form.get(
                    "description", ""
                ).strip()

                if (
                    not service_type
                    or not math.isfinite(cost)
                    or cost < 0
                    or (
                        planned_mileage is not None
                        and planned_mileage < 0
                    )
                ):
                    raise ValueError()

                cursor = conn.execute("""
                    INSERT INTO maintenance
                    (vehicle_id, service_type,
                     planned_date, planned_mileage,
                     cost, description, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'Жоспарланған')
                """, (
                    vehicle_id,
                    service_type,
                    planned_date,
                    planned_mileage,
                    cost,
                    description
                ))

                conn.execute("""
                    INSERT INTO notifications
                    (vehicle_id, message, notification_date)
                    VALUES (?, ?, ?)
                """, (
                    vehicle_id,
                    f"ТҚК №{cursor.lastrowid}: {service_type} жоспарланды",
                    date.today().isoformat()
                ))

                conn.commit()

            except (
                ValueError,
                KeyError,
                sqlite3.IntegrityError
            ):

                return "Қызмет мәліметтерін тексеріңіз!", 400

            return redirect(url_for("maintenance"))

        update_statuses(conn)

        vehicle_list = conn.execute("""
            SELECT * FROM vehicles
            ORDER BY brand
        """).fetchall()

        maintenance_list = conn.execute("""
            SELECT m.*, v.brand, v.model
            FROM maintenance m
            JOIN vehicles v ON m.vehicle_id = v.id
            ORDER BY m.planned_date
        """).fetchall()

    return render_template(
        "maintenance.html",
        vehicles=vehicle_list,
        maintenance_list=maintenance_list
    )


# 4. Қызметті орындалған деп белгілеу

@app.route(
    "/maintenance/complete/<int:item_id>",
    methods=["POST"]
)
def complete_maintenance(item_id):

    with closing(get_db_connection()) as conn:

        conn.execute("""
            UPDATE maintenance
            SET status = 'Орындалған'
            WHERE id = ?
        """, (item_id,))

        conn.commit()

    return redirect(url_for("maintenance"))


# 5. Жөндеу тарихы

@app.route("/history", methods=["GET", "POST"])
def history():

    with closing(get_db_connection()) as conn:

        if request.method == "POST":

            try:

                vehicle_id = int(request.form["vehicle_id"])

                repair_type = request.form[
                    "repair_type"
                ].strip()

                repair_date = date.fromisoformat(
                    request.form["repair_date"]
                ).isoformat()

                mileage = int(request.form["mileage"])

                cost = float(request.form["cost"])

                description = request.form.get(
                    "description", ""
                ).strip()

                if (
                    mileage < 0
                    or cost < 0
                    or not math.isfinite(cost)
                    or not repair_type
                ):
                    raise ValueError()

                conn.execute("""
                    INSERT INTO repair_history
                    (vehicle_id, repair_type, repair_date,
                     mileage, cost, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    vehicle_id,
                    repair_type,
                    repair_date,
                    mileage,
                    cost,
                    description
                ))

                conn.execute("""
                    UPDATE vehicles
                    SET mileage = MAX(mileage, ?)
                    WHERE id = ?
                """, (mileage, vehicle_id))

                conn.commit()

            except (
                ValueError,
                KeyError,
                sqlite3.IntegrityError
            ):

                return "Жөндеу мәліметтерін тексеріңіз!", 400

            return redirect(url_for("history"))

        vehicle_list = conn.execute("""
            SELECT * FROM vehicles
            ORDER BY brand
        """).fetchall()

        repair_list = conn.execute("""
            SELECT r.*, v.brand, v.model
            FROM repair_history r
            JOIN vehicles v ON r.vehicle_id = v.id
            ORDER BY r.repair_date DESC
        """).fetchall()

    return render_template(
        "history.html",
        vehicles=vehicle_list,
        repair_list=repair_list
    )


# 6. Хабарламалар орталығы

@app.route("/notifications")
def notifications():

    with closing(get_db_connection()) as conn:

        update_statuses(conn)

        notification_list = conn.execute("""
            SELECT n.*, v.brand, v.model
            FROM notifications n
            JOIN vehicles v ON n.vehicle_id = v.id
            ORDER BY n.id DESC
        """).fetchall()

        total_notifications = len(notification_list)

        unread_count = sum(
            1 for item in notification_list
            if not item["is_read"]
        )

        read_count = total_notifications - unread_count

    return render_template(
        "notifications.html",
        notifications=notification_list,
        total_notifications=total_notifications,
        unread_count=unread_count,
        read_count=read_count
    )


# 7. Хабарламаны оқылған деп белгілеу

@app.route(
    "/notifications/read/<int:item_id>",
    methods=["POST"]
)
def read_notification(item_id):

    with closing(get_db_connection()) as conn:

        conn.execute("""
            UPDATE notifications
            SET is_read = 1
            WHERE id = ?
        """, (item_id,))

        conn.commit()

    return redirect(url_for("notifications"))


# 8. Статистикалық есептер

@app.route("/reports")
def reports():

    with closing(get_db_connection()) as conn:

        update_statuses(conn)

        total_cost = conn.execute("""
            SELECT COALESCE(SUM(cost), 0)
            FROM repair_history
        """).fetchone()[0]

        repair_count = conn.execute("""
            SELECT COUNT(*) FROM repair_history
        """).fetchone()[0]

        average_cost = (
            round(total_cost / repair_count, 2)
            if repair_count else 0
        )

        planned_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Жоспарланған'
        """).fetchone()[0]

        completed_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Орындалған'
        """).fetchone()[0]

        overdue_count = conn.execute("""
            SELECT COUNT(*) FROM maintenance
            WHERE status = 'Мерзімі өткен'
        """).fetchone()[0]

        total_maintenance = (
            planned_count +
            completed_count +
            overdue_count
        )

        completion_rate = (
            round(
                completed_count / total_maintenance * 100,
                1
            )
            if total_maintenance else 0
        )

        cost_report = conn.execute("""
            SELECT
                v.id,
                v.brand,
                v.model,
                v.plate_number,
                COUNT(r.id) AS repair_count,
                COALESCE(SUM(r.cost), 0) AS total_cost
            FROM vehicles v
            LEFT JOIN repair_history r
                ON v.id = r.vehicle_id
            GROUP BY
                v.id,
                v.brand,
                v.model,
                v.plate_number
            ORDER BY total_cost DESC
        """).fetchall()

        vehicle_labels = [
            f"{item['brand']} {item['model']} ({item['plate_number']})"
            for item in cost_report
        ]

        vehicle_costs = [
            item["total_cost"]
            for item in cost_report
        ]

    return render_template(
        "reports.html",
        total_cost=round(total_cost, 2),
        repair_count=repair_count,
        average_cost=average_cost,
        completion_rate=completion_rate,
        planned_count=planned_count,
        completed_count=completed_count,
        overdue_count=overdue_count,
        cost_report=cost_report,
        vehicle_labels=vehicle_labels,
        vehicle_costs=vehicle_costs
    )


# 9. Жасанды интеллект көмекшісі

@app.route("/ai", methods=["GET", "POST"])
def ai_assistant():

    if request.method == "POST":

        vehicle = request.form.get(
            "vehicle", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        if not vehicle or not description:

            return render_template(
                "ai.html",
                vehicle=vehicle,
                description=description,
                error="Барлық мәліметтерді енгізіңіз!"
            )

        if len(vehicle) > 200 or len(description) > 3000:

            return render_template(
                "ai.html",
                vehicle=vehicle,
                description=description,
                error="Енгізілген мәтін тым ұзын."
            )

        result, error = analyze_fault(
            vehicle,
            description
        )

        return render_template(
            "ai.html",
            vehicle=vehicle,
            description=description,
            result=result,
            error=error
        )

    return render_template("ai.html")


# 10. Бағдарламаны іске қосу

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
