import urllib.request
import json
import time

# Test creating an assessment
url = 'http://127.0.0.1:8002/api/v1/assessments'
data = json.dumps({'auto_grade': False}).encode('utf-8')

# Use a file upload test
import requests

# Let's just test the GET /health and the POST /assessments with file upload
# First, let's check what endpoints exist
url = 'http://127.0.0.1:8002/docs'
try:
    response = urllib.request.urlopen(url, timeout=5)
    print('Docs accessible')
except Exception as e:
    print('Docs error:', e)