import random
import base64
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

# === AES Configuration ===
KEY1 = b"WINPAY@#10@MPEBV"         # Used for login/token
IV1 = b"JAIBALAJIVIBHORM"

KEY2 = b"XYBLJSHRMJM_M7GN"         # Used for BPLX / token-based operations
IV2 = b"THISISDSCMVLDURJ"

# === User Credentials List ===
USERPASS = [
    "hi-123", "bye-111", "this-123", "rram-222", "shhyam-123",
    "mohan-555", "sohan-111", "ravi-123", "anand-222", "aaa-123", "tttt-555"
]

# === Headers & Base URL ===
BASE_URL = "https://mpwzservices3.mpwin.co.in"
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://mpwzservices.mpwin.co.in",
    "Referer": "https://mpwzservices.mpwin.co.in/",
    "User-Agent": "Mozilla/5.0"
}

# === Encrypt with KEY1 + IV1 ===
def encrypt_with_key1_iv1(text: str) -> str:
    cipher = AES.new(KEY1, AES.MODE_CBC, IV1)
    padded = pad(text.encode('utf-8'), AES.block_size)
    encrypted = cipher.encrypt(padded)
    return base64.b64encode(encrypted).decode('utf-8')

# === Main: Generate Token ===
def generate_token():
    # 1. Pick random credentials
    username, password = random.choice(USERPASS).split("-")

    # 2. Encrypt using KEY1/IV1
    encrypted_username = encrypt_with_key1_iv1(username)
    encrypted_password = encrypt_with_key1_iv1(password)

    print(f"🔐 Encrypted Username (KEY1): {encrypted_username}")
    print(f"🔐 Encrypted Password (KEY1): {encrypted_password}")

    # 3. Form Data
    form_data = {
        "username": encrypted_username,
        "password": encrypted_password
    }

    # 4. POST Request
    try:
        response = requests.post(
            f"{BASE_URL}/billpayments/token/generate-token",
            data=form_data,
            headers=HEADERS
        )
        response.raise_for_status()
        json_resp = response.json()

        if "token" in json_resp:
            token = "Discom-Payment " + json_resp["token"]
            print("✅ Token received:", token)
            return token
        else:
            print("❌ Token missing in response:", json_resp)
            return None
    except requests.RequestException as e:
        print("❌ Request failed:", e)
        return None

# === Run ===
if __name__ == "__main__":
    generate_token()
