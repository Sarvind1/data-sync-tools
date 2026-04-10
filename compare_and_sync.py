"""
Excel Comparison & SharePoint Sync Script
Compares old vs new Excel files, detects updates/additions,
and sends them to Power Automate HTTP trigger.
"""

import pandas as pd
import requests
import json
from typing import Optional


# Power Automate HTTP trigger URL - UPDATE THIS
POWER_AUTOMATE_URL = "YOUR_POWER_AUTOMATE_HTTP_TRIGGER_URL"

# Column mappings: Excel column -> SharePoint internal field name
FIELD_MAPPINGS = {
    "otif_id": "Title",
    "SM_PRD_Status": "field_1",
    "SM_PRD_Blocker": "field_2",
    "SM_PRD_Comments": "field_3",
}

# Primary key column (used to match rows between old and new)
PRIMARY_KEY = "otif_id"


def load_excel(file_path: str) -> pd.DataFrame:
    """Load Excel or CSV file into DataFrame."""
    if file_path.endswith('.csv'):
        # Skip the schema line if present (MS List export)
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            first_line = f.readline()
            if first_line.startswith('ListSchema='):
                df = pd.read_csv(file_path, skiprows=1, encoding='utf-8-sig', dtype=str)
            else:
                df = pd.read_csv(file_path, encoding='utf-8-sig', dtype=str)
    else:
        df = pd.read_excel(file_path, dtype=str)
    
    # Clean column names and string values
    df.columns = df.columns.str.strip()
    
    # Normalize all columns - fill NaN and strip whitespace
    for col in df.columns:
        df[col] = df[col].fillna('').astype(str).str.strip()
        df[col] = df[col].replace('nan', '')
    
    return df


def build_sharepoint_payload(row: pd.Series, item_id: Optional[int] = None) -> dict:
    """
    Build SharePoint-compatible JSON payload.
    Skips empty/null fields (matching your Compose logic).
    """
    payload = {
        "__metadata": {"type": "SP.Data.HTTP_x005f_ListListItem"}
    }
    
    for excel_col, sp_field in FIELD_MAPPINGS.items():
        value = row.get(excel_col, "")
        # Convert to string and check if empty (matching trim() logic)
        str_value = str(value).strip() if pd.notna(value) else ""
        if str_value and str_value.lower() != 'nan':
            payload[sp_field] = str_value
    
    # Include ID for updates
    if item_id is not None:
        payload["ID"] = item_id
    
    return payload


def compare_dataframes(old_df: pd.DataFrame, new_df: pd.DataFrame) -> tuple[list, list]:
    """
    Compare old and new DataFrames.
    Returns (updates, additions) as lists of payloads.
    """
    updates = []
    additions = []
    
    # Create lookup from old data (key -> row + index)
    old_lookup = {}
    for idx, row in old_df.iterrows():
        key = str(row[PRIMARY_KEY]).strip()
        old_lookup[key] = {"row": row, "index": idx}
    
    # Compare each new row
    for _, new_row in new_df.iterrows():
        key = str(new_row[PRIMARY_KEY]).strip()
        
        if key in old_lookup:
            # Existing row - check for changes
            old_row = old_lookup[key]["row"]
            item_id = old_lookup[key]["index"] + 1  # SharePoint IDs are 1-based
            
            has_changes = False
            for col in FIELD_MAPPINGS.keys():
                old_val = str(old_row.get(col, ""))
                new_val = str(new_row.get(col, ""))
                if old_val != new_val:
                    has_changes = True
                    break
            
            if has_changes:
                payload = build_sharepoint_payload(new_row, item_id)
                updates.append(payload)
        else:
            # New row - addition
            payload = build_sharepoint_payload(new_row)
            payload["_action"] = "add"  # Flag for Power Automate to handle
            additions.append(payload)
    
    return updates, additions


def send_to_power_automate(payload: dict, action: str = "update") -> bool:
    """Send a single payload to Power Automate."""
    try:
        data = {
            "action": action,
            "data": payload
        }
        
        response = requests.post(
            POWER_AUTOMATE_URL,
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in [200, 202]:
            print(f"✓ {action.upper()}: {payload.get('Title', 'N/A')}")
            return True
        else:
            print(f"✗ Failed {action}: {payload.get('Title', 'N/A')} - {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Error: {e}")
        return False


def send_batch_to_power_automate(updates: list, additions: list) -> dict:
    """Send all changes as a single batch request."""
    try:
        batch_payload = {
            "updates": updates,
            "additions": additions,
            "total_updates": len(updates),
            "total_additions": len(additions)
        }
        
        response = requests.post(
            POWER_AUTOMATE_URL,
            json=batch_payload,
            headers={"Content-Type": "application/json"}
        )
        
        return {
            "success": response.status_code in [200, 202],
            "status_code": response.status_code,
            "response": response.text
        }
            
    except Exception as e:
        return {"success": False, "error": str(e)}


def main(old_file: str, new_file: str, batch_mode: bool = True):
    """Main function to compare files and sync changes."""
    print(f"Loading old file: {old_file}")
    old_df = load_excel(old_file)
    print(f"  → {len(old_df)} rows")
    
    print(f"Loading new file: {new_file}")
    new_df = load_excel(new_file)
    print(f"  → {len(new_df)} rows")
    
    print("\nComparing files...")
    updates, additions = compare_dataframes(old_df, new_df)
    
    print(f"\nResults:")
    print(f"  Updates:   {len(updates)}")
    print(f"  Additions: {len(additions)}")
    
    if not updates and not additions:
        print("\nNo changes detected.")
        return
    
    # Preview changes
    print("\n--- Updates ---")
    for u in updates:
        print(f"  ID {u.get('ID')}: {u.get('Title')}")
    
    print("\n--- Additions ---")
    for a in additions:
        print(f"  NEW: {a.get('Title')}")
    
    # Send to Power Automate
    if POWER_AUTOMATE_URL == "YOUR_POWER_AUTOMATE_HTTP_TRIGGER_URL":
        print("\n⚠ Set POWER_AUTOMATE_URL before sending requests!")
        print("\nGenerated payloads (for testing):")
        print(json.dumps({"updates": updates, "additions": additions}, indent=2))
        return
    
    print("\nSending to Power Automate...")
    
    if batch_mode:
        result = send_batch_to_power_automate(updates, additions)
        if result["success"]:
            print("✓ Batch sent successfully!")
        else:
            print(f"✗ Batch failed: {result}")
    else:
        # Send individually
        for payload in updates:
            send_to_power_automate(payload, "update")
        for payload in additions:
            send_to_power_automate(payload, "add")
    
    print("\nDone!")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) >= 3:
        old_file = sys.argv[1]
        new_file = sys.argv[2]
    else:
        # Default file names
        old_file = "old.csv"
        new_file = "new.csv"
    
    main(old_file, new_file)
