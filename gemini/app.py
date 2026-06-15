from flask import Flask, render_template, request, jsonify
import json
import os
import uuid
from datetime import datetime

app = Flask(__name__)

DATA_FILE = 'appointments.json'

def load_appointments():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def save_appointments(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# دالة مساعدة لتحويل التاريخ والنص المختار من القائمة إلى كائن datetime
def parse_datetime(date_str, time_str):
    # تحويل الوقت من تنسيق الواجهة العربي "09:00 ص" أو "01:00 م" إلى تنسيق قياسي 24 ساعة
    time_clean = time_str.replace('ص', 'AM').replace('م', 'PM').strip()
    try:
        return datetime.strptime(f"{date_str} {time_clean}", "%Y-%m-%d %I:%M %p")
    except ValueError:
        return None

# دالة التحقق الذكية (تشمل الآن منع الحجز في الماضي + منع التضارب)
def validate_and_check_conflict(doctor, date, time, exclude_id=None):
    input_dt = parse_datetime(date, time)
    
    if not input_dt:
        return "تنسيق الوقت أو التاريخ غير صحيح!"

    # 1. التحقق من أن الموعد ليس في الماضي
    if input_dt < datetime.now():
        return "لا يمكن حجز أو تعديل موعد في تاريخ ووقت قد مضى!"

    # 2. التحقق من تضارب المواعيد مع نفس الطبيب
    appointments = load_appointments()
    for appt in appointments:
        if exclude_id and appt['id'] == exclude_id:
            continue
        if appt['doctor'] == doctor and appt['date'] == date and appt['time'] == time:
            return f"عذراً، الطبيب {doctor} غير متاح في هذا الوقت والتاريخ."
            
    return None # لا توجد أخطاء، الموعد متاح وصحيح

@app.route('/')
def home():
    return render_template('index.html')

# 1. إنشاء حجز جديد (POST /bookings)
@app.route('/bookings', methods=['POST'])
def create_booking():
    data = request.get_json()
    
    patient = data.get('patient', '').strip()
    doctor = data.get('doctor', '').strip()
    date = data.get('date', '').strip()
    time = data.get('time', '').strip()

    if not all([patient, doctor, date, time]):
        return jsonify({'error': 'جميع الحقول مطلوبة!'}), 400

    # فحص الماضي والتضارب معاً
    error_message = validate_and_check_conflict(doctor, date, time)
    if error_message:
        return jsonify({'error': error_message}), 409

    appointments = load_appointments()
    new_appointment = {
        'id': str(uuid.uuid4())[:8],
        'patient': patient,
        'doctor': doctor,
        'date': date,
        'time': time
    }
    
    appointments.append(new_appointment)
    save_appointments(appointments)
    
    return jsonify({'message': 'تم حجز الموعد بنجاح!', 'appointment': new_appointment}), 201

# 2. عرض المواعيد مع الفلترة (GET /appointments)
@app.route('/appointments', methods=['GET'])
def get_appointments():
    appointments = load_appointments()
    doctor_filter = request.args.get('doctor', '').strip()
    date_filter = request.args.get('date', '').strip()

    filtered_appointments = appointments

    if doctor_filter:
        filtered_appointments = [a for a in filtered_appointments if doctor_filter.lower() in a['doctor'].lower()]
    if date_filter:
        filtered_appointments = [a for a in filtered_appointments if a['date'] == date_filter]

    return jsonify(filtered_appointments), 200

# 3. تعديل أو إلغاء الحجز (PUT /appointments/<id>/cancel)
@app.route('/appointments/<id>/cancel', methods=['PUT'])
def update_or_cancel_appointment(id):
    appointments = load_appointments()
    appt_index = next((index for (index, d) in enumerate(appointments) if d["id"] == id), None)

    if appt_index is None:
        return jsonify({'error': 'الموعد غير موجود!'}), 404

    data = request.get_json()
    action = data.get('action', 'cancel')

    if action == 'cancel':
        appointments.pop(appt_index)
        save_appointments(appointments)
        return jsonify({'message': 'تم إلغاء الموعد بنجاح!'}), 200

    elif action == 'update':
        new_date = data.get('date', '').strip()
        new_time = data.get('time', '').strip()
        
        if not new_date or not new_time:
            return jsonify({'error': 'يجب تحديد التاريخ والوقت الجديدين للتعديل!'}), 400

        doctor = appointments[appt_index]['doctor']
        
        # فحص الماضي والتضارب للموعد الجديد أثناء التعديل
        error_message = validate_and_check_conflict(doctor, new_date, new_time, exclude_id=id)
        if error_message:
            return jsonify({'error': error_message}), 409

        appointments[appt_index]['date'] = new_date
        appointments[appt_index]['time'] = new_time
        save_appointments(appointments)
        
        return jsonify({'message': 'تم تحديث الموعد بنجاح!', 'appointment': appointments[appt_index]}), 200

    return jsonify({'error': 'إجراء غير معروف!'}), 400

if __name__ == '__main__':
    app.run(debug=True)