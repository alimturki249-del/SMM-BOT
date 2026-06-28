import telebot
from telebot.types import Message, CallbackQuery
from config import ADMIN_ID
from database import (
    add_user, get_setting, set_setting, get_all_plans, get_plan_by_id,
    get_plan_media, set_plan_media, clear_plan_media
)
from utils import (
    home_keyboard, plans_keyboard, payment_confirm_keyboard, PLAN_ICONS
)
from qr_generator import generate_upi_qr


def register_user_handlers(bot: telebot.TeleBot):

    # ──────────────────────────────────────────
    # /start — pehle videos, phir welcome msg
    # ──────────────────────────────────────────
    @bot.message_handler(commands=["start"])
    def cmd_start(msg: Message):
        user = msg.from_user
        add_user(user.id, user.username, user.full_name)

        # Send media first
        media_raw = get_setting("media_urls") or ""
        if media_raw.strip():
            urls = [u.strip() for u in media_raw.split(",") if u.strip()]
            for url in urls[:5]:
                try:
                    if url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                        bot.send_photo(msg.chat.id, url)
                    else:
                        bot.send_video(msg.chat.id, url)
                except Exception:
                    pass

        # Welcome message
        bot.send_chat_action(msg.chat.id, "typing")
        welcome = get_setting("welcome_msg") or (
            "🌟 <b>Welcome to Premium Subscription Bot!</b>\n\n"
            "Get exclusive access to our premium channels.\n"
            "Choose a plan and enjoy unlimited content. 🎯"
        )
        bot.send_message(
            msg.chat.id, welcome,
            parse_mode="HTML",
            reply_markup=home_keyboard()
        )

    # ──────────────────────────────────────────
    # Admin: /addmedia <url1,url2>  (start pe)
    # ──────────────────────────────────────────
    @bot.message_handler(commands=["addmedia"])
    def cmd_addmedia(msg: Message):
        if msg.from_user.id != ADMIN_ID:
            return
        parts = msg.text.split(maxsplit=1)
        if len(parts) < 2:
            return bot.send_message(msg.chat.id,
                "Usage:\n/addmedia url1,url2,url3\n\n"
                "Example:\n/addmedia https://example.com/v1.mp4,https://example.com/v2.mp4"
            )
        set_setting("media_urls", parts[1].strip())
        count = len([u for u in parts[1].split(",") if u.strip()])
        bot.send_message(msg.chat.id, f"✅ {count} media URL(s) saved!\nShown on /start.")

    # ──────────────────────────────────────────
    # Admin: /setplanmedia <plan_id> <url>
    # ──────────────────────────────────────────
    @bot.message_handler(commands=["setplanmedia"])
    def cmd_setplanmedia(msg: Message):
        if msg.from_user.id != ADMIN_ID:
            return
        parts = msg.text.split(maxsplit=2)
        if len(parts) < 3:
            return bot.send_message(msg.chat.id,
                "Usage:\n/setplanmedia <plan_id> <video_url>\n\n"
                "Example:\n/setplanmedia 1 https://example.com/video.mp4\n\n"
                "Use /listplans to see plan IDs."
            )
        try:
            pid = int(parts[1])
        except:
            return bot.send_message(msg.chat.id, "Plan ID must be a number!")
        url = parts[2].strip()
        plan = get_plan_by_id(pid)
        if not plan:
            return bot.send_message(msg.chat.id, f"Plan {pid} not found!")
        set_plan_media(pid, url)
        bot.send_message(msg.chat.id,
            f"✅ Media set for plan: <b>{plan['name']}</b>\n\n"
            f"URL: {url}\n\n"
            f"Video will show when user clicks this plan!",
            parse_mode="HTML"
        )

    # ──────────────────────────────────────────
    # Admin: /clearplanmedia <plan_id>
    # ──────────────────────────────────────────
    @bot.message_handler(commands=["clearplanmedia"])
    def cmd_clearplanmedia(msg: Message):
        if msg.from_user.id != ADMIN_ID:
            return
        parts = msg.text.split()
        if len(parts) < 2:
            return bot.send_message(msg.chat.id, "Usage: /clearplanmedia <plan_id>")
        pid = int(parts[1])
        clear_plan_media(pid)
        bot.send_message(msg.chat.id, f"✅ Media cleared for plan {pid}!")

    # ──────────────────────────────────────────
    # Admin: /listmedia
    # ──────────────────────────────────────────
    @bot.message_handler(commands=["listmedia"])
    def cmd_listmedia(msg: Message):
        if msg.from_user.id != ADMIN_ID:
            return
        media_raw = get_setting("media_urls") or ""
        plans = get_all_plans()
        text = "📹 <b>Start Media:</b>\n"
        if media_raw.strip():
            for i, u in enumerate([u.strip() for u in media_raw.split(",") if u.strip()], 1):
                text += f"{i}. {u}\n"
        else:
            text += "None\n"
        text += "\n📹 <b>Plan Media:</b>\n"
        found = False
        for p in plans:
            m = get_plan_media(p["id"])
            if m:
                text += f"Plan {p['id']} ({p['name']}): {m}\n"
                found = True
        if not found:
            text += "None\n"
        bot.send_message(msg.chat.id, text, parse_mode="HTML")

    # ──────────────────────────────────────────
    # Buy Subscription button
    # ──────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "buy_subscription")
    def cb_buy_subscription(call: CallbackQuery):
        bot.answer_callback_query(call.id)
        bot.send_chat_action(call.message.chat.id, "typing")
        markup, plans = plans_keyboard()
        if not plans:
            bot.send_message(
                call.message.chat.id,
                "😔 <b>No plans available right now.</b>",
                parse_mode="HTML", reply_markup=home_keyboard()
            )
            return
        bot.send_message(
            call.message.chat.id,
            "💎 <b>Choose Your Subscription Plan</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━\n"
            "Select a plan to view details:",
            parse_mode="HTML", reply_markup=markup
        )

    # ──────────────────────────────────────────
    # Support button
    # ──────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data == "support")
    def cb_support(call: CallbackQuery):
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            "📞 <b>Support</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
            "For any assistance, contact our admin.\n\n"
            "⏰ Response time: Usually within a few hours.",
            parse_mode="HTML", reply_markup=home_keyboard()
        )

    # ──────────────────────────────────────────
    # Plan selected → pehle video, phir QR
    # ──────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("plan_"))
    def cb_plan_selected(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        plan_id = int(call.data.split("_")[1])
        plan = get_plan_by_id(plan_id)
        if not plan:
            bot.send_message(call.message.chat.id, "⚠️ Plan not found.")
            return

        # Send plan media first if set
        media_url = get_plan_media(plan_id)
        if media_url:
            bot.send_chat_action(call.message.chat.id, "upload_video")
            try:
                if media_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    bot.send_photo(call.message.chat.id, media_url)
                else:
                    bot.send_video(call.message.chat.id, media_url)
            except Exception:
                pass

        # Now send QR
        bot.send_chat_action(call.message.chat.id, "upload_photo")
        upi_id = get_setting("upi_id")
        if not upi_id:
            bot.send_message(
                call.message.chat.id,
                "⚠️ <b>Payment not configured yet.</b>\nContact support.",
                parse_mode="HTML"
            )
            return

        merchant_name = get_setting("merchant_name") or "Premium Bot"
        qr_buf = generate_upi_qr(
            upi_id=upi_id,
            amount=float(plan["price"]),
            name=merchant_name,
            note=f"{plan['name']} Subscription"
        )

        channels     = plan["channel_links"].split(",")
        channel_count = len(channels)

        caption = (
            f"💳 <b>Payment Details</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"📌 <b>Plan:</b> {plan['name']}\n"
            f"💰 <b>Amount:</b> ₹{plan['price']:.0f}\n"
            f"📅 <b>Validity:</b> {plan['validity_days']} Days\n"
            f"📡 <b>Channels:</b> {channel_count} included\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"🏦 <b>UPI ID:</b> <code>{upi_id}</code>\n\n"
            f"📱 Scan QR or use UPI ID to pay <b>₹{plan['price']:.0f}</b>\n\n"
            f"⚠️ <i>Do not modify the amount.</i>"
        )

        bot.send_photo(
            call.message.chat.id,
            photo=qr_buf,
            caption=caption,
            parse_mode="HTML",
            reply_markup=payment_confirm_keyboard(plan_id)
        )

    # ──────────────────────────────────────────
    # I've Paid button
    # ──────────────────────────────────────────
    @bot.callback_query_handler(func=lambda c: c.data.startswith("paid_"))
    def cb_paid(call: CallbackQuery):
        bot.answer_callback_query(call.id)
        plan_id = int(call.data.split("_")[1])
        plan = get_plan_by_id(plan_id)
        if not plan:
            bot.send_message(call.message.chat.id, "⚠️ Plan not found.")
            return
        bot.send_message(
            call.message.chat.id,
            f"✅ <b>Payment Confirmation</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"Plan: <b>{plan['name']}</b> | ₹{plan['price']:.0f}\n\n"
            f"📋 <b>Step 1:</b> Send your <b>UTR Number</b>\n"
            f"<i>(12-digit transaction reference number)</i>",
            parse_mode="HTML",
            reply_markup=telebot.types.InlineKeyboardMarkup().add(
                telebot.types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_payment")
            )
        )
        from handlers.payments import payment_state
        payment_state[call.from_user.id] = {"step": "utr", "plan_id": plan_id}

    @bot.callback_query_handler(func=lambda c: c.data == "cancel_payment")
    def cb_cancel_payment(call: CallbackQuery):
        from handlers.payments import payment_state
        if call.from_user.id in payment_state:
            del payment_state[call.from_user.id]
        bot.answer_callback_query(call.id, "❌ Payment cancelled.")
        bot.edit_message_text(
            "❌ <b>Payment cancelled.</b>\nYou can restart anytime.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML",
            reply_markup=home_keyboard()
        )
