import os
import re
import ssl
import base64
import hashlib
import json
import time
import uuid
import urllib.parse
import random
import string
import requests
import pdfplumber
import subprocess
from datetime import datetime
from bs4 import BeautifulSoup
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from requests.adapters import HTTPAdapter
from urllib3.poolmanager import PoolManager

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
    
def remove_unicode(text):
    pattern = re.compile(r'[^\x00-\x7F]+')
    text = pattern.sub('', text)
    return text

def derive_key_and_iv(password, salt, key_length, iv_length):
    d = d_i = b''
    while len(d) < key_length + iv_length:
        d_i = hashlib.md5(d_i + password.encode('utf-8') + salt).digest()
        d += d_i
    return d[:key_length], d[key_length:key_length + iv_length]

def pad(data):
    pad_len = AES.block_size - len(data) % AES.block_size
    return data + bytes([pad_len] * pad_len)

def encrypt(data_dict, password):
    data = json.dumps(data_dict, separators=(',', ':')).encode('utf-8')
    salt = get_random_bytes(8)
    key, iv = derive_key_and_iv(password, salt, 32, 16)
    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded_data = pad(data)
    encrypted = cipher.encrypt(padded_data)
    return base64.b64encode(b"Salted__" + salt + encrypted).decode('utf-8')

def build_payment_payload(scno, name, billid, amount=None, mobile=None, email="NA", consid=None):
    # Make amount dynamic if not provided
    if amount is None:
        amount = float(input(f"Enter amount for SCNO {scno}: "))
    
    # Make mobile dynamic if not provided
    if mobile is None:
        mobile = input(f"Enter mobile number for SCNO {scno}: ")
    
    # Use billid (bill number) as consid automatically
    if consid is None:
        consid = billid
    
    # Convert amount to integer if it's a whole number to avoid decimal points
    if amount == int(amount):
        amount = int(amount)
    
    return {
        "email": email,
        "scno": scno,
        "accno": scno,
        "consid": billid,
        "name": name,
        "billid": billid,
        "ucode": scno,
        "officeid": scno,
        "mobile": mobile,
        "officeName": scno,
        "amount": amount,
        "from": "DASHBOARD",
        "gateway": "5c5833e1-bbd3-4615-8265-d018d14975e0",
        "paymentType": "B",
        "consType": "POST"
    }

