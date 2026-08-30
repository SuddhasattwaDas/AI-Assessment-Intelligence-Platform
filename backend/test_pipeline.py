import os
os.environ["AI_VALIDATION_ENABLED"] = "false"

import sys
sys.path.insert(0, r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\backend')

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

# Test creating an assessment with real PDFs
with open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\backend\uploads\9997d1a3-fa0f-4b50-9cf6-af9bbcae8246\question_class_12_biology_paper_updated.pdf', 'rb') as qp, \
     open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\backend\uploads\9997d1a3-fa0f-4b50-9cf6-af9bbcae8246\answer_Bio_Answer.pdf', 'rb') as ans:
    
    response = client.post('/api/v1/assessments/', files={
        'question_paper': ('question.pdf', qp.read(), 'application/pdf'),
        'answer_sheet': ('answer.pdf', ans.read(), 'application/pdf'),
        'title': 'Biology Test',
        'subject': 'Biology'
    })
    print(f'Create assessment: {response.status_code}')
    
    if response.status_code == 200:
        assessment_id = response.json()['assessment_id']
        print(f'Assessment ID: {assessment_id}')
        
        # Test process
        response = client.post(f'/api/v1/assessments/{assessment_id}/process', json={'auto_grade': True})
        print(f'Process: {response.status_code} - {response.json()}')
        
        # Check status after a moment
        import time
        time.sleep(8)
        response = client.get(f'/api/v1/assessments/{assessment_id}/status')
        print(f'Status: {response.status_code} - {response.json()}')