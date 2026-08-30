import urllib.request
import json

url = 'http://127.0.0.1:8002/api/v1/assessments/f3f5820d-d67f-4de9-980d-564cf4299e42'
try:
    response = urllib.request.urlopen(url, timeout=5)
    data = json.loads(response.read().decode())
    print(json.dumps(data, indent=2))
except Exception as e:
    print('Error:', e)