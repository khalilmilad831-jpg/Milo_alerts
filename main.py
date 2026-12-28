import os
import urllib.request
import urllib.parse

token = os.environ["TELEGRAM_BOT_TOKEN"]
chat_id = os.environ["TELEGRAM_CHAT_ID"]
text = "✅ Milo alerts اشتغل!"

data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
url = f"https://api.telegram.org/bot{token}/sendMessage"
urllib.request.urlopen(url, data=data)
print("Sent!")
