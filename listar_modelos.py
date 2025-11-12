import requests

API_KEY = "AIzaSyBEeChadViyI_GP3JwcJMUX53xOEZ8c6r4"

url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"

response = requests.get(url)
print(response.status_code)
print(response.json())
