import requests
import json

base_url = 'http://127.0.0.1:8002/api/v1'
job_id = '2e0e10c7-1230-485b-9967-da1bc7d46aba'

# Get job status
r = requests.get(f'{base_url}/jobs/{job_id}')
print(f"Job Status: {r.status_code}")
if r.status_code == 200:
    print(json.dumps(r.json(), indent=2))
else:
    print(r.text)