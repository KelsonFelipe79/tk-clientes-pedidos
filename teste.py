import requests

API_KEY = "AIzaSyBEeChadViyI_GP3JwcJMUX53xOEZ8c6r4"
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

headers = {"Content-Type": "application/json"}
data = {
    "contents": [
        {"parts": [{"text": "Diga olá, mundo!"}]}
    ]
}

response = requests.post(API_URL, headers=headers, json=data)
print(response.status_code)
print(response.json())
