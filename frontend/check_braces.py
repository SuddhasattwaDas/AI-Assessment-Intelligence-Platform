with open(r'C:\Users\KIIT\OneDrive\Desktop\AI Assessment Extraction & Answer Mapping\frontend\components\assessment\AssessmentView.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

lines = content.split('\n')
brace_count = 0
for i, line in enumerate(lines):
    for char in line:
        if char == '{':
            brace_count += 1
        elif char == '}':
            brace_count -= 1
            if brace_count < 0:
                print(f'Extra closing brace at line {i+1}: {line.strip()}')
                break
    if brace_count < 0:
        break
print(f'Final brace count: {brace_count}')