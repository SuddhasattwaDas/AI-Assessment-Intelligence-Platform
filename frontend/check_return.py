with open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\frontend\components\assessment\AssessmentView.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

lines = content.split('\n')
for i, line in enumerate(lines[195:210], 196):
    print(f'{i}: {line}')