cards = [
    {
        "name": "VISA Card",
        "payment_method": "VISA",
        "name_on_card": "enc-knyVgmoydGJ5xypzf+kdr3ZzYP88ZSw26ybnL6Ied1dhyT6+LizI3LZiLw4rWSvOwpwiEftqt+LmM+lw9kEYzok86Gvp93R/Nl8J1ztlBD74bwwNOc3TB1oE9KntDr0cVuaCyb89xNJYYTjNXgwdxBcbk5nQmeXkDQ+iVFk4HpuTtMVzL/8Wn3GxttBOCuPq6T4m1REzjH7l/haZxRN2ZmWu64uJ+/VsgtdeksmpBD5N2kgTIXgYTfxif6hlidPttNPIGQAq9zd+bEpsePpztyzoPOjHwyLCKKbMguNbTHndr3sbGYBgIZMRjtwKtp3N5aA+OMB9XR3K8FkIJKk4kg==",
        "card_security_code": "enc-vkLuAPX+zmIkEurn61ptoaP/Zbe53jUGCbenu4u9VWA1EwbveF3PdD292Gj6HL6+kHgXK/E/rwKaQPwB/GlnAK98jcH4iG8UaDLF76/qFjrde5GuBuS2UPPRW8P/h0Bv3n26aQxvKJ1N0ZNHi7enKsuB83M6awgDQZh4cJazhhei8Jo6FPjygTpXpDI8eR93Oj9Qo3ernKOspmCXrKXoSiJw3jJBS99eT9NRhtRV7zSRnCvdOPCCXJYne8Oz4RUK3yPjWP4BRnwqU6kLmygMEzagtuLefodYpFBSYlWVEhkLL0yB5D6LKMBzIrn+ONf2qATSaFvlFdtMhRvUc0vBKg==",
        "card_number": "enc-XmQlh89bdWHaeiF5YWDkDbHOMRpbPJqeMlpOzKgHRA01kyXZcsIF1yFBdxcVm1xKsTHHqXNA6vME0KmYVhWS4ozy2ytuF9Ra/7z/pRtUG+dhKUyFOmWy53Wt3KVYGOcR5Rri894BTVIzE+Z6YHk9UQaFt1YQz/fXpGXFvLtBJvB8LAZWEoiBdP/VCvgkT/68GCtNH0xuTSjte0x2gZnGSAwjKJKhrbMXbZlgKmuf6VR1LVdZaedrmxLu4UX771WN7OUHkm0BOrVKsOCkLWI8u9SCaf+vs7ubumFfv1LjkcRIvvP7exKxG3W5VbEhTqWxPFMHeeEYm2Wymedu4QVC8g==",
        "card_exp_year": "enc-ejaCvDOpb2Mbl1HyDiqOzSqJ6YWGX79qU7ryzCd0x3/Yc2Y28pAwzryrHyzDohhoukv+icNv27MJchDhOY7w7Fd79BtsjyY1/a8w6S7Y3l3Jk1UiVUdYw972CAAMi5Sen3tATYuEYbjRrqvs0cRKL6z9CAQOgxLpz8hRAfG10DIfr84FkWgXyGFhLMtqo03qsvuLDAjAy27koLQMqJW7LuQWVDq6ltWsTpQPHxn8cs2yA0DK9pLuixnlcIs7II65JFvEsyv9DBsmjOObljJ1Gl6GWTv5biqNI0ezEoD3/ThqYPNvGImi83T2AtqG8bG4Pd7JdueMec1UR1bF8TDmUQ==",
        "card_exp_month": "enc-dvwvQnWYK2PcEStqra+SEHL0w/RHWMvdOh+zswpUES3EmU7veTtfmv4dgQvuidfnhorT8WFxkc2d3LMl3L+THasgxGSeATj46XWAC6urqQkmj99S0yBO3sx6UvQgWbHwLmd1a1+WrYju1E6MufcnVt+Ne8f7CDIBSPug7SYzYvLlyDn3UWJRwu/JxsfMcXLVowaZlFADkJ+Zt1UGzqAwmINe9NvtoqoQ+GbebYh4bAYmYpBCUQ/9lI/lZHMmp8U2rUb/Xfoi8S3vEgdRM1spndlAv25IW5kVwZlnXmykdjZptFYi/271/eBPKh4xF8iqXdMJmOi1Ydt4Tl+KIT+Dkw=="
    },
    {
        "name": "ICICI MASTERCARD 513008",
        "payment_method": "MASTERCARD", 
        "card_number_visible": "5405290001513008",
        "name_on_card": "enc-iaDYL7EIyKWiszZnM5iAbWP5ZNc/+BVrl9Fr6SouF06Izok+WqH4MvB7pRSGKgoz3EakkhH4kl32shGu84Fun2lhG6NvcDxex8q8l0/HSSr4RtURyGpDJ+MfGMdHTc/fCtrDD8AxgA659+wrBL5JeFI8uUAHlO+BYJpaIaxhT/Kj+85cdZUqk/FXQbY1C2EunLWNWWpPvaxF5Wc8vQ6LIjPzcf2phUeJpkagLLvciAno59XS8uCI/MCsRDPlT2kDSsVvf4liRyRn6jBjqhIAzr92D/jNYuWCopkoWpzSZh9Ic9RM+2RhU95pzN3BDC8j1KKwgFjEqPl5qlji5IedEw==",
        "card_security_code": "enc-k+65LIljn7VqiO3Eds0PznYle9Vm5iXaEPa2Dj18j1HThbr3gy+tCalIqHm3VutafSAt08MiX86TdvbE2kpEw77/StCOc41rScNZZ2e5JJPswsIDwmPKlva6hvPu/b4H10N/ahGykcUYOYNsCJJIw1/4XIbdTQLGo0TycH8M9O5Ou7Nl2ci4elyCHM5VPuC+T2dBRtDV9R6q0wHjxqIJZebCrRRYou+mhOnVVPXqB0f2XPQ7PxLDj7WKl2v8tCF+qHnTBsFCg+9vJiirdaMjKTw4abhN3hd6jILmfKohv517PbjAXVj/tnOo58FwN5MA/Fa42h+KlN4CnofT7rDQLA==",
        "card_number": "enc-WnKqYsjZfcY2IPQewFkg60foFgS3kDiGZcjy5SohAC1z6hIpBmTAZgISpisHZMLeojy7bFLQBiLKgQ9HsWkmtzC33dsSW6QXl314UELc4QmCcEYwMnO6wrjtKhfovr85nfxHFMsaoGWw+yThFmeSES4YHAwJSikkArzyKHgbhbF7GUMKzRwZbXiqAp1uMGkBcawTJER9jNeTpFi90Kn4hdjj+SCgQsLlKFBobE8oCwE3Og8gYlx9Q4jpcLVN7agHFnjCWnM6LoJ9DzoOxnOl2gS/aXn4UrsuEI6quqtkQkDiFXmTHcQR/+xnLSU4sWvwinemuktI/pIwvY6VdTz5kw==",
        "card_exp_year": "enc-eX/wRmdR8MLVbbCWzppfaD8jyv67r/RyLmSyPW2/13FBa9kJ1MCJXyWaNh5oOvSmERsJvqNdY5B2J90SBSng6VDMRe8eh6m4d1klMTNSbz/sdCHTTpmO1gsLm/4iyIbENqviulo3ZrHpmu53PL+O6+1uBtZrTU5v1dm/q5k3W4FdaDaYZt4qQWt/PdqDxYsavePnxMv58jRG4XNwy3zqJ8+rBeG8v395/mqf74O/uG6SdbVE2eO5YQ5Kjbqk+SpqrIwHsLGKXQTKe3ixw5QwMrL5TjPx8MV+asddogPwjrGI7h9xgi93q1SMTCdvbULY/LS9GFjXBEuoB0l6rLZgWQ==",
        "card_exp_month": "enc-PAY5ExUxQlv+5MtlSjn4gwqEGdJDjpjCxDAibf1Rtk5RuYrtTJSCFZgCZODIdKb5TfVSJGHXXRkjrvq1ek4lDWxCFPTpPIxUw7hebjHjT3yGyzVQJoer1Jrkcq0izFeug9R9NM+xBrfrnvyL8GJNP7ymdfaGDUUAhK/RVrFRqKNXnOqLNF8U5ssJZQPXlHfantk8dhpyh38/HTE/5rdsEMff4BbfJpcnylEgIQ/dnVqIUzAakwlpf7J/nRIcwkgtC2aa6WMZD9+RHYj5kq3WFjZH3DeJKhNdbXOQ3u3VBT556Ksy3FczTgbzJnIB2xjKclnqBlhjugg6ztaEpcgzDg=="
    },
    {
        "name": "SBI MASTERCARD 000210",
        "payment_method": "MASTERCARD",
        "card_number_visible": "5423687099000210",
        "name_on_card": "enc-BXBlT8czrRbRZQk5R0KDxXITFiQth3XpbjmGGprm4SyHt8fKoOBA/4CZToEQwpDsyahvNmsX31/+7BpO+7EQVyGht8ph6pGQ/Npdp7SdheqZqgJKZGFie59L6JEz0uhlgrTX91210ruommiddTNM+TvSwDi+/VV5YQQjb87rjgVT1JDFSFDE2b60lZ81dBMj31Od96gewY9ocqKkodK6D4MZzmTOsVe+oZn1/3jHIssbZu35p+fdtQpoqCkjUwBjJlJTDZtheUFFsO0nYpH0+4KdpSVB47t0IUBStywKriKE8Vz1Di968fAGCzl4QglrRzIG7y0ChxUglBmuGjlR/A==",
        "card_security_code": "enc-X4fPpj1aFizF5QlOpyIuNHqoUbyu3gTYPWjz+7d3ITmtW+nhgsiJ1O9tbMmWJq492R8nKZkfwKarZizv/mQT9rPfMci0swO5HIo6jf2QxFMxLOFBtQZeMinF6A2Z25l0lUpTeY8quRbZvfPz2JJhAnDt+QadR7hE7Hl0EVnnUJGn1CqwDW4tQkIW7u9eZBLDuykvh83zVl3FDGPSFg67oJ927HyHwL/geWAc08g6/yxDSFd8oZseNK7Fqkhj66HPKuMmuUYkPBFIQnTpvdArmk8qgVbCvhSSoZqfyBsLQkqjCumn1DAwmsImJIyVX2HSJI2BSilKM6/LiWK5f/3iwQ==",
        "card_number": "enc-GKL5VITxzGNusGb2NUFn4gxv4o32O109qF3yauOgKUA3JZsP/YaLeyrbnDwK/Utvk/ELN0GQg8WFAAJotqSb91bhhc9tL2Omr4EiAZS/VkNeua0/Ji2cGC9BWcwdd5DSLtfQilhNneY+xzwALvZ8l/rC/7CIhlu5HtQuQXNPnLN1/g9ESXm5K/b/xpA7CQE6UtVlRs9DSCl904YAatx0h1Thy57JPX1uJ2+e9PYQria6RsN3N07+dDZksFKoZYsegURlEMFwKV8jD32EIBDgKey32ZVWCIB8nYHM3D9lNCCs+sGH4B4E5+iqe9jCoTrgfaKbyLMhjGyZs6fvJvWlkw==",
        "card_exp_year": "enc-kTq629LqUk6jO21sIcaRZKsj2lBS74PETCDZ1CKQSGce3FUAP2yFeGFRehhhjihIlpPek9FKdYW/EHFB+vekmgjLEy9cSmZ+HYnzpHKYe4BSyPcql7G4TIHyHyiQ3asCFoK9XuG14z5dm6T90xYFEWQNwqzr1nMsHiDX9jxa3yR8H2Vv6+JVdxI29Oo17Z27x+BvCPKeouAM3GvD0Y6MsfR7NEqEyM+JzRwcKXVY/+bLjQwtIPUB3BI/UJWRZrgyo0yIDtPcQEJA5PuIuwjUwnAwOGBWKJZpdBYLC+ET6awPRYYzZJjVakCXfjMlog173wxSRC/YBekHtiq9z4PPzA==",
        "card_exp_month": "enc-gVoToO7Yh0J4MWiRj2h7Bu15fwYSq0pUeaIfKyoYGk1WkeIJvP5GSj3Dvg9EpOSq/VKiA+mwj9kfiKUyoIRmr4Jw/sHS0BnhCLDIV8pJSQZeZMPkBHzVKcc/rCzE/fYEREIu2o01zrlkNONOxU7k+XcDYcpIUubVVLajjADqL+aSIBK5GUDEqDpRzMOsWAdA2JfX7SPL4F11CbVoQ3h15mbuZF9a+q03DQP9bFuT3mRFbp/XYOK3HucjSn1PeuxK60sluFoGnoN5t7ZkcX/4vsJg1uhgi3drDgkB705iootvU5dAwIiN5aaDc+RolQDkD8tozrAKBi/EEluYgiqEGg=="
    },
    {
        "name": "SBI CARD MASTERCARD 000140",
        "payment_method": "MASTERCARD",
        "card_number_visible": "5423687094000140",
        "name_on_card": "enc-F8oYJjXGbffq5Q+h2WU28My+EAn9a4Rc/WJQDwmhXcNY6Q1EzxWkek0pSHT/c1HJ5YH8ja+FfSCWnKK/V4LcFm12wt3c33DGIntLPxNi9cQzA4Bg4nQW21KDZhfxrBVJl4Kzi27ElTnWpGUedTycUSRuMsAw1BAPlnztRtsuZOMlg1XiuvYpXKVyc4l5D6a/Qt7Le9DtHtGQEw1B6w7zqMxGkuU3YfalVidJJr+72ZNR/Y83CB7VvGU4X0K1aVGdYKttsBOQVhxrjXENH5Kr4gnM/YKjPcToiXXwG9UKsS9yx2OhZqoNsOvSD7Rp79aGxMad6f5JjZ5Lg/7fuXtCBA==",
        "card_security_code": "enc-Qq6BGI3VPkvbFgyy3Vi7jiFF17Lmq8vh62cvMDxrSBeVmUwpuIH54Om8C0RMCfe//9TjoRSqvCX08/KmzR1fGr3skX+mXMfvVRdFa+3NiOouFw7uMAxBh0MtRZDwIAv+8hKOhYT419Y0oIvZEilkWKIMRDYXAwVnuqLKpO+HiJY3b4i7hS1y8hcX74WFEtotKJjG8VeLIetQcOuWSNTINFTgIA2PQg/1PthTLGuZiiMYitr++ASWWBoauScd0AwtTULPTVx16Y6+iAybob/DiVarOudJb0C+brHk9/QKf7qEN9wOpWxxJ49OoVEwT5y25IziA4K0Ol0+DNPOo0b2uA==",
        "card_number": "enc-Qvp5cZZnI9G2VJ0erRj2P+C/j0p8wsQWK1B+o2+rfjHztmwaN/ssOk6CTB/0IZz/K+9cRURTeNrTVpdsdY6GvOR62PPLXVeCLUW6rodEiPlq3IFit2Kmt78Zw3qA6Wrt/iT72ZicNm3cM6vpbINSZRk9IuAD3kFyuOFtgeEsMJSEsqDuoIq/0msoPoITqKQ9QZynjJ2IKYwyl7fn7tS9SReMZ6hbzyyFz3PeWkznKG78DPE8Sr8/w/lqHSypl2tapNIlZqn5FR6wqaT97kgfhBTIGKKzev5L/dEE+9DH1SlcxE2FHoaSRMUHX+Gs7fKYwiE56K3FKv4fwyqlpLjFCg==",
        "card_exp_year": "enc-yKIkfugioqv5BfgstUfzN8T+pm3LNiW/g2WhHniOBH1SxcTzwOWXE6ocJfWubIex5OjQUusZnrgqkxRQ7qaaAlfQdyKTMQLiGUD5++h7VQstbLKV8jn4Dn45yFkF98xKQmTABJahHfAYEb4Lm00DKFu4cX4MHEzz6Mh6GecJRQDCrQEQy3CCEBxWbxnYAcHEqyu8945gkgXLn5gJpmTBReWUfLMYxNsKOkLN82b+n5mOaMqcdLTObV7xx1IxT0To45pWOr2f6il5Sg9OF3d5L2H/6EF0i4BzG0ukOppPihK4ZGXanQOGiSi85Sxvx4iK5izg2jfzbnqhAlnJ8/eb4Q==",
        "card_exp_month": "enc-E3w6/ou/9AGyPp77GarWXdBQ3wyj4cXYp+qyrzVJV/XgpU1/PYHAJ+k2eusIaL1INOCGglGwz+rWTupWdYdju7FNnBN22Rvxrw6ixif/y1u0FAWA5sORx8V0MPAnl/52DFgDkyaU0Xas7CH+vXKlqbNm/dWUT7ymknmtqXeNaZrRQmXtZjWXRZbCUmuK0d1UMjQVDDMGIRKDWqynpqPNw5rySC0gHsUZeFW4yZzTN+F+sK7HADyWxSF2suePYKXAU2+5vqkoNtpW58foQ4uuSXk2J2gFkkIo9Ihf4k3JF42QNkylGXj2t+KevljZzjAjdzktUSJxs3qYRElv0Xs8nQ=="
    },
    {
        "name": "ICICI MASTERCARD 626024",
        "payment_method": "MASTERCARD",
        "card_number_visible": "5405290001626024",
        "name_on_card": "enc-Wjb5lzII86hny0Sm5Ojcp0rNp+WjTNuXFO1icROOSWWcBXLwinDW2LtjAoqpoTInq3Btz33Lxug9CDiK5h85vK6wMxwtlkh1g0wUTI8270rvHrNsBQY3C5dAvKIoJLF0xJEqW5iemZWWFl9ys5N7jKvXJjsorH7qe4LgpJsTXKHU7/nJpKDOJlF8L7Txf8lDXJJ6837gpD2up1qqrLMcTR6VbFQXB2eHCndzYh0ktS1eStZbjZ3MkkOT2WhTbXCjNKtuTSC5iCMXSms/8XM/jB2OnZ9VjOiXCyXzypEYOaPGPGaynLVIyN7ZGSFlBYwlWlvHUGGqzo5e/dZuKmyC5g==",
        "card_security_code": "enc-rbob3f14a+zn8tsA0XhIxSNBYTX0NYF5ejnsaF02c6YRvem0ERPewPTtcUzn7WEHxo8YjVTPmIXnBFImNxOi3f4UPoJTioPpPpxGOhylIFMt4foXQartEvVibXDF6V8NG/RitWfLmd/4yOl7SVAx0xYfYexYj4fpmR8WmZVtxvwpCrh9Bd0ifMIujQpFo3B95MPaxT1LOiauTABHCpRb3s5pWx9+yArEvNT29nq8VJ69YKjJfDrY8pV41dz00WTcvHKddmPJcUTE+tENwxdvUuOo5LNAXwhj2C9I2xCbtqONNSW7lgGq1VZZU0b5ODl5M8qDY+oiYS2PPH3vhGRUhQ==",
        "card_number": "enc-IZpAqQBBTZysDL5w4yrFMFFSvhHqYPhLTpCr+IswwNIKJsNPm8wAcQT6zvMRh7AhelxbG+stfnd31l2bgBRFfhqiAJIXO97Rlsj7biRSMWdTMdFgAS/4jV28D/mmSigZzCLlxBWLGDaUuXXJXc7qUFZ5xuzJFEZqnDQQUs8LMo0kTeSSQh75j6XmcaY5gdnOb4EVcUteanhDHaWrKo20rEqExTOt+B6ESYugKk8ZYKXhsKDWbtfQlO1TcBtcEVHPphgtFQQI/vzK8+ZbZBUjMpD9XlHCDplL7nu1tP3tIErMwZs08XZA8ofXOil83VADUaQ3zsnE/UXDGmkZD1VKPg==",
        "card_exp_year": "enc-tcoZujuUtd82AlIC6Jt9v74DCPgnt2zJmXl5K9IJUrVbBnk6sP5A28OcEeWTQGf7D569ERu0JALiRsnWbkwqWcyxDliJuznYAbpmqG0IIOmyhSKrqR1hVOph5GWCN6VbycLfklFDyXVkur0nZ+Vto4Hw0zDI+KgE6TBiAEjARDevj9m4qHf8LNlVXndqVW5ivyB3Pe4vgiDgAyjVoOGgQ75xOWKlDmSbEV/cOQpzVenRAyps8GM2JUO/vT3e3G58F4dXsJwBHG0feOJ3q5VIEn/VY91CRiAsq0u4JlKG9I5QSo9Py3cyTfE8Euxkc3SZ5e8XRNhKMk51TOiZ1+whFQ==",
        "card_exp_month": "enc-TllSZuZtspWNl+ouIYN8HwepNwWtuIYLq+/mMAlWA3emvLQ3PV0A20kVbo4uvBi814L3pc2sb1epx/cMRdFlZ0wN9KIUdVrgylN7hDSFmxTgmPwjAHNx4X2XRhXBd2UOxXsGG7s4wIIQNxXsllwodJ+wv5OeHQ/esQbH3iLtQmidIdO2UIHY6jy4eGgNHXvoPe/GODtZi/v83m+HqL9MLgo0ksTOdzoW77r4ISF30LyUEr3QFYG7cYMNxyF+7NND0t7BBh3RZvif9XP99vc16BfMZQRlwqVG5T5zouSPd4MInxPP9oKf+yIzJZdKtiJrSlPvwJe6grJQKHDuD83CIw=="
    },
    {
        "name": "ICICI CARD MASTERCARD 622015",
        "payment_method": "MASTERCARD",
        "card_number_visible": "5405290001622015",
        "name_on_card": "enc-gR449U/h/2CIDaV2yWQjoqmbqsXExmQb+TmnFJJPUrMJNtGIr1dhmNLvNVl6zB0JY+2uirwZTf82clko1aW/TNSiUKHqHJpCMwTurMtSxVdl99peLKDmXRkMWjuYvr8FncS0BNTvJe23cxN8ukdIAAkCWpX17w3Zv+zSo+al4NEi3Tvb67rmL5PIceV8gSDVxuAqi+jZl2COk7y4+qAFn213X9lmvqnht4C7/AM6rhCUnfcV/728asQh/pffUPAIhDQTaNSejw3gfRsIUGdhg2XNBn4Bj1AWpaVGWoVUQrXI3GFlN7er4l8Tx04Xc+fahQdaQvb+iBkMQWH7n4CP5A==",
        "card_security_code": "enc-l5knkP3HEJl27kSFz6HXWSY2EQ4mhxPUlRINEPGeiMCaXAlBfOgiT0VwlCZ6oauh/ohv6U6JKvnwC6oX81PFQrgY1+b4mHlie1VT0trvaWBjKPmHRlK9DYxSMuNRvbhttv0isfz4rn5rKx4D5hlMmcBYlY9kLi4s1OPZlcu+MwNxBlm+nMiq9gz7qIberL1KVtAQPPM4EbO0cL8RcfY0Epsxq8Bbi0bsO4D5nZ9BcmJhgZK30PkACw7D40wdT0Qz5ZreiSuLnZFO0c3U72EusFuHUxqOOVGFWgAJJSNEfrVSEfgi+yWuLskEs8PW5YyBbtm9XNpZ1PLDAxUsO3kA/A==",
        "card_number": "enc-ta4dsZN8lMMVXRdl+T3d0gZmTg+4UByX0NE751MwjRn9mwVCJ2JRMOWuDMDoLK7lBsqzHsHjWudPS16ujfXNhJZx7eQnGPjgySpsS5EO2XCiquAxJwvmSHj78o49LdY4X1t/yM1h/IwlGNK5HfeX3UTeOtc4hgUCdWeQXBn+q82AIRgabJMeWLRvZz3fjm43Dcft+OcwGnVluU18KulbTwPte0TYXQfOvmOIl2WMVAswHgMZ0vliJMR9tu/8L1hLHxf94cFPywVzW7AUqAJw3EFAFG6yq7BvMga60eAy8TEZoj+RTTXKGZJx2yT5GOnRJu66E7+RxXQOa/f7rMf1Vw==",
        "card_exp_year": "enc-KSuuwaY45KQIdrM8Ny0nyw8OL1UJBVrNpvHAoil+/nZeJshcFzgpcmdjUQc3XXA2AJqR6/P+0OSPqho93YycLIixqDQjyWKy3pnm6Q2hOWi0U6r6eiSerTydIOPPGe6kPhGQUIvw3tXS17xPdyDgSW4Yp7zGJ6skmspukA2u4tplt0gafdtpLNZv9UdAARrgazzouGw6gimaaOr1hDHXBsMBp4TMS4/7mIps1S7xQBtSMHsT4U/f7Cn/ZG/7HbMHiCkB66SM8A7LTDfhtdQitGY22XtDxCL4dIv+cI26pKMY5IxmXvTvdirhQd5+DZSDeg2jCl1K3bMXUeQ1dNMKkg==",
        "card_exp_month": "enc-KGvWWjM/nzKgEZ6RoFyFso2ZKX/T8VXfjk3V/qF/kbUrwjE1EGLnIwykPHM28eXRzEemfrvcu1N/1Hm6ckbAKFRwg6saddqRxfHcsPSaUyUJE8C78nGNIJy6NTF15lBbX+zoC3SCGFeuDAinuxMKHSQlCCV8CXIuXAW4Fl05lsuzC2Lg9J8qIHKJZFlwFILHrvvLjqBRcE7vs0f5T+MDY5zeZDj80OXc3RKkwRJf7KDuF28kWY8xQ6e0sq+7JThfoOTmMbj8dfAlMkEukmmu+8Fh2taU9Hc1svVeSYE6RaY6iycdGfyATWvxMW3I2dyC14rCnSLkrq/QvLi7ftKjeQ=="
    },
    {
        "name" : "KOTAK CARD 3482",
        "payment_method": "VISA",
        "card_number_visible": "4780063350373482",
        "name_on_card": "enc-knyVgmoydGJ5xypzf+kdr3ZzYP88ZSw26ybnL6Ied1dhyT6+LizI3LZiLw4rWSvOwpwiEftqt+LmM+lw9kEYzok86Gvp93R/Nl8J1ztlBD74bwwNOc3TB1oE9KntDr0cVuaCyb89xNJYYTjNXgwdxBcbk5nQmeXkDQ+iVFk4HpuTtMVzL/8Wn3GxttBOCuPq6T4m1REzjH7l/haZxRN2ZmWu64uJ+/VsgtdeksmpBD5N2kgTIXgYTfxif6hlidPttNPIGQAq9zd+bEpsePpztyzoPOjHwyLCKKbMguNbTHndr3sbGYBgIZMRjtwKtp3N5aA+OMB9XR3K8FkIJKk4kg==",
        "card_security_code": "enc-vkLuAPX+zmIkEurn61ptoaP/Zbe53jUGCbenu4u9VWA1EwbveF3PdD292Gj6HL6+kHgXK/E/rwKaQPwB/GlnAK98jcH4iG8UaDLF76/qFjrde5GuBuS2UPPRW8P/h0Bv3n26aQxvKJ1N0ZNHi7enKsuB83M6awgDQZh4cJazhhei8Jo6FPjygTpXpDI8eR93Oj9Qo3ernKOspmCXrKXoSiJw3jJBS99eT9NRhtRV7zSRnCvdOPCCXJYne8Oz4RUK3yPjWP4BRnwqU6kLmygMEzagtuLefodYpFBSYlWVEhkLL0yB5D6LKMBzIrn+ONf2qATSaFvlFdtMhRvUc0vBKg==",
        "card_number": "enc-XmQlh89bdWHaeiF5YWDkDbHOMRpbPJqeMlpOzKgHRA01kyXZcsIF1yFBdxcVm1xKsTHHqXNA6vME0KmYVhWS4ozy2ytuF9Ra/7z/pRtUG+dhKUyFOmWy53Wt3KVYGOcR5Rri894BTVIzE+Z6YHk9UQaFt1YQz/fXpGXFvLtBJvB8LAZWEoiBdP/VCvgkT/68GCtNH0xuTSjte0x2gZnGSAwjKJKhrbMXbZlgKmuf6VR1LVdZaedrmxLu4UX771WN7OUHkm0BOrVKsOCkLWI8u9SCaf+vs7ubumFfv1LjkcRIvvP7exKxG3W5VbEhTqWxPFMHeeEYm2Wymedu4QVC8g==",
        "card_exp_year": "enc-ejaCvDOpb2Mbl1HyDiqOzSqJ6YWGX79qU7ryzCd0x3/Yc2Y28pAwzryrHyzDohhoukv+icNv27MJchDhOY7w7Fd79BtsjyY1/a8w6S7Y3l3Jk1UiVUdYw972CAAMi5Sen3tATYuEYbjRrqvs0cRKL6z9CAQOgxLpz8hRAfG10DIfr84FkWgXyGFhLMtqo03qsvuLDAjAy27koLQMqJW7LuQWVDq6ltWsTpQPHxn8cs2yA0DK9pLuixnlcIs7II65JFvEsyv9DBsmjOObljJ1Gl6GWTv5biqNI0ezEoD3/ThqYPNvGImi83T2AtqG8bG4Pd7JdueMec1UR1bF8TDmUQ==",
        "card_exp_month": "enc-dvwvQnWYK2PcEStqra+SEHL0w/RHWMvdOh+zswpUES3EmU7veTtfmv4dgQvuidfnhorT8WFxkc2d3LMl3L+THasgxGSeATj46XWAC6urqQkmj99S0yBO3sx6UvQgWbHwLmd1a1+WrYju1E6MufcnVt+Ne8f7CDIBSPug7SYzYvLlyDn3UWJRwu/JxsfMcXLVowaZlFADkJ+Zt1UGzqAwmINe9NvtoqoQ+GbebYh4bAYmYpBCUQ/9lI/lZHMmp8U2rUb/Xfoi8S3vEgdRM1spndlAv25IW5kVwZlnXmykdjZptFYi/271/eBPKh4xF8iqXdMJmOi1Ydt4Tl+KIT+Dkw=="
    },
    {
        "name" : "KOTAK CARD 4258",
        "payment_method": "VISA",
        "card_number_visible": "4780063350374258",
        "name_on_card": "enc-guxs/c3Y1oMjdOMnVOPqivK7SeK5R8rtMInSLCKxAYHNRWcdRNglWD4PGI01KHWT+Y+IO7xJsUrOxlJ0m8RHSCpunaWMtEwm6xHvh0jtZ+vuJHkoAF8HVcNXeL6i+RR/IZposH1gzkYz4wvPyykDqFHxwwa75Vx88m6qrNi6X6mgVN9vXTJbg9Gj/1/n+4EE5/q/vWLFUUPoWn3zEG9EJ2owQO+wfAGp7f/JiIJBvPDnB8Ro4crxaVJZfr4dhVDN6anXwk7Ehgo2D5Byz9uA9DM31TX+WjCs758aeV+Kcs+/bfxb8BDiqJofxoYkOdr8DQtQFumj+HnlKsxUbS+1KA==",
        "card_security_code": "enc-cIiFo1ePinOdW+cDtYTBlo5FbVmr3Pl9NKcQXuisJv653hbkWIvPYQoxLTRUEH+0bw663kGeX3+kbZIq/GObhkLQKpMnGKxE4trQL5LEV96YpzCjdBSwt4sQTv871B4pFQV6+WrWX3GSPwT4OQw2nkw6xrc2ZMbikZgRotJ2HKFO5kULqWe1a2fEorgejVhHysJ2pGoRK1c+uB6lT5k6UrbOxV/KgOAJiIjMqXNuG/WFP92z49kaZGzfqbbBMILlTofmhNS/j9VDWdY/2CsnerdbVSccn7awvBeDiaB0+BIQ38C2NYX8GiFphubqBRkdxHHFN4b4/+VlU0z/nRlnow==",
        "card_number": "enc-AKnrYkFxfEAum7aHMjOL78RHaKPGXHCaT5TXAX+Hys4o8vHaGiEZU0ArC9VS65xsgQck4twPtGVOAR7XZcGZ4ouF+eLYcvFIxbQJlTVbO4/4HN63wL0kiBSqvEBUnZHqUgcYN5k94fR/j7ege82caWJnP0cadlGa1KTSW4r1jGjFZUEe/ilTQJyde0H/AGrVAVQokDWs66M1jQ+BthWvZq/3rpz/+YkCgM2RWVEsP7jG/xllrYrO0Efume+1tFWa1Tp5YjyQPzJI90ffMl07tgpgYY+SYMc1LxOopE9HMf8XARit2tSdq23WUFGmNaS0eDysBkmI31klZsStla1cRQ==",
        "card_exp_year": "enc-ZO7v6srS4pOSdXBgAJuvuhOBypvYJHRY036zahVWKLmVB0zl8D0fYpYIRJqHcbmLQekslsrHIs7YxWIzs3mhCxAXHDoe9UMfgvYdaTv14XjhW2PsEOZaUr5i/herFfSMMXJ7frFf5yavk4A+QLJnD/CchNzor47y4St9BnpRIEOZ7Lo/R+ACaU2GKIMYM6G8aYXBXIdF7E7ltplAvyh5Wi3T6923PaXj2gXH76y+JQrh83dlWdxr3ikYL8lxaji2xHriVaLooIS4zF5Yk85vk0CvaYPCYuEPgew4q3EqEeNwhQ1mTfVrtWH6r1JfJY/gsf8cZKMGe0bqW/sA+IvJ2w==",
        "card_exp_month": "enc-v6f4dvMOriBKTqnzpJwLzOgUWTH0HCgYt1rDpe4i5f5rIKrSa2I1azx0K1apD/GeZeSCAcXsemTPCE9Jx/iOszFdwbAPS94BYI4HhWDjT4v0V5s7M6zGV6riY3GeTbwqQ/QApQ1MDIsuwpHjgUgkfUTshtTBVYGWICJqs7Rzs3vWyRnNwY3DuCe3BaCdOUJQt7IJFTrabINYZ45JIxTDHaI/2IkUh/bvnp2CctlRXr2k8DevoV1CzRVGoagHSZMcV0yMgVMaJESNrqxX0TtJbPNSxFVuOzmJ/MswOqD45t9KSFiklf2v+/uq8n7fIxQUfUZY1ijGQrpT5aTM3qgOLQ=="
    }
]

