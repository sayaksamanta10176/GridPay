import requests
import json
import base64
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Util.Padding import pad, unpad
from os import urandom

# -------------------------------
# 🔐 CESCOM Encryption Classes
# -------------------------------
class CescomEncryptor:
    def __init__(self, encryption_key, key_size=256, iv_size=128, iteration_count=1989):
        self.key_size = key_size
        self.iv_size = iv_size
        self.iteration_count = iteration_count
        self.encryption_key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key

    def encrypt(self, plaintext):
        salt = urandom(self.key_size // 8)
        iv = urandom(self.iv_size // 8)
        key = PBKDF2(self.encryption_key, salt, dkLen=self.key_size // 8, count=self.iteration_count)
        cipher = AES.new(key, AES.MODE_CBC, iv)
        padded_data = pad(plaintext.encode(), AES.block_size)
        ciphertext = cipher.encrypt(padded_data)
        return f"{salt.hex()}{iv.hex()}{base64.b64encode(ciphertext).decode()}"

class CescomDecryptor:
    def __init__(self, encryption_key, key_size=256, iv_size=128, iteration_count=1989):
        self.key_size = key_size
        self.iv_size = iv_size
        self.iteration_count = iteration_count
        self.encryption_key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key

    def decrypt(self, encrypted_data):
        try:
            salt = bytes.fromhex(encrypted_data[:64])
            iv = bytes.fromhex(encrypted_data[64:96])
            ciphertext = base64.b64decode(encrypted_data[96:])
            key = PBKDF2(self.encryption_key, salt, dkLen=self.key_size // 8, count=self.iteration_count)
            cipher = AES.new(key, AES.MODE_CBC, iv)
            decrypted = unpad(cipher.decrypt(ciphertext), AES.block_size)
            return decrypted.decode()
        except Exception:
            return encrypted_data  # return original if not decryptable

# 🔁 Recursive JSON decryption
def decrypt_json_tree(data, decryptor):
    if isinstance(data, dict):
        return {k: decrypt_json_tree(v, decryptor) for k, v in data.items()}
    elif isinstance(data, list):
        return [decrypt_json_tree(item, decryptor) for item in data]
    elif isinstance(data, str):
        return decryptor.decrypt(data)
    else:
        return data

# -----------------------------------------
# 🔽 Main Execution
# -----------------------------------------
if __name__ == "__main__":
    consumer_ids = ["9382418603"]
    encryption_key = "b57ea4714sd2d6ahi7896e8"
    decryptor = CescomDecryptor(encryption_key)
    encryptor = CescomEncryptor(encryption_key)

    headers = {
        'Accept': 'application/json, text/plain, */*',
        'Origin': 'https://cescmysore.in',
        'Referer': 'https://cescmysore.in/',
        'User-Agent': 'Mozilla/5.0',
        'appServiceKey': '$3z$23$JBC7QqHzHEzJ/TzoS5qH4.Morw8ublIgfA.0byOEKrvnMyOr1K8Aj'
    }

    for consumer_id in consumer_ids:
        print(f"\n🔍 Fetching data for Consumer ID: {consumer_id}")
        try:
            url = f"https://cescmysore.in:8081/ccb-escom/api/getCustomerEntity?ConsumerAccountId={consumer_id}"
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            encrypted_data = response.json()

            decrypted_data = decrypt_json_tree(encrypted_data, decryptor)
            print(f"\n✅ Decrypted JSON Tree:\n{json.dumps(decrypted_data, indent=4, ensure_ascii=False)}")

            inner_json = json.loads(decrypted_data["_cdata"])
            consumer_entity = inner_json.get("consumerEntity", {})

            consumerPhone = consumer_entity.get("consumerPhone")
            perId = consumer_entity.get("perId")
            consumerEmailId = consumer_entity.get("consumerEmailId")
            discomId = consumer_entity.get("cisDivision")
            billDueDate = consumer_entity.get("billDueDate")
            subDivisionCode = consumer_entity.get("subdivisionCode")
            dueAmount = consumer_entity.get("dueAmount")

        except Exception as e:
            print(f"\n❌ Error fetching consumer entity: {e}")
            continue

        # 🔐 Encrypt and POST to /savePropertyId
        data_to_encrypt = {
            "customerAccountNumber": consumer_id,
            "propertyId": None,
            "ispropertyAvl": "N"
        }
        json_str = json.dumps(data_to_encrypt, separators=(",", ":"))
        encrypted_output = encryptor.encrypt(json_str)

        save_property_url = "https://cescmysore.in:8081/cescom/v1/savePropertyId"
        payload = json.dumps({"_cdata": encrypted_output})

        save_property_headers = headers.copy()
        save_property_headers.update({
            'Content-Type': 'application/json',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
            'sec-ch-ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"'
        })

        try:
            response = requests.post(save_property_url, headers=save_property_headers, data=payload)
            # print("\n📨 /savePropertyId Response:")
            print(response.text)
        except Exception as e:
            print(f"❌ Error sending /savePropertyId request: {e}")
            continue

        # 🔄 Encrypt payment payload and initiate payment
        try:
            totalAmount = input("💰 Enter the amount to pay: ").strip()

            payment_payload = {
                "userId": "1",
                "personId": perId,
                "clientIP": "0.0.0.0",
                "discomId": discomId,
                "emailId": consumerEmailId,
                "mobileNo": consumerPhone,
                "paymentSource": "ICICI",
                "totalAmount": totalAmount,
                "accountPaymentDetailsList": [{
                    "accountId": consumer_id,
                    "paymentDueAmount": dueAmount,
                    "paymentAmount": totalAmount,
                    "paymentDueDate": billDueDate,
                    "paymentType": "NEWPAY",
                    "subDivisionCode": subDivisionCode
                }]
            }

            print("\n📦 Final Payment Payload:")
            print(json.dumps(payment_payload, indent=4))

            payment_json_str = json.dumps(payment_payload, separators=(",", ":"))
            encrypted_payment_payload = encryptor.encrypt(payment_json_str)

            payment_url = "https://cescmysore.in:8081/cesc/api/billPGPayment"
            payload = json.dumps({"_cdata": encrypted_payment_payload})

            response = requests.post(payment_url, headers=save_property_headers, data=payload)
            print("\n📨 /billPGPayment Response:")
            print(response.text)

        except Exception as e:
            print(f"❌ Error sending /billPGPayment request: {e}")
