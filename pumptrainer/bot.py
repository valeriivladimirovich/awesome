#!/usr/bin/env python3
"""PumpTrainer — Telegram-бот, который открывает мини-приложение тренажёра.

Запуск:
    BOT_TOKEN=123456:ABC... WEBAPP_URL=https://<user>.github.io/<repo>/pumptrainer/ python3 bot.py

Без сторонних библиотек: только стандартный Python 3.8+.
При старте бот сам настраивает кнопку меню, описание и список команд.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

TOKEN = os.environ.get("BOT_TOKEN", "").strip()
WEBAPP_URL = os.environ.get("WEBAPP_URL", "").strip()
if not TOKEN or not WEBAPP_URL:
    sys.exit("Задай переменные окружения BOT_TOKEN и WEBAPP_URL.")
if not WEBAPP_URL.startswith("https://"):
    sys.exit("WEBAPP_URL должен начинаться с https:// — Telegram открывает мини-приложения только по HTTPS.")

API = f"https://api.telegram.org/bot{TOKEN}/"

START_TEXT = (
    "⚙️ <b>PumpTrainer</b>\n"
    "Подготовка к экзамену на 5 разряд · АГПЗ\n\n"
    "Вопросы «от начальника производства» по темам:\n"
    "🔵 потоки установки 60/70\n"
    "⚡ пуск и остановка насоса\n"
    "🔥 кавитация и аварии\n"
    "🛡️ торцевые уплотнения, Plan 11+52\n"
    "💥 взрывозащита Exde\n"
    "🏭 колонны — ректификация\n\n"
    "Отвечай своими словами — главное суть. Ошибки сохраняются, их можно прогнать отдельно.\n\n"
    "Жми кнопку ниже 👇"
)

HELP_TEXT = (
    "Команды:\n"
    "/start — открыть тренажёр\n"
    "/help — помощь\n\n"
    "Режимы в приложении:\n"
    "🎯 Экзамен — 5 случайных вопросов\n"
    "📚 Все вопросы — по порядку тем\n"
    "🔁 Работа над ошибками — только то, где ошибся\n\n"
    "Если проверка не засчитала верный по сути ответ — нажми «Я ответил верно»."
)


def call(method, **params):
    data = json.dumps(params).encode()
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        print(f"[{method}] HTTP {e.code}: {body}", file=sys.stderr)
        return {"ok": False}
    except Exception as e:  # сеть, таймаут
        print(f"[{method}] {e}", file=sys.stderr)
        return {"ok": False}


def app_keyboard():
    return {"inline_keyboard": [[{"text": "🚀 Открыть тренажёр", "web_app": {"url": WEBAPP_URL}}]]}


def setup():
    me = call("getMe")
    if not me.get("ok"):
        sys.exit("Токен не подошёл (getMe вернул ошибку). Проверь BOT_TOKEN.")
    print(f"Бот @{me['result']['username']} запущен")
    call("setChatMenuButton", menu_button={"type": "web_app", "text": "Тренажёр", "web_app": {"url": WEBAPP_URL}})
    call("setMyCommands", commands=[
        {"command": "start", "description": "Открыть тренажёр"},
        {"command": "help", "description": "Помощь"},
    ])
    call("setMyShortDescription", short_description="Тренажёр к экзамену машиниста насосов · 5 разряд · АГПЗ")
    call("setMyDescription", description=(
        "⚙️ PumpTrainer — подготовка к экзамену на 5 разряд.\n\n"
        "Насосы, потоки 60/70, торцевые уплотнения, кавитация, взрывозащита, колонны.\n"
        "Нажми «Старт», чтобы начать."
    ))


def handle(msg):
    chat_id = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    cmd = text.split()[0].split("@")[0].lower() if text else ""
    if cmd == "/help":
        call("sendMessage", chat_id=chat_id, text=HELP_TEXT, reply_markup=app_keyboard())
    else:
        call("sendMessage", chat_id=chat_id, text=START_TEXT, parse_mode="HTML", reply_markup=app_keyboard())


def main():
    setup()
    call("deleteWebhook")  # long polling не работает, пока установлен вебхук
    offset = 0
    while True:
        res = call("getUpdates", offset=offset, timeout=50, allowed_updates=["message"])
        if not res.get("ok"):
            time.sleep(5)
            continue
        for upd in res["result"]:
            offset = upd["update_id"] + 1
            if "message" in upd:
                try:
                    handle(upd["message"])
                except Exception as e:
                    print(f"Ошибка обработки: {e}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Остановлен")
