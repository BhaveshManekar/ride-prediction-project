import requests
import time

url = 'http://127.0.0.1:5000/'
session = requests.Session()
for attempt in range(5):
    try:
        r = session.post(url, data={'action': 'login', 'username': 'admin', 'password': 'admin123'}, allow_redirects=True, timeout=5)
        print('POST status:', r.status_code)
        # After login, the dashboard should be reachable
        d = session.get('http://127.0.0.1:5000/dashboard', timeout=5)
        print('DASHBOARD status:', d.status_code)
        snippet = d.text[:200].replace('\n',' ')
        print('DASHBOARD content snippet:', snippet)
        break
    except Exception as e:
        print('Attempt', attempt + 1, 'failed:', e)
        time.sleep(1)
