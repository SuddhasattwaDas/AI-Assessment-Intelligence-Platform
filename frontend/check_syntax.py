with open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\frontend\components\assessment\AssessmentView.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

print('Has use client:', 'use client' in content[:20])
print('Has React import:', 'import React' in content or 'from "react"' in content)

idx = content.find('return (')
if idx > 0:
    print(f'Return statement found at index {idx}')
    before = content[max(0, idx-200):idx]
    print('Before return:', repr(before[-200:]))

# Count braces
open_braces = content.count('{')
close_braces = content.count('}')
print(f'Braces: {open_braces} open, {close_braces} close, diff: {open_braces - close_braces}')