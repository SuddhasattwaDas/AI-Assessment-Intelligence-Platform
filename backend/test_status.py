import urllib.request
import json
import time

url = 'http://127.0.0.1:8002/api/v1/assessments/f3f5820d-d67f-4de9-980d-564cf4299e42/status'
for i in range(10):
    time.sleep(3)
    try:
        response = urllib.request.urlopen(url, timeout=5)
        data = json.loads(response.read().decode())
        print('Status:', data['status'], 'Progress:', data['progress'], 'Stage:', data.get('current_stage'))
        if data['status'] in ('completed', 'failed'):
            break
    except Exception as e:
        print('Error:', e)
        break