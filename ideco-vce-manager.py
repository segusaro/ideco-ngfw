#!/usr/bin/env python3
"""
Ideco NGFW VCE Manager
Script for creating and managing Virtual Computing Environments (VCE) in Ideco NGFW

VCE Types:
- ngfw: Next-Generation Firewall VCE
- vpp: Vector Packet Processing VCE

Requirements:
- Minimum 4 CPU cores
- Minimum 8GB RAM (8589934592 bytes)
"""

import requests
import json
import ssl
from typing import Dict, Any, Optional, List
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

# Configuration
IDECO_HOST = "x.x.x.x"  # Replace with your Ideco NGFW IP address
IDECO_PORT = "8443"
USERNAME = "login"  # Replace with your username
PASSWORD = "password"  # Replace with your password

# Base URL
BASE_URL = f"https://{IDECO_HOST}:{IDECO_PORT}"

# Disable SSL warnings
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure session with TLS 1.2+ support
try:
    class TLS12Adapter(HTTPAdapter):
        """
        Custom adapter to use TLS 1.2+ (compatible with both LibreSSL and OpenSSL)
        """
        def init_poolmanager(self, *args, **kwargs):
            context = create_urllib3_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            try:
                if hasattr(ssl, 'TLSVersion'):
                    context.minimum_version = ssl.TLSVersion.TLSv1_2
                    context.maximum_version = ssl.TLSVersion.MAXIMUM_SUPPORTED
                else:
                    context.options |= ssl.OP_NO_SSLv2
                    context.options |= ssl.OP_NO_SSLv3
                    context.options |= ssl.OP_NO_TLSv1
                    context.options |= ssl.OP_NO_TLSv1_1
            except Exception as e:
                print(f"⚠ Warning configuring TLS version: {e}")
            
            kwargs['ssl_context'] = context
            return super().init_poolmanager(*args, **kwargs)
    
    session = requests.Session()
    session.verify = False
    session.mount('https://', TLS12Adapter())
    print("✓ Using custom TLS 1.2+ adapter")
    
except Exception as e:
    print(f"⚠ Warning: Could not configure custom SSL adapter: {e}")
    print("  Using standard configuration...")
    session = requests.Session()
    session.verify = False


