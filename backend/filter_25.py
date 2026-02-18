
try:
    with open('gen_models.txt', 'r') as f:
        lines = f.readlines()
        
    print(f"Filtering for '2.5' + 'flash' models:")
    matched = [line.strip() for line in lines if '2.5' in line and 'flash' in line]
    
    if matched:
        print(matched[0]) # Print only the first match to avoid truncation
    else:
        print("No models with '2.5' and 'flash' found in list.")
        
except Exception as e:
    print(e)
