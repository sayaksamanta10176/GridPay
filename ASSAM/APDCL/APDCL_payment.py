import os
import re
import time
import json
import numpy as np
import string
import base64
import random
import pdfkit
import requests
import pytesseract
from PIL import Image, ImageFilter
from bs4 import BeautifulSoup
from datetime import datetime
from .headless import get_cookie

PAYEMENT_LOG_FILE = os.path.abspath('payment_status_log.txt')

class Decryption:
    def format_json_tree(self, data):
        try:
            parsed_json = json.loads(data)
            formatted_json = json.dumps(parsed_json, indent=4)
            return formatted_json
        except json.JSONDecodeError:
            return
    
    def remove_unicode(self, text):
        pattern = re.compile(r'[^\x00-\x7F]+')
        text = pattern.sub('', text)
        return text
    
    def get_string_between(self, string, start, end):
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

    def write_to_jpg(self, base64text, img_file):
        try:
            with open(img_file, "wb") as image_write:
                image_write.write(base64.b64decode(base64text))    
                print(f"Image written successfully")  
        except Exception as e:
            print(f"Error writing base64 text to image;{e}")  

    def extract_text_from_image(self, img_file):
        img = Image.open(img_file)
        width, height = img.size
        part_width = width // 2
        divided_images = []
        for i in range(2):
            x_start = i * part_width
            x_end = x_start + part_width
            y_start = 0
            y_end = height
            
            part_img = img.crop((x_start, y_start, x_end, y_end))
            divided_images.append(part_img)

        for i, part_img in enumerate(divided_images):
            part_img.save(f"part_{i+1}.png")

        def solve_captcha(image_path):
            try:
                img = Image.open(image_path)
                img = img.convert("L")
                img = img.filter(ImageFilter.MedianFilter())
                text = pytesseract.image_to_string(img, config="--psm 7")
                return text.strip()
            except Exception as e:
                return ""

        captcha_text_1 = solve_captcha("part_1.png")
        captcha_text_2 = solve_captcha("part_2.png")

        return captcha_text_1 + captcha_text_2
    
    def bd_timestamp(self):
        import datetime
        bd_timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

        return bd_timestamp
        
    def bd_traceid(self):
        e = int(time.time() * 1000)
        POSSIBLE_CHARS = string.ascii_uppercase + string.digits
        t = ''.join(random.choice(POSSIBLE_CHARS) for _ in range(6))
        traceid = (format(e, 'x') + t).upper()
        bd_traceid = 'M' + traceid[4:]

        return bd_traceid