def auto_select_card(target_card_number=None):
    """Automatically select card based on target card number from Excel data"""
    if target_card_number:
        # Try to match the card number with available cards
        for i, card in enumerate(cards):
            if 'card_number_visible' in card and card['card_number_visible'] == target_card_number:
                print(f"🎯 Auto-selected card: {card['name']} - {card['card_number_visible']}")
                return i
        
        # If exact match not found, print available cards and use default
        print(f"⚠️ Target card {target_card_number} not found in available cards")
        print("📋 Available cards:")
        for i, card in enumerate(cards):
            card_display = f"{card['name']} ({card['payment_method']})"
            if 'card_number_visible' in card:
                card_display += f" - {card['card_number_visible']}"
            print(f"  {i}: {card_display}")
    
    # Default to first card if no match found
    default_card = cards[0]
    print(f"🎯 Using default card: {default_card['name']}")
    return 0

def nbp_payment(payment_details, receipt_url):
    scno = payment_details[0]
    amount_entered = payment_details[2]
    card_no = payment_details[3]
    ph_no = payment_details[4]

    password = "fgwebcp@2020"
    
    try:
        # Step 1: Get bill details
        payload_dict = {
            "action": "fgexternal/rest/fetchBillDetails/",
            "method": "POST",
            "req": {
                "scno": scno
            },
            "auth": "TOKEN",
            "baseUrlName": "",
            "reqType": "CISENC"
        }
        
        encrypted = encrypt(payload_dict, password)
        if encrypted:
            print(f"📤 Sending Encrypted Payload:\n{encrypted}\n")

            url = "https://wss.nbpdcl.co.in/fgweb/web/json/plugin/com.fluentgrid.cp.api.SpmIntegrationsData/service"
        
            headers = [
                "Accept: application/json, text/plain, */*",
                "Content-Type: application/json",
                "Origin: https://wss.nbpdcl.co.in",
                "Referer: https://wss.nbpdcl.co.in/cportal/",
                "User-Agent: Mozilla/5.0"
            ]

            payload_b64 = encrypted
            
            command = [
                "curl",
                "-k",
                "-X", "POST",
                url,
                "-d", payload_b64
            ]
            
            for header in headers:
                command.extend(["-H", header])
            
            result = subprocess.run(command, capture_output=True, text=True)
            
            try:
                response_json = json.loads(result.stdout)
                print("✅ Response:")
                print(json.dumps(response_json, indent=4, ensure_ascii=False))
                # Extract and print scno, billNo, and name
                if isinstance(response_json, list) and response_json:
                    data = response_json[0].get("data", {})
                    scno = data.get("scno", "")
                    billno = data.get("billNo", "")
                    name = data.get("name", "")
                    print(f"\n🔎 SCNO: {scno}\n🔎 BillNo: {billno}\n🔎 Name: {name}\n")
                    if scno and billno and name:
                        # Step 2: Build payment payload
                        payment_payload = build_payment_payload(scno, name, billno, amount_entered, mobile = '9999999999')
                        print(f"💰 Payment Payload:\n{json.dumps(payment_payload, indent=4)}")
                        
                        # Step 3: Encrypt and send payment request
                        encrypted_payment = encrypt(payment_payload, password)
                        if encrypted_payment:
                            print(f"🔐 Encrypted Payment Payload:\n{encrypted_payment}\n")

                            url = "https://wss.nbpdcl.co.in/fgweb/web/json/plugin/com.fluentgrid.cp.api.PGRequestService/service"
        
                            headers = [
                                "Accept: application/json, text/plain, */*",
                                "Accept-Language: en-US,en;q=0.9",
                                "Connection: keep-alive",
                                "Content-Type: text/plain",
                                "Origin: https://wss.nbpdcl.co.in",
                                "Referer: https://wss.nbpdcl.co.in/cportal/",
                                "Sec-Fetch-Dest: empty",
                                "Sec-Fetch-Mode: cors",
                                "Sec-Fetch-Site: same-origin",
                                "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                                "sec-ch-ua: \"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
                                "sec-ch-ua-mobile: ?0",
                                "sec-ch-ua-platform: \"Windows\""
                            ]

                            encrypted_payload = encrypted_payment
                            
                            command = [
                                "curl",
                                "-k",
                                "-X", "POST",
                                url,
                                "--data-raw", encrypted_payload
                            ]
                            
                            for header in headers:
                                command.extend(["-H", header])
                            
                            result = subprocess.run(command, capture_output=True, text=True)
                            
                            try:
                                response_json = json.loads(result.stdout)
                                print("✅ Payment Request Response:")
                                print(json.dumps(response_json, indent=4, ensure_ascii=False))
                                print(response_json)
                                if response_json:
                                    payment_response = response_json
                                    if payment_response and "data" in payment_response:
                                        payment_url = payment_response["data"]
                                        
                                        # Hit the payment gateway
                                        # Generate dynamic cookies
                                        timestamp = int(time.time() * 1000)
                                        session_id = str(uuid.uuid4()).upper()
                                        
                                        # Dynamic cookies
                                        cookies = [
                                            f"bmuid={timestamp}-{session_id}",
                                            "AMCVS_3817033753EE89720A490D4D%40AdobeOrg=1",
                                            "s_cc=true",
                                            f"AMCV_3817033753EE89720A490D4D%40AdobeOrg=179643557%7CMCIDTS%7C20293%7CMCMID%7C59409027945731998754232452483312880324%7CMCAAMLH-1753686504%7C12%7CMCAAMB-1753265450%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1753088904s%7CNONE%7CvVersion%7C5.5.0",
                                            "cdContextId=30"
                                        ]
                                        
                                        cookie_string = "; ".join(cookies)
                                        
                                        headers = [
                                            "accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                                            "accept-language: en-US,en;q=0.9",
                                            "cache-control: max-age=0",
                                            "priority: u=0, i",
                                            "referer: https://wss.nbpdcl.co.in/",
                                            "sec-ch-ua: \"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
                                            "sec-ch-ua-mobile: ?0",
                                            "sec-ch-ua-platform: \"Windows\"",
                                            "sec-fetch-dest: document",
                                            "sec-fetch-mode: navigate",
                                            "sec-fetch-site: cross-site",
                                            "sec-fetch-user: ?1",
                                            "upgrade-insecure-requests: 1",
                                            "user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
                                        ]
                                        
                                        command = [
                                            "curl",
                                            "-k",
                                            "-X", "GET",
                                            payment_url,
                                            "-b", cookie_string
                                        ]
                                        
                                        for header in headers:
                                            command.extend(["-H", header])
                                        
                                        print(f"🌐 Hitting payment gateway: {payment_url}")
                                        print(f"🍪 Using cookies: {cookie_string}")
                                        
                                        try:
                                            # Use binary mode to avoid encoding issues
                                            result = subprocess.run(command, capture_output=True, text=False)
                                            
                                            print(f"📄 Response Status: {result.returncode}")
                                            
                                            # Handle the response properly
                                            if result.stdout:
                                                # Try to decode with UTF-8, fallback to latin-1 if needed
                                                try:
                                                    response_text = result.stdout.decode('utf-8')
                                                except UnicodeDecodeError:
                                                    response_text = result.stdout.decode('latin-1')
                                                
                                                print(f"📄 Response Length: {len(response_text)} characters")
                                                if response_text:
                                                    """Extract and URL decode the window.ssr_payload from the response"""
                                                    # Pattern to match window.ssr_payload=JSON.parse(decodeURIComponent('...'))
                                                    pattern = r'window\.ssr_payload=JSON\.parse\(decodeURIComponent\(\'([^\']+)\'\)\)'
                                                    
                                                    match = re.search(pattern, response_text)
                                                    
                                                    if match:
                                                        encoded_payload = match.group(1)
                                                        print(f"🔍 Found encoded payload: {encoded_payload[:100]}...")
                                                        
                                                        try:
                                                            # URL decode the payload
                                                            decoded_payload = urllib.parse.unquote(encoded_payload)
                                                            print(f"🔓 Decoded payload: {decoded_payload[:200]}...")
                                                            
                                                            # Parse as JSON for pretty printing
                                                            payload_json = json.loads(decoded_payload)
                                                            print("\n📋 SSR Payload (Formatted):")
                                                            print(json.dumps(payload_json, indent=2, ensure_ascii=False))
                                                            
                                                            # Extract key information
                                                            if 'initPayload' in payload_json:
                                                                init_payload = payload_json['initPayload']['payload']
                                                                merchantId = init_payload.get('merchantId', 'N/A')
                                                                client_auth_token = init_payload.get('clientAuthToken', 'N/A')
                                                                customer_id = init_payload.get('customerId', 'N/A')
                                                                order_id = payload_json.get('processPayload', {}).get('payload', {}).get('orderId', 'N/A')
                                                                amount = payload_json.get('processPayload', {}).get('payload', {}).get('amount', 'N/A')
                                                                
                                                                # Send payment request to HDFC gateway
                                                                if order_id != 'N/A':
                                                                    # Automatically select card based on target card number
                                                                    selected_card_index = auto_select_card(card_no)

                                                                    url = "https://smartgateway.hdfcbank.com/wapi/txns"
        
                                                                    # Generate dynamic session ID and timestamp
                                                                    timestamp = int(time.time() * 1000)
                                                                    session_id = str(uuid.uuid4()).upper()
                                                                    idempotency_key = str(uuid.uuid4())
                                                                    
                                                                    # Headers
                                                                    headers = [
                                                                        "accept: */*",
                                                                        "accept-language: en-US,en;q=0.9",
                                                                        "cache-control: no-cache",
                                                                        "content-type: application/x-www-form-urlencoded",
                                                                        "origin: https://smartgateway.hdfcbank.com",
                                                                        "priority: u=1, i",
                                                                        "sdk-app-name: unknown_appname",
                                                                        "sdk-client-id: hdfcmaster",
                                                                        "sdk-dotp-support: false",
                                                                        "sdk-godel-build-version: unknown_build",
                                                                        "sdk-godel-version: 1.57.12",
                                                                        "sdk-mandate-support: false",
                                                                        "sdk-os: WEB",
                                                                        "sdk-ppflow: paymentpage,PP_NEW",
                                                                        "sdk-redirection-flow: true",
                                                                        "sdk-tokenisation-support: true",
                                                                        "sdk-user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                                                                        "sdk-version-dotp: 5.0.52",
                                                                        "sdk-version-ec: 4.1.0",
                                                                        "sdk-version-ec-config: 1.155.1",
                                                                        "sdk-version-flyer: 2.5.2",
                                                                        "sdk-version-hyperos: 1.0.0-hyper-core-web.50",
                                                                        "sdk-version-hyperos-config: 56099073966473353-patch-1.57.12",
                                                                        "sdk-version-hyperos-tracker: 2.1.19",
                                                                        "sdk-version-hyperpay: 4.117.15-release-20250714.1",
                                                                        "sdk-version-hyperpay-config: 1.155.1",
                                                                        "sdk-version-hyperpay-icons: 1.165.1",
                                                                        "sdk-version-hyperpay-strings: 1.165.1",
                                                                        "sdk-version-upiintent: 4.18.8",
                                                                        "sdk-version-upiintent-config: 1.155.1",
                                                                        "sec-ch-ua: \"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
                                                                        "sec-ch-ua-mobile: ?0",
                                                                        "sec-ch-ua-platform: \"Windows\"",
                                                                        "sec-fetch-dest: empty",
                                                                        "sec-fetch-mode: cors",
                                                                        "sec-fetch-site: same-origin",
                                                                        "user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                                                                        f"x-idempotency-key: {idempotency_key}",
                                                                        f"x-jp-merchant-id: {merchantId}",
                                                                        f"x-merchantid: {merchantId}",
                                                                        f"x-orderid: {order_id}",
                                                                        f"x-session-id: {session_id}"
                                                                    ]
                                                                    
                                                                    # Generate dynamic cookies
                                                                    adobe_tracking_id = ''.join(random.choices(string.digits, k=9))
                                                                    adobe_session_id = ''.join(random.choices(string.hexdigits.upper(), k=32))
                                                                    context_id = str(random.randint(10, 99))
                                                                    
                                                                    # Dynamic cookies
                                                                    cookies = [
                                                                        f"bmuid={timestamp}-{session_id}",
                                                                        "AMCVS_3817033753EE89720A490D4D%40AdobeOrg=1",
                                                                        "s_cc=true",
                                                                        f"AMCV_3817033753EE89720A490D4D%40AdobeOrg={adobe_tracking_id}%7CMCIDTS%7C20293%7CMCMID%7C{adobe_session_id}%7CMCAAMLH-1753686504%7C12%7CMCAAMB-1753265450%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1753088904s%7CNONE%7CvVersion%7C5.5.0",
                                                                        f"cdContextId={context_id}"
                                                                    ]
                                                                    
                                                                    cookie_string = "; ".join(cookies)
                                                                    
                                                                    # Get selected card details
                                                                    selected_card = cards[selected_card_index]
                                                                    print(f"💳 Using {selected_card['name']} for payment")
                                                                    
                                                                    # Form data with dynamic card selection
                                                                    form_data = {
                                                                        "tokenize": "true",
                                                                        "save_to_locker": "true",
                                                                        "redirect_after_payment": "true",
                                                                        "payment_method_type": "CARD",
                                                                        "payment_method": selected_card["payment_method"],
                                                                        "payment_channel": "WEB",
                                                                        "order_id": order_id,
                                                                        "offer_token": "",
                                                                        "name_on_card": selected_card["name_on_card"],
                                                                        "metadata": '{"pp_mode":"RELEASE","payment_channel":"WEB","microapp":"hyperpay","cred_offer_data":[]}',
                                                                        "merchant_id": merchantId,
                                                                        "language": "english",
                                                                        "format": "json",
                                                                        "discountedAmount": "100.0",
                                                                        "client_type": "WEB_POP_UP",
                                                                        "client_auth_token": client_auth_token,
                                                                        "card_security_code": selected_card["card_security_code"],
                                                                        "card_number": selected_card["card_number"],
                                                                        "card_exp_year": selected_card["card_exp_year"],
                                                                        "card_exp_month": selected_card["card_exp_month"],
                                                                        "card_encoding_version": "2021-01-22",
                                                                        "auth_type": "THREE_DS",
                                                                        "additional_payment_details": "[]",
                                                                        "add_merchant_return_url": "true",
                                                                        "payment_page_client_id": "hdfcmaster"
                                                                    }
                                                                    
                                                                    # Convert form data to URL-encoded string
                                                                    form_data_string = urllib.parse.urlencode(form_data)
                                                                    
                                                                    command = [
                                                                        "curl",
                                                                        "-k",
                                                                        "-X", "POST",
                                                                        url,
                                                                        "-d", form_data_string,
                                                                        "-b", cookie_string
                                                                    ]
                                                                    
                                                                    for header in headers:
                                                                        command.extend(["-H", header])
                                                                    
                                                                    print(f"\n💳 Sending payment request to HDFC gateway...")
                                                                    print(f"🔑 Order ID: {order_id}")
                                                                    print(f"🔑 Client Auth Token: {client_auth_token}")
                                                                    
                                                                    try:
                                                                        result = subprocess.run(command, capture_output=True, text=True)
                                                                        
                                                                        if result.returncode == 0:
                                                                            # Try to parse JSON response
                                                                            try:
                                                                                response_json = json.loads(result.stdout)
                                                                                print(response_json)
                                                                                # Extract URL from the response and hit it
                                                                                if isinstance(response_json, dict):
                                                                                    # Look for common URL fields in the response
                                                                                    url_fields = ['url', 'redirectUrl', 'paymentUrl', 'gatewayUrl', 'redirect_url', 'payment_url']
                                                                                    extracted_url = None
                                                                                    
                                                                                    # First, check for the specific nested structure: payment.authentication.url
                                                                                    if 'payment' in response_json and isinstance(response_json['payment'], dict):
                                                                                        if 'authentication' in response_json['payment'] and isinstance(response_json['payment']['authentication'], dict):
                                                                                            if 'url' in response_json['payment']['authentication']:
                                                                                                extracted_url = response_json['payment']['authentication']['url']
                                                                                    
                                                                                    # If not found in nested structure, look for direct URL fields
                                                                                    if not extracted_url:
                                                                                        for field in url_fields:
                                                                                            if field in response_json:
                                                                                                extracted_url = response_json[field]
                                                                                                break
                                                                                    
                                                                                    # If still not found, look in other nested structures
                                                                                    if not extracted_url:
                                                                                        for key, value in response_json.items():
                                                                                            if isinstance(value, dict):
                                                                                                for url_field in url_fields:
                                                                                                    if url_field in value:
                                                                                                        extracted_url = value[url_field]
                                                                                                        break
                                                                                                if extracted_url:
                                                                                                    break
                                                                                    
                                                                                    print('Extracted url:')
                                                                                    print(extracted_url)
                                                                                    
                                                                                    if extracted_url:
                                                                                        """Hit the extracted URL from payment response"""
        
                                                                                        # Generate dynamic session ID and timestamp
                                                                                        timestamp = int(time.time() * 1000)
                                                                                        session_id = str(uuid.uuid4()).upper()
                                                                                        
                                                                                        # Headers for the request
                                                                                        headers = [
                                                                                            "accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                                                                                            "accept-language: en-US,en;q=0.9",
                                                                                            "cache-control: max-age=0",
                                                                                            "priority: u=0, i",
                                                                                            "sec-ch-ua: \"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
                                                                                            "sec-ch-ua-mobile: ?0",
                                                                                            "sec-ch-ua-platform: \"Windows\"",
                                                                                            "sec-fetch-dest: document",
                                                                                            "sec-fetch-mode: navigate",
                                                                                            "sec-fetch-site: cross-site",
                                                                                            "sec-fetch-user: ?1",
                                                                                            "upgrade-insecure-requests: 1",
                                                                                            "user-agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
                                                                                        ]
                                                                                        
                                                                                        # Generate dynamic cookies
                                                                                        adobe_tracking_id = ''.join(random.choices(string.digits, k=9))
                                                                                        adobe_session_id = ''.join(random.choices(string.hexdigits.upper(), k=32))
                                                                                        context_id = str(random.randint(10, 99))
                                                                                        
                                                                                        # Dynamic cookies
                                                                                        cookies = [
                                                                                            f"bmuid={timestamp}-{session_id}",
                                                                                            "AMCVS_3817033753EE89720A490D4D%40AdobeOrg=1",
                                                                                            "s_cc=true",
                                                                                            f"AMCV_3817033753EE89720A490D4D%40AdobeOrg={adobe_tracking_id}%7CMCIDTS%7C20293%7CMCMID%7C{adobe_session_id}%7CMCAAMLH-1753686504%7C12%7CMCAAMB-1753265450%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1753088904s%7CNONE%7CvVersion%7C5.5.0",
                                                                                            f"cdContextId={context_id}"
                                                                                        ]
                                                                                        
                                                                                        cookie_string = "; ".join(cookies)
                                                                                        
                                                                                        url = extracted_url

                                                                                        command = [
                                                                                            "curl",
                                                                                            "-k",
                                                                                            "-X", "GET",
                                                                                            url,
                                                                                            "-b", cookie_string
                                                                                        ]
                                                                                        
                                                                                        for header in headers:
                                                                                            command.extend(["-H", header])
                                                                                        
                                                                                        try:
                                                                                            result = subprocess.run(command, capture_output=True, text=True)
                                                                                            
                                                                                            if result.returncode == 0:
                                                                                                # Save response to HTML file
                                                                                                timestamp = int(time.time())
                                                                                                filename = f"payment_gateway_response_{timestamp}.html"
                                                                                                
                                                                                                with open(filename, 'w', encoding='utf-8') as f:
                                                                                                    f.write(result.stdout)
                                                                                                
                                                                                                print(f"💾 Payment Gateway Response saved to: {filename}")

                                                                                                """Extract form data from HTML and create VPAS URL"""
                                                                                                # Extract form action URL

                                                                                                html_content = result.stdout
                                                                                                form_action_pattern = r'<form[^>]*action=["\']([^"\']+)["\'][^>]*>'
                                                                                                form_action_match = re.search(form_action_pattern, html_content, re.IGNORECASE)
                                                                                                
                                                                                                if not form_action_match:
                                                                                                    print("❌ No form action found in HTML")
                                                                                                    return
                                                                                                
                                                                                                form_action_url = form_action_match.group(1)
                                                                                                
                                                                                                # Extract all form fields
                                                                                                form_data = {}
                                                                                                
                                                                                                # Extract input fields
                                                                                                input_pattern = r'<input[^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)["\'][^>]*>'
                                                                                                input_matches = re.findall(input_pattern, html_content, re.IGNORECASE)
                                                                                                
                                                                                                for name, value in input_matches:
                                                                                                    form_data[name] = value
                                                                                                
                                                                                                # Extract hidden fields
                                                                                                hidden_pattern = r'<input[^>]*type=["\']hidden["\'][^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)["\'][^>]*>'
                                                                                                hidden_matches = re.findall(hidden_pattern, html_content, re.IGNORECASE)
                                                                                                
                                                                                                for name, value in hidden_matches:
                                                                                                    form_data[name] = value
                                                                                                
                                                                                                if not form_data:
                                                                                                    print("❌ No form data found in HTML")
                                                                                                    return
                                                                                                
                                                                                                # Create VPAS URL with extracted parameters
                                                                                                base_url = "https://hdfcbankpayments.hdfcbank.com/PG/VPAS.htm"
                                                                                                
                                                                                                # Extract key parameters from form data
                                                                                                trandata = form_data.get('trandata', '')
                                                                                                tranportalId = form_data.get('tranportalId', '76506565')  # Default value
                                                                                                responseURL = form_data.get('responseURL', '')
                                                                                                errorURL = form_data.get('errorURL', '')
                                                                                                
                                                                                                # Browser parameters
                                                                                                browser_params = {
                                                                                                    'browserLanguage': 'en-US',
                                                                                                    'browserColorDepth': '24',
                                                                                                    'browserScreenHeight': '768',
                                                                                                    'browserScreenWidth': '1366',
                                                                                                    'browserTZ': '-330',
                                                                                                    'javaEnabled': 'false',
                                                                                                    'jsEnabled': 'true'
                                                                                                }
                                                                                                
                                                                                                # Build the VPAS URL
                                                                                                vpas_params = {
                                                                                                    'actionVPAS': 'VbvVEReqProcessHTTP',
                                                                                                    'tranportalId': tranportalId,
                                                                                                    'responseURL': responseURL,
                                                                                                    'errorURL': errorURL,
                                                                                                    'trandata': trandata
                                                                                                }
                                                                                                
                                                                                                # Add browser parameters
                                                                                                vpas_params.update(browser_params)
                                                                                                
                                                                                                # Create the final URL
                                                                                                vpas_url = base_url + "?" + urllib.parse.urlencode(vpas_params)
                                                                                                print(vpas_url)
                                                                                                if vpas_url:
                                                                                                    """Hit the VPAS URL to continue payment flow"""
        
                                                                                                    # Generate dynamic session data
                                                                                                    timestamp = int(time.time() * 1000)
                                                                                                    session_id = str(uuid.uuid4()).upper()
                                                                                                    
                                                                                                    # Headers for the VPAS request
                                                                                                    headers = [
                                                                                                        "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                                                                                                        "Accept-Language: en-US,en;q=0.9",
                                                                                                        "Cache-Control: max-age=0",
                                                                                                        "Connection: keep-alive",
                                                                                                        "Sec-Fetch-Dest: document",
                                                                                                        "Sec-Fetch-Mode: navigate",
                                                                                                        "Sec-Fetch-Site: cross-site",
                                                                                                        "Upgrade-Insecure-Requests: 1",
                                                                                                        "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                                                                                                        "sec-ch-ua: \"Not)A;Brand\";v=\"8\", \"Chromium\";v=\"138\", \"Google Chrome\";v=\"138\"",
                                                                                                        "sec-ch-ua-mobile: ?0",
                                                                                                        "sec-ch-ua-platform: \"Windows\""
                                                                                                    ]
                                                                                                    
                                                                                                    # Generate dynamic cookies
                                                                                                    adobe_tracking_id = ''.join(random.choices(string.digits, k=9))
                                                                                                    adobe_session_id = ''.join(random.choices(string.hexdigits.upper(), k=32))
                                                                                                    context_id = str(random.randint(10, 99))
                                                                                                    
                                                                                                    # Dynamic cookies
                                                                                                    cookies = [
                                                                                                        f"bmuid={timestamp}-{session_id}",
                                                                                                        "AMCVS_3817033753EE89720A490D4D%40AdobeOrg=1",
                                                                                                        "s_cc=true",
                                                                                                        f"AMCV_3817033753EE89720A490D4D%40AdobeOrg={adobe_tracking_id}%7CMCIDTS%7C20293%7CMCMID%7C{adobe_session_id}%7CMCAAMLH-1753686504%7C12%7CMCAAMB-1753265450%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1753088904s%7CNONE%7CvVersion%7C5.5.0",
                                                                                                        f"cdContextId={context_id}"
                                                                                                    ]
                                                                                                    
                                                                                                    cookie_string = "; ".join(cookies)
                                                                                                    
                                                                                                    command = [
                                                                                                        "curl",
                                                                                                        "-k",
                                                                                                        "-L",  # Follow redirects
                                                                                                        "-X", "GET",
                                                                                                        vpas_url,
                                                                                                        "-b", cookie_string
                                                                                                    ]
                                                                                                    
                                                                                                    for header in headers:
                                                                                                        command.extend(["-H", header])
                                                                                                    
                                                                                                    try:
                                                                                                        result = subprocess.run(command, capture_output=True, text=True)
                                                                                                        
                                                                                                        if result.returncode == 0:
                                                                                                            # Check for processing message
                                                                                                            if "processing" in result.stdout.lower() or "please wait" in result.stdout.lower():
                                                                                                                print("⏳ Payment processing detected!")
                                                                                                            
                                                                                                            # Save VPAS response to HTML file
                                                                                                            timestamp = int(time.time())
                                                                                                            filename = f"vpas_response_{timestamp}.html"
                                                                                                            
                                                                                                            with open(filename, 'w', encoding='utf-8') as f:
                                                                                                                f.write(result.stdout)
                                                                                                            
                                                                                                            print(f"💾 VPAS Response saved to: {filename}")

                                                                                                            html_content = result.stdout

                                                                                                            # Extract form action URL
                                                                                                            form_action_pattern = r'<form[^>]*action=["\']([^"\']+)["\'][^>]*>'
                                                                                                            form_action_match = re.search(form_action_pattern, html_content, re.IGNORECASE)
                                                                                                            
                                                                                                            if form_action_match:
                                                                                                                form_action_url = form_action_match.group(1)

                                                                                                                # Check if this is an ACS (3D Secure) request
                                                                                                                if 'wibmo.com' in form_action_url or 'acs' in form_action_url.lower():
                                                                                                                    print("🔐 Detected ACS (3D Secure) request")
                                                                                                                    """Extract action URL and payload from HTML and send ACS request"""
                                                                                                                    
                                                                                                                    # Extract all form fields to build payload
                                                                                                                    form_data = {}
                                                                                                                    
                                                                                                                    # Extract input fields
                                                                                                                    input_pattern = r'<input[^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)["\'][^>]*>'
                                                                                                                    input_matches = re.findall(input_pattern, html_content, re.IGNORECASE)
                                                                                                                    
                                                                                                                    for name, value in input_matches:
                                                                                                                        form_data[name] = value
                                                                                                                    
                                                                                                                    # Extract hidden fields specifically
                                                                                                                    hidden_pattern = r'<input[^>]*type=["\']hidden["\'][^>]*name=["\']([^"\']+)["\'][^>]*value=["\']([^"\']*)["\'][^>]*>'
                                                                                                                    hidden_matches = re.findall(hidden_pattern, html_content, re.IGNORECASE)
                                                                                                                    
                                                                                                                    for name, value in hidden_matches:
                                                                                                                        form_data[name] = value
                                                                                                                        print(f"🔒 Hidden field: {name} = {value}")
                                                                                                                    
                                                                                                                    if not form_data:
                                                                                                                        print("❌ No form data found in HTML")
                                                                                                                        return None
                                                                                                                    
                                                                                                                    # Convert form data to URL-encoded string
                                                                                                                    payload = urllib.parse.urlencode(form_data)
                                                                                                                    print(f"\n📤 Payload: {payload}")
                                                                                                                    
                                                                                                                    # Headers for the ACS request
                                                                                                                    headers = {
                                                                                                                        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                                        'accept-language': 'en-US,en;q=0.9',
                                                                                                                        'cache-control': 'max-age=0',
                                                                                                                        'content-type': 'application/x-www-form-urlencoded',
                                                                                                                        'origin': 'https://hdfcbankpayments.hdfcbank.com',
                                                                                                                        'priority': 'u=0, i',
                                                                                                                        'referer': 'https://hdfcbankpayments.hdfcbank.com/',
                                                                                                                        'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
                                                                                                                        'sec-ch-ua-mobile': '?0',
                                                                                                                        'sec-ch-ua-platform': '"Windows"',
                                                                                                                        'sec-fetch-dest': 'document',
                                                                                                                        'sec-fetch-mode': 'navigate',
                                                                                                                        'sec-fetch-site': 'cross-site',
                                                                                                                        'upgrade-insecure-requests': '1',
                                                                                                                        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                                                                                    }
                                                                                                                    
                                                                                                                    # Generate dynamic cookies
                                                                                                                    timestamp = int(time.time() * 1000)
                                                                                                                    session_id = str(uuid.uuid4()).upper()
                                                                                                                    
                                                                                                                    # Generate random Adobe tracking ID
                                                                                                                    adobe_tracking_id = ''.join(random.choices(string.digits, k=9))
                                                                                                                    adobe_session_id = ''.join(random.choices(string.hexdigits.upper(), k=32))
                                                                                                                    
                                                                                                                    # Generate random context ID
                                                                                                                    context_id = str(random.randint(10, 99))
                                                                                                                    
                                                                                                                    # Dynamic cookies
                                                                                                                    cookies = {
                                                                                                                        'bmuid': f'{timestamp}-{session_id}',
                                                                                                                        'AMCVS_3817033753EE89720A490D4D%40AdobeOrg': '1',
                                                                                                                        's_cc': 'true',
                                                                                                                        'AMCV_3817033753EE89720A490D4D%40AdobeOrg': f'{adobe_tracking_id}%7CMCIDTS%7C20293%7CMCMID%7C{adobe_session_id}%7CMCAAMLH-1753686504%7C12%7CMCAAMB-1753265450%7CRKhpRz8krg2tLO6pguXWp5olkAcUniQYPHaMWWgdJ3xzPWQmdj0y%7CMCOPTOUT-1753088904s%7CNONE%7CvVersion%7C5.5.0',
                                                                                                                        'cdContextId': context_id
                                                                                                                    }
                                                                                                                    
                                                                                                                    print(f"\n🚀 Sending ACS request to: {form_action_url}")
                                                                                                                    print(f"📤 Payload: {payload}")
                                                                                                                    
                                                                                                                    try:
                                                                                                                        # Send POST request using requests library
                                                                                                                        response = requests.post(
                                                                                                                            form_action_url,
                                                                                                                            headers=headers,
                                                                                                                            cookies=cookies,
                                                                                                                            data=payload
                                                                                                                        )
                                                                                                                        if response.status_code == 200 and response.text:
                                                                                                                            print(f"📄 Response Status: {response.status_code}")
                                                                                                                            print(f"📄 Response Headers: {dict(response.headers)}")
                                                                                                                            print(f"\n📄 Response Content:")
                                                                                                                            print("=" * 80)
                                                                                                                            print(response.text)
                                                                                                                            print("=" * 80)
                                                                                                                            
                                                                                                                            # Save response to HTML file
                                                                                                                            timestamp = int(time.time())
                                                                                                                            filename = f"acs_response_{timestamp}.html"
                                                                                                                            
                                                                                                                            with open(filename, 'w', encoding='utf-8') as f:
                                                                                                                                f.write(response.text)
                                                                                                                            
                                                                                                                            print(f"💾 Response saved to: {filename}")

                                                                                                                            otp_post_resp = ''
                                                                                                                            
                                                                                                                            final_amount = get_string_between(response.text,'Complete Payment of Rs. ','</h1>')
                                                                                                                            if final_amount == False:
                                                                                                                                final_amount = get_string_between(response.text,'amount of',' on').strip()
                                                                                                                                match = re.search(r'\d+(?:\.\d{2})?', final_amount)
                                                                                                                                final_amount = match.group()
                                                                                                                            
                                                                                                                            print('Final amount : ',final_amount)                                                                                                                            
                                                                                                                            if float(amount_entered) == float(final_amount):
                                                                                                                                # return 'Success', f"✅ Process successfully completed and OTP sent for {consumer_id}", ['1','2','3','4','5']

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
                                                                                                                                        if ph_no in our_number and final_amount in message and 'NBPDCL POS' in message and card_last_four in message:
                                                                                                                                            break
                                                                                                                                
                                                                                                                                print(our_number)
                                                                                                                                print(message)
                                                                                                                                otp = str(message).split(' ')[0]
                                                                                                                                print(otp)
                                                                                                                                # return 'Success', f"✅ Process successfully completed and OTP {otp} sent for {consumer_id}"

                                                                                                                                creq = form_data['creq']
                                                                                                                                
                                                                                                                                if 'https://secure-acs2ui-b4' in form_action_url:
                                                                                                                                    payload = {
                                                                                                                                        'otpValue' : otp,
                                                                                                                                        'creq' : creq,
                                                                                                                                        'acctId' : '',
                                                                                                                                        'formReqType' : 'SUBMIT'
                                                                                                                                    }
                                                                                                                                elif 'https://secure-acs2ui-b1' in form_action_url:
                                                                                                                                    payload = {
                                                                                                                                        'otpValue' : otp,
                                                                                                                                        'creq' : creq,
                                                                                                                                        'formReqType' : 'SUBMIT',
                                                                                                                                        'browserFingerprint' : 'eyJ1c2VyLWFnZW50Ijp7InZhbHVlIjoiTW96aWxsYS81LjAgKFdpbmRvd3MgTlQgMTAuMDsgV2luNjQ7IHg2NDsgcnY6MTQxLjApIEdlY2tvLzIwMTAwMTAxIEZpcmVmb3gvMTQxLjAiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImFwcC12ZXJzaW9uIjp7InZhbHVlIjoiNS4wIChXaW5kb3dzKSIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDUgcGx1Z2lucyIsInN0YXR1cyI6ImhlYWRmdWwifSwicGx1Z2lucy1wcm90b3R5cGUiOnsidmFsdWUiOiJQbHVnaW5BcnJheSBhbmQgUGx1Z2luIHByb3RvdHlwZSBhcmUgY29uc2lzdGVudCIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZSI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbWltZSB0eXBlcyIsInN0YXR1cyI6ImhlYWRmdWwifSwibWltZS1wcm90b3R5cGUiOnsidmFsdWUiOiJNaW1lVHlwZUFycmF5IGFuZCBNaW1lVHlwZSBwcm90b3R5cGUgYXJlIGNvbnNpc3RlbnQiLCJzdGF0dXMiOiJoZWFkZnVsIn0sImxhbmd1YWdlcyI6eyJ2YWx1ZSI6IkRldGVjdGVkIDIgbGFuZ3VhZ2VzIGFuZCB1c2luZyBlbi1VUyIsInN0YXR1cyI6ImhlYWRmdWwifSwid2ViZHJpdmVyIjp7InZhbHVlIjoiTWlzc2luZyB3ZWJkcml2ZXIiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInRpbWUtZWxhcHNlIjp7InZhbHVlIjoiVGltZSBlbGFwc2VkIHRvIGNsb3NlIGFsZXJ0OiAwICg8IDMwKSIsInN0YXR1cyI6ImhlYWRsZXNzIn0sImNocm9tZS1lbGVtZW50Ijp7InZhbHVlIjoiQ2hyb21lIGVsZW1lbnQgbm90IHByZXNlbnQiLCJzdGF0dXMiOiJ1bmRlZmluZWQifSwicGVybWlzc2lvbiI6eyJ2YWx1ZSI6IlBlcm1pc3Npb24gc3RhdHVzIGlzIFwicHJvbXB0XCIgYW5kIG5vdGlmaWNhdGlvbiBwZXJtaXNzaW9uIGlzIFwiZGVmYXVsdFwiIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJkZXZ0b29sIjp7InZhbHVlIjoiTm90IHVzaW5nIGRldnRvb2xzIHByb3RvY29sIiwic3RhdHVzIjoiaGVhZGZ1bCJ9LCJpbWFnZSI6eyJ2YWx1ZSI6IkJyb2tlbiBpbWFnZSBoYXMgd2lkdGggMCBhbmQgaGVpZ2h0IDAiLCJzdGF0dXMiOiJ1bmtub3duIn0sIm91dGVyIjp7InZhbHVlIjoiT3V0ZXJoZWlnaHQ6IDY3MiBhbmQgb3V0ZXJ3aWR0aDogMTA2NSIsInN0YXR1cyI6ImhlYWRmdWwifSwiY29ubmVjdGlvbi1ydHQiOnsidmFsdWUiOiJDb25uZWN0aW9uLXJ0dCBub3QgZGVmaW5lZCIsInN0YXR1cyI6InVuZGVmaW5lZCJ9LCJtb3VzZS1tb3ZlIjp7InZhbHVlIjoiTW92ZW1lbnRYIGFuZCBtb3ZlbWVudFkgdmFyeSBpbiBtb3VzZSBldmVudHMiLCJzdGF0dXMiOiJoZWFkZnVsIn0sInN1bW1hcnkiOnsiaXNIZWFkbGVzcyI6ZmFsc2UsImNvbmZpZGVuY2UiOjc1LCJoZWFkbGVzc0NvdW50IjoxLCJoZWFkZnVsQ291bnQiOjEyLCJ1bmRlZmluZWRDb3VudCI6MywidGltZXN0YW1wIjoiMjAyNS0wOC0wNVQwNzozNTo0OS40NzZaIn19'
                                                                                                                                    }

                                                                                                                                headers = {
                                                                                                                                    'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                                                    'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                                                    'Referer' : form_action_url,
                                                                                                                                    'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                                                                                                }

                                                                                                                                cookies_text = get_cookie(form_action_url,creq)
                                                                                                                                print('Cookie text : ',cookies_text)

                                                                                                                                cookie_dict = {
                                                                                                                                    '__cf_bm' : get_string_between(cookies_text, '__cf_bm=', ';'),
                                                                                                                                    '__cfruid' : get_string_between(cookies_text, '__cfruid=', ';'),
                                                                                                                                    '_cfuvid' : get_string_between(cookies_text, '_cfuvid=', ';'),
                                                                                                                                    # 'cf_clearance' : decryption.get_string_between(cookies_text, 'cf_clearance=', ';')
                                                                                                                                }
                                                                                                                                
                                                                                                                                otp_post_resp = requests.post(form_action_url,data=payload,headers=headers,cookies=cookie_dict)
                                                                                                                                if otp_post_resp.status_code == 200 and otp_post_resp.text:
                                                                                                                                    if os.path.exists(PAYEMENT_LOG_FILE):
                                                                                                                                        with open(PAYEMENT_LOG_FILE, "a", encoding="utf-8") as f:
                                                                                                                                            date = datetime.now().strftime("%Y-%m-%d")
                                                                                                                                            f.write(f"OTP Status: Success , Status: Failure , Consumer Id : {scno}, Date: {date}\n")

                                                                                                                                    print(otp_post_resp.text)
                                                                                                                                    print(otp_post_resp.headers)

                                                                                                                                    if 'OTP entered by you is incorrect, please try again with correct OTP to complete the transaction.' in otp_post_resp.text:
                                                                                                                                        return 'Failure', f"❌ Incorrect otp found for {scno}", []

                                                                                                                                    url = get_string_between(otp_post_resp.text, 'action= "', '" >')
                                                                                                                                    threeDSSessionData = get_string_between(otp_post_resp.text, 'threeDSSessionData" value= "', '" />')
                                                                                                                                    cres = get_string_between(otp_post_resp.text, 'cres" value= "', '" >')

                                                                                                                                    payload = {
                                                                                                                                        'threeDSSessionData' : threeDSSessionData,
                                                                                                                                        'cres' : cres
                                                                                                                                    }

                                                                                                                                    print(url,threeDSSessionData,cres)

                                                                                                                                    headers = {
                                                                                                                                        'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                                                        'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                                                        'Referer' : 'https://secure-acs2ui-b4-indmum-munmdc.wibmo.com/',
                                                                                                                                        # Cookie: JSESSIONID=ZjmSmB4gPKd7U1V5UI-uSOjTYY9iXpCSK2jIoPaoeo1xPQTZNmwW!1887680289; NSC_WT_Qbznfou_Hbufxbz_QH=ffffffff09e9e90845525d5f4f58455e445a4a422978; TS01a7549f=016d05ce014efb0e3b472d2d65f5d83866105221b3ed3721bb119a9c04ce427498a098850ebe6513c32ee9b9d692592db0180b397d3fae44382980e6325f01980e746102e621a0d9d276f99341f3b21db271a4531941befd9cbdf6be02601c32da99600924b8851783a80e3cf1102f96586878d8a0c9cd6d33484751de6d97af351b4717e60b74a5ad093a00e2c34f03326fa0c66d5bb60725ee0e3621a596186fb6c6312d
                                                                                                                                        'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                                                                                                    }

                                                                                                                                    vbvcresprocesshttp = requests.post(url, data=payload, headers=headers)
                                                                                                                                    if vbvcresprocesshttp.status_code == 200 and vbvcresprocesshttp.text:
                                                                                                                                        print(vbvcresprocesshttp.text)
                                                                                                                                        print(vbvcresprocesshttp.headers)

                                                                                                                                        url = get_string_between(vbvcresprocesshttp.text, "action='", "' method")
                                                                                                                                        paymentid = get_string_between(vbvcresprocesshttp.text, 'paymentid" value=', "'/>").replace("'",'')
                                                                                                                                        trackid = get_string_between(vbvcresprocesshttp.text, 'trackid" value=', "'/>").replace("'",'')
                                                                                                                                        tranid = get_string_between(vbvcresprocesshttp.text, 'tranid" value=', "'/>").replace("'",'')
                                                                                                                                        trandata = get_string_between(vbvcresprocesshttp.text, 'trandata" value=', "'/>").replace("'",'')

                                                                                                                                        print(url)
                                                                                                                                        print(paymentid)
                                                                                                                                        print(trackid)
                                                                                                                                        print(tranid)
                                                                                                                                        print(trandata)

                                                                                                                                        payload = {
                                                                                                                                            'paymentid' : paymentid,
                                                                                                                                            'trackid' : trackid,
                                                                                                                                            'tranid' : tranid,
                                                                                                                                            'trandata' : trandata,
                                                                                                                                            "auth": "",
                                                                                                                                            "ref": "",
                                                                                                                                            "amt": "",
                                                                                                                                            "result": "",
                                                                                                                                            "udf1": "",
                                                                                                                                            "udf2": "",
                                                                                                                                            "udf3": "",
                                                                                                                                            "udf4": "",
                                                                                                                                            "udf5": "",
                                                                                                                                            "udf6": "",
                                                                                                                                            "udf7": "",
                                                                                                                                            "udf8": "",
                                                                                                                                            "udf9": "",
                                                                                                                                            "udf10": "",
                                                                                                                                            "udf11": "",
                                                                                                                                            "udf12": "",
                                                                                                                                            "udf13": "",
                                                                                                                                            "udf14": "",
                                                                                                                                            "udf15": "",
                                                                                                                                            "udf16": "",
                                                                                                                                            "udf17": "",
                                                                                                                                            "udf18": "",
                                                                                                                                            "udf19": "",
                                                                                                                                            "udf20": "",
                                                                                                                                            "udf21": "",
                                                                                                                                            "udf22": "",
                                                                                                                                            "udf23": "",
                                                                                                                                            "udf24": "",
                                                                                                                                            "udf25": "",
                                                                                                                                            "postdate": "",
                                                                                                                                            "avr": "",
                                                                                                                                            "authRespCode": "",
                                                                                                                                            "threeDSServerTranID": "",
                                                                                                                                            "dsTranID": "",
                                                                                                                                            "acsTranID": ""
                                                                                                                                        }

                                                                                                                                        headers = {
                                                                                                                                            'Accept' : 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                                                                                                                                            'Content-Type' : 'application/x-www-form-urlencoded',
                                                                                                                                            'Referer' : 'https://hdfcbankpayments.hdfcbank.com/',
                                                                                                                                            'User-Agent' : 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36'
                                                                                                                                        }

                                                                                                                                        hdfc_bihar_redir_302 = requests.post(url, data=payload, headers=headers, allow_redirects=False)
                                                                                                                                        if hdfc_bihar_redir_302.status_code == 302:
                                                                                                                                            print(hdfc_bihar_redir_302.text)
                                                                                                                                            print(hdfc_bihar_redir_302.headers)

                                                                                                                                            hdfc_bihar_redir_302_headers = dict(hdfc_bihar_redir_302.headers)
                                                                                                                                            new_url = hdfc_bihar_redir_302_headers['location']

                                                                                                                                            headers = {
                                                                                                                                                "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                                                                                                                                                "accept-encoding": "gzip, deflate, br, zstd",
                                                                                                                                                "accept-language": "en-US,en;q=0.9",
                                                                                                                                                "cache-control": "max-age=0",
                                                                                                                                                "priority": "u=0, i",
                                                                                                                                                "referer": "https://hdfcbankpayments.hdfcbank.com/",
                                                                                                                                                "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Google Chrome";v="138"',
                                                                                                                                                "sec-ch-ua-mobile": "?0",
                                                                                                                                                "sec-ch-ua-platform": '"Windows"',
                                                                                                                                                "sec-fetch-dest": "document",
                                                                                                                                                "sec-fetch-mode": "navigate",
                                                                                                                                                "sec-fetch-site": "same-site",
                                                                                                                                                "upgrade-insecure-requests": "1",
                                                                                                                                                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
                                                                                                                                            }
                                                                                                                                            
                                                                                                                                            hdfc_bihar_redir_200 = requests.get(new_url, headers=headers)
                                                                                                                                            if hdfc_bihar_redir_200.status_code == 200 and hdfc_bihar_redir_200.text:
                                                                                                                                                print(hdfc_bihar_redir_200.status_code)
                                                                                                                                                print(hdfc_bihar_redir_200.text)
                                                                                                                                                print(hdfc_bihar_redir_200.headers)
                                                                                                                                            
                                                                                                                                                soup = BeautifulSoup(hdfc_bihar_redir_200.text, 'html.parser')
                                                                                                                                                form = soup.find('form')
                                                                                                                                                data = {
                                                                                                                                                    "action": form.get('action'),
                                                                                                                                                    "status": form.find('input', {'name': 'status'}).get('value'),
                                                                                                                                                    "signature_algorithm": form.find('input', {'name': 'signature_algorithm'}).get('value'),
                                                                                                                                                    "status_id": form.find('input', {'name': 'status_id'}).get('value'),
                                                                                                                                                    "signature": form.find('input', {'name': 'signature'}).get('value'),
                                                                                                                                                    "order_id": form.find('input', {'name': 'order_id'}).get('value')
                                                                                                                                                }

                                                                                                                                                print(data)
                                                                                                                                                
                                                                                                                                                if data['status'] == 'PENDING_VBV' and data['status_id'] == '23':
                                                                                                                                                    return 'Failure', f'❌ Payment not completed for {scno}', []
                                                                                                                                                else:
                                                                                                                                                    time.sleep(8)
                                                                                                                                                    order_id = data['order_id']

                                                                                                                                                    #service request starting
                                                                                                                                                    url = f'https://wss.nbpdcl.co.in/fgweb/web/json/plugin/com.fluentgrid.cp.plugin.DynamicServiceReportGenerator/service?name=BILL_PAYMENT_RECEIPT&orderno={order_id}&scno={scno}&billtype=R&transtype=PG'

                                                                                                                                                    class UnsafeLegacyAdapter(HTTPAdapter):
                                                                                                                                                        """HTTPAdapter that enables unsafe legacy renegotiation"""
                                                                                                                                                        def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
                                                                                                                                                            ctx = ssl.create_default_context()
                                                                                                                                                            ctx.check_hostname = False  # Required if verify_mode = CERT_NONE
                                                                                                                                                            ctx.verify_mode = ssl.CERT_NONE
                                                                                                                                                            ctx.options |= 0x4  # SSL_OP_LEGACY_SERVER_CONNECT
                                                                                                                                                            self.poolmanager = PoolManager(
                                                                                                                                                                num_pools=connections,
                                                                                                                                                                maxsize=maxsize,
                                                                                                                                                                block=block,
                                                                                                                                                                ssl_context=ctx,
                                                                                                                                                                **pool_kwargs
                                                                                                                                                            )

                                                                                                                                                    session = requests.Session()
                                                                                                                                                    session.mount("https://", UnsafeLegacyAdapter())

                                                                                                                                                    response = session.get(url)  # No need verify=False here; context already skips verification

                                                                                                                                                    pdf_url = f'{receipt_url}/{scno}.pdf'
                                                                                                                                                    try:
                                                                                                                                                        with open(pdf_url, "wb") as f:
                                                                                                                                                            f.write(response.content)
                                                                                                                                                        print('Receipt saved to: ',pdf_url)

                                                                                                                                                        with pdfplumber.open(pdf_url) as pdf:
                                                                                                                                                            text = ""
                                                                                                                                                            for page in pdf.pages:
                                                                                                                                                                text += page.extract_text() + "\n"

                                                                                                                                                        # Extract Transaction ID
                                                                                                                                                        transaction_id_match = re.search(r"Transaction ID\s+(\S+)", text)
                                                                                                                                                        transaction_id = transaction_id_match.group(1) if transaction_id_match else None

                                                                                                                                                        # Extract Payment Date
                                                                                                                                                        payment_date_match = re.search(r"Payment Date\s*&\s*([\d-]+\s[\d:.]+)", text)
                                                                                                                                                        payment_date = payment_date_match.group(1) if payment_date_match else None
                                                                                                                                                        payment_date = payment_date.strip().split(' ')[0]

                                                                                                                                                        print("Transaction ID:", transaction_id)
                                                                                                                                                        print("Payment Date:", payment_date)

                                                                                                                                                        excel_val = [payment_date, 'Success', transaction_id, '', final_amount, '']

                                                                                                                                                        return 'Success', f'✅ PDF saved to {pdf_url} for {scno}', excel_val 
                                                                                                                                                    except Exception as e:
                                                                                                                                                        if order_id:
                                                                                                                                                            excel_val = [datetime.today().strftime('%Y-%m-%d'), 'Success', order_id, '', final_amount, '']

                                                                                                                                                            return 'Success', f'✅ PDF not generated but transaction completed for {scno}', excel_val
                                                                                                                                                        else:
                                                                                                                                                            return 'Failure', f'❌ Receipt save error: {e}, for {scno}', [] 
                                                                                                                                            else:
                                                                                                                                                return 'Failure', f"❌ receipt url response not found for {scno}", []
                                                                                                                                        else:
                                                                                                                                            return 'Failure', f"❌ bihar 302 redirection post response not found for {scno}", []
                                                                                                                                    else:
                                                                                                                                        return 'Failure', f"❌ vbvcresprocesshttp not found for {scno}", []
                                                                                                                                else:
                                                                                                                                    return 'Failure', f"❌ OTP post response not found for {scno}", [] 
                                                                                                                            else:
                                                                                                                                return 'Failure', f"❌ Amount in portal not matched with amount entered for {scno}", []
                                                                                                                        else:
                                                                                                                            return 'Failure', f"❌ OTP page response not found for {scno}", []
                                                                                                                    except Exception as e:
                                                                                                                        return 'Failure', f"❌ Error sending ACS request: {e}, for {scno}", [] 
                                                                                                                else:
                                                                                                                    return 'Failure', f"❌ wibmo.com and acs not in otp page url for {scno}", []
                                                                                                            else:
                                                                                                                return 'Failure', f"❌ No form action URL found for {scno}", []
                                                                                                        else:
                                                                                                            return 'Failure', f"❌ Failed to hit VPAS URL with return code: {result.returncode}, for {scno}", []
                                                                                                    except Exception as e:
                                                                                                        return 'Failure', f"❌ Error hitting VPAS URL: {e}, for {scno}", []
                                                                                                else:
                                                                                                    return 'Failure', f"❌ VPAS URL not found for {scno}", []
                                                                                            else:
                                                                                                return 'Failure', f"❌ Failed to hit URL with return code: {result.returncode}, for {scno}", []
                                                                                        except Exception as e:
                                                                                            return 'Failure', f"❌ Error hitting extracted URL: {e}, for {scno}", []
                                                                                    else:
                                                                                        return 'Failure', f"❌ No URL found in the payment response for {scno}", []
                                                                                else:
                                                                                    return 'Failure', f"📄 hdfc txns is not json for {scno}", []                                                                                  
                                                                            except json.JSONDecodeError:
                                                                                return 'Failure', f"📄 Raw response (not JSON) found for {scno}", []
                                                                        else:
                                                                            return 'Failure', f"❌ Payment request failed with return code: {result.returncode} for {scno}", []                                                                           
                                                                    except Exception as e:
                                                                        return 'Failure', f"❌ Error sending payment request: {e}, for {scno}", []
                                                                else:
                                                                    return 'Failure', f"❌ Order Id is N/A for {scno}", []
                                                            else:
                                                                return 'Failure', f"❌ initPayload payload json for {scno}", []
                                                        except Exception as e:
                                                            return 'Failure', f"❌ Error decoding payload: {e}, for {scno}", []
                                                    else:
                                                        return 'Failure', f"❌ No ssr_payload found in response for {scno}", []
                                                else:
                                                    return 'Failure', f"❌ Payment gateway response text not found for {scno}", []                                                
                                            else:
                                                return 'Failure', f"❌ No payment gateway response received for {scno}", []                                                
                                        except Exception as e:
                                            return 'Failure', f"❌ Error hitting payment gateway: {e}, for {scno}", []                                    
                                    else:
                                        return 'Failure', f"❌ 'data' not in payment response JSON for {scno}", []
                                else:
                                    return 'Failure', f"❌ Payment response JSON not found for {scno}", []
                            except json.JSONDecodeError:
                                return 'Failure', f"❌ Failed to parse payment response as JSON for {scno}", []
                        else:
                            return 'Failure', f"❌ Encrypted payment payload not found for {scno}", []
                    else:
                        return 'Failure', f"❌ scno, billno and name not found for {scno}", []
                else:
                    return 'Failure', f"❌ SpmIntegrationsData/service not found in json for {scno}", []
            except json.JSONDecodeError:
                return 'Failure', f"❌ Failed to parse response as JSON for {scno}", []
        else:
            return 'Failure', f'❌ Encrypted data not found for {scno}', []
    except Exception as e:
        return 'Failure', f'❌ Error : {e} for {scno}', []

# status, msg, excel_val = sbp_payment(['100904671','','100','4780063350374258','8905985521'])
# print(status, msg)