import requests
import json

base_url = 'http://127.0.0.1:8002/api/v1'
assessment_id = 'e2fea79a-9dcb-41d3-888d-be5b49d651f0'

# Get full assessment result
r = requests.get(f'{base_url}/assessments/{assessment_id}')
print(f"Status: {r.status_code}")
if r.status_code == 200:
    data = r.json()
    print(json.dumps(data, indent=2))
else:
    print(r.text)