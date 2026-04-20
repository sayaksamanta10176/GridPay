import requests
import json
import base64
from Crypto.Cipher import AES
from Crypto.Protocol.KDF import PBKDF2
from Crypto.Util.Padding import pad, unpad
from os import urandom
from .headless import get_cookie

# -------------------------------
# 🔐 mescom Encryption Classes
# -------------------------------
class mescomEncryptor:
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

class mescomDecryptor:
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

# 🔁 Recursively decrypt the full tree
def decrypt_json_tree(data, decryptor):
    if isinstance(data, dict):
        return {k: decrypt_json_tree(v, decryptor) for k, v in data.items()}
    elif isinstance(data, list):
        return [decrypt_json_tree(item, decryptor) for item in data]
    elif isinstance(data, str):
        return decryptor.decrypt(data)
    else:
        return data

def get_string_between(string, start, end):
    if start in string:
        string = ' ' + string
        ini = string.find(start)
        if ini == -1:
            return ''
        ini += len(start)
        len_end = string.find(end, ini)
        if len_end != -1:
            temp_value = string[ini:len_end]
            if temp_value and temp_value != '':
                return temp_value.strip()
            else:
                return False
        else:
            return False
    else:
        return False
    
# -----------------------------------------
# 🔽 Main Execution
# -----------------------------------------
# if __name__ == "__main__":
def pay_mescom(consumer_details):
    consumer_id = consumer_details[0]
    amount_entered = consumer_details[2]
    card_no = consumer_details[3]

    encryption_key = "b57ea4714sd2d6ahi7896e8"
    decryptor = mescomDecryptor(encryption_key)
    encryptor = mescomEncryptor(encryption_key)

    # for consumer_id in consumer_ids:
    # print(f"\n🔍 Fetching data for Consumer ID: {consumer_id}")
    headers = {
        'Accept': 'application/json, text/plain, */*',
        'Origin': 'https://www.mescom.org.in',
        'Referer': 'https://www.mescom.org.in/',
        'User-Agent': 'Mozilla/5.0',
        'appServiceKey': '$3z$23$JBC7QqHzHEzJ/TzoS5qH4.Morw8ublIgfA.0byOEKrvnMyOr1K8Aj'
    }

    try:
        url = f"https://www.mescom.org.in:8081/ccb-escom/api/getCustomerEntity?ConsumerAccountId={consumer_id}"
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        encrypted_data = response.json()

        decrypted_data = decrypt_json_tree(encrypted_data, decryptor)
        # print(f"\n✅ Decrypted JSON Tree:\n{json.dumps(decrypted_data, indent=4, ensure_ascii=False)}")

        # Step 1: Parse the _cdata string
        inner_json = json.loads(decrypted_data["_cdata"])

        # Step 2: Extract fields from consumerEntity
        consumer_entity = inner_json.get("consumerEntity", {})

        # Example: Extracting specific fields
        consumerPhone = consumer_entity.get("consumerPhone")
        perId = consumer_entity.get("perId")
        consumerEmailId = consumer_entity.get("consumerEmailId")
        discomId = consumer_entity.get("cisDivision")
        billDueDate = consumer_entity.get("billDueDate")
        subDivisionCode = consumer_entity.get("subdivisionCode")
        dueAmount = consumer_entity.get("dueAmount")

        # print("Phone:", consumerPhone)
        # print("Email:", consumerEmailId)
        # print("Due Amount:", dueAmount)
        # print("Due Date:", billDueDate)
        # print("Sub Division:", subDivisionCode)

    except Exception as e:
        print(f"\n❌ Error fetching consumer entity: {e}")

    # 🔹 Step 2: Encrypt and POST to /savePropertyId
    data_to_encrypt = {
        "customerAccountNumber": consumer_id,
        "propertyId": None,
        "ispropertyAvl": "N"
    }

    json_str = json.dumps(data_to_encrypt, separators=(",", ":"))
    encrypted_output = encryptor.encrypt(json_str)

    save_property_url = "https://www.mescom.org.in:8081/mescom/v1/savePropertyId"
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
        # print(response.text)
    except Exception as e:
        print(f"❌ Error sending /savePropertyId request: {e}")

    try:
        response = requests.post(save_property_url, headers=save_property_headers, data=payload)
        # print("\n📨 /savePropertyId Response:")
        # print(response.text)
    except Exception as e:
        print(f"❌ Error sending /savePropertyId request: {e}")

    # 🔹 Step 4: Prepare Payment JSON (example)
    try:
        # totalAmount = input("💰 Enter the amount to pay: ").strip()

        payment_payload = {
            "userId": "1",
            "personId": perId,
            "clientIP": "0.0.0.0",
            "discomId": discomId,
            "emailId": consumerEmailId,
            "mobileNo": consumerPhone,
            "paymentSource": "BillDesk",
            "totalAmount": 1,
            "initChannel": "internet",
            "ip": "0.0.0.0",
            "mac": "11-AC-58-21-1B-AA",
            "imei": "990000112233445",
            "userAgent": "Mozilla/5.0 (Windows NT 10.0; WOW64; rv:51.0) Gecko/20100101 Firefox/51.0",
            "acceptHeader": "text/html",
            "fingerPrintId": "61b12c18b5d0cf901be34a23ca64bb19",
            "accountPaymentDetailsList": [
                {
                    "accountId": consumer_id,
                    "paymentDueAmount": dueAmount,
                    "paymentAmount": 1,
                    "paymentDueDate": billDueDate,
                    "paymentType": "NEWPAY",
                    "subDivisionCode": subDivisionCode
                }
            ]
        }

        # print("\n📦 Final Payment Payload:")
        # print(json.dumps(payment_payload, indent=4))

        # Encrypt the payment_payload
        payment_json_str = json.dumps(payment_payload, separators=(",", ":"))
        encrypted_payment_payload = encryptor.encrypt(payment_json_str)

        url = "https://www.mescom.org.in:8081/mescom/api/billDeskCreateOrder"

        # Prepare the payload with the encrypted payment payload
        payload = json.dumps({
            "_cdata": encrypted_payment_payload
        })

        headers = {
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
            'Content-Type': 'application/json',
            'Origin': 'https://www.mescom.org.in',
            'Referer': 'https://www.mescom.org.in/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
            'appServiceKey': '$3z$23$JBC7QqHzHEzJ/TzoS5qH4.Morw8ublIgfA.0byOEKrvnMyOr1K8Aj',
            'sec-ch-ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"'
        }

        # Send the POST request
        response = requests.post(url, headers=headers, data=payload)

        # Print the response
        # print("\n📨 /billDeskCreateOrder Response:")
        # print(response.text)
        import datetime
        import random
        import string
        def generate_bd_timestamp():
            return datetime.datetime.now().strftime('%Y%m%d%H%M%S')

        def generate_bd_traceid():
            timestamp = generate_bd_timestamp()
            suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))  # 5-char alphanumeric
            return timestamp + suffix
        
        # Print bd-timestamp and bd-traceid
        bd_timestamp = generate_bd_timestamp()
        bd_traceid = generate_bd_traceid()
        # print("bd-timestamp:", bd_timestamp)
        # print("bd-traceid:", bd_traceid)

        try:
            resp_json = response.json()
            enc_resp = resp_json.get("encResp")
            if enc_resp:
                # # print("\n🔑 Extracted encResp:")
                # print(enc_resp)
                # Step 1: Decode from base64
                decoded_bytes = base64.b64decode(enc_resp)

                # Step 2: Convert bytes to string
                decoded_str = decoded_bytes.decode('utf-8')

                # Step 3: Load as JSON
                try:
                    decoded_json = json.loads(decoded_str)
                    # print(json.dumps(decoded_json, indent=4))
                    # print("bdorderid:", decoded_json.get("bdorderid"))
                    # print("merchantId:", decoded_json.get("merchantId"))
                    # print("authToken:", decoded_json.get("authToken"))

                    # Extract values from decoded_json
                    bdorderid = decoded_json.get("bdorderid")
                    merchantId = decoded_json.get("merchantId")
                    authToken = decoded_json.get("authToken")

                    # Build the final payload
                    final_payload = {
                        "mercid": merchantId,
                        "bdorderid": bdorderid,
                        "flowConfig": {
                            "merchantId": merchantId,
                            "bdOrderId": bdorderid,
                            "authToken": authToken,
                            "childWindow": False,
                            "returnUrl": "https://www.mescom.org.in:8081/mescom/api/pgBillPaymentResp",
                            "crossButtonHandling": "N",
                            "retryCount": 0
                        }
                    }

                    # Print or use the final payload
                    # print(json.dumps(final_payload, indent=4))

                    url = "https://api.billdesk.com/payments/v1_2/orders/midstatus"

                    headers = {
                        'Accept': 'application/json',
                        'Accept-Language': 'en-US,en;q=0.9',
                        'Authorization': authToken,
                        'BD-Timestamp': bd_timestamp,
                        'BD-TraceId': bd_traceid,
                        'Connection': 'keep-alive',
                        'Content-Type': 'application/json',
                        'Origin': 'https://www.mescom.co.in',
                        'Referer': 'https://www.mescom.co.in/',
                        'Sec-Fetch-Dest': 'empty',
                        'Sec-Fetch-Mode': 'cors',
                        'Sec-Fetch-Site': 'cross-site',
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
                        'sec-ch-ua': '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
                        'sec-ch-ua-mobile': '?0',
                        'sec-ch-ua-platform': '"Windows"'
                    }

                    response = requests.post(url, headers=headers, data=json.dumps(final_payload))
                    if response.status_code == 200:
                        # print(response.text)
                        #Get billdesk response
                        url = 'https://api.billdesk.com/payments/v1_2/orders/get'

                        headers['BD-Timestamp'] = generate_bd_timestamp()
                        headers['BD-TraceId'] = generate_bd_traceid()

                        final_payload = {
                            "mercid": merchantId,
                            "bdorderid": bdorderid
                        }

                        response = requests.post(url, headers=headers, data=json.dumps(final_payload))
                        if response.status_code == 200:
                            # print(response.text)
                            #Mercpref billdesk response
                            url = 'https://api.billdesk.com/payments/v1_2/orders/mercpref'

                            headers['BD-Timestamp'] = generate_bd_timestamp()
                            headers['BD-TraceId'] = generate_bd_traceid()

                            response = requests.post(url, headers=headers, data=json.dumps(final_payload))
                            if response.status_code == 200:
                                # print(response.text)
                                #SDKtemplate billdesk response
                                url = 'https://api.billdesk.com/payments/v1_2/orders/sdktemplate'

                                headers['BD-Timestamp'] = generate_bd_timestamp()
                                headers['BD-TraceId'] = generate_bd_traceid()

                                final_payload['major_version'] = 1
                                # print(json.dumps(final_payload, indent=4))

                                response = requests.post(url, headers=headers, data=json.dumps(final_payload))
                                if response.status_code == 200:
                                    # print(response.text)
                                    # return 'Success', f"✅ Process successfully completed till credit card page for {consumer_id}"

                                    card_start = card_no[:6]
                                    card_dict = {
                                        '461119' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Ve1A_CY7QPLTUj9vd2e3XMFhE79pvm4lxbo4qSiPz5AzqRTCSkPR2SqDUQQwxeGeO0E79I1kNw8iwHt0bDjp6t25RTtQvi8bdWbkQm4YOVwscS8XZaQ6WCG1zDnTsIipTlwQXXCqxOMCOSllZIeSHdHWE1DRFU2vQdM_mCnHhM_Ux39pa1MCnWO1KOBXdn-04Xy5J8c4t1dohbFkJqg7nFv7OOIqVYLkwE0OwVdI-BYCTce-qHqxdM_nnQLuDfBdwbR43D2kFPTjGOHyQtjuI-LUE9daCz2IsiX-erfwl1pcX87qsn30DQZisfhSJNb2JEDZF13n8Sr898LA7bmyow.d0Ry1Y3i0jmrHSea.MpudVyVctQ2USk5UK39ZYgGJeaFGLucQ9ftVNmEjnIaawpvHr1WX7eYCKOWU4DO0szTjjUTxh3nKsLBwEgqF8XFoLGMgsBV7PzaLGus_9BIzJQJ5ASR1RM8JNrs1_EHwni2xfXWjD06KZYByJZlu.aqzS7thbbh2CT6SIWDmHMw',
                                        '542368' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.AmIbu8Pz66xM-v6WulWrApi8IH5vtBFuMV0inKF6SkgWg-JtIOoHWMns2X6UmSsTdOxK4b1NKQ8nHFXfmvzGNb-LRg8ZTSc1s_qNReVlV56S36pNt09S8hIurwfphmNHoQ2-GBD0v6kz2kttDY2_h4TVVqH9JKAYGltBV7ac-qcCBZDiudrmyNT2bt18Kns56JkwhvwHrCFykEkQb1s-yINCvRaHk_tPToS8F7pZ80sLTiZUz58GByDYnkxfBOWIIBLxME3rk5CiKvBjtn98cZ1BQtcOsmDZ_-HLo0IwOz5FMJVjvPrJxmAkgIlfzntzEuOvMLZr7j27QWzRTaEv_g.dcUJpfrtusRwpxpG.HJdNy9dVGZIr7REpcGdy3Jhu95AUbdN9DnPRU5Zhlyz04O--AjWrre_YtSjJAhB-tMK1KmFOprmQelEW6mTiriO0j2zZZ2ZhqMAwJlPmGgxKZRDdoXySpyp9kWtJOuvCmspT_2WEE-epsHsWmQ8.4-fUvvpKrdSTHiUwjRPRfA'
                                    }
                                
                                    v1_2_orders_surcharge_headers = headers.copy()
                                    v1_2_orders_surcharge_headers["Bd-Timestamp"] = generate_bd_timestamp()
                                    v1_2_orders_surcharge_headers["Bd-Traceid"] = generate_bd_traceid()

                                    v1_2_orders_surcharge_payload = '{"mercid":"' + merchantId + '","bdorderid":"' + bdorderid + '","amount":"1","bank_id":"NA","payment_method_type":"card","txn_process_type":"3ds","product_id":"DIRECT","card":{"card_start":"' + card_start + '"}}'

                                    v1_2_orders_surcharge = requests.post('https://api.billdesk.com/payments/v1_2/orders/surcharge',data=v1_2_orders_surcharge_payload, headers=v1_2_orders_surcharge_headers)
                                    if v1_2_orders_surcharge.status_code == 200:
                                        # print(v1_2_orders_surcharge.text)

                                        transactions_order_payload = '{"mercid":"' + merchantId + '","bdorderid":"' + bdorderid + '","issuer_response_type":"billdesk","itemcode":"DIRECT","bankid":"NA","authentication_type":"3ds2","3ds_parameter":"merchant","txn_process_type":"3ds","payment_method_type":"card","device":{"browser_tz":-330,"browser_color_depth":24,"browser_java_enabled":false,"browser_screen_height":720,"browser_screen_width":1280,"browser_language":"en-US","browser_user_agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36","browser_javascript_enabled":true},"jwe_card":"' + card_dict[card_start] + '","amount":"1"}'

                                        transactions_order_headers = v1_2_orders_surcharge_headers.copy()
                                        transactions_order_headers['Bd-Timestamp'] = generate_bd_timestamp()
                                        transactions_order_headers["Bd-Traceid"] = generate_bd_traceid()
                                        transactions_order_headers["Referer"] = 'https://powerapi.guvnl.in/paytm/BillDeskGW/diSclAim4.php'

                                        # transactions_order_cookies_dict = web_v1_2_sdk_cookies_dict

                                        v1_2_transactions_order = requests.post('https://pay.billdesk.com/web/v1_2/transactions/order',data=transactions_order_payload,headers=transactions_order_headers)
                                        if v1_2_transactions_order.status_code == 200:
                                            # print(v1_2_transactions_order.text)

                                            v1_2_transactions_order_text = v1_2_transactions_order.text

                                            url = get_string_between(v1_2_transactions_order_text, '"href":"', '",')
                                            creq = get_string_between(v1_2_transactions_order_text, '"creq":"', '"}')

                                            cookies_text = get_cookie(url,creq)
                                            print('Cookie text : ',cookies_text)

                                            cookie_dict = {
                                                '__cf_bm' : get_string_between(cookies_text, '__cf_bm=', ';'),
                                                '__cfruid' : get_string_between(cookies_text, '__cfruid=', ';'),
                                                '_cfuvid' : get_string_between(cookies_text, '_cfuvid=', ';'),
                                                # 'cf_clearance' : decryption.get_string_between(cookies_text, 'cf_clearance=', ';')
                                            }

                                            payload = f"creq={creq}"

                                            headers = {
                                                'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                'Accept-Language' : 'en-US,en;q=0.9',
                                                'Content-Type' : 'application/x-www-form-urlencoded',
                                                'Origin' : 'https://pgi.billdesk.com',
                                                'Referer' : 'https://pgi.billdesk.com/',
                                                'Upgrade-Insecure-Requests' : '1',
                                                'Sec-Fetch-Dest' : 'document',
                                                'Sec-Fetch-Mode' : 'navigate',
                                                'Sec-Fetch-Site' : 'cross-site',
                                                'Sec-Fetch-User' : '?1',
                                                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
                                            }

                                            final_resp = requests.post(url,data=payload,headers=headers,cookies=cookie_dict)
                                            if final_resp.status_code == 200 and final_resp.text:
                                                return 'Success', f"✅ Process successfully completed and OTP sent for {consumer_id}"
                                            else:
                                                return 'Failure', f'❌ OTP not sent for {consumer_id}'
                                        else:
                                            return 'Failure', f"❌ Order response in billdesk portal not found {consumer_id}"                                            
                                    else:
                                        return 'Failure', f"❌ Surcharge response in billdesk portal not found {consumer_id}"
                                else:
                                    return 'Failure', f"❌ SDKtemplate response in billdesk portal not found {consumer_id}"
                            else:
                                return 'Failure', f"❌ Mercpref response in billdesk portal not found {consumer_id}"
                        else:
                            return 'Failure', f"❌ Get response in billdesk portal not found {consumer_id}"
                    else:
                        return 'Failure', f"❌ Midstatus response in billdesk portal not found {consumer_id}"
                except json.JSONDecodeError as e:
                    return 'Failure', f"Failed to decode JSON for {consumer_id}:", e
            else:
                return 'Failure', f"encResp not found in the response for {consumer_id}"
        except Exception as e:
            return 'Failure', f"❌ Error extracting encResp for {consumer_id} : {e}"
    except Exception as e:
        return 'Failure', f"❌ Error preparing payment payload for {consumer_id}: {e}"