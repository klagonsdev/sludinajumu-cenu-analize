"""Vienreizējs ielādes tests"""

import requests
url = "https://www.ss.lv/lv/transport/cars/audi/"
headers = {"User-Agent": "sludinajumu-analize/0.1 (LU kvalifikacijas darbs)"}
atbilde = requests.get(url, headers=headers, timeout=15)
print(atbilde.status_code)
print(len(atbilde.text))
print('id="head_line"' in atbilde.text)
