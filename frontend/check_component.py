with open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\frontend\components\assessment\AssessmentView.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# Check for React import
print('Has React import:', 'import React' in content or 'from "react"' in content)

# Check for export function
idx = content.find('export function AssessmentView')
if idx > 0:
    print('Found component at:', idx)
    print(content[idx:idx+200])