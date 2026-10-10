
import os
import json
import shutil

def run():
    source_site = "app.alexasfor.com"
    target_site = "nahda.alexasfor.com"
    
    base_path = "/home/redtch/redtch/sites"
    
    # 1. Find the firebase-admin.json in the source site
    source_json_path = None
    for root, dirs, files in os.walk(os.path.join(base_path, source_site)):
        for f in files:
            if "firebase" in f.lower() and f.endswith(".json"):
                source_json_path = os.path.join(root, f)
                break
        if source_json_path:
            break
            
    if not source_json_path:
        print("Could not find firebase json in app.alexasfor.com")
        return
        
    print(f"Found firebase json at {source_json_path}")
    
    # 2. Copy it to nahda.alexasfor.com/private/
    target_json_path = os.path.join(base_path, target_site, "private", "firebase-admin.json")
    shutil.copy2(source_json_path, target_json_path)
    print(f"Copied to {target_json_path}")
    
    # 3. Update nahda.alexasfor.com's site_config.json
    site_config_path = os.path.join(base_path, target_site, "site_config.json")
    with open(site_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    config["firebase_service_account_path"] = target_json_path
    
    with open(site_config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=1)
        
    print("Updated site_config.json for nahda.alexasfor.com")
