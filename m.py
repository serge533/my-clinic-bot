import telebot
from telebot import types
import csv

# --- الإعدادات النهائية الجاهزة ---
TOKEN = '8721559093:AAH6Cd16-h3MXDt5pIwVpRyt8Zcg12RTS8A'
bot = telebot.TeleBot(TOKEN)

# قائمة المسموح لهم (أنت والـ 3 الباقيين) - أضف IDs الآخرين بجانب رقمك
ALLOWED_USERS = [7324620909] 

# إنشاء ملف البيانات إذا لم يكن موجوداً
def init_csv():
    try:
        with open('patients.csv', 'x', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['الاسم', 'الجوال', 'العملية', 'تاريخ التنفيذ'])
    except FileExistsError: pass

# تخزين مؤقت للبيانات أثناء الإدخال
user_temp_data = {}

# القائمة الرئيسية للأزرار
def main_menu():
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add('➕ إضافة مريض جديد', '🔍 بحث عن مريض', '📋 السجل الكامل (Excel)')
    return markup

@bot.message_handler(commands=['start'])
def start(message):
    if message.from_user.id not in ALLOWED_USERS:
        bot.reply_to(message, "❌ نعتذر دكتور، هذا البوت خاص بـ د. هيثم ومساعديه فقط.")
        return
    bot.send_message(message.chat.id, "👨‍⚕️ أهلاً بك دكتور هيثم في نظامك الخاص.\nيرجى اختيار أحد الخيارات من الأسفل:", reply_markup=main_menu())

# --- مسار إضافة مريض جديد ---
@bot.message_handler(func=lambda m: m.text == '➕ إضافة مريض جديد')
def add_patient(message):
    msg = bot.send_message(message.chat.id, "👤 يرجى إدخال اسم المريض بالكامل:")
    bot.register_next_step_handler(msg, step_phone)

def step_phone(message):
    user_temp_data[message.chat.id] = {'name': message.text}
    msg = bot.send_message(message.chat.id, "📞 رقم هاتف المريض:")
    bot.register_next_step_handler(msg, step_op)

def step_op(message):
    user_temp_data[message.chat.id]['phone'] = message.text
    msg = bot.send_message(message.chat.id, "💉 ما هو اسم العملية؟")
    bot.register_next_step_handler(msg, step_date)

def step_date(message):
    user_temp_data[message.chat.id]['op'] = message.text
    msg = bot.send_message(message.chat.id, "📅 ما هو تاريخ تنفيذ العملية؟")
    bot.register_next_step_handler(msg, step_confirm)

def step_confirm(message):
    user_temp_data[message.chat.id]['date'] = message.text
    d = user_temp_data[message.chat.id]
    
    # عرض البيانات للمراجعة قبل الحفظ
    text = f"⚙️ **مراجعة البيانات قبل الحفظ:**\n\n" \
           f"👤 **الاسم:** {d['name']}\n" \
           f"📞 **الجوال:** {d['phone']}\n" \
           f"💉 **العملية:** {d['op']}\n" \
           f"📅 **التاريخ:** {d['date']}"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("✅ تأكيد وحفظ في السجل", callback_data="save_now"))
    markup.add(types.InlineKeyboardButton("❌ إلغاء العملية", callback_data="cancel_action"))
    bot.send_message(message.chat.id, text, reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data in ["save_now", "cancel_action"])
def callback_handler(call):
    if call.data == "save_now":
        d = user_temp_data.get(call.message.chat.id)
        if d:
            with open('patients.csv', 'a', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([d['name'], d['phone'], d['op'], d['date']])
            bot.edit_message_text("✅ تم حفظ بيانات المريض بنجاح دكتور هيثم!", call.message.chat.id, call.message.message_id)
            # مسح البيانات المؤقتة بعد الحفظ
            user_temp_data.pop(call.message.chat.id, None)
    else:
        bot.edit_message_text("🚫 تم إلغاء عملية الحفظ.", call.message.chat.id, call.message.message_id)

# --- مسار البحث الأنيق ---
@bot.message_handler(func=lambda m: m.text == '🔍 بحث عن مريض')
def search_start(message):
    msg = bot.send_message(message.chat.id, "🔎 أدخل اسم المريض للبحث عنه:")
    bot.register_next_step_handler(msg, perform_search)

def perform_search(message):
    search_term = message.text.lower()
    found = False
    try:
        with open('patients.csv', 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            next(reader) # تخطي رأس الجدول
            for row in reader:
                if search_term in row[0].lower():
                    found = True
                    response = f"💎 **بيانات المريض المكتشفة:**\n" \
                               f"━━━━━━━━━━━━━━\n" \
                               f"👤 **الاسم:** {row[0]}\n" \
                               f"📞 **الجوال:** {row[1]}\n" \
                               f"💉 **العملية:** {row[2]}\n" \
                               f"📅 **تاريخ التنفيذ:** {row[3]}\n" \
                               f"━━━━━━━━━━━━━━"
                    bot.send_message(message.chat.id, response, parse_mode="Markdown")
        
        if not found:
            bot.send_message(message.chat.id, "❌ لم يتم العثور على مريض بهذا الاسم في السجل.")
    except Exception as e:
        bot.send_message(message.chat.id, "السجل فارغ حالياً.")

# --- تحميل السجل الكامل ---
@bot.message_handler(func=lambda m: m.text == '📋 السجل الكامل (Excel)')
def send_all_file(message):
    try:
        with open('patients.csv', 'rb') as f:
            bot.send_document(message.chat.id, f, caption="إليك ملف السجل الكامل لمرضاك يا دكتور.")
    except:
        bot.send_message(message.chat.id, "لا يوجد بيانات في السجل بعد.")

# تشغيل البوت
init_csv()
print("البوت يعمل الآن يا دكتور هيثم...")
bot.infinity_polling()