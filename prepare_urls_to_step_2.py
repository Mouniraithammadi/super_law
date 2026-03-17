import json 

lines = open("boston_lawyers_urls.jsonl", "r", encoding="utf-8") 
data = []
for line in lines:
    if line.startswith("http"):
        data.append(line.strip()) 
data = list(set(data))
print(len(data))
json.dump(data, open("data_boston.json", "w", encoding="utf-8"), indent=4)
    
    