def login(username: str, password: str) -> bool:
    """
    Authenticate administrator
    
    Args:
        username: Administrator login
        password: Administrator password
    
    Returns:
        True if login successful
    """
    url = f"{BASE_URL}/web/auth/login"
    data = {
        "login": username,
        "password": password,
        "rest_path": "/"
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        print(f"✓ Authentication successful (Status: {response.status_code})")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ Authentication error: {e}")
        return False


def create_vce(
    name: str,
    vce_type: str,
    enabled: bool = True,
    comment: str = "",
    cpu_cores: Optional[int] = 4,
    ram: Optional[int] = 8589934592
) -> Optional[str]:
    """
    Create a Virtual Computing Environment (VCE)
    
    Args:
        name: VCE name (max 42 characters)
        vce_type: VCE type ('ngfw' or 'vpp')
        enabled: VCE status (True = enabled, False = disabled)
        comment: Comment (max 255 characters)
        cpu_cores: Number of CPU cores (minimum 4)
        ram: RAM in bytes (minimum 8589934592 = 8GB)
    
    Returns:
        VCE ID if successful, None otherwise
    """
    url = f"{BASE_URL}/vce/vces"
    
    # Validate inputs
    if len(name) > 42:
        print(f"✗ Error: VCE name too long (max 42 characters, got {len(name)})")
        return None
    
    if len(comment) > 255:
        print(f"✗ Error: Comment too long (max 255 characters, got {len(comment)})")
        return None
    
    if vce_type not in ['ngfw', 'vpp']:
        print(f"✗ Error: Invalid VCE type '{vce_type}' (must be 'ngfw' or 'vpp')")
        return None
    
    if cpu_cores is not None and cpu_cores < 4:
        print(f"✗ Error: CPU cores must be at least 4 (got {cpu_cores})")
        return None
    
    if ram is not None and ram < 8589934592:
        print(f"✗ Error: RAM must be at least 8GB/8589934592 bytes (got {ram})")
        return None
    
    # Prepare VCE data
    vce_data = {
        "name": name,
        "enabled": enabled,
        "comment": comment,
        "type": vce_type,
        "cpu_cores": cpu_cores,
        "ram": ram
    }
    
    
    try:
        response = session.post(url, json=vce_data)
        response.raise_for_status()
        result = response.json()
        vce_id = result.get("id")
        
        print(f"✓ VCE created successfully")
        print(f"  ID: {vce_id}")
        print(f"  Name: {name}")
        print(f"  Type: {vce_type}")
        print(f"  CPU Cores: {cpu_cores}")
        print(f"  RAM: {ram} bytes ({ram / 1024 / 1024 / 1024:.1f} GB)")
        print(f"  Enabled: {enabled}")
        
        return vce_id
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error creating VCE: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Server response: {e.response.text}")
        return None


def list_vces() -> Optional[List[Dict[str, Any]]]:
    """
    List all VCEs with full details
    
    Returns:
        List of VCE objects or None on error
        
    Each VCE object contains:
        - id: VCE identifier
        - name: VCE name (max 42 characters)
        - enabled: VCE status (true/false)
        - comment: Comment (max 255 characters)
        - type: VCE type ('ngfw' or 'vpp')
        - cpu_cores: Number of CPU cores (minimum 4)
        - ram: RAM in bytes (minimum 8589934592)
        - virt_mgmt_addr: IPv6 address for VCE web interface access
    """
    url = f"{BASE_URL}/vce/vces"
    
    try:
        response = session.get(url)
        response.raise_for_status()
        vces = response.json()
        
        print(f"✓ Retrieved {len(vces)} VCE(s)")
        print()
        
        if vces:
            for i, vce in enumerate(vces, 1):
                print(f"VCE #{i}:")
                print(f"  ID: {vce.get('id')}")
                print(f"  Name: {vce.get('name')}")
                print(f"  Type: {vce.get('type')}")
                print(f"  Enabled: {vce.get('enabled')}")
                print(f"  CPU Cores: {vce.get('cpu_cores')}")
                ram_bytes = vce.get('ram')
                if ram_bytes:
                    ram_gb = ram_bytes / 1024 / 1024 / 1024
                    print(f"  RAM: {ram_bytes} bytes ({ram_gb:.1f} GB)")
                else:
                    print(f"  RAM: {ram_bytes}")
                print(f"  Management Address: {vce.get('virt_mgmt_addr')}")
                print(f"  Comment: {vce.get('comment')}")
                print()
        
        return vces
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error retrieving VCEs: {e}")
        return None


def update_vce(
    vce_id: str,
    name: Optional[str] = None,
    enabled: Optional[bool] = None,
    comment: Optional[str] = None,
    cpu_cores: Optional[int] = None,
    ram: Optional[int] = None
) -> bool:
    """
    Update VCE configuration
    Note: VCE type cannot be changed after creation
    
    Args:
        vce_id: VCE identifier
        name: New VCE name (optional)
        enabled: New status (optional)
        comment: New comment (optional)
        cpu_cores: New CPU cores count (optional)
        ram: New RAM in bytes (optional)
    
    Returns:
        True if successful
    """
    url = f"{BASE_URL}/vce/vces/{vce_id}"
    
    # Build update data with only provided fields
    data = {}
    
    if name is not None:
        if len(name) > 42:
            print(f"✗ Error: VCE name too long (max 42 characters)")
            return False
        data["name"] = name
    
    if enabled is not None:
        data["enabled"] = enabled
    
    if comment is not None:
        if len(comment) > 255:
            print(f"✗ Error: Comment too long (max 255 characters)")
            return False
        data["comment"] = comment
    
    if cpu_cores is not None:
        if cpu_cores < 4:
            print(f"✗ Error: CPU cores must be at least 4")
            return False
        data["cpu_cores"] = cpu_cores
    
    if ram is not None:
        if ram < 8589934592:
            print(f"✗ Error: RAM must be at least 8GB")
            return False
        data["ram"] = ram
    
    try:
        response = session.patch(url, json=data)
        response.raise_for_status()
        print(f"✓ VCE {vce_id} updated successfully")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error updating VCE: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Server response: {e.response.text}")
        return False


def delete_vce(vce_id: str) -> bool:
    """
    Delete VCE
    
    Args:
        vce_id: VCE identifier
    
    Returns:
        True if successful
    """
    url = f"{BASE_URL}/vce/vces/{vce_id}"
    
    try:
        response = session.delete(url)
        response.raise_for_status()
        print(f"✓ VCE {vce_id} deleted successfully")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"✗ Error deleting VCE: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Server response: {e.response.text}")
        return False


def main():
    """
    Main function - demonstrates VCE management
    """
    print("=" * 70)
    print("Ideco NGFW VCE Manager")
    print("=" * 70)
    print()
    
    # Authenticate
    print("Step 1: Authentication")
    print("-" * 70)
    if not login(USERNAME, PASSWORD):
        print("Authentication failed. Check credentials.")
        return
    print()
    
    # Example 1: Create NGFW VCE
    print("Example 1: Creating NGFW VCE")
    print("-" * 70)
    vce_id = create_vce(
        name="context-2",
        vce_type="ngfw",
        enabled=True,
        comment="Production NGFW VCE context-2",
        cpu_cores=4,
        ram=8589934592  # 8 GB
    )
    print()
    
    if vce_id:
        # Example 2: Update VCE
        print("Example 2: Updating VCE comment")
        print("-" * 70)
        update_vce(
            vce_id=vce_id,
            comment="Updated production NGFW VCE context-2"
        )
        print()
    
    # Example 3: List all VCEs with details
    print("Example 3: Listing all VCEs with details")
    print("-" * 70)
    vces = list_vces()
    
    print("=" * 70)
    print("VCE management examples completed")
    print("=" * 70)


if __name__ == "__main__":
    # Check configuration
    if IDECO_HOST == "x.x.x.x" or USERNAME == "login" or PASSWORD == "password":
        print("⚠ WARNING: Configure connection parameters!")
        print()
        print("Update these variables in the script:")
        print("  - IDECO_HOST: Your Ideco NGFW IP address")
        print("  - USERNAME: Administrator login")
        print("  - PASSWORD: Administrator password")
        print()
    else:
        main()