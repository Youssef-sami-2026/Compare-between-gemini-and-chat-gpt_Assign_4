from flask import Flask, request, jsonify, render_template
import json
import os
from datetime import datetime

app = Flask(__name__)

DATA_FILE = "bookings.json"


# ----------------------------------
# Helper Functions
# ----------------------------------

def load_bookings():
    if not os.path.exists(DATA_FILE):
        return []

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_bookings(bookings):
    with open(DATA_FILE, "w", encoding="utf-8") as file:
        json.dump(bookings, file, indent=4, ensure_ascii=False)


def appointment_conflict(bookings, doctor, date, time, exclude_id=None):

    for booking in bookings:

        if exclude_id and booking["id"] == exclude_id:
            continue

        if (
            booking["doctor"].lower() == doctor.lower()
            and booking["date"] == date
            and booking["time"] == time
            and booking["status"] == "active"
        ):
            return True

    return False


def is_past_appointment(date_str, time_str):

    appointment_datetime = datetime.strptime(
        f"{date_str} {time_str}",
        "%Y-%m-%d %H:%M"
    )

    return appointment_datetime < datetime.now()


# ----------------------------------
# Frontend Page
# ----------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# ----------------------------------
# Create Appointment
# ----------------------------------

@app.route("/bookings", methods=["POST"])
def create_booking():

    data = request.get_json()

    patient = data.get("patient")
    doctor = data.get("doctor")
    date = data.get("date")
    time = data.get("time")

    if not all([patient, doctor, date, time]):
        return jsonify({
            "success": False,
            "message": "جميع الحقول مطلوبة"
        }), 400
    # منع الحجز في الماضي

    if is_past_appointment(date, time):
        return jsonify({
        "success": False,
        "message": "لا يمكن حجز موعد في وقت أو تاريخ سابق"
        }), 400

    bookings = load_bookings()

    if appointment_conflict(bookings, doctor, date, time):
        return jsonify({
            "success": False,
            "message": "هذا الموعد محجوز مسبقاً للطبيب"
        }), 409

    new_booking = {
        "id": len(bookings) + 1,
        "patient": patient,
        "doctor": doctor,
        "date": date,
        "time": time,
        "status": "active",
        "created_at": datetime.now().isoformat()
    }

    bookings.append(new_booking)
    save_bookings(bookings)

    return jsonify({
        "success": True,
        "message": "تم الحجز بنجاح",
        "appointment": new_booking
    }), 201


# ----------------------------------
# Get Appointments
# ----------------------------------

@app.route("/appointments", methods=["GET"])
def get_appointments():

    doctor = request.args.get("doctor")
    date = request.args.get("date")

    bookings = load_bookings()

    results = bookings

    if doctor:
        results = [
            b for b in results
            if b["doctor"].lower() == doctor.lower()
        ]

    if date:
        results = [
            b for b in results
            if b["date"] == date
        ]

    return jsonify(results)


# ----------------------------------
# Cancel / Update Appointment
# ----------------------------------

@app.route("/appointments/<int:appointment_id>/cancel",
           methods=["PUT"])
def update_or_cancel(appointment_id):

    data = request.get_json()

    action = data.get("action")

    bookings = load_bookings()

    appointment = next(
        (b for b in bookings if b["id"] == appointment_id),
        None
    )

    if not appointment:
        return jsonify({
            "success": False,
            "message": "الموعد غير موجود"
        }), 404

    # Cancel

    if action == "cancel":

        appointment["status"] = "cancelled"

        save_bookings(bookings)

        return jsonify({
            "success": True,
            "message": "تم إلغاء الموعد"
        })

    # Update

    elif action == "update":

        new_date = data.get("date")
        new_time = data.get("time")

        if not new_date or not new_time:
            return jsonify({
                "success": False,
                "message": "التاريخ والوقت مطلوبان"
            }), 400
        if is_past_appointment(new_date, new_time):
            return jsonify({
                "success": False,
                "message": "لا يمكن نقل الموعد إلى وقت سابق"
            }), 400
        if appointment_conflict(
            bookings,
            appointment["doctor"],
            new_date,
            new_time,
            appointment_id
        ):
            return jsonify({
                "success": False,
                "message": "الموعد الجديد متضارب"
            }), 409

        appointment["date"] = new_date
        appointment["time"] = new_time

        save_bookings(bookings)

        return jsonify({
            "success": True,
            "message": "تم تعديل الموعد"
        })

    return jsonify({
        "success": False,
        "message": "عملية غير صحيحة"
    }), 400


if __name__ == "__main__":
    app.run(debug=True)