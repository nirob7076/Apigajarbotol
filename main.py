from fastapi import FastAPI, Request, BackgroundTasks
import requests
import os
import time
import re
import html

app = FastAPI()

BOT_TOKEN = os.environ.get("BOT_TOKEN")
TG_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
AI_API = "https://ai-hyper.vercel.app/api"

def remove_references(text: str) -> str:
    text = re.sub(r"\[\d+\]", "", text)
    text = re.sub(r"\.\d+", "", text)
    return text.strip()

def markdown_to_html(text: str) -> str:
    code_blocks = []
    
    def extract(match):
        placeholder = f"__CODEBLOCK_{len(code_blocks)}__"
        code_blocks.append(match.group(1))
        return placeholder

    text = re.sub(r"```(?:\w+)?\s*([\s\S]*?)```", extract, text)
    text = re.sub(r"`([^`]*)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"__(.*?)__", r"<b>\1</b>", text)
    text = re.sub(r"~~(.*?)~~", r"<s>\1</s>", text)
    text = re.sub(r"^###\s*(.*)$", r"<b>\1</b>", text, flags=re.MULTILINE)

    for i, code in enumerate(code_blocks):
        safe_code = html.escape(code)
        html_block = f"<pre><code>{safe_code}</code></pre>"
        text = text.replace(f"__CODEBLOCK_{i}__", html_block)
        text = text.replace(f"CODEBLOCK_{i}", html_block)

    return text

def clean_and_convert(text: str) -> str:
    text = remove_references(text)
    text = markdown_to_html(text)
    return text

def send_message(chat_id, text, reply_markup=None):
    payload = {
        "chat_id": chat_id,
        "parse_mode": "HTML",
        "text": text,
        "disable_web_page_preview": True
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    
    requests.post(f"{TG_API}/sendMessage", json=payload)

def process_chat(chat_id: int, text: str, message_id: int, user_info: dict):
    name = html.escape(user_info.get("first_name", "User"))
    username = user_info.get("username", "Unknown")
    
    if text == "/start":
        welcome_msg = f"""
<b>👋 Welcome to SkyGen AI Professional</b>
━━━━━━━━━━━━━━━━━━━━━━
🤖 <b>Advanced AI Assistant</b>
<i>Powered by Hyper Intelligence</i>

👤 <b>User:</b> {name}
🆔 <b>ID:</b> <code>{chat_id}</code>

🚀 <b>Features:</b>
• ⚡ Fast Response
• 📝 Clean Code Generation
• 🛡️ Secure & Reliable

👇 <b>Tap below to explore:</b>
"""
        buttons = {
            "inline_keyboard": [[
                {"text": "👨‍💻 Developer", "url": "https://t.me/BD_Prime_Minister"},
                {"text": "📢 Updates", "url": "https://t.me/Hyper_10_Squad"}
            ]]
        }
        send_message(chat_id, welcome_msg, buttons)
        return

    if text == "/about":
        about_msg = """
<b>ℹ️ About SkyGen AI</b>
━━━━━━━━━━━━━━━━━━━━━━
🛠 <b>Developer:</b> <a href="https://t.me/BD_Prime_Minister">@BD_Prime_Minister</a>
📡 <b>Channel:</b> <a href="https://t.me/Hyper_10_Squad">Hyper Squad</a>
⚙️ <b>Version:</b> <code>2.5.0 (Stable)</code>

🧩 <b>Technology:</b>
• FastAPI (Python)
• Hyper AI API
• Telegram Bot API

<i>Made with ❤️ in Bangladesh.</i>
"""
        send_message(chat_id, about_msg)
        return

    if text == "/help":
        help_msg = """
<b>🆘 SkyGen Help Center</b>
━━━━━━━━━━━━━━━━━━━━━━
<b>How to use?</b>
Simply send any question or coding request to the bot.

<b>📌 Available Commands:</b>
• /start - Restart the bot
• /help - Usage instructions
• /about - Developer info

<b>💡 Example Queries:</b>
• <code>Write a Python calculator code</code>
• <code>Explain Quantum Physics</code>
• <code>How to make biryani?</code>

<i>We ensure clean formatting for all code blocks!</i>
"""
        send_message(chat_id, help_msg)
        return

    thinking = requests.post(
        f"{TG_API}/sendMessage",
        json={
            "chat_id": chat_id,
            "parse_mode": "HTML",
            "reply_to_message_id": message_id,
            "text": "🔮 <i>Thinking...</i>"
        }
    ).json()

    if not thinking.get("ok"):
        return

    thinking_id = thinking["result"]["message_id"]
    ai_res = None
    start_time = time.time()
    last_action = 0

    while True:
        now = time.time()
        if now - last_action >= 4:
            requests.post(
                f"{TG_API}/sendChatAction",
                json={"chat_id": chat_id, "action": "typing"}
            )
            last_action = now

        try:
            ai_res = requests.post(
                AI_API,
                json={"q": text},
                timeout=20
            ).json()
            if ai_res.get("ok"):
                break
        except Exception:
            pass

        if now - start_time > 30:
            break
        time.sleep(2)

    if not ai_res or not ai_res.get("ok"):
        final_text = "❌ <b>Error:</b> Server is busy or unreachable. Please try again later."
    else:
        raw_answer = ai_res.get("results", {}).get("answer", "")
        final_text = clean_and_convert(raw_answer)

    if len(final_text) > 4090:
        final_text = final_text[:4090] + "\n\n<b>... [Message Truncated]</b>"

    edit_req = requests.post(
        f"{TG_API}/editMessageText",
        json={
            "chat_id": chat_id,
            "message_id": thinking_id,
            "parse_mode": "HTML",
            "text": final_text
        }
    )
    
    response_json = edit_req.json()
    
    if not response_json.get("ok"):
        error_desc = response_json.get("description", "Unknown Error")
        requests.post(
            f"{TG_API}/editMessageText",
            json={
                "chat_id": chat_id,
                "message_id": thinking_id,
                "parse_mode": "HTML",
                "text": f"⚠️ <b>Telegram API Error:</b>\n<code>{html.escape(error_desc)}</code>"
            }
        )

@app.get("/")
def home():
    return {"status": "Active", "bot": "SkyGen Pro"}

@app.post("/webhook")
async def telegram_webhook(req: Request, background_tasks: BackgroundTasks):
    data = await req.json()
    
    if "message" in data:
        msg = data["message"]
        chat_id = msg["chat"]["id"]
        text = msg.get("text", "").strip()
        message_id = msg.get("message_id")
        user = msg.get("from", {})

        if text:
            background_tasks.add_task(process_chat, chat_id, text, message_id, user)

    return {"ok": True}