# if __name__ == "__main__":
def pay_apdcl(consumer_details, receipt_path):
    cn_id = consumer_details[0]
    card_no = consumer_details[3]
    amount_entered = consumer_details[2]
    ph_no = consumer_details[4]

    decryption = Decryption()

    try:
        headers = {
        'Accept' : 'application/json, text/plain, */*',
        'Accept-Language' : 'en-US,en;q=0.9',
        'Connection' : 'keep-alive',
        'Content-Length' : '0',
        'Origin' : 'https://www.apdcl.org',
        'Referer' : 'https://www.apdcl.org/website/PayBill',
        'Sec-Fetch-Dest' : 'empty',
        'Sec-Fetch-Mode' : 'cors',
        'Sec-Fetch-Site' : 'same-origin',
        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36',
        'sec-ch-ua' : '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
        'sec-ch-ua-mobile' : '?0',
        'sec-ch-ua-platform' : '"Windows"'
        }

        img_file = "output.jpg"
        getCaptcha = requests.post('https://www.apdcl.org/website/api/web/getCaptcha',headers=headers)
        if getCaptcha.status_code == 200 and getCaptcha.text:
            getCaptcha_headers = dict(getCaptcha.headers)
            decryption.write_to_jpg(getCaptcha.text.strip(), img_file)
            img_text = decryption.extract_text_from_image(img_file)
            if img_text:
                replace_dict = {
                    'B' : '8',
                    'a' : '4',
                    'I' : '1',
                    'l' : '1',
                    'o' : ''
                }
                for key,val in replace_dict.items():
                    if key in img_text:
                        img_text = img_text.replace(key,val)

                img_text = img_text.replace('=','')
                print('Captcha Text : ',img_text)
                captcha_val = int(img_text.split('+')[0]) + int(img_text.split('+')[1])
                armssessionid = decryption.get_string_between(getCaptcha_headers['Set-Cookie'],'ARMSSESSIONID=',';')

                getConsDetails_headers = {
                    'Accept' : 'application/json, text/plain, */*',
                    'Cookie' : 'ARMSSESSIONID=' + armssessionid,
                    'Referer' : 'https://www.apdcl.org/website/PayBill',
                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
                }

                getConsDetails_url = 'https://www.apdcl.org/website/api/web/energyBillPayment/getConsDetails?consNo=' + cn_id + '&result=' + str(captcha_val) + '&fetchHolding=n'
                getConsDetails = requests.get(getConsDetails_url, headers=getConsDetails_headers)
                getConsDetails_text = getConsDetails.text
                if getConsDetails.status_code == 200 and getConsDetails_text:
                    amount = decryption.get_string_between(getConsDetails_text,'"due_amount":',',')
                    rcdc_charge = decryption.get_string_between(getConsDetails_text,'"rcdc_charge":',',')
                    if rcdc_charge:
                        total_amount = float(amount) + float(rcdc_charge)
                    else:
                        total_amount = float(amount)

                    if float(total_amount) == float(amount_entered):
                        print('Amount to pay = ' + amount + '\n')

                        if amount == 0 or amount == '0' or amount == '0.00':
                            return 'Failure', f"❌ Amount is 0 for {cn_id}"
                        elif '-' in amount:
                            return 'Failure', f"❌ Amount in negative for {cn_id}"

                        pgrequest_headers = getConsDetails_headers.copy()
                        pgrequest_url = 'https://www.apdcl.org/website/api/onlinepostpaid/pgrequest?consNo=' + cn_id + '&subDiv='
                        pgrequest = requests.post(pgrequest_url, headers=pgrequest_headers)
                        if pgrequest.status_code == 200 and pgrequest.text:
                            pgrequest_json = json.loads(pgrequest.text)
                            
                            pgimerchantpayment_data = f"msg={pgrequest_json['msg']}"
                            pgimerchantpayment_headers = {
                                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                                "Content-Type": "application/x-www-form-urlencoded",
                                "Host": "pgi.billdesk.com",
                                "Origin": "https://www.apdcl.org",
                                "Referer": "https://www.apdcl.org/",
                                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"
                            }

                            pgimerchantpayment = requests.post('https://pgi.billdesk.com/pgidsk/PGIMerchantPayment',data=pgimerchantpayment_data,headers=pgimerchantpayment_headers,allow_redirects=False)
                            if pgimerchantpayment.status_code == 302:
                                processpayment_url = pgimerchantpayment.headers['Location']
                                processpayment_headers = {
                                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                                    "Referer": "https://www.apdcl.org/",
                                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0",
                                }

                                processpayment = requests.get(processpayment_url,headers=processpayment_headers,cookies=pgimerchantpayment.cookies)
                                if processpayment.status_code == 200 and processpayment.text:
                                    processpayment_text = processpayment.text
                                    # print(processpayment_text)

                                    web_v1_2_data = {
                                        "merchantId": decryption.get_string_between(processpayment_text,'merchantId":"','",'),
                                        "bdOrderId": decryption.get_string_between(processpayment_text,'bdOrderId":"','",'),
                                        "mandateTokenId": "",
                                        "authToken": decryption.get_string_between(processpayment_text,'authToken":"','",'),
                                        "childWindow": decryption.get_string_between(processpayment_text,'childWindow":"','",'),
                                        "retryCount": "0",
                                        "returnUrl": decryption.get_string_between(processpayment_text,'returnUrl":"','",'),
                                        "showConvenienceFeeDetails": "",
                                        "savedCards": "{}",
                                        "netBanking": "{}",
                                        "referenceIdsConfig": "[]",
                                        "crossButtonHandling": "N",
                                        "prefs": "{}",
                                        "isBackwardCompatible": decryption.get_string_between(processpayment_text,'isBackwardCompatible" :"','",'),
                                        "flowType": "payments",
                                        "merchantBanner": "",
                                        "themeConfig": "{}",
                                        "showSingleColumnSdk": decryption.get_string_between(processpayment_text,'showSingleColumnSdk":"','",'),
                                        "target": "{}"
                                    }
                                    
                                    web_v1_2_headers = {
                                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                                        "Content-Type": "application/x-www-form-urlencoded",
                                        "Referer": "https://pgi.billdesk.com/",
                                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"
                                    }

                                    web_v1_2_sdk = requests.post('https://pay.billdesk.com/web/v1_2/sdk',data=web_v1_2_data,headers=web_v1_2_headers)
                                    if web_v1_2_sdk.status_code == 200 and web_v1_2_sdk.text:
                                        web_v1_2_sdk_cookies_dict = requests.utils.dict_from_cookiejar(web_v1_2_sdk.cookies)
                                        web_v1_2_sdk_text = web_v1_2_sdk.text

                                        mercid = decryption.get_string_between(web_v1_2_sdk_text,'merchantId" value="','"/>')
                                        bdorderid = decryption.get_string_between(web_v1_2_sdk_text,'bdOrderId" value="','"/>')

                                        v1_2_orders_get_data = '{"mercid":"' + mercid +  '","bdorderid":"' + bdorderid + '"}'
                                        v1_2_orders_get_headers = {
                                            "Accept": "application/json",
                                            "Content-Type": "application/json",
                                            "Authorization": decryption.get_string_between(web_v1_2_sdk_text,'authToken" value="','"/>'),
                                            "Bd-Traceid": decryption.bd_traceid(),
                                            "Bd-Timestamp": decryption.bd_timestamp(),
                                            "Referer": "https://pay.billdesk.com/",
                                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"
                                        }

                                        v1_2_orders_get_sdk = requests.post('https://api.billdesk.com/payments/v1_2/orders/get',data=v1_2_orders_get_data,headers=v1_2_orders_get_headers)
                                        if v1_2_orders_get_sdk.status_code == 200 and v1_2_orders_get_sdk.text:
                                            v1_2_orders_mercpref_headers = v1_2_orders_get_headers.copy()
                                            v1_2_orders_mercpref_headers["Bd-Traceid"] = decryption.bd_traceid()
                                            v1_2_orders_mercpref_headers["Bd-Timestamp"] = decryption.bd_timestamp()

                                            v1_2_orders_mercpref_data = v1_2_orders_get_data
                                            v1_2_orders_mercpref = requests.post('https://api.billdesk.com/payments/v1_2/orders/mercpref',data=v1_2_orders_mercpref_data,headers=v1_2_orders_mercpref_headers)
                                            if v1_2_orders_mercpref.status_code == 200 and v1_2_orders_mercpref.text:
                                                # print(v1_2_orders_mercpref.text)
                                                # return 'Success', msg + f"✅ Process successfully completed till credit card page for {cn_id}"

                                                card_start = card_no[:6]
                                                card_dict = {
                                                    '5423687094000140' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.TjLLCfTHBniR_zaWixbHA5xkgO64K0XbPGDgM97QD2z4sgMLnEUaJJO_pAkmEGcL0vt5aTHZoKsI8sUpAt4zjLR3s6jdzz6tRQcOKKnylgoqKRKhMk2w-TIka-lSamVrG9u92DGQQPa3lAb37_GNvpBZWtbCm4eaKznbVcABhewR6UOm7rTwe1TyP0cZDFi3hHsCndVNrtW8kZf_llyIDGGQ6LX_wQIhbn_vn_3FUa05y5whAPy57ZtEafMwEvqyW9DOEkyR0a9Z9jmcS7k5taY6jSg7DtakNis1rJRM5vvmnhccTxBDcBXhPEba5xNEIfpY68-atw6J9t6XQc3fZg.e8im9BQ32LBeplVz.dzVwt2iVDDLwMjYisJgcCcjiKT3mDlNVHaqf4xfhenhH0MrTMUFZqwIk2x3tWa7rtIlFQaBjy_MndkveSEEolKC-NI7Wqpq8luYfzCp2afYbfqKrbAzGG_hu2RSYY8SDiRba8LMBd7ueCvxe.PjRXAGNqFrxGLcozVxkshA',
                                                    '5405290001622015' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.B-2ELov9Vh_fCV0X8T32k7RPrfPalv_lUyAoasIbndsEKXoIHoReBnOP-GSNDug7t6XVoYcy15-SUaZ2mGA0ioUPeK-6v0728A7U-RDRh_Tc8aO32jD1OJKUT1dWvam_LelB7AI3cvvZYcLxpB_wv60W3Uy3yEWRbyaqVfChAyIdtijfDIzfxlr7JXjiU1UcC7i3IYV3xOTUPGjg5UPAbGKScr5Apu9M0LReIaIpm28OMvSojgtaT_HI4h0AlPMwZllzDzzyq6jVp-TpxER5ysrTy6oSks62pY8TBG8ILuAQJ2xLhOci8yHhoCa-oPb76wcsmBHh-UfldTCLVBiUNw.mtPs3q9lHb9xKWOo.cnpdkcDauAN_uOWD_FL7NFpbN81qwFxdSusi_vbDwK13_SeyI2_FKGp1iRgIvuZaBpyWHoIj-clyeX210tO8ENVjNT8HCz8qMof4znrdqEOd5r1Uq9PCKfRBKFhWKNxW7oE5Spr7tYg-.Qu18Wgp-1kZG3qFA0jeUvg',
                                                    '5405290001513008' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.YOz5F8gt7-G9giOS-xWwLQAfpvF36eNpA21YemWB8jRGAegR-vjlUyd_qZ8L6boJ7TMUiHyAXzKOep5du5MGpv2A6ahYMi3kjYqzXO9L1_ij5Zml0ZUcCUAMo9Sbpmgw1zBsAAiC8GeIRiOWwklBQRZhbWO7BOCzHMCnkynboMS_GeVg0PqQocz-8jhFOhzaHpImGw9auQK6PQQYW26VJoKZCtx1D-BMqk63F0CzaWNOrtpAy-fVpeE8QI3JnRjqRMYbLKoBFxVKlnpZ07OpDuFF7VaGb5cLuZixdHDT_bdoogbAp2fgpkhBKfgvhe5LUiZo_uWGPClwNZbSBsSjzA.UkdYFdoHMAZPgdNo.aJldipgFIyXsP6HakyGD7vaIeqQHqJ0RWD7NpvoaUQr9ir39TqnB-dWXckzouAEWMNsm2Lw0IbIpi4bnTwdeGU_q7K-DAySU8vsIj71sLCxVFTtiJn2OH4iIRTbf_4irgGfm7Jjhwj3U.2swONqN26lXmCXcHsa500Q',
                                                    '5405290001626024' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.dX98sdVX5Q8v-Yl2E4718Dq0RSnlzooqXxicaHN3YaCJmMN4bNCgwlav3MFW88-4VFhMfD8scXGhqzsmlmVwJMVtEDEqS1_h_4OYJCyrqgMd98-1MzhpsUzioae62wwMkl6abEKhUFm5dzO38INlH3FwzyX_TjEyZotZK80JBYkGhYEtTowBAijUrt_d0B-7aFAOYPediEA1k4EhqtQv2__JSdSe3EQLL2taOEbqdprHMYUpAXfo3t1iroreDCoicaAFxbLBNhmrwcbKOAunRBW_2x_NAr2Xqxliz70KUxa0ZRmLu14yUEfp5OnKm9x_nhxaqnSHtv73aiGRP5kdzQ.oFpzCg3InMCq4VsO.YZ44Mp8jxiIgbhgMT21UdJCEk9M2J2JJR_FJhmQnabukTTyp98Yuc1wEJbeR3Fi462vcA_FWo3YmMUqbneSFApOLp-IYdf_JucsMR91Iqn982papght_D8rXECUuGrWLSJxTLy6K.DmEXy0iN95EhTMQ_hWIeFQ',
                                                    '4780063350373482' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.IZ-29oDAAmIAnUIfx7WINQKtTmXuMovNXSk0-BPG8oqTlRuGmX-7Q4dueWwFuNiEWrLEVaXp27d-XOsefXRKpNkNAqAvsuFKDYh8OZ0r8y_Ib13heJoKp6S0GcVMLWECSRqxSIU1avuYaJFa5qTq2pZj05u2ar_kIAKep34smztao5y9FT8T2RwaZjEXYLH3KFUUqtm8bXohGlitfUFMVxk7O8UjG7dJdnx1E1fkxUDykS6a4u_h5_onqao9ZgCenWY6jKBL2RXb4Sm4DDao1MItbwQ7pipEoiYhdfWuYNhqJP1B6P9ymYf2ylvvzkFGDuj-BnaRE7496ov9vH-yNA.gM1waglbnXTbMKbN.P8Ct1B-CoRm5mQHTn0LyZ7vENPhUFSds377HweA2HmmUKNA51r5G-UmWSPyt0RmJKUqIEINb332cCmJj-vqRuhSfDmoRuqH7zEadBoHtuJ-3N38-TvWTln94ckzIekZ4ToRoOqdMfqzX.RbXWxqe0jCAsCLfarwJiMQ',
                                                    '4780063350374258' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.CS06PYR6NwsrQmOefYqgba4VmqF_sQfIcF4mToBtx8ADk7jPL5MsrVmaXvQLHyq-8HY-omXnxwsBu0jGJNPW3BdUfs2SSbxxgV1jn1NObFOaT6LRh6Sv_eQy8VUMhO8ZSttcqBvifdu06ELGSs4Y09pRlaiYbxR79dEnU1jz8kvORFW-T2DTRcol-1IXuUIkB-HGlO8kLAt0wHQ3yLG3Y5DiWx7YG0CdDVZpIr0MKs2xRaYN1xhR-gXVj3fThfYX-vGszH04QnAGu9bMJdgockQI3m6mUL99vgFM67mao4odU1n3D4Odvf6hm9cDbrPTWi3oeDOjhYgoEtppqre7bw.9Tf730vrRpLfN7QP.Mc5wtClllpzB3kdv9zdIzE6WX6U8tozzZ_JMg1oVCkSeCwKsRHR34CyfN_7szy2ChYxn5MYCpSSvntrp39xta48L1lUqTdL7zkrTrFISEZmVO-yJi18zc0lyxetuKAt7nh40XVRdjIFw.ypro_Xy3npKCHVHGhNaUQQ',
                                                    '5423687099000210' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Q6LT0hMy4fJRMv_DZ9kJr3yjq-ACHoEJIt-olYYH65OsJTYJnEQNGigV94M3BvQepCawqzkVKYrcFJ3N1FDA9MG13DgbdzW8MIgFqSffFu4fLEjsS_Bj_oaxZzGDYAZkGHQAtWQEl5mwKsEpAkMSUnvGLd8oo3hLpTDVDvoL21dNjLHEdYMV9dgBv1rZb9wRw44WLM_OviaQxECTSNRa8K33qV4CNbTjtU4tIbx98A-8GPE4MGR9h0fVGq8CVHJJC2tqwqwOEvL4TEOVoD_7jGVJrnU5-ut8fpBBGekBywB6AFQpNRXAF-yWq7DemNsYJmEVWxQzzIMaC0q_cXgNYQ.civzqbMkJJoVHl8-.dO3NpV6l_1oibUmA3Qe91m-qC7b5zal_I9SAmBXzT1u6ueVvn3To3246jwecWG8z_u7B8txX_LLKsgd4-ROqe_iC8MCalfS0PqexpLY_IXpnyXNRI-YbuKFDhHEVJFFQryornt35r7Im.jPdol1WTIt3Qncwb_K_wwg',
                                                    '5405290002734017' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.bhTUjuJCzMFgzc0xbRbeptBiI4ZuOEKhc5ny2tk6IbC59-tAaPa2oe9QXEIQRN2HlSWhylEgggu-uJO8ZCPQcOKbN5dBwU17OAcjJAlS4CLm-y1rlqqCsNobacj9cQHQUvORUbgoFD_bd6bmbhD2oHjVOzMRyprnrRqTZdMAkC0tFFa9zSTc7XaT1jjoCF4p_BQVjtI09MYB9JXu0Y4L2KLe56fPSGHlovhWAo_H71KrGjUThfTbPO039ZwyEPxIQsilYS5XrPlk2W7BBvnVY1opw45eROgK4FnCbKZ4k4GkFpJFSF66iIVp-akQefFgqZhk_EpatLfqKOtapLrVEg.fJ9bqczrY1QvUcsG.3YbAaVc1e309ddQaGKYV8jcjU97tL2RBN5j8ddVSsJQJF7qxePqY-ygM3pIKj8Ucq22vIzeNf6a6WVsHZlQwKF3eWEW3dg-VEauWKwesETMMaAvCyJToIcPPrGSmAZ8y6gsC_yq00DPz.MG8AyIpXx7PahbHgtQO49Q',
                                                    '5423687094002468' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.KuGyJpiaZRohnzEHBGQVzjiyRC7xi1yqtGF9pPniGeSstNdHi-jPGP1_oiTo53IDnTwDLwZH5jLeVAdTAJIha5zDemlmajxm1Xff02WplwZ1bgxlJ1RxMywvhFuzgYKqsY5yAbuZjbdKCgx1QRAKf0HPB0VApeeZl8EzFQrtDePCR0ZbBzy-wchEv6RTv3SkV8hJTQoxvq-olg7TIeMpD98gZvvh4Fkf5v02FDBT2SL7ASYwIcP8QLMUz1BpZGsiCDu-5FAJjgJwLGJauvfSNRq0jinPLODpp_WKPR1yzhPFqQE87C4Uxd0QDZYWbfvLmjar7Kom0oe7hsD8_WCAow.XRikRG2hwhXDC4-j.ms3qgG2BkDzKrUHuaW7-l2TvmjgI83mYIIF8DctY-y6WCFO5pEhBs5HySIrIeW2KYwofsItF_DmgflQOj5ljYriUOeuAIH3tNe7f_Hpo0nTkB1Je84eysQPhKK34M2yFuXEHRQTE8lSQ.MeyRwN2drBQaNDVkP5c1_w',
                                                    '6530667734002068' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.O2BWTa1__-Qtk6UAip0zS369UCLpZvPqXOB19DEgLKsRZC9exZaZhNV4rmIcYEB5Yoyn8lUFL36TQ0ELmcp1PAsOKHGuyCgEauwG8SiGx99vDbJxNqoMDSlxaVz_SUd76FeJ6ZmSVvDMfabZZWAx0rupx7wknaAUQMUZCjFxbOxQhFBpADjp3t1xqXbs42b0D_6wsSiw8LanmP40G1e1OrZiEAJvQXpEZnYtWoMxS-MYeWuveH1bzk4AutkGog5E8P_GE3dIZ1KE6WLd80MqaztSrZu0HgN45MuVUrLwrttCFxbfCa_jbt_iJaH-5Q81XIeV3d2r0FK7glVLfe1thA.8H_QDzSrV7ud0Bif.emdbLvM1eJhpp_NrZ_-uO1T3w134y-2g5KkDvWBFaxdHYOyr9XzCXSciJ8-cVprvqkMRq8MpwcsuKZFzigzU_A46iWmMTMY_s5tvqV23AK-rUQf31YEHxoBAKgByxTI5BAHCFX_BkzE.sJ3Mg4tnI3TFd_ZSPDOA8w',
                                                    '6530667734001938' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.FG5lXV2cOBoVFBNLARk5vR_2W6WURdagJqSVbbAGrhgz_qpI7wlQBxx3957l-pNiUUn9iMf_421qrHSAujfjxqi6u21UDx4ofBprDBO5lngiZw4LtOX6Ngp4AoDkZgujSm0zxltPFgEh6JfWCOqUnrXoW4pRGR0WZtCsfOAztSZXxjpgm5vPP5SHvt7mtrYvOltFVd5AVGrfQlP-TlykPHF52plEgDufpVBBOIUBNYyF06STffXCkhW3IzfQN5x9GLiUa0tkwJ4oJ_FDgidhzVBFgWQR4Soi3JTy2mXSwz0xYHATBZojBFXLxhhzz0-hi77wU0qOCzQFYUH9--_3Cg.NCqhl-fzlQQ8IhmT.HSOs7vymC3o8NRzBom9-rpJ3HWsljCFefRphGd3dA-Q0z4Ka_-jSSUWSRN36qEl64SR-aVNNi2I0QO7nvQDi3UQFa6uUcoKw_netet64Sp1theM7qn4PxSsaY7ojMIVbaawpZIRxYf0.tWlUjhon0etwPJfctiHTBA',
                                                    '6530667734001979' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.ciWJr5iIWmSIP0Pgzv8CO-wZzcBs_azIBxVKBNDhnkBGpYjGLeEnZSqRTVwFXfYmyjCvCK7qSoni4056XIe4TjnrND729mzNn3heDRNRY1uyB6ByN9rgO_umwbUfVqMYmtnyhojtsHZncVmQdjz676zlTMJnMqZrdeGGTAJga-NLuXokmO4WRoEbcEl0m0KilEZ6eknfMXAJJu8Ys9E2nlHv4kNFnqKtOLmaAY5cc4JwHzFK4kF34-J3aMURwmX58RV1kIxhh28-3Vs0Gn6PeFqIM527OiJvgHHZDYMxkHnEJ88oY7OT9255MU-8UeFPikl6JICnoh1r3sFLxN6iHw.Y6nGFFfzTcMkkRoW.DqGDpnh1KL11vRvuIOHWo-UgKpIfv7OloGKFhlnesdyFQrCe1Vwf-cUywiFY1ek1o7QwEf8DINlUba-c0UKCETr1j81n8gPIOD2tZge3Xo27vuMDCbo_6owp9qalKuMZ6pGDbky6B6A.KJAPSHgTfe1nCDQvf4X-kA',
                                                    '6530667734002399' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.V3uLw_9PiDWZ8eriLVAdo8eePLgMwzsSoN5FTFXyOjExZTZEHaS169mbLv2B0LYw-xkJO4qhc0p-cmcYRcuoOj_XyWWsbmUmDDVOxoA1sCSJ-EoPyjdnEj1tkHZubPHeNw1u1z_n5gXEclm04RCCLVIxR5bZYBT5b812hvNeIqLmi8Jz6Ub6DDqbz0jnOZW6VmVrLtksiTc71qLFE5Tm-SkYNMdiHmgmD0uvE3cPcmKVtI4mtXzebCzAgLFi2ct2GcHMwmS5KaaYWCDwggIYt5qeRT45dTN4o0jD84rmi18QGp-3LZe8SB8ymYCUqeH2JAylBiqf6TkuQXKIdINqUw.cBZM9sBSFYdmwVag.mqKoXrV6uPKr4BY0DBDlGclP4bhDp_h2Ti34DB3wxj8Qyrpa6KMBk6YBni3ph6FPMrGAZ0XXBGGzt1_x70-Y6P7n8OTATvSoyi7rRpZ-0u4oecBqGVFCs-b-b6BejoZcV-PrbiWWcFAv.15L4vjMuWCQ2_V25C-Oqbg',
                                                    '6530667734002407' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.TWzU4RzyURtLoThCxR1QT_hMF9cduTDgmRW_po-3UzCI7gse9QcHbEZrnrW7d3jJFppZaT8RrBhTXJ-Q21YMbtKk0v3j-Mq9vIPu1IpWsNoi1pT2jXHK3VpsYhQD1p4f4Id67X0TVQ8kSs1fwvWxkqfkp6mTFm8T8xSlFz8pnD5it4-UbjkWXMHam63I08TGMEsKBOeVElPk8hNYexBUDQfAC_x04VqiBQ6wOa2IwHwfsctTi7CCDLbAJdN7fo0jBywor6DrljIM3vV-Qj-pG0F83pMUAMuISmDZaY0_PDj_CPdsIWHmwlOzIufZcv972fLKPp4V3MwPIukBn07ptQ.ivyVGuyud4w5gMJG.4QDF5-gIAdjhEkSxzRVBCJraymyVb4osuI19WLLq53Z3FXVYjq3a0DC0qczOeGQjp6NfNvTr1Vk8N4WJ8r1P1M1OxlyJ6-aHGQltoxUM9-skYFYoloit5mCkgpmEa4k0BezUK7dpiYIF.Zfu2bhgR-g_kfA9x3bunaw',
                                                    '6530667734002225' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.dE82moQSKVibkBzCF4Dlh685gJcFl6xjqn6tzUP9L8O_evKAIFBqR2sDOoj-YjCAmOptsDZNDN9K9J96CdqFQmjz1W3b9KYpEJINySJQKBDngYyRh1tN-oKppgYo9u-ZELI4rXKFYChkLo9G6_drLwXp66Yn7jMU4y5g1jm-pw7Q_EiFhiSqg9tfFTmjt_ueh3QTdkFNUYm8Iw5yjI-7GaMIcGhmin6ZO2PxoiyIoDn0ToSPWmMPIlT_OTtotueWX0z4DNsLD-zESL0rVBw7cgf0SQXSkXGTENg_by8jz-E4JnnFHwRXZRuqy-E5ccZuSJwdSaceBY-HLuqY9kTs9Q.hpoMjLKtiYbCUac_.d0AhrGShC3pIYsULsYN-XJ99kATvTnzkPmEPzlguUtPfGh6t3Cysy-Qq5yi107gkrqyHbTPvs3dc9gLeN08M8ZQpw44DkEx0FWkFQIYuSleVuvqI3HdFfZRhRLI7jJYOM4g2m4UgcVM2.pOhyHTi4YY-erOBnoktxSw',
                                                    '6530667734002571' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.K-I9-ZEV8tMvUmiUQrMPz6ierPVvUx85Dmq4NBHlgVSTLWIhnOO0MyDntYnZ0_maq4IFlH3itJ2L2m8uww6uTRNJd1HTkDFwMLAOpQACUDAvHaihfsKFPYX-J1I54bXkzvsuUSt9LnV8Ln2LsN9FW7KqfBz3WcGBNziC8I4eR4Cc0LdX_H8oOxTZohk4qwKLYFqU4X00zkmF97Q7ho5GXyaWT2FA2w9kpejy_Pe1HObl0nh_dSnCIs3KyQr9-7wYVCODhr5FMBJJGTR-45lCUgZLgzHqtZGX3K26x10BLWRrXvZj2m5ouSTpgmU8h-vfapZWDwRg6UrfseduQglrmA.Vx12HpWooVv_qN9B.z-tyEFypmuzyn2EXFUSFOhPfZrga0kUgFoGfWaOB1VxXKj7yyrhXeDjwM237d15QiFgw3eXr6AaKu6I_5V5Apdcmrv26CRdQZOX4zsPxynfvtbx6yc8C_zQUhnLMJmqgx3vVXJmpTT8q.amQCHyuOQft2ynbgcxuYsw',
                                                    '5405290001572012' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.fCa13uyvm7qQRvRjlaUQxNF_OotRYuVqi22FE6CSy2o6Yhr4cHD7lXo1hSO6AN0z7Nq6hXGAbDCd9DHY28OOMmkl5PVlVuHTLA4wJUHTfuw9LA8eADDUxRgMRD9UGoPKIoJ1eMwdP1n4a50lnXZ2XmRR_VkSNcZijD6-7umhnj1BWxsa-R6tovuehPog3KAhVhZQhHL5shDiMkuVxTEqJ02n5NHoGQVycXB8XdLz2db8UTs8GAwN1RotlBiufVj0KPBxhtc98pAfiq3OHBeX50Y728b3KdudVqiSGMxnAOp6qUXE_Ozv6ZEUnEJnxGZzt-C6Ec4zqdRp6xaxOouVAA.DfHZAnVA869bZ02C.x4K3dXMBCd_bsTzu1yx0atd4aDVZxj9QHjinvDzmuD2IwSMuaw_pPnk2kRlSbJEI4cVW5dRgVQRgMc__8hVHjNUgUXS0c1giowHeTK8gnmGtJAdDJb5uZXILPgVRzqrYh4FQL_UXWnUM.8bM8I7aNBOgWPlYJJnx3nw',
                                                    '5534187104007207' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Fm8C929m7TIiAtdLHfE7oM3LdDHjLjWMKRd0zM49BzkxuCOEc3EL8wJGq9JxRl-U0ZjfZfj6nHfr1v5mj-1xQZoA2K0R9HSeVVhz_hzJpdBKRrTukLY5VQqr-RxCLn3s9K9QtTWPnERJUbLKxSv_3N7uFqAA0lDaxoBq0fzQA-YEmWX9bwXoCdOPcyyq3ND4uz6r0XXQQ5QYg-SzdEkCCwt6hjB4DFfZRJT-lkF0oHNIehHKWq8QFj0O90GD8-8ZIEy2rHzpyw87BbQc-3oJXAVaBsveWOMwz_8NaG0kuaE_hxoP-5NRY9MWeLfRvT6fRso5-Y90XEBBEUNfecnTnA.p6xB3eKWRmA-GxFO.yN1dbsRD6k3s86o8IhF8uXyOTPNc-guxs6Q0wKvGgBw1sQzN7ZE9ZVMsLj78a6Vj-rNx48K8o5ayzgnQqfHZ3wzjBM-zW2bszt2xfRjVwNvyjpPlAgS9X6hyNtu_XLFmZ2qqFvbFtzKb.cdV5IlZgCkellihWaPKhIg',
                                                    '5423687094000108' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Yk9zs1K-j86b4zVsjsR6PyUhBhCNP3TlSWOWfALv5P4oAy-j_GVlMO5aRvsZAniLq438hLO20q98wWBiRODPBjDqWcZxmZNR3M4aJBHN8Ii8WDwPS27Ur4kpic_-b3hdtteuxDwxX8V6i71ApTZjjj9_d8O0S2QPpn6fyhp6dqkk3HGaEgEqPLT_PIr2K6E6mwIWcJo4HgneXb7QgqzSdS3FDSqog0GoD3lOFhCC5JjG-Hey2mxrWwZ8we-MdPJlCMXSHoQ47kFLzPeuXqRG0KeeYA0Vkh9LPM1JYRDuR2eQCMG24ER0Dp1NhbvJZM8paHVvY90UIFN0XEmXLMiOAA.E5PDKRiKmzpXa1qF.q_VLYaYSKy_T-Zib0vIGDe2O2Gu688fEkNdS4WY4bJ_fKf_-4w23GTlOkvrOWJBsX7_SO0UJTdpDesZVdzbo5o5nODfjh9Fgjv5-SvtAExjRQoIJFVECjzhr8LQ7P4FBB0xO-atC-pR6.2nL_lBmSTKphjzo5Y6pi4A',
                                                    '5405290002723010' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.d2JqXLjlEaGJePbL8YaocEVdHJwHMrA07zLABbnyFqjmT0k7LmidUVkAru_xFbKvyX9iztqZ1_-wS6v0su-DW8P7gTm-lYbPa6SpFagNLvrTpSCNLvhoz4-8px37pP9OC8lO7lBc2GXcDs3zz_S-bN-_lQsAvcKA8JJBbU9TYwEXn9Jgv50KKcZd4zG5xYSO02AEGqdEGzYh6iKTdVYgAIJVpclV33qoBlVsApB9eIBUmxXs5QEZBYugwAuyRDCtQkCvYPsiYUQa904ETmnquq2dO5X0iCBABX-UugVoBj4_Mg8uTxfVZpQ-rarqNg9_aFkS49V3aoHdYLy4VGo19w.DQkzXLWjgmD7tJNN.xec6IggeA0VErGE4gwShhWHwgze3h3NghnZmcs3Kh6CN0QMnjbTyJdnCaIXwR4dt5EKiYcXALiProT8AU4ki0W_2j6wicuR_O9_kH-yt5SFdd6RFbBtBZ6lN9MZPvN4L4BDfb4B0d8K3.5AfTZoUWSBFTyWDh76X6Mg',
                                                }
                                            
                                                v1_2_orders_surcharge_headers = v1_2_orders_mercpref_headers.copy()
                                                v1_2_orders_surcharge_headers["Bd-Timestamp"] = decryption.bd_timestamp()
                                                v1_2_orders_surcharge_headers["Bd-Traceid"] = decryption.bd_traceid()

                                                v1_2_orders_surcharge_payload = '{"mercid":"' + mercid + '","bdorderid":"' + bdorderid + '","amount":"' + amount + '","bank_id":"NA","payment_method_type":"card","txn_process_type":"3ds","product_id":"DIRECT","card":{"card_start":"' + card_start + '"}}'

                                                v1_2_orders_surcharge = requests.post('https://api.billdesk.com/payments/v1_2/orders/surcharge',data=v1_2_orders_surcharge_payload, headers=v1_2_orders_surcharge_headers)
                                                if v1_2_orders_surcharge.status_code == 200:
                                                    # print(v1_2_orders_surcharge.text)

                                                    transactions_order_payload = '{"mercid":"' + mercid + '","bdorderid":"' + bdorderid + '","issuer_response_type":"billdesk","itemcode":"DIRECT","bankid":"NA","authentication_type":"3ds2","3ds_parameter":"merchant","txn_process_type":"3ds","payment_method_type":"card","device":{"browser_tz":-330,"browser_color_depth":24,"browser_java_enabled":false,"browser_screen_height":720,"browser_screen_width":1280,"browser_language":"en-US","browser_user_agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36","browser_javascript_enabled":true},"jwe_card":"' + card_dict[card_no] + '","amount":"' + amount + '"}'

                                                    transactions_order_headers = v1_2_orders_surcharge_headers.copy()
                                                    transactions_order_headers['Bd-Timestamp'] = decryption.bd_timestamp()
                                                    transactions_order_headers["Bd-Traceid"] = decryption.bd_traceid()
                                                    transactions_order_headers["Referer"] = 'https://pay.billdesk.com/web/v1_2/sdk'

                                                    transactions_order_cookies_dict = web_v1_2_sdk_cookies_dict

                                                    v1_2_transactions_order = requests.post('https://pay.billdesk.com/web/v1_2/transactions/order',data=transactions_order_payload,headers=transactions_order_headers,cookies=transactions_order_cookies_dict)
                                                    if v1_2_transactions_order.status_code == 200:
                                                        # print(v1_2_transactions_order.text)

                                                        v1_2_transactions_order_text = v1_2_transactions_order.text

                                                        url = decryption.get_string_between(v1_2_transactions_order_text, '"href":"', '",')
                                                        creq = decryption.get_string_between(v1_2_transactions_order_text, '"creq":"', '"}')
                                                        
                                                        print(url)
                                                        print(creq)
                                                        
                                                        if url and creq:
                                                            bank_card_type_flag = ''
                                                            final_resp = ''
                                                            if 'https://secure-acs2ui-b4' in url and 'wibmo' in url:
                                                                bank_card_type_flag = 'sbi'

                                                                cookies_text = get_cookie(url,creq)
                                                                # print('Cookie text : ',cookies_text)

                                                                cookie_dict = {
                                                                    '__cf_bm' : decryption.get_string_between(cookies_text, '__cf_bm=', ';'),
                                                                    '__cfruid' : decryption.get_string_between(cookies_text, '__cfruid=', ';'),
                                                                    '_cfuvid' : decryption.get_string_between(cookies_text, '_cfuvid=', ';'),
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
                                                            elif 'https://secureicici-cr1.icicibank.com' in url:
                                                                bank_card_type_flag = 'icici'

                                                                payload = f"creq={creq}"

                                                                headers = {
                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                }

                                                                final_resp = requests.post(url,data=payload,headers=headers)

                                                            if final_resp.status_code == 200 and final_resp.text:
                                                                print(final_resp.text)
                                                                print(final_resp.headers)
                                                                                                                        
                                                                otp_post_resp = ''
                                                                if bank_card_type_flag == 'sbi':
                                                                    final_amount = decryption.get_string_between(final_resp.text,'Complete Payment of Rs. ','</h1>')
                                                                    print('Final amount : ',final_amount)
                                                                    if float(amount_entered) == float(final_amount):
                                                                        # return 'Success', f"✅ Process successfully completed and OTP sent for {cn_id}", ['1','2','3','4','5']

                                                                        time.sleep(10)

                                                                        # ph_no = '8905985512'
                                                                        card_last_four = card_no[-4]

                                                                        sms_url = 'http://159.69.88.103:4432/?code=otp'
                                                                        sms_payload = '{"code": "otp"}'
                                                                        sms_resp = requests.get(sms_url,data=sms_payload)
                                                                        sms_resp_txt = decryption.remove_unicode(sms_resp.text)

                                                                        soup = BeautifulSoup(sms_resp_txt, "html.parser")
                                                                        rows = soup.find_all("tr")

                                                                        for row in rows[1:]:
                                                                            cols = row.find_all("td")
                                                                            if len(cols) >= 4:
                                                                                our_number = cols[2].get_text(strip=True)
                                                                                message = cols[3].get_text(strip=True)
                                                                                if ph_no in our_number and final_amount in message and 'UGVCL' in message and card_last_four in message:
                                                                                    break
                                                                        
                                                                        print(our_number)
                                                                        print(message)
                                                                        otp = str(message).split(' ')[0]
                                                                        print(otp)
                                                                        # return 'Success', f"✅ Process successfully completed and OTP {otp} sent for {consumer_id}"

                                                                        payload = {
                                                                            'otpValue' : otp,
                                                                            'creq' : creq,
                                                                            'acctId' : '',
                                                                            'formReqType' : 'SUBMIT'
                                                                        }

                                                                        headers = {
                                                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                            'Content-Type' : 'application/x-www-form-urlencoded',
                                                                            'Referer' : url,
                                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36'
                                                                        }
                                                                        
                                                                        otp_post_resp = requests.post(url,data=payload,headers=headers,cookies=cookie_dict)
                                                                    else:
                                                                        return 'Failure', f"❌ Amount in portal not matched with amount entered for {cn_id}", []
                                                                    
                                                                elif bank_card_type_flag == 'icici':
                                                                    final_amount = decryption.get_string_between(final_resp.text,'<td>INR','</td>')
                                                                    print('Final amount : ',final_amount)
                                                                    if float(amount_entered) == float(final_amount):
                                                                        # return 'Success', f"✅ Process successfully completed till pin page for {cn_id}", ['1','2','3','4','5']

                                                                        time.sleep(5)
                                                                        
                                                                        pin_dict = {
                                                                            '5405290001622015' : '074960c3e27ffae5f5d6b2eee2a0a524502d3c2ca1abc8b64483a48033870c3c',
                                                                            '5405290001513008' : 'a014779571ee693e2be43be83ad0d9ad5dd72d329b53944b55d00e7bf0faef61',
                                                                            '5405290001626024' : 'a014779571ee693e2be43be83ad0d9ad5dd72d329b53944b55d00e7bf0faef61',
                                                                            '5405290002734017' : '00c2e565feadb3dde2df801773f199cc77849327a979a6e5ffe95918e343fcf7',
                                                                            '5405290001572012' : '6f5f2b7994bbdc7ed89ddce8614ba4a0fe70ace35a9e06f489a549f6a40f4e17',
                                                                            '5405290002723010' : 'a070d93c9d300a81f80bbeee813bbfac1451c04c013337e521f4aea249ed976e'
                                                                        }
                                                                        payload = f'staticPinValue={pin_dict[card_no]}&creq={creq}&acctId=&otpTrigger=false&forgotClick=false&activeSection=staticPin&formReqType=SUBMIT&isOtpHashed=true'

                                                                        headers = {
                                                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                                                            'Content-Type' : 'application/x-www-form-urlencoded',
                                                                            'Referer' : url,
                                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                                        }

                                                                        otp_post_resp = requests.post(url,data=payload,headers=headers)
                                                                    else:
                                                                        return 'Failure', f"❌ Amount in portal not matched with amount entered for {cn_id}", []
                                                                
                                                                if otp_post_resp.status_code == 200 and otp_post_resp.text:
                                                                    if os.path.exists(PAYEMENT_LOG_FILE):
                                                                        with open(PAYEMENT_LOG_FILE, "a", encoding="utf-8") as f:
                                                                            date = datetime.now().strftime("%Y-%m-%d")
                                                                            f.write(f"OTP Status: Success , Status: Failure , Consumer Id : {cn_id}, Date: {date}\n")
                                                                    
                                                                    print(otp_post_resp.text)
                                                                    
                                                                    url = decryption.get_string_between(otp_post_resp.text,'action= "','" >')
                                                                    cres = decryption.get_string_between(otp_post_resp.text, 'name="cres" value= "', '" >')
                                                                    if cres:
                                                                        payload = {
                                                                            'threeDSSessionData' : '',
                                                                            'cres' : cres
                                                                        }
                                                                        print(payload)

                                                                        if bank_card_type_flag == 'sbi':
                                                                            headers['Referer'] = 'https://secure-acs2ui-b4-indmum-munmdc.wibmo.com/'
                                                                        elif bank_card_type_flag == 'icici':
                                                                            headers['Referer'] = 'https://secureicici-cr1.icicibank.com/'
                                                                            
                                                                        responseprocessor = requests.post(url,data=payload,headers=headers)
                                                                        if responseprocessor.status_code == 200 and responseprocessor.text:
                                                                            print(responseprocessor.text)
                                                                            responseprocessor_text = responseprocessor.text

                                                                            def extract_values_from_html(html_content):
                                                                                """Extract msg and orderid from HTML content"""
                                                                                soup = BeautifulSoup(html_content, 'html.parser')
                                                                                
                                                                                # Find the form inputs
                                                                                msg_input = soup.find('input', {'name': 'msg'})
                                                                                orderid_input = soup.find('input', {'name': 'orderid'})
                                                                                
                                                                                if msg_input and orderid_input:
                                                                                    msg = msg_input.get('value')
                                                                                    orderid = orderid_input.get('value')
                                                                                    return msg, orderid
                                                                                else:
                                                                                    print("Could not find msg or orderid in HTML")
                                                                                    return None, None

                                                                            # Extract values from HTML
                                                                            msg, orderid = extract_values_from_html(responseprocessor_text)
                                                                            
                                                                            if msg and orderid:
                                                                                print("Extracted values:")
                                                                                print(f"msg: {msg[:50]}...")
                                                                                print(f"Order ID: {orderid}")
                                                                                print("-" * 50)
                                                                            else:
                                                                                print("Failed to extract required values from HTML")
                                                                            
                                                                            payload = {
                                                                                'msg' : msg,
                                                                                'orderid' : orderid
                                                                            }
                                                                            print(payload)

                                                                            headers = {
                                                                                'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                'Referer': 'https://pay.billdesk.com/',
                                                                                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                            }
                                                                            
                                                                            apdclreceiptresponse = requests.post('https://pgi.billdesk.com/pgidsk/pgmerc/APDCLResponse.jsp', data=payload, headers=headers)
                                                                            if apdclreceiptresponse.status_code == 200 and apdclreceiptresponse.text:
                                                                                html_content = decryption.remove_unicode(apdclreceiptresponse.text)
                                                                                
                                                                                def get_receipt_excel_values(html_content): 
                                                                                    soup = BeautifulSoup(html_content, "html.parser")

                                                                                    fields = {
                                                                                        "Transaction Reference Number": None,
                                                                                        "Transaction Date and Time": None,
                                                                                        "Transaction Status": None
                                                                                    }

                                                                                    table = soup.find("table", class_="trxnTbl")
                                                                                    if table:
                                                                                        rows = table.find_all("tr")
                                                                                        for row in rows:
                                                                                            cells = row.find_all("td")
                                                                                            if len(cells) == 2:
                                                                                                label = cells[0].get_text(strip=True)
                                                                                                value = cells[1].get_text(strip=True)
                                                                                                if "Transaction Reference Number" in label:
                                                                                                    fields["Transaction Reference Number"] = value
                                                                                                elif "Transaction Date and Time" in label:
                                                                                                    fields["Transaction Date and Time"] = value
                                                                                                elif "Transaction Status" in label:
                                                                                                    # If value is inside a span, get its text
                                                                                                    span = cells[1].find("span")
                                                                                                    if span:
                                                                                                        fields["Transaction Status"] = span.get_text(strip=True)
                                                                                                    else:
                                                                                                        fields["Transaction Status"] = value

                                                                                    excel_values = []
                                                                                    excel_values_key = ['Transaction Date and Time','Transaction Status','Transaction Reference Number']
                                                                                    for key in excel_values_key:
                                                                                        if key == 'Transaction Date and Time':
                                                                                            val = str(fields[key]).split(' ')[0]
                                                                                            date_object = datetime.strptime(val, "%d-%m-%Y")
                                                                                            new_date_str = date_object.strftime("%Y-%m-%d")
                                                                                            val = new_date_str
                                                                                        else:
                                                                                            val = fields[key]
                                                                                        excel_values.append(val)
                                                                                    
                                                                                    return excel_values

                                                                                excel_row_data = get_receipt_excel_values(html_content)
                                                                                excel_row_data.append('')
                                                                                excel_row_data.append(final_amount)
                                                                                excel_row_data.append('')

                                                                                # write to html
                                                                                with open(f'{receipt_path}/{cn_id}.html', 'w', encoding='utf-8') as f:
                                                                                    f.write(html_content)

                                                                                # write to pdf
                                                                                def convert_html_to_pdf(html_content, pdf_path):
                                                                                    try:
                                                                                        pdfkit.from_string(html_content, pdf_path)
                                                                                        return 'Success', f"✅ PDF generated and receipt saved at {pdf_path} for {cn_id}", excel_row_data
                                                                                    except Exception as e:
                                                                                        # Print success message even if there is an error
                                                                                        if 'ProtocolUnknownError' in str(e):
                                                                                            return 'Success', f"✅ PDF generation attempted. Please check {pdf_path} for output for {cn_id}", excel_row_data
                                                                                        else:
                                                                                            return 'Failure', f"❌ PDF generation failed: {e} for {cn_id}", []
                                                                                
                                                                                pdf_path = f'{receipt_path}/{cn_id}.pdf'
                                                                                print(pdf_path)

                                                                                return convert_html_to_pdf(html_content, pdf_path)
                                                                            else:
                                                                                return 'Failure', f"❌ Receipt not found for {cn_id}", []
                                                                        else:
                                                                            return 'Failure', f'❌ Response Processor not found for {cn_id}', []
                                                                    else:
                                                                        return 'Failure', f'❌ Cres value not found and invalid otp post for {cn_id}', []
                                                                else:
                                                                    return 'Failure', f'❌ Post response after sending otp not found for {cn_id}', []
                                                            else:
                                                                return 'Failure', f'❌ OTP not sent for {cn_id}'
                                                        else:
                                                            return 'Failure', f'❌ OTP/PIN page url and creq not found for {cn_id}', []
                                                    else:
                                                        return 'Failure', f"❌ Order response in billdesk portal not found {cn_id}", []                                            
                                                else:
                                                    return 'Failure', f"❌ Surcharge response in billdesk portal not found {cn_id}", []                                                    
                                            else:
                                                return 'Failure', f'❌ v1_2/orders/mercpref not found for {cn_id}', []
                                        else:
                                            return 'Failure', f'❌ v1_2/orders/get not found for {cn_id}', []                                
                                    else:
                                        return 'Failure', f'❌ web/v1_2/sdk not found for {cn_id}', []                                
                                else:
                                    return 'Failure', f'❌ Process Payment not found for {cn_id}', []
                            else:
                                return 'Failure', f'❌ PGI Merchant Payment not found for {cn_id}', []
                        else:
                            return 'Failure', f'❌ PG request not found for {cn_id}', []
                    else:
                        return 'Failure', f'❌ Portal amount not matching with given amount for {cn_id}', []
                else:
                    return 'Failure', f'❌ Get Consumer Details not found for {cn_id}', []
            else:
                return 'Failure', f'❌ Invalid captcha for {cn_id}', []            
        else:
            return 'Failure', f'❌ Captcha not found for {cn_id}', []
    except Exception as e:
        return 'Failure', f"❌  Error : {e} for {cn_id}", []
    
# status, msg, excel_val = pay_apdcl(['064000108626','','53832','5423687094000140', '8905985512'], 'receipts')
# print(status,msg,excel_val)