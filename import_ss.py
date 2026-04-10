import os
import requests
import json
import urllib.parse

def fetch_netsuite_saved_search(account_id, email, password, role, search_id, is_sandbox=False):
    """
    Fetch data from a NetSuite saved search directly using the searchresults.nl endpoint
    
    Parameters:
    -----------
    account_id : str
        NetSuite account ID
    email : str
        NetSuite login email
    password : str
        NetSuite password
    role : str or int
        NetSuite role ID or name
    search_id : str
        The internal ID of the saved search
    is_sandbox : bool
        Whether this is a sandbox account
        
    Returns:
    --------
    str
        HTML or JSON response from the search
    """
    # Construct the base URL
    subdomain = f"{account_id}-sb1" if is_sandbox else account_id
    base_url = f"https://{subdomain}.app.netsuite.com/app/common/search/searchresults.nl"
    
    # Query parameters for the saved search
    params = {
        'searchid': search_id,
        'whence': ''
    }
    
    # Set up authentication headers with role
    headers = {
        'Authorization': f'NLAuth nlauth_account={account_id}, nlauth_email={email}, nlauth_signature={password}, nlauth_role={role}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    # Create a session to handle cookies
    session = requests.Session()
    
    try:
        # First, authenticate to get cookies
        auth_url = f"https://{subdomain}.app.netsuite.com/app/site/hosting/scriptlet.nl"
        auth_params = {
            'script': 'customscript_auth_endpoint',
            'deploy': '1'
        }
        auth_response = session.get(
            auth_url, 
            params=auth_params, 
            headers=headers
        )
        auth_response.raise_for_status()
        
        # Now try the actual search request with the authenticated session
        response = session.get(base_url, params=params)
        response.raise_for_status()
        
        return response.text
    
    except requests.exceptions.RequestException as e:
        print(f"Error occurred: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response status code: {e.response.status_code}")
            print(f"Response content: {e.response.text[:1000]}...")  # Print first 1000 chars of response
        return None

def fetch_netsuite_restlet(account_id, email, password, role, script_id, deploy_id, is_sandbox=False, **params):
    """
    Alternative approach: Fetch data from a NetSuite RESTlet with custom parameters
    
    Parameters:
    -----------
    account_id : str
        NetSuite account ID
    email : str
        NetSuite login email
    password : str
        NetSuite password
    role : str or int
        NetSuite role ID or name
    script_id : str
        The ID of the RESTlet script
    deploy_id : str
        The deployment ID of the RESTlet
    is_sandbox : bool
        Whether this is a sandbox account
    **params : dict
        Additional parameters to pass to the RESTlet
        
    Returns:
    --------
    dict
        JSON response from the RESTlet
    """
    # Construct the base URL
    subdomain = f"{account_id}-sb1" if is_sandbox else account_id
    base_url = f"https://{subdomain}.restlets.api.netsuite.com/app/site/hosting/restlet.nl"
    
    # Query parameters
    query_params = {
        'script': script_id,
        'deploy': deploy_id
    }
    
    # Add custom parameters
    query_params.update(params)
    
    # Set up authentication headers with role
    headers = {
        'Authorization': f'NLAuth nlauth_account={account_id}, nlauth_email={email}, nlauth_signature={password}, nlauth_role={role}',
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    try:
        # Try a GET request first
        response = requests.get(
            base_url, 
            params=query_params, 
            headers=headers
        )
        
        # If GET fails with 405 Method Not Allowed, try POST
        if response.status_code == 405:
            print("GET method not allowed, trying POST...")
            response = requests.post(
                base_url,
                params=query_params,
                headers=headers,
                json=params  # Send parameters in the request body as well
            )
        
        response.raise_for_status()
        
        # Try to parse as JSON
        try:
            return response.json()
        except json.JSONDecodeError:
            # If not JSON, return text
            return response.text
    
    except requests.exceptions.RequestException as e:
        print(f"Error occurred: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response status code: {e.response.status_code}")
            print(f"Response headers: {e.response.headers}")
            print(f"Response content: {e.response.text[:1000]}...")  # Print first 1000 chars
        return None

# Example usage
if __name__ == "__main__":
    # Configuration - load from environment variables
    PASSWORD = os.environ.get("NETSUITE_PASSWORD")
    ACCOUNT_ID = os.environ.get("NETSUITE_ACCOUNT_ID")
    EMAIL = os.environ.get("NETSUITE_EMAIL")
    ROLE = os.environ.get("NETSUITE_ROLE", "Integration Developer")
    SEARCH_ID = "29899"
    SCRIPT_ID = "3078"
    DEPLOY_ID = "1"
    IS_SANDBOX = True
    
    print("Attempting direct saved search approach...")
    results = fetch_netsuite_saved_search(
        account_id=ACCOUNT_ID,
        email=EMAIL,
        password=PASSWORD,
        role=ROLE,
        search_id=SEARCH_ID,
        is_sandbox=IS_SANDBOX
    )
    
    if results:
        print("Search results retrieved successfully")
        with open("search_results.html", "w") as f:
            f.write(results)
        print("Results saved to search_results.html")
    else:
        print("Failed to retrieve search results directly")
        
        print("\nAttempting alternative RESTlet approach...")
        # Try with different parameter variations
        params_variations = [
            # Try exact values from the example URL
            {"search_id": SEARCH_ID},
            
            # Try with customrecord from the second example
            {"search_id": SEARCH_ID, "recordtype": "customrecord_rg_automated_dto_plan"},
            
            # Try with explicit parameters from Jorge's example
            {"searchid": SEARCH_ID, "searchtype": "customrecord_rg_automated_dto_plan"},
            
            # Try with different parameter names based on the URL structure
            {"id": SEARCH_ID, "type": "customrecord_rg_automated_dto_plan"},
            
            # Try with the full URL parameters from Jorge's example
            {"customscript_rg_r1_record_import": "", "customdeploy_rg_r1_record_import": "", 
             "type": "customrecord_rg_automated_dto_plan", "filters": ""}
        ]
        
        for i, params in enumerate(params_variations):
            print(f"\nTrying parameter variation {i+1}: {params}")
            restlet_results = fetch_netsuite_restlet(
                account_id=ACCOUNT_ID,
                email=EMAIL,
                password=PASSWORD,
                role=ROLE,
                script_id=SCRIPT_ID,
                deploy_id=DEPLOY_ID,
                is_sandbox=IS_SANDBOX,
                **params
            )
            
            if restlet_results:
                print("RESTlet request successful!")
                if isinstance(restlet_results, str):
                    with open(f"restlet_results_{i+1}.html", "w") as f:
                        f.write(restlet_results)
                    print(f"Results saved to restlet_results_{i+1}.html")
                else:
                    with open(f"restlet_results_{i+1}.json", "w") as f:
                        json.dump(restlet_results, f, indent=2)
                    print(f"Results saved to restlet_results_{i+1}.json")
                break
            else:
                print(f"RESTlet attempt {i+1} failed")