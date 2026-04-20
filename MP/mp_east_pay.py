import os
import re
import json
import time
import urllib
import random
import string
import pdfkit
import requests
import subprocess
import urllib.parse
from twocaptcha import TwoCaptcha
from bs4 import BeautifulSoup
from datetime import datetime

from .headless import get_cookie

PAYEMENT_LOG_FILE = os.path.abspath('payment_status_log.txt')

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

def bd_timestamp():
        import datetime
        bd_timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

        return bd_timestamp
        
def bd_traceid():
    e = int(time.time() * 1000)
    POSSIBLE_CHARS = string.ascii_uppercase + string.digits
    t = ''.join(random.choice(POSSIBLE_CHARS) for _ in range(6))
    traceid = (format(e, 'x') + t).upper()
    bd_traceid = 'M' + traceid[4:]

    return bd_traceid

def remove_unicode(text):
    pattern = re.compile(r'[^\x00-\x7F]+')
    text = pattern.sub('', text)
    return text

# if __name__ == '__main__':
def pay_mp_east(consumer_details, receipt_path):
    ivrs = consumer_details[0]
    card_no = consumer_details[3]
    amount_payable = amount_entered = consumer_details[2]
    ph_no = consumer_details[4]

    try:
        resp_1 = requests.get('https://billing.mpez.co.in/')
        if resp_1.status_code == 200 and resp_1.text:
            def get_captcha(g_recaptcha):
                API_KEY = 'e72acf92e1a5b092e9e7a5e319beb0af'
                solver = TwoCaptcha(API_KEY)
                sitekey = g_recaptcha
                url = 'https://billing.mpez.co.in/'

                try:
                    result = solver.recaptcha(sitekey=sitekey, url=url)
                    return result['code']
                except Exception as e:
                    exit(e)
            
            captcha_code = get_string_between(resp_1.text,'data-sitekey="','"')
            g_recaptcha_response = get_captcha(captcha_code)
            if g_recaptcha_response != 'CAPCHA_NOT_READY' and g_recaptcha_response:
                headers = {
                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                    'Content-Type' : 'application/x-www-form-urlencoded',
                    'Referer' : 'https://billing.mpez.co.in/',
                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                }

                payload_dict = {'ivrs':ivrs,'g-recaptcha-response': g_recaptcha_response}
                payload = urllib.parse.urlencode(payload_dict)

                getinsbill_resp = requests.post('https://billing.mpez.co.in/GetInsBill', data=payload, headers=headers, allow_redirects=False)
                if getinsbill_resp.status_code == 302 and getinsbill_resp.text == '':
                    getinsbill_resp_headers = getinsbill_resp.headers
                    # jsessionid = get_string_between(getinsbill_resp_headers['Set-Cookie'],'JSESSIONID=',';')
                    # print('JSESSIONID', jsessionid)

                    cookies_dict = requests.utils.dict_from_cookiejar(getinsbill_resp.cookies)
                    jsessionid = cookies_dict.get('JSESSIONID', '')
                    
                    instantbill_headers = {
                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                        'Referer': 'https://billing.mpez.co.in/',
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0',
                    }
                    
                    instantbill_cookies = {
                        'JSESSIONID': jsessionid
                    }
                    
                    instantbill_resp = requests.get(
                        'https://billing.mpez.co.in/instantbill.jsp',
                        headers=instantbill_headers,
                        cookies=instantbill_cookies
                    )
                    if instantbill_resp.status_code == 200 and instantbill_resp.text:
                        # print(instantbill_resp.text)

                        soup = BeautifulSoup(instantbill_resp.text, 'html.parser')
                        # value = soup.find('input', {'id' : 'input4'})['value']
                        # amount_payable = value
                        # Extract captcha from instantbill.jsp response
                        captcha_code = get_string_between(instantbill_resp.text,'data-sitekey="','"')
                        if captcha_code:
                            g_recaptcha_response = get_captcha(captcha_code)
                            if g_recaptcha_response and g_recaptcha_response != 'CAPCHA_NOT_READY':
                                # if amount_payable == '0.0':
                                payload_dict = {
                                    'ivrs': ivrs,
                                    'advamt': amount_payable,
                                    'mobile': '',
                                    'email': '',
                                    'g-recaptcha-response': g_recaptcha_response,
                                    'paygw': 'HDFC'
                                }
                                payload = urllib.parse.urlencode(payload_dict)
                                # else:
                                #     payload_dict = {
                                #         'ivrs': f'N{ivrs}',
                                #         'mobile': '',
                                #         'email': '',
                                #         'g-recaptcha-response': g_recaptcha_response,
                                #         'paygw': 'billdesk'
                                #     }
                                #     payload = urllib.parse.urlencode(payload_dict)
                                
                                getbill_headers = {
                                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                    'Content-Type': 'application/x-www-form-urlencoded',
                                    'Referer': 'https://billing.mpez.co.in/instantbill.jsp',
                                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                }
                                
                                getbill_resp = requests.post('https://billing.mpez.co.in/GetBill', 
                                                        data=payload, 
                                                        headers=getbill_headers, 
                                                        cookies=instantbill_cookies, 
                                                        allow_redirects=False)
                                
                                if getbill_resp.status_code == 302 and getbill_resp.text == '':
                                    headers.pop('Content-Type')

                                    billdesk_resp = requests.get('https://billing.mpez.co.in/hdfcbilldesk.jsp', 
                                                            headers=headers, 
                                                            cookies=instantbill_cookies)
                                    if billdesk_resp.status_code == 200 and billdesk_resp.text:
                                        msg_value = get_string_between(billdesk_resp.text,"name='msg' value='","'>")

                                        if msg_value:
                                            headers['Content-Type'] = 'application/x-www-form-urlencoded'
                                            headers['Referer'] = 'https://billing.mpez.co.in/'
                                            
                                            payload_dict = {'msg': msg_value}
                                            payload = urllib.parse.urlencode(payload_dict)
                                            
                                            pgimerchantpayment_resp = requests.post('https://pgi.billdesk.com/pgidsk/PGIMerchantPayment', 
                                                                                data=payload, 
                                                                                headers=headers, 
                                                                                allow_redirects=False)
                                            if pgimerchantpayment_resp.status_code == 302 and 'Location' in pgimerchantpayment_resp.headers:
                                                processpayment_url = pgimerchantpayment_resp.headers['Location']

                                                final_headers = {
                                                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                    'Referer': 'https://billing.mpez.co.in/',
                                                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                }
                                                
                                                new_cookies = requests.utils.dict_from_cookiejar(pgimerchantpayment_resp.cookies)
                                                cookies_dict.update(new_cookies)
                                                
                                                processpayment = requests.request("GET", processpayment_url, 
                                                                                headers=final_headers, 
                                                                                data={}, 
                                                                                cookies=cookies_dict)
                                                if processpayment.status_code == 200 and processpayment.text:
                                                    # print(processpayment.text)

                                                    flowconfig_content = get_string_between(processpayment.text,'"flowConfig":','let flow_config = {}').replace('};','')

                                                    if flowconfig_content:
                                                        mercid = get_string_between(flowconfig_content,'merchantId":"','",')
                                                        bdorderid = get_string_between(flowconfig_content,'bdOrderId":"','",')
                                                        authtoken = get_string_between(flowconfig_content,'authToken":"','",')
                                                        returnUrl = get_string_between(flowconfig_content,'returnUrl":"','",')
                                                        crossButtonHandling = get_string_between(flowconfig_content,'crossButtonHandling": "','",')
                                                        
                                                        payload = {
                                                            "merchantId": mercid,
                                                            "bdOrderId": bdorderid,
                                                            "mandateTokenId": '',
                                                            "authToken": authtoken,
                                                            "childWindow": 'false',
                                                            "retryCount": '0',
                                                            "returnUrl": returnUrl,
                                                            "showConvenienceFeeDetails": '',
                                                            "savedCards": '{}',
                                                            "netBanking": '{}',
                                                            "referenceIdsConfig": '[]',
                                                            "crossButtonHandling": crossButtonHandling,
                                                            "prefs": '{}',
                                                            "isBackwardCompatible": 'true',
                                                            "flowType": "payments",
                                                            "merchantBanner": 'None',
                                                            "themeConfig": '{}',
                                                            "showSingleColumnSdk": 'false',
                                                            "target": '{}'
                                                        }

                                                        headers = {
                                                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                            'Content-Type' : 'application/x-www-form-urlencoded',
                                                            'Referer' : 'https://pgi.billdesk.com/',
                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                        }

                                                        sdk_response = requests.post('https://pay.billdesk.com/web/v1_2/sdk', data=payload, headers=headers) 
                                                        if sdk_response.status_code == 200 and sdk_response.text:
                                                            payload = '{"mercid":"' + mercid + '","bdorderid":"' + bdorderid + '"}'
                                                            
                                                            headers = {
                                                                'Accept' : 'application/json',
                                                                'Authorization' : authtoken,
                                                                'Bd-Timestamp' : bd_timestamp(),
                                                                'Bd-Traceid' : bd_traceid(),
                                                                'Content-Type' : 'application/json',
                                                                'Referer': 'https://pay.billdesk.com/',
                                                                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                            }
                                                            
                                                            get_resp = requests.post('https://api.billdesk.com/payments/v1_2/orders/get', data=payload, headers=headers)
                                                            if get_resp.status_code == 200 and get_resp.text:
                                                                headers['Bd-Timestamp'] = bd_timestamp()
                                                                headers['Bd-Traceid'] = bd_traceid()

                                                                mercpref_resp = requests.post('https://api.billdesk.com/payments/v1_2/orders/mercpref', data=payload, headers=headers)
                                                                if mercpref_resp.status_code == 200 and mercpref_resp.text:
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
                                                                        '6530667734001938' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.KHVWxQKNRnLJcAKzY0BDCQuJbkqRNYJ9ic3nVal9hqSyDCHqYzeLlh9PLu7MqffVSBK_dQw-LhqMp8VZxDiujyPLIos1DE6NG0i0VvGF83JgGBax3D8TcGYlLk1cuaa0Tuv2HhCehGW4C7hKqtIkzVOZmFJvM4T9_QLxkNYjrKOM0l6BANicjiFHjUaKKKDO6CJPDbJuMPqMaI3f4xjkjBrxnSX5EXOTehXW5519wWEmsFepcK4edpBkfTyNcH7UCaxE1Ign-2r3bFXFqstw-WcRbDHe5jL-RUuylOXVW60GOw76pVSmKMvq9xU262Q3y8f219MJVv6diUwrl7daGQ.GGOyczXa2OpfmGBH.M8rtF9UkwWmKKk5hOwiSUopeabis6JGIQ3Lzn9nfq77cB0P-1tbF89KazbA2q6Bcv6cnVq1GJV5n9LeW-lG55xIPRK-PvQBRfcdHhErwsqe3QjBT7tu8B_-rdPvn0LlHd5WT0Q4Tmf3lUCZHW0Y.mqNv6knTzW66xJCBCFEkrg',
                                                                        '6530667734002068' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.AC4Muw2n0EQExodpyPK9ZJv52PMnnvYUuDMIxsWIfJFV2KB3cf_QwudMlGwxA3TMWXSAuCnuDXB-tjkSJTGvMbbyX1O9nRksblzRvvsY9jBl48PeN6UjUBVKmwbjcnQa8CQ6Ln_blcuMaD4qRngPyhSIl16-HeFBFkLTxw939MAy-hrV5P1Mo4HddmEoSFMgrfuprRVN7nLLdma4HCh3R92U7diLUTcd_xDirN9EiM7JASLnJxSR1t6spVYg5tXo1RAzf3ruT9RTBXhKInIQWgB1pKJq8a6Djnec-KDxLWUXTfKG841vedXDhmJuOCOnUqOUiW4LnF6z7MGGdR_Reg.gonTEtFnwIHa7oTz.vRZ1jgHhClHykYpOMUYCLfcoQOWXQjZDaDMRM8WX0Fw2aGyL9xDXFfpVY39F1BQLXtkxm91TwX1PMJ1_jNQ5rCYbzXC3i1x_vqnbkg2643XlQGaj4JVxatqEoZeyTCGePXVG_BJCrkKlf4rZjpVKJ32go31DY_QY.WhqN1m4NVQgCnVeMvKkb0w',
                                                                        '6530667734003777' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.bs9kBNX9k3i4H1sxvCcSSIol6JH-i28tVWK0w4tnG-gte2FCcga47WIQqt8ZU9PRMH5ikE11u_HF8BsOGU02gDrIQy05Kp89jeyxTVptP29dHuRNX9zOfmqboF6YDQ9oeJOPjPz0sEjg90aBqddxAtnp1GKKiUj4nqNN-8T0wJQcdvqE10WJZBazW5r3THbvVWazHR_1CN0UsJm_x7dllesSmGjfr8KEQtHrLa8nRCSwjX0sBxyywWkTTdn3CVL-qe3XiR0Bc3gbfOOuab1mI_MuNBxvpImZpjlN4rlF_qvtlBzMjmwSYPnXV8v5y6rCrdxFcpc9mQ1pwF9unUn9OA.WVH-Yoyc0W60Zw_f.8SS5P2G3EiKqiJZuPwnRyvFITTOiG9XK7hqYKrVqZbqpDDoHxBYlG-NsCInEFfpNgST17jM-CyxiQAk4lGyeZ7teRbZ_b9wWXzJWpVoQT23_OxK93lmz_BHG2CFy_fqnlQTYT8GFY2i2J973-HcRV8k.25e9Vlvwss7_2ss0l1RXNQ',
                                                                        '6530667734003801' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.RiEhDGEKfAZK45yO4D-1AVaqc4Ya4Ve4_FFbcY9AjDXrEUNkuBmzP9cybweJ3RnM6dFlnbhSkIZ-0mnVn78khxN_nWYtgneSpHIxNM8pPcQSZg4rQdiV4_b6GoLlaMJgH9QRgZ804jrsNAg4XohB0RMCXA1PzCx6C5tXAvu9qANqCN6_r7P5RsPPm_ntCcP4F8Dgm4D9pkn0JujnV1wB9ayX5jLGllnn3xK8DGTs9vhu_BrNteReoBL1svlEryTNaRLpUFo_o1xHa4CR8J1a7GM6yFR4ISY2m7et6LUopMDRxV5k3wOaYYDxy3eJDdCatvFQ7nfP515htzUjnO85bg.NlItYbS8KtqwV2uB.93CAJAlSPhepYoXKIBAHXg00kbifWYUXy6MXg60kVcUN7ABV11YpW-mU1T8Hzis2cVCUmvGoKYWxwqdzpJArREo-UnM2YHllSQpbOeJZ2HtAcjK2PBFnSXs8p3UhdvxKNE5VfHe5KztLGZvUtg.4eYHGd0-nUpCqk3EoIy-9w',
                                                                        '6530667734004031' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.BuBLMu6qbBx_sVtcj-UfHSlYHunrSLQrS5ftCnLOomlCKSDase-5ly6UMjLXSLjZcbdP3oht7ladoR2da5Vy_ZfXtqzEL6FUKsbCjWjHhP0GZNJLBcn7PA1dF5SpwItXLg6YH5F7yux_qgPpX1_4LfKX84wQpq8AoZb-TQlbFVpRYgdRV_kcHM9IG-kikzUBSZREOeftKAL32pKAuLiD177y2qtHeNzp8oX6nPt8kLKbSTdUe9RAyJs72OhMQq1ACbjYjbqBkAyVRCI9KpAb3lCdAvwfaPSJNBDfwyFBYpXuFW8v79yz55xACsvlWmlxU2B8jQfuEHLUzg8qnufSHw.CJtsb2mGRx4LHs09.Dg-r4VNxK3uPKxFRQXSnW3lc7SxUfW5SrocaPmYo2kqiwBFUwScWEoazhVvjCTS4ebMz0WeXGABQUgXHJELjErqsetw45c4kWIngBfCaQ7VoWeKmDAvzheI_yJwD0LDceHwV9HFpmyErh6LUesk3.QqjY20AK0fnZUl_PTHDIHA',
                                                                        '6530667734004049' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.MTWzCOS-9OElpVSWvUB6nCiLlmUPSPoUhMs4T6oI5de_kjcoPItFxFARIZRdmO8nqt3Crd43K3eNPgzZc8ADZVJEtl4nteCjDZGyCbkEuLfuGNtUbZPVG3WERa3v69zhJETbef-zsmukDHL1lnSCATegtd9CXlqAFWA_BFU7I6lu54gvZ2tE1yeXzIy1w6B4a7Lg8IYUF_cXa3Gak7VF5BKChRRL7VzQxusj1PI8QdtOG143_VFlyVXQwQBZm9rI29WXGRCdgCP28vqCfY_PBIa5GAfsa_mWLePRfdNRL5mjZjqzPEMc_ylANn3fjkEO9oFr9vOsbpwUbgjQw_cSBQ.yNixrNFS5QWZY0_k.cyB2ZlB1j091beD24FwrGK1J3WTIvguOiBtNcgPw89YR2Fdo9PERqiFuC45s_87jlgNtkAQXif1dXT9kmojePyqw97yotNppQQZ8xlJ6jlR5DvuySbHJLIoJ4dWW8_4AycamjeLxpY0g3N2voGtzDqM.mk8Aq5anq9ufQjnda3SHeg',
                                                                        '6530667734004056' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.HOOF_UNNUGIT4uzuLAzp_o9xfKnzTkFyRgQA1BJJBIDZB-VxP5EeSgHSDXPTScIrokjL10IKz8Q7G0E3NDvN_78YxKc7EiuFc-flQulLS4j_w_cnHGyE7kkpWyZLArNcOscNDTK1X7UsFKZV8Xiqu5Fh1WvumeAMJWKMAd1Tb57kzUmE-L6ht9IvRGdGaoVl996wlGyQvRNn-_tNPAkx9U9e1NzFWsoFKgTAaMppvm9swgYeVnQk-GLLw8iTP31ikoXXoEhd4BMdFkuZyNomY58bTyUF29MyEJ94T10ENmlMkRqmcGzdPMDNtxVN3gws63kxmiVBrKQJ4rrNIqkY4w.VR739roNcJ3Yq2W3.ZYHJ46hNFNJLiIHqjtIosAOa2pTAy7C9vCFzNeLO08uBAPyWGIWF1J4lppUVXykRZbaxRHo-xWQGy8JNOMsM6_eYsMOL5qEkbofHTF7zYbDlqRKBjuQtmerS19PNf7BwjW_XhA3iNptyqQzmyl-VkOSdvg.WlyXJiaMoSrK1pgTVEYVzQ',
                                                                        '6530667734004064' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.c23d-FrdwHIw5WnlJZVyRes6y6gev-fWDxduQP_yRrMZ0VGfryXzdT8VejNLhXddgD40bt7_zwu67bP9fu2kqqab86Si5ZfViSFXkdL867A9W75N7keFkN0HR0gk4hdbB7l_uMM8XCRWy6pGs_BFEK-NcgVT_wh4b4tklbGdz7CFVQo5qiStKX0ec2S6SDCOhdM1BjW3IsUrSRur6j_ZPN1VuJ1ynZPGtddQnjp4AF4ugn567gfs8zfCiHOyKSgy8f3ZH11XN2bawCSyy40htBfigU_DlIx6nLNEBdUo4Z4kMaFGfVHAYKDGf1WOK3qn-FJmnLtwv9FmBEM0wim6ZA.1f_REa0kL3ZqlDj4.uQL-3kFQ3M9AatBL-7VgrNgcuIcfTFCpVyROAq9H_OM0ZtPkxwIjgFSer8EWQiHHbjpNwtN_tSGu2kWZDMvxvSHlkJTg5yGz0F2b65tG3-RoxMAaqRLJQ5o2B5fuDkrsg_Refd9LEEpAGhvppFtHwA.UhxHuWkRthDxpeQWVdhunA',
                                                                        '6530667734004130' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.PKMZ39zaZ8753jwqJaxFtrm5_JyUGxVBQZvwAL6gFpRYHJxDTPShg_5j6yALT0DX3BwJSxEIskighfl_deDsMakgmkMBrfnW66nGmlJ8Srgg7Kp3pB8bm7lXCMYBkzEbRbJ_vDHChyA_woJ8QjdgRrD3dOiE-DhMCAjV1NbPb5-JaXuDcGDCK_dqtmW-MDhHk_O_UZHxYtetkWqyBzcqhbj6C_VOkt_HaxF_VF3_D6TSSVflICE28b3e8b4pAN_axeTCRzdDBIcSM2MXyOxldRNRJT3KNA0lRXeVc4n0jO0ZgWEqaapTrqjvDtMAQ-N6loY0X-TjzPMQ7qQWD0mGKw.NpebNWQmkO-vzhbB.CBwqcL4Zgw84Z-HyD9wsLXs-UEuA02nYBlT1XR-zDqrn5HM2FtYJhjH6dmQyoFb6wY4rSPn1tu3dxQBMmg1lL-SEobHtG84AYzEmBvIBzi69axhUkZafaRgnGYaV9f3NbEKRBX7bYouzQmwT2TtGTF6-2NiSbcN5R08.xy5QFp8-h5SCz8l-6XQ9cA',
                                                                        '6530667734005111' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Ksa4dVNO5uL0BjI4A8kafLfw8fVkPllsgT6rbemwjZ_gacO3WpbzC68S8S6lIOEATDUuwVjwk3PCMMbb6VCKh-U-fYRTAehE12N9iAqNLVXO3Hvfe_uW2q0mbO79vORqYRpjxxulFqcfIuc6Ow_tDoNZOrsbtFSeQKN-bE-BAVfCP7uKLmhfabIm_sGXFqH4c7n5GcoRD5tuRcCl423uUvM5_ICI3wOahhLP00gCuasfNImBvyfnmp4jpNKcNYf-eNQ83pQO_rIAxewN2gyWQXage6wtw502EvsS_skNzrBU1lAFE1rNj-7AyxNrQpCwovdDGDXHZ2Jlq3puzdmQFg.ACe_MCypyGfv0kEN.lUVyskw-GL_8MwnsL-H-BwL2sHFHALcnh7J94ABPl-yiwcBSGtWjJYz7kyzllAoF-L922ihnn0QNuN8xtj5K0xL7v2RLH3oMsiULH6PaZXgnbUIfOMbgHKQB7VNgrlT2L8ONM0b51VxTsaZXD0_bCw.DF2VRHgLxJ8Bm1mDoMe0Kw',
                                                                        '6530667734005269' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.AsmbMrzPaN3NmL4SQcUek6dX0p9xwOobZFlQv1bgHetFa9x9sz_E4sCnJpWYycDo33J97NJP-I9KfuTFUNRInALE-nDeKLXCruIGdgZpYE0zQxxktXd9pKfOPgTYdJYTvx3oP63h1P6w5UG7hfANoJotaVJWLGWkze1aWmER6qAFQx-1GVhEhqnhYoDhsXnW5LMFLYtFdZK8kxyK1nXpOLcNcmesFvMb7IW3efvlekIBlLNcQo6SD0yNzj3r-xZSzOPUUTx5aqjym2S0YJLrMmmEhNEIrHSOITojap95f0nPaowwq6LxhlURZtSpR43dMJI4UVPIyap8I4pRgjMBLw.2bcLht_9x7ZELJzK.pzsAf_0t-mts251PMUVcicgUusOOJ0iN3LRuBazFhSL-afI2CYTBWVMikwqJI2tGkY8zj2t8d9sv40QcOtzikrXs3lQvvFhgXAThdlNiIbe_nnZVxsDRPLOlPFQCXEKz-qry5beyuUqK4jXgCcI9_g.5n3qJggkHTB8Z66f4EKS0g',
                                                                        '6530667734005624' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.Fg5jrLPXJTiPFL5Mihn3YDG2vThUDx5MnZ_8aUsMCAMZp2Z8EthVxuZDbWLa39h0NvCSrInSfWJrbY-cgcJGb2q9Qd-ENze2FFwtRxrY5wgdBNnNYqDRpYT1PIJyJEedxNWdqXNqDWbA4pznvNProeMkqeu1t-fmS-F0-C0kpt4PCnfkw5yRHWplUpGyB85DfHH_5njFXlhST5-FUWTZQ7fWHAnkVW-OP-Oc0pBy--iRE2Gl5Ko1TUqv6f04_3LJHRVgFmGo8_h3cgfUt0KRQxBe5RL530SNiz0QNwFgX2Tr1Oe_N2Hj9IpszfnUjcVGPuRJ9y7iIXk9scs62WOHXQ.bwXTFAUfritz8Dt6.acVnQh52DBmFDPclEmM5cTjPeyINDhb6IgDubI69zwa32oaB5DkrKpvEoXfYWZ5RiigCgB1gApW-QIi8i-a9Kcf1i-LCkJXuNkCYsrt24ayWgFJ-_g2q3msQZFIh4NH3MUd7Rum5BI4zD4fklyL7ck8.EjTzU58eLB-kKVgdfSsawQ',
                                                                        '6530667734003942' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.OnL9SOHmEKVIz2fURYZcSVNAJd8Ny0bk8vnMmIrC5B_1AuVH-OU2XK1zvzLC6DzCjgrRJUsbDhghDH9sIuRjexS_-CWoz76WvVswoN_NLKUQo64iDu9V70gl5Pl5Ww4UIoXhtl6yni1LTZsqvymNJ_mU_NUzkPxR7CyPg68y-Yvblpd5PMasqdHMRauf1p7u2INZkh8j6cxGd3euXTe-yE9aGpNC79P4uhrX5aPiuYQMUx8SqSxr882Vdibq7t9k06X4hLUx_5io4ILD0U5hS7ehPkoYYachhjxKgmCbmX1AZk2wl1GOr1lyWKGCTbsA-TtmMYlOi_O-bYQT7-MlYw.5haj8tIBSVLA4Nnn.V6g4Ul3-Zc1O3N6dsYKymWfhmA6mUfm5DI0XzucP6oM94vYXJgOxFm7aexY-RoJ9nischy41kzmPiOKVusLQoDr4bTPKWzZ_wlr64SYIJa8qJM_VdEFVLe_6l9Jxw99FJgVck_-RZX0E-zkeEA.uZ4WAbhQcNA77t0SCT3wEw',
                                                                        '6530667734003934' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.MfsbVWQ11D-2DuvdDtC2NvPyjCnPhyodIqXs6w78QgeLmvkteuWuXmpTZFrioB2RFK16h9R3mhxSwDIbU2FTFTxcJZg2ST1MjHInGLxjPZd73OIJWCUGvopObOfFCDHcf9F6HP_tZKCZnv5j2wx0mRE4YT-aqBlqjJ0R2FRh0rbOluj7rwbmY6bAH0WMlGBDPFZIvQag22WN-deI7MQ0avgGDBlIYBE7E8bK8cZCbD4Nwet8G8Cdn7Xe1gBTmURGOpWltP6QSpnJLWCWI7VWyaNAXS1vKimD9qa6jhQ0RWfyYLlL95Lqsh03eGEp42jJfdpa6O9qLBAocokK_GKD7A.Wc2MpK-MJYx9GxUI.7eWClj8Kdoz9Wjkh4UACWyJpEqiEC9zjqci1ScOo4Wc_ms7hQjjF5UEEPXW0wHIH9AnFOjtd1fmdamzqpyOvVTgYtLhuZ4pF1vq4Kqz3Km9Pz2vTQqSliDFIBNkfMkxsCg8vECxmEqrA2uUy2OM.BUWZbKv7S7T2gpSWW1FwEg',
                                                                        '6530667734005632' : 'eyJhbGciOiJSU0EtT0FFUC0yNTYiLCJraWQiOiJwZ2lwYXltZW50ZGF0YSIsImVuYyI6IkEyNTZHQ00iLCJ4NXQjUzI1NiI6IjVSaG9iS1RWUzB5c0dKeVdERnF6ZmttbE5TeEY0NWhDMVVyLUtIaEFXV2cifQ.PHtUdFeg4iwzGiQy5Rk7GvnFCKq3I2C1ryB-6yw49z9LTSI4wZ61jcTQy-mWWqsC0dHJxoJKTIUzdkkmXuOkU1ccs5UQsYgI5-Pa8iDq-rYx-joyvj3o28OHgNivBhrW0PBES23Cfe_pvUy_1SvnVSROTBL2q2fxxFRORD5CIg33uQRvGmRWpg9ykmyRB5836-W2senXUf2Eh_bl_EeLWuwqcZO7n1ThlY45Mm8ECRAWp-u3az8qS073xYs3wPW34UOsgLkPsWLzgEjO_qrRHlnpyBBdaOOB_8e-wjM0huX4uMVy4Ik0dNacTrLN98uK0pg34nrbjWzTzivnYRKVEw.9eYxieYMurw4scA0.yte9C4uQ2QvkVkTR5N1jPJPkdnT9akPSpohMgHj4y7If9Utd2nxo_aI32K6DjWQE4xTTFJZAi37uIEqdJiwchmj3HAoQm0FvKXJ9Ly8JPCBaGMMmt8q8MZCrIAu3rCcM-JPztOmUjL849K1jg7NOk_s.UBwDvxa9Z-8kZsbKG643pA'
                                                                    }

                                                                    payload = '{"mercid":"' + mercid + '","bdorderid":"' + bdorderid + '","amount":"' + str(amount_payable) + '","bank_id":"NA","payment_method_type":"card","txn_process_type":"3ds","product_id":"DIRECT","card":{"card_start":"' + card_start + '"}}'

                                                                    headers['Bd-Timestamp'] = bd_timestamp()
                                                                    headers['Bd-Traceid'] = bd_traceid()
                                                                    
                                                                    surcharge_resp = requests.post('https://api.billdesk.com/payments/v1_2/orders/surcharge',data=payload, headers=headers)
                                                                    if surcharge_resp.status_code == 200 and surcharge_resp.text:
                                                                        payload = '{"mercid":"' + mercid + '","bdorderid":"' + bdorderid + '","issuer_response_type":"billdesk","itemcode":"DIRECT","bankid":"NA","authentication_type":"3ds2","3ds_parameter":"merchant","txn_process_type":"3ds","payment_method_type":"card","device":{"browser_tz":-330,"browser_color_depth":24,"browser_java_enabled":false,"browser_screen_height":720,"browser_screen_width":1280,"browser_language":"en-US","browser_user_agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36","browser_javascript_enabled":true},"jwe_card":"' + card_dict[card_no] + '","amount":"' + str(amount_payable) + '"}'

                                                                        headers['Bd-Timestamp'] = bd_timestamp()
                                                                        headers["Bd-Traceid"] = bd_traceid()
                                                                        headers["Referer"] = 'https://pay.billdesk.com/web/v1_2/sdk'

                                                                        order_resp = requests.post('https://pay.billdesk.com/web/v1_2/transactions/order',data=payload,headers=headers)
                                                                        if order_resp.status_code == 200 and order_resp.text:
                                                                            order_resp_json = json.loads(order_resp.text)
                                                                            # print(json.dumps(order_resp_json, indent=4))

                                                                            url = creq = url = accucardholderid = accureturnurl = session = accuguid = accurequestid = ''
                                                                            if '/flex.in.cybersource.com/' in order_resp_json['links'][0]['href']:
                                                                                cybersource_url = order_resp_json['links'][0]['href']
                                                                                
                                                                                cybersource_headers = {
                                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                    'Referer' : 'https://pgi.billdesk.com/',
                                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
                                                                                }

                                                                                cybersource_payload = {
                                                                                    'MD' : order_resp_json['links'][0]['parameters']['MD'],
                                                                                    'PaReq' : order_resp_json['links'][0]['parameters']['PaReq'],
                                                                                    'TermUrl' : order_resp_json['links'][0]['parameters']['TermUrl']
                                                                                } 

                                                                                cybersource_resp = requests.post(cybersource_url, data=cybersource_payload, headers=cybersource_headers)
                                                                                if cybersource_resp.status_code == 200 and cybersource_resp.text:
                                                                                    url = get_string_between(cybersource_resp.text,'action="','"')
                                                                                    accucardholderid = get_string_between(cybersource_resp.text,'AccuCardholderId" value="','"/>')
                                                                                    accuguid = get_string_between(cybersource_resp.text,'AccuGuid" value="','"/>')
                                                                                    accureturnurl = get_string_between(cybersource_resp.text,'AccuReturnURL" value="','"/>')
                                                                                    session = get_string_between(cybersource_resp.text,'session" value="','"/>')
                                                                                    accurequestid = get_string_between(cybersource_resp.text,'AccuRequestId" value="','"/>')
                                                                                    print(url, accucardholderid, accuguid, accureturnurl, session, accurequestid)
                                                                            else:
                                                                                url = order_resp_json['links'][0]['href']
                                                                                creq = order_resp_json['links'][0]['parameters']['creq']
                                                                                print(url)
                                                                                print(creq)

                                                                            if url and creq or url and accucardholderid and accureturnurl and session and accuguid and accurequestid:
                                                                                bank_card_type_flag = ''
                                                                                final_resp = ''
                                                                                if 'https://secure-acs2ui-b4' in url or 'https://secure-acs2ui-b1' in url and 'wibmo' in url:
                                                                                    bank_card_type_flag = 'sbi/kotak'

                                                                                    cookies_text = get_cookie(url,creq)
                                                                                    # print('Cookie text : ',cookies_text)

                                                                                    cookie_dict = {
                                                                                        '__cf_bm' : get_string_between(cookies_text, '__cf_bm=', ';'),
                                                                                        '__cfruid' : get_string_between(cookies_text, '__cfruid=', ';'),
                                                                                        '_cfuvid' : get_string_between(cookies_text, '_cfuvid=', ';'),
                                                                                        # 'cf_clearance' : decryption.get_string_between(cookies_text, 'cf_clearance=', ';')
                                                                                    }

                                                                                    payload = {
                                                                                        'creq' : creq
                                                                                    }

                                                                                    headers = {
                                                                                        'accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                        'content-type' : 'application/x-www-form-urlencoded',
                                                                                        'referer' : 'https://pgi.billdesk.com/',
                                                                                        'user-agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                                    }

                                                                                    final_resp = requests.post(url, data=payload, headers=headers, cookies=cookie_dict)
                                                                                elif 'rupay-web-v1' in url:
                                                                                    bank_card_type_flag = 'sbi_rupay'
                                                                                
                                                                                    payload = {
                                                                                        "AccuCardholderId" : accucardholderid,
                                                                                        "AccuGuid" : accuguid,
                                                                                        "AccuReturnURL" : accureturnurl,
                                                                                        "session" : session,
                                                                                        "AccuRequestId" : accurequestid
                                                                                    }

                                                                                    headers = {
                                                                                        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                        'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                        'Referer' : 'https://flex.in.cybersource.com/',
                                                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
                                                                                    }

                                                                                    final_resp = requests.post(url,data=payload,headers=headers)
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

                                                                                    # return 'Success', f"✅ OTP sent or PIN page found for {ivrs}"
                                                                                    otp_post_resp = ''
                                                                                    if bank_card_type_flag == 'sbi/kotak' or bank_card_type_flag == 'sbi_rupay':
                                                                                        final_amount = get_string_between(final_resp.text,'Complete Payment of Rs. ','</h1>')
                                                                                        if final_amount == False:
                                                                                            final_amount = get_string_between(final_resp.text,'Complete Payment of INR ','</h1>')
                                                                                        if final_amount == False:
                                                                                            final_amount = order_resp_json['charge_amount']
                                                                                        print('Final amount : ',final_amount)
                                                                                        
                                                                                        if float(amount_entered) == float(final_amount):
                                                                                            # return 'Success', f"✅ Process successfully completed and OTP sent for {ivrs}", ['1','2','3','4','5']

                                                                                            time.sleep(10)

                                                                                            # ph_no = '8905985512'
                                                                                            card_last_four = card_no[-4]

                                                                                            sms_url = 'http://159.69.88.103:4432/?code=otp'
                                                                                            sms_payload = '{"code": "otp"}'
                                                                                            sms_resp = requests.get(sms_url,data=sms_payload)
                                                                                            sms_resp_txt = remove_unicode(sms_resp.text)

                                                                                            soup = BeautifulSoup(sms_resp_txt, "html.parser")
                                                                                            rows = soup.find_all("tr")

                                                                                            for row in rows[1:]:
                                                                                                cols = row.find_all("td")
                                                                                                if len(cols) >= 4:
                                                                                                    our_number = cols[2].get_text(strip=True)
                                                                                                    message = cols[3].get_text(strip=True)
                                                                                                    if ph_no in our_number and final_amount in message and 'MADHYAPRAD' in message and card_last_four in message:
                                                                                                        break
                                                                                            
                                                                                            print(our_number)
                                                                                            print(message)
                                                                                            otp = str(message).split(' ')[0]
                                                                                            print(otp)
                                                                                            # return 'Success', f"✅ Process successfully completed and OTP {otp} sent for {consumer_id}"

                                                                                            if bank_card_type_flag == 'sbi/kotak':
                                                                                                if 'https://secure-acs2ui-b4' in url:
                                                                                                    payload = {
                                                                                                        'otpValue' : otp,
                                                                                                        'creq' : creq,
                                                                                                        'acctId' : '',
                                                                                                        'formReqType' : 'SUBMIT'
                                                                                                    }
                                                                                                elif 'https://secure-acs2ui-b1' in url:
                                                                                                    payload = {
                                                                                                        'otpValue' : otp,
                                                                                                        'creq' : creq,
                                                                                                        'formReqType' : 'SUBMIT',
                                                                                                        'browserFingerprint' : 'eyJ1c2VyLWFnZW50Ijp7InZhbHVlIjoiTW96aWxsYS81LjAgKFdpbmRvd3MgTlQgMTAuMDsgV2luNjQ7IHg2NDsgcnY6MTQxLjApIEdlY2tvLzIwMTAwMTAxIEZpcmVmb3gvMTQxLjAiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImFwcC12ZXJzaW9uIjp7InZhbHVlIjoiNS4wIChXaW5kb3dzKSIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDUgcGx1Z2lucyIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucy1wcm90b3R5cGUiOnsidmFsdWUiOiJQbHVnaW5BcnJheSBhbmQgUGx1Z2luIHByb3RvdHlwZSBhcmUgY29uc2lzdGVudCIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZSI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbWltZSB0eXBlcyIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZS1wcm90b3R5cGUiOnsidmFsdWUiOiJNaW1lVHlwZUFycmF5IGFuZCBNaW1lVHlwZSBwcm90b3R5cGUgYXJlIGNvbnNpc3RlbnQiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImxhbmd1YWdlcyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbGFuZ3VhZ2VzIGFuZCB1c2luZyBlbi1VUyIsInN0YXR1cyI6ImhlYWRmdWwifSwid2ViZHJpdmVyIjp7InZhbHVlIjoiTWlzc2luZyB3ZWJkcml2ZXIiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInRpbWUtZWxhcHNlIjp7InZhbHVlIjoiVGltZSBlbGFwc2VkIHRvIGNsb3NlIGFsZXJ0OiAwICg8IDMwKSIsInN0YXR1cyI6ImhlYWRsZXNzIn0sImNocm9tZS1lbGVtZW50Ijp7InZhbHVlIjoiQ2hyb21lIGVsZW1lbnQgbm90IHByZXNlbnQiLCJzdGF0dXMiOiJ1bmRlZmluZWQifSwicGVybWlzc2lvbiI6eyJ2YWx1ZSI6IlBlcm1pc3Npb24gc3RhdHVzIGlzIFwicHJvbXB0XCIgYW5kIG5vdGlmaWNhdGlvbiBwZXJtaXNzaW9uIGlzIFwiZGVmYXVsdFwiIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJkZXZ0b29sIjp7InZhbHVlIjoiTm90IHVzaW5nIGRldnRvb2xzIHByb3RvY29sIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJpbWFnZSI6eyJ2YWx1ZSI6IkJyb2tlbiBpbWFnZSBoYXMgd2lkdGggMCBhbmQgaGVpZ2h0IDAiLCJzdGF0dXMiOiJ1bmtub3duIn0sIm91dGVyIjp7InZhbHVlIjoiT3V0ZXJoZWlnaHQ6IDY3MiBhbmQgb3V0ZXJ3aWR0aDogMTA2NSIsInN0YXR1cyI6ImhlYWRmdWwifSwiY29ubmVjdGlvbi1ydHQiOnsidmFsdWUiOiJDb25uZWN0aW9uLXJ0dCBub3QgZGVmaW5lZCIsInN0YXR1cyI6InVuZGVmaW5lZCJ9LCJtb3VzZS1tb3ZlIjp7InZhbHVlIjoiTW92ZW1lbnRYIGFuZCBtb3ZlbWVudFkgdmFyeSBpbiBtb3VzZSBldmVudHMiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInN1bW1hcnkiOnsiaXNIZWFkbGVzcyI6ZmFsc2UsImNvbmZpZGVuY2UiOjc1LCJoZWFkbGVzc0NvdW50IjoxLCJoZWFkZnVsQ291bnQiOjEyLCJ1bmRlZmluZWRDb3VudCI6MywidGltZXN0YW1wIjoiMjAyNS0wOC0wNVQwNzozNTo0OS40NzZaIn19'
                                                                                                    }

                                                                                                headers = {
                                                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                    'Referer' : url,
                                                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                                                }
                                                                                                
                                                                                                otp_post_url = url
                                                                                                otp_post_resp = requests.post(otp_post_url,data=payload,headers=headers,cookies=cookie_dict)
                                                                                            elif bank_card_type_flag == 'sbi_rupay':
                                                                                                payload = {
                                                                                                    'otpValue' : otp,
                                                                                                    'acctId' : get_string_between(final_resp.text,'name="acctId" value="','">'),
                                                                                                    'formReqType' : 'ValidateOtp'
                                                                                                }

                                                                                                headers = {
                                                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                                                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                    'Referer' : url,
                                                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:143.0) Gecko/20100101 Firefox/143.0'
                                                                                                }

                                                                                                otp_post_url = get_string_between(final_resp.text,".action = '","';")
                                                                                                otp_post_resp = requests.post(otp_post_url,data=payload,headers=headers)
                                                                                        else:
                                                                                            return 'Failure', f"❌ Amount in portal not matched with amount entered for {ivrs}", []
                                                                                        
                                                                                    elif bank_card_type_flag == 'icici':
                                                                                        final_amount = get_string_between(final_resp.text,'<td>INR','</td>')
                                                                                        print('Final amount : ',final_amount)
                                                                                        if float(amount_entered) == float(final_amount):
                                                                                            # return 'Success', f"✅ Process successfully completed till pin page for {ivrs}", ['1','2','3','4','5']

                                                                                            time.sleep(10)
                                                                                            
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
                                                                                                'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                                            }

                                                                                            otp_post_url = url
                                                                                            otp_post_resp = requests.post(otp_post_url,data=payload,headers=headers)
                                                                                        else:
                                                                                            return 'Failure', f"❌ Amount in portal not matched with amount entered for {ivrs}", []
                                                                                    
                                                                                    if otp_post_resp.status_code == 200 and otp_post_resp.text:
                                                                                        if os.path.exists(PAYEMENT_LOG_FILE):
                                                                                            with open(PAYEMENT_LOG_FILE, "a", encoding="utf-8") as f:
                                                                                                date = datetime.now().strftime("%Y-%m-%d")
                                                                                                f.write(f"OTP Status: Success , Status: Failure , Consumer Id : {ivrs}, Date: {date}\n")
                                                                                        
                                                                                        print(otp_post_resp.text)
                                                                                        print(otp_post_resp.headers)

                                                                                        url = get_string_between(otp_post_resp.text,'action= "','" >')
                                                                                        if url == False:
                                                                                            url = get_string_between(otp_post_resp.text,'action="','">')
                                                                                        print(url)

                                                                                        cres = get_string_between(otp_post_resp.text, 'name="cres" value= "', '" >')
                                                                                        
                                                                                        accuresponsecode = get_string_between(otp_post_resp.text, 'name="AccuResponseCode" value="', '">')
                                                                                        session = get_string_between(otp_post_resp.text, 'name="session" value="', '">')
                                                                                        accuguid = get_string_between(otp_post_resp.text, 'name="AccuGuid" value="', '">')
                                                                                        accurequestid = get_string_between(otp_post_resp.text, 'name="AccuRequestId" value="', '">')

                                                                                        if cres or accuresponsecode and session and accuguid and accurequestid:
                                                                                            if bank_card_type_flag == 'sbi/kotak' or bank_card_type_flag == 'icici':
                                                                                                payload = {
                                                                                                    'threeDSSessionData' : '',
                                                                                                    'cres' : cres
                                                                                                }
                                                                                                print(payload)

                                                                                                if bank_card_type_flag == 'sbi/kotak':
                                                                                                    if 'https://secure-acs2ui-b4' in url:
                                                                                                        headers['Referer'] = 'https://secure-acs2ui-b4-indmum-munmdc.wibmo.com/'
                                                                                                    elif 'https://secure-acs2ui-b1' in url:
                                                                                                        headers['Referer'] = 'https://secure-acs2ui-b1-indmum-mumrdc.wibmo.com/'
                                                                                                
                                                                                                elif bank_card_type_flag == 'icici':
                                                                                                    headers['Referer'] = 'https://secureicici-cr1.icicibank.com/'

                                                                                                responseprocessor = requests.post(url,data=payload,headers=headers)
                                                                                            elif bank_card_type_flag == 'sbi_rupay':
                                                                                                payload = {
                                                                                                    'AccuResponseCode' : accuresponsecode,
                                                                                                    'session' : session,
                                                                                                    'AccuGuid' : accuguid,
                                                                                                    'AccuRequestId' : accurequestid
                                                                                                }
                                                                                                print(payload)

                                                                                                if 'rumu' in otp_post_url:
                                                                                                    referrer = 'https://rumu.enstage-sas.com/'
                                                                                                else:
                                                                                                    referrer = 'https://ruch.enstage-sas.com/'

                                                                                                cybersource_exit_headers = {
                                                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                    'Referer' : referrer,
                                                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
                                                                                                }
                                                                                                print(cybersource_exit_headers)

                                                                                                cybersource_exit_resp = requests.post(url, data = payload, headers = cybersource_exit_headers)                                                                               
                                                                                                if cybersource_exit_resp.status_code == 200 and cybersource_exit_resp.text:
                                                                                                    print(cybersource_exit_resp.text)

                                                                                                    url = get_string_between(cybersource_exit_resp.text,'action="','"')
                                                                                                    print(url)
                                                                                                    
                                                                                                    payload = {
                                                                                                        'PaRes' : get_string_between(cybersource_exit_resp.text,'PaRes" value="','"/>'),
                                                                                                        'MD' : get_string_between(cybersource_exit_resp.text,'MD" value="','"/>')
                                                                                                    }
                                                                                                    print(payload)

                                                                                                    headers = {
                                                                                                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                        'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                        'Referer' : 'https://flex.in.cybersource.com/',
                                                                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'
                                                                                                    }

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
                                                                                                
                                                                                                getpaymentbilldeskweb_resp = requests.post('https://billing.mpez.co.in/GetPaymentHDFCBillDeskWeb', data=payload, headers=headers, cookies=instantbill_cookies, allow_redirects=False)
                                                                                                if getpaymentbilldeskweb_resp.status_code == 302:
                                                                                                    print(getpaymentbilldeskweb_resp.text)
                                                                                                    print(getpaymentbilldeskweb_resp.headers)

                                                                                                    headers = {
                                                                                                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                        'Referer' : 'https://pay.billdesk.com/',
                                                                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                                                    }

                                                                                                    payreceipt_resp = requests.get('https://billing.mpez.co.in/payReceipt.jsp', headers=headers, cookies=instantbill_cookies)
                                                                                                    if payreceipt_resp.status_code == 200 and payreceipt_resp.text:

                                                                                                        headers = {
                                                                                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                            'Referer' : 'https://billing.mpez.co.in/payReceipt.jsp',
                                                                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:141.0) Gecko/20100101 Firefox/141.0'
                                                                                                        }

                                                                                                        final_receipt_resp = requests.get('https://billing.mpez.co.in/receipt.jsp', headers=headers, cookies=instantbill_cookies)
                                                                                                        if final_receipt_resp.status_code == 200 and final_receipt_resp.text:
                                                                                                            print(final_receipt_resp.text)
                                                                                                            html_content = final_receipt_resp.text

                                                                                                            try:
                                                                                                                #get receipt data from html
                                                                                                                soup = BeautifulSoup(html_content, "html.parser")
                                                                                                                patterns = {
                                                                                                                    "Payment Reference Number": re.compile(r"Payment\s+Reference\s+Number", re.I),
                                                                                                                    "Transaction Number": re.compile(r"Transaction\s+Number", re.I),
                                                                                                                    "Transaction Date and Time": re.compile(r"Transaction\s+Date\s+and\s+Time", re.I),
                                                                                                                    "Transaction Status": re.compile(r"Transaction\s+Status", re.I),
                                                                                                                }
                                                                                                                results = {
                                                                                                                    "Payment Reference Number": None,
                                                                                                                    "Transaction Number": None,
                                                                                                                    "Transaction Date and Time": None,
                                                                                                                    "Transaction Status": None,
                                                                                                                }
                                                                                                                for row in soup.find_all("tr"):
                                                                                                                    cells = row.find_all("td")
                                                                                                                    if len(cells) >= 2:
                                                                                                                        label = cells[0].get_text(separator=" ", strip=True)
                                                                                                                        value = cells[-1].get_text(separator=" ", strip=True)

                                                                                                                        for field, pattern in patterns.items():
                                                                                                                            if pattern.search(label):
                                                                                                                                results[field] = value

                                                                                                                excel_row_data = []
                                                                                                                excel_row_key = ['Transaction Date and Time', 'Transaction Status', 'Transaction Number', 'Payment Reference Number']
                                                                                                                for key in excel_row_key:
                                                                                                                    if key == 'Transaction Date and Time':
                                                                                                                        key_value = str(results[key]).strip().split(' ')[0]
                                                                                                                        date_object = datetime.strptime(key_value, '%d-%m-%Y')
                                                                                                                        formatted_date = date_object.strftime('%Y-%m-%d')
                                                                                                                        key_value = formatted_date
                                                                                                                    else:
                                                                                                                        key_value = results[key]

                                                                                                                    excel_row_data.append(key_value)
                                                                                                                
                                                                                                                excel_row_data.append(final_amount)
                                                                                                                excel_row_data.append('')
                                                                                                                print(excel_row_data)
                                                                                                            except Exception as e:
                                                                                                                print(e)

                                                                                                            # write to html
                                                                                                            with open(f'{receipt_path}/{ivrs}.html', 'w', encoding='utf-8') as f:
                                                                                                                f.write(html_content)

                                                                                                            # write to pdf
                                                                                                            def convert_html_to_pdf(html_content, pdf_path):
                                                                                                                try:
                                                                                                                    pdfkit.from_string(html_content, pdf_path)
                                                                                                                    return 'Success', f"✅ PDF generated and receipt saved at {pdf_path} for {ivrs}", excel_row_data
                                                                                                                except Exception as e:
                                                                                                                    # Print success message even if there is an error
                                                                                                                    if 'ProtocolUnknownError' in str(e):
                                                                                                                        return 'Success', f"✅ PDF generation attempted. Please check {pdf_path} for output for {ivrs}", excel_row_data
                                                                                                                    else:
                                                                                                                        return 'Failure', f"❌ PDF generation failed: {e} for {ivrs}", []
                                                                                                            
                                                                                                            pdf_path = f'{receipt_path}/{ivrs}.pdf'
                                                                                                            print(pdf_path)

                                                                                                            return convert_html_to_pdf(html_content, pdf_path)
                                                                                                        else:
                                                                                                            return 'Failure', f'❌ Final receipt response not found for {ivrs}', []                                                                                                        
                                                                                                    else:
                                                                                                        return 'Failure', f'❌ Pay Receipt response not found for {ivrs}', []
                                                                                                else:
                                                                                                    return 'Failure', f'❌ Get payment billdesk web response not found for {ivrs}', []
                                                                                            else:
                                                                                                return 'Failure', f'❌ Response Processor not found for {ivrs}', []
                                                                                        else:
                                                                                            return 'Failure', f'❌ Cres value not found and invalid otp post for {ivrs}', []
                                                                                    else:
                                                                                        return 'Failure', f'❌ Post response after sending otp not found for {ivrs}', []
                                                                                else:
                                                                                    return 'Failure', f"❌ OTP not sent or PIN page not available for {ivrs}"
                                                                            else:
                                                                                return 'Failure', f'❌ OTP/PIN page url and creq not found for {ivrs}', []
                                                                        else:
                                                                            return 'Failure', f"❌ v1_2/transactions/order in billdesk portal not found for consumer {ivrs}", []
                                                                    else:
                                                                        return 'Failure', f"❌ v1_2/orders/surcharge in billdesk portal not found for consumer {ivrs}", []
                                                                else:
                                                                    return 'Failure', f"❌ v1_2/orders/mercpref in billdesk portal not found for consumer {ivrs}", []
                                                            else:
                                                                return 'Failure', f"❌ v1_2/orders/get in billdesk portal not found for consumer {ivrs}", []
                                                        else:
                                                            return 'Failure', f"❌ web/v1_2/sdk in billdesk portal not found for consumer {ivrs}", []
                                                    else:
                                                        return 'Failure', f"❌ Flowconfig data not found for {ivrs}", []
                                                else:
                                                    return 'Failure', f"❌ ProcessPayment failed or no redirect for {ivrs}", []                                                                     
                                            else:
                                                return 'Failure', f"❌ PGI Merchant Payment failed or no redirect for {ivrs}", []
                                        else:
                                            return 'Failure', f"❌ POST msg value not found for billdesk redirection {ivrs}", []
                                    else:
                                        return 'Failure', f"❌ Failed to load billdesk.jsp: {ivrs}", []
                                else:
                                    return 'Failure', f"❌ GetBill failed for : {ivrs}", []
                            else:
                                return 'Failure', f"❌ Failed to solve captcha for instantbill.jsp {ivrs}", []
                        else:
                            return 'Failure', f"❌ Could not find captcha sitekey in instantbill.jsp for {ivrs}", []
                    else:
                        return 'Failure', f"❌ Failed to retrieve instantbill.jsp page for {ivrs}", []
                else:
                    return 'Failure', f'❌ GetInsBill response not found for {ivrs}', []
            else:
                return 'Failure', f'❌ Failed to solve captcha for {ivrs}', []
        else:
            return 'Failure', f'❌ Invalid first resposnse for {ivrs}', []
    except Exception as e:
        return 'Failure', f'❌ Error : {e}, for {ivrs}', []

# status, msg, excel_row = pay_mp_east(['N1898004968','','100','5405290001626024'])
# print(status,msg)