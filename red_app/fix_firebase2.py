
import os
import json
import shutil

def run():
    source_site = "app.alexasfor.com"
    target_site = "nahda.alexasfor.com"
    base_path = "/home/redtch/redtch/sites"
    
    # Check source site config
    source_config_path = os.path.join(base_path, source_site, "site_config.json")
    try:
        with open(source_config_path, "r", encoding="utf-8") as f:
            src_config = json.load(f)
    except Exception as e:
        print(f"Error reading source config: {e}")
        return
        
    source_json_path = src_config.get("firebase_service_account_path")
    
    if not source_json_path or not os.path.exists(source_json_path):
        print(f"Source JSON path not found or invalid: {source_json_path}")
        # let's look for any .json file in private/
        priv_dir = os.path.join(base_path, source_site, "private")
        if os.path.exists(priv_dir):
            for f in os.listdir(priv_dir):
                if f.endswith(".json"):
                    print(f"Found JSON file in private: {f}")
        return
        
    print(f"Found firebase json at {source_json_path}")
    
    # 2. Copy it to nahda.alexasfor.com/private/
    target_json_path = os.path.join(base_path, target_site, "private", os.path.basename(source_json_path))
    shutil.copy2(source_json_path, target_json_path)
    print(f"Copied to {target_json_path}")
    
    # 3. Update nahda.alexasfor.com's site_config.json
    target_config_path = os.path.join(base_path, target_site, "site_config.json")
    with open(target_config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    config["firebase_service_account_path"] = target_json_path
    
    with open(target_config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=1)
        
    print("Updated site_config.json for nahda.alexasfor.com")
