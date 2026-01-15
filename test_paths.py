from src.installer import InputValidator

test_cases = [
    ('C:/ProgramData/TRICENTIS/Tosca Testsuite/Logs', 'Should be VALID'),
    ('C:/Windows/System32', 'Should be INVALID'),
    ('C:/Program Files/App', 'Should be VALID'),
    ('C:/Users/John/Documents/Logs', 'Should be VALID'),
]

print("Testing path validation:\n")
for path, expected in test_cases:
    valid, error = InputValidator.validate_path(path)
    status = "✅ VALID" if valid else "❌ INVALID"
    print(f"{status:12} | {path:50} | {expected}")
    if error:
        print(f"{'':12} | Error: {error}\n")
    else:
        print()
