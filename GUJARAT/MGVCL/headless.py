import requests
import json
import time
from urllib.parse import urlparse, parse_qs

class PaymentRequests:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
    
    def setup_session(self):
        """Setup session with proper headers and user agent"""
        # Set default headers
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0"
        })
    
    def get_cloudflare_cookies(self):
        """Get Cloudflare cookies by making initial request"""
        # print("[+] Getting Cloudflare cookies...")
        
        try:
            # Step 1: Initial request to get Cloudflare challenge
            response = self.session.get("https://pgi.billdesk.com", timeout=30)
            
            # Step 2: If we get a Cloudflare challenge, wait and retry
            if response.status_code == 403 or "cloudflare" in response.text.lower():
                time.sleep(5)
                
                # Retry with additional headers
                self.session.headers.update({
                    "Referer": "https://pgi.billdesk.com/",
                    "Origin": "https://pgi.billdesk.com"
                })
                
                response = self.session.get("https://pgi.billdesk.com", timeout=30)
            
            # Step 3: Check if we have Cloudflare cookies
            cf_cookies = []
            for cookie in self.session.cookies:
                if 'cf_' in cookie.name.lower():
                    cf_cookies.append(f"{cookie.name}={cookie.value}")
            
            if cf_cookies:
                print(f"[+] Found Cloudflare cookies: {cf_cookies}")
            else:
                print("[!] No Cloudflare cookies found")
            
            return response.status_code == 200
            
        except Exception as e:
            print(f"[!] Error getting Cloudflare cookies: {e}")
            return False
    
    def make_3d_secure_request(self, post_url, creq_data):
        """Make 3D Secure request"""
        
        # Headers for 3D Secure request
        headers = {
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "accept-language": "en-US,en;q=0.9",
            "cache-control": "max-age=0",
            "content-type": "application/x-www-form-urlencoded",
            "origin": "https://pgi.billdesk.com",
            "referer": "https://pgi.billdesk.com/",
            "sec-ch-ua": '"Google Chrome";v="137", "Chromium";v="137", "Not/A)Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "sec-fetch-dest": "document",
            "sec-fetch-mode": "navigate",
            "sec-fetch-site": "cross-site",
            "sec-fetch-user": "?1",
            "upgrade-insecure-requests": "1"
        }
        
        # Payload for 3D Secure
        payload = {
            "creq": creq_data
        }
        
        try:
            response = self.session.post(post_url, data=payload, headers=headers, timeout=30)
            
            cookie = ''
            for header, value in response.headers.items():
                # print(f"  {header}: {value}")
                if header == 'Set-Cookie':
                    cookie = value
            
            # Save response
            with open("3d_secure_response.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            # print("[+] Response saved to 3d_secure_response.html")
            
            return cookie
            
        except Exception as e:
            print(f"[!] Error making 3D Secure request: {e}")
            return None
    
    def save_cookies(self, filename="session_cookies.json"):
        """Save current session cookies to file"""
        cookies_dict = {}
        for cookie in self.session.cookies:
            cookies_dict[cookie.name] = {
                'value': cookie.value,
                'domain': cookie.domain,
                'path': cookie.path
            }
        
        with open(filename, 'w') as f:
            json.dump(cookies_dict, f, indent=2)
        # print(f"[+] Cookies saved to {filename}")
    
    def load_cookies(self, filename="session_cookies.json"):
        """Load cookies from file"""
        try:
            with open(filename, 'r') as f:
                cookies_dict = json.load(f)
            
            for name, cookie_data in cookies_dict.items():
                self.session.cookies.set(
                    name, 
                    cookie_data['value'],
                    domain=cookie_data.get('domain'),
                    path=cookie_data.get('path', '/')
                )
            # print(f"[+] Loaded {len(cookies_dict)} cookies from {filename}")
            return True
        except FileNotFoundError:
            # print(f"[!] Cookie file {filename} not found")
            return False
        except Exception as e:
            # print(f"[!] Error loading cookies: {e}")
            return False

def get_cookie(post_url,creq_data):
    """Main function"""
    print("[+] Starting 3D Secure payment with requests only...")
    
    # Create payment requests instance
    payment = PaymentRequests()
    
    # Try to load existing cookies first
    if not payment.load_cookies():
        print("[+] No existing cookies found, getting fresh ones...")
        
        # Get Cloudflare cookies
        if not payment.get_cloudflare_cookies():
            print("[!] Failed to get Cloudflare cookies")
            return
    
    # Save cookies for future use
    payment.save_cookies()
    
    # Make 3D Secure request
    cookie = payment.make_3d_secure_request(post_url,creq_data)
    
    if cookie:
        return cookie
    else:
        print("\n❌ Failed to complete 3D Secure request")