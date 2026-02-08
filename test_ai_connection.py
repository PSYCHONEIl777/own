import os
import requests
import json

api_key = "sk-6a8077d9f05f45569b912744a3b6bb68"
base_url = "http://127.0.0.1:8045/v1"
model = "gemini-3-pro-high"

print(f"Testing connection to {base_url} with model {model}...")

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

payload = {
    "model": model,
    "messages": [
        {"role": "user", "content": "Hello, are you working?"}
    ],
    "max_tokens": 10
}

try:
    response = requests.post(f"{base_url}/chat/completions", headers=headers, json=payload, timeout=10)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
