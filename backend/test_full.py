import requests
import time
import json

base_url = 'http://127.0.0.1:8002/api/v1'

# Test 1: Health check
print("1. Health check...")
r = requests.get('http://127.0.0.1:8002/health')
print(f"   Status: {r.status_code}, Body: {r.json()}")

# Test 2: Create assessment with file upload
print("\n2. Creating assessment...")
with open('C:/Users/KIIT/OneDrive/Desktop/AI-Assessment-Extraction-and-Answer-Mapping/frontend/test.png', 'rb') as f:
    files = {'question_paper': ('test.png', f, 'image/png')}
    r = requests.post(f'{base_url}/assessments', files=files)
    print(f"   Status: {r.status_code}")
    if r.status_code == 200:
        assessment = r.json()
        assessment_id = assessment['assessment_id']
        print(f"   Assessment ID: {assessment_id}")
        
        # Test 3: Start processing
        print("\n3. Starting processing...")
        r = requests.post(f'{base_url}/assessments/{assessment_id}/process', 
                          json={'auto_grade': True})
        print(f"   Status: {r.status_code}, Body: {r.json()}")
        
        # Test 4: Poll status
        print("\n4. Polling status...")
        for i in range(30):
            time.sleep(3)
            r = requests.get(f'{base_url}/assessments/{assessment_id}/status')
            if r.status_code == 200:
                data = r.json()
                print(f"   Status: {data['status']}, Progress: {data['progress']}%, Stage: {data.get('current_stage')}")
                if data['status'] in ('completed', 'failed'):
                    print(f"   Final: {json.dumps(data, indent=2)}")
                    break
            else:
                print(f"   Status check failed: {r.status_code}, {r.text}")
                break
        
        # Test 5: Get full assessment result
        print("\n5. Getting full assessment result...")
        r = requests.get(f'{base_url}/assessments/{assessment_id}')
        print(f"   Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            print(json.dumps(data, indent=2))
        else:
            print(r.text)
    else:
        print(f"   Error: {r.text}")