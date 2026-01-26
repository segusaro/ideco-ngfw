#!/usr/bin/env python3
"""
Ideco NGFW API Example - Creating a Forward Rule
Based on: https://docs.ideco.ru/v21/ru/ngfw/api/examples/creating-a-forward-rule

Task: Create a FORWARD rule for TCP protocol and edit it by specifying the time schedule.

The rule requires:
- IP address range (192.168.0.1-192.168.0.20)
- Address list as source (9.9.9.9, 9.9.9.10)
- Time schedule (09:00 to 18:00, Monday to Friday)

IMPORTANT for macOS with LibreSSL:
Ideco NGFW supports TLS 1.3, but LibreSSL 2.8.3 (built into macOS) does not support TLS 1.3.
Solutions:
1. Install Python with OpenSSL via Homebrew:
   brew install python@3.11
   /usr/local/bin/python3.11 ideco-api-example.py
   
2. Or downgrade urllib3 version:
   pip3 install 'urllib3<2.0' --force-reinstall
   
3. Or use curl directly (as in the original Ideco documentation)
"""

import requests
import json
import ssl
from typing import Dict, Any, Optional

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
    from requests.adapters import HTTPAdapter
    from urllib3.util.ssl_ import create_urllib3_context
    
    class TLS12Adapter(HTTPAdapter):
        """
        Custom adapter to use TLS 1.2+ (compatible with both LibreSSL and OpenSSL)
        Ideco NGFW supports TLS 1.3, but we use TLS 1.2 as minimum for LibreSSL compatibility
        """
        def init_poolmanager(self, *args, **kwargs):
            context = create_urllib3_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            # Try to set TLS 1.2 as minimum (works with both LibreSSL and OpenSSL)
            try:
                # For Python 3.7+
                if hasattr(ssl, 'TLSVersion'):
                    context.minimum_version = ssl.TLSVersion.TLSv1_2
                    context.maximum_version = ssl.TLSVersion.MAXIMUM_SUPPORTED
                else:
                    # Fallback for older Python
                    context.options |= ssl.OP_NO_SSLv2
                    context.options |= ssl.OP_NO_SSLv3
                    context.options |= ssl.OP_NO_TLSv1
                    context.options |= ssl.OP_NO_TLSv1_1
            except Exception as e:
                print(f"⚠ Warning configuring TLS version: {e}")
            
            kwargs['ssl_context'] = context
            return super().init_poolmanager(*args, **kwargs)
    
    # Session for cookie management with custom adapter
    session = requests.Session()
    session.verify = False
    session.mount('https://', TLS12Adapter())
    print("✓ Using custom TLS 1.2+ adapter")
    
except Exception as e:
    # Fallback to basic session if custom adapter fails
    print(f"⚠ Warning: Could not configure custom SSL adapter: {e}")
    print("  Using standard configuration...")
    print("  If SSL errors occur, try:")
    print("    pip3 install 'urllib3<2.0' --force-reinstall")
    session = requests.Session()
    session.verify = False


def login(username: str, password: str) -> bool:
    """
    Step 1: Administrator authentication
    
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
        print(f"✓ Step 1: Authentication successful (Status: {response.status_code})")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ Authentication error: {e}")
        return False


def create_ip_range(title: str, comment: str, start_ip: str, end_ip: str) -> Optional[str]:
    """
    Step 2: Create IP address range object
    
    Args:
        title: Range title
        comment: Comment
        start_ip: Starting IP address
        end_ip: Ending IP address
    
    Returns:
        Created object ID or None
    """
    url = f"{BASE_URL}/aliases/ip_ranges"
    data = {
        "title": title,
        "comment": comment,
        "start": start_ip,
        "end": end_ip
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        ip_range_id = result.get("id")
        print(f"✓ Step 2: IP range created: {ip_range_id}")
        print(f"  Range: {start_ip} - {end_ip}")
        return ip_range_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Error creating IP range: {e}")
        return None


def create_ip_address(title: str, comment: str, ip_address: str) -> Optional[str]:
    """
    Step 3a: Create IP address object
    
    Args:
        title: Title
        comment: Comment
        ip_address: IP address
    
    Returns:
        Created object ID or None
    """
    url = f"{BASE_URL}/aliases/ip_addresses"
    data = {
        "title": title,
        "comment": comment,
        "value": ip_address
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        ip_id = result.get("id")
        print(f"  ✓ Created IP address {ip_address}: {ip_id}")
        return ip_id
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Error creating IP address {ip_address}: {e}")
        return None


def create_address_list(title: str, comment: str, ip_ids: list) -> Optional[str]:
    """
    Step 3b: Create IP address list object
    
    Args:
        title: List title
        comment: Comment
        ip_ids: List of IP address IDs
    
    Returns:
        Created list ID or None
    """
    url = f"{BASE_URL}/aliases/lists/addresses"
    data = {
        "title": title,
        "comment": comment,
        "values": ip_ids
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        list_id = result.get("id")
        print(f"✓ Step 3: IP address list created: {list_id}")
        print(f"  Contains: {len(ip_ids)} addresses")
        return list_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Error creating address list: {e}")
        return None


def create_time_range(title: str, comment: str, weekdays: list, start_time: str, end_time: str) -> Optional[str]:
    """
    Step 4: Create time range object
    
    Args:
        title: Title
        comment: Comment
        weekdays: List of weekdays (1=Mon, 2=Tue, ..., 7=Sun)
        start_time: Start time (format HH:MM)
        end_time: End time (format HH:MM)
    
    Returns:
        Created object ID or None
    """
    url = f"{BASE_URL}/aliases/time_ranges"
    data = {
        "title": title,
        "comment": comment,
        "weekdays": weekdays,
        "start": start_time,
        "end": end_time,
        "period": None
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        time_range_id = result.get("id")
        print(f"✓ Step 4: Time range created: {time_range_id}")
        print(f"  Schedule: {comment}")
        return time_range_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Error creating time range: {e}")
        return None


def create_forward_rule(
    action: str,
    source_addresses: list,
    destination_addresses: list,
    protocol: str = "protocol.tcp",
    source_ports: list = None,
    destination_ports: list = None,
    timetable: list = None,
    comment: str = "",
    enabled: bool = True,
    parent_id: str = "f3ffde22-a562-4f43-ac04-c40fcec6a88c"
) -> Optional[int]:
    """
    Step 5: Create FORWARD firewall rule
    
    Args:
        action: Action ('accept' or 'drop')
        source_addresses: List of source IDs
        destination_addresses: List of destination IDs
        protocol: Protocol (default 'protocol.tcp')
        destination_ports: List of destination ports
        timetable: List of schedule IDs
        comment: Comment
        enabled: Whether the rule is enabled
        parent_id: Parent element ID
    
    Returns:
        Created rule ID or None
    """
    url = f"{BASE_URL}/firewall/rules/forward"
    
    if source_ports is None:
        source_ports = ["any"]
    
    if destination_ports is None:
        destination_ports = ["any"]
    
    if timetable is None:
        timetable = ["any"]
    
    # Format sources and destinations as objects with addresses field
    sources_formatted = [{"addresses": source_addresses, "addresses_negate": False}]
    destinations_formatted = [{"addresses": destination_addresses, "addresses_negate": False}]
    
    data = {
        "action": action,
        "comment": comment,
        "destinations": destinations_formatted,
        "destination_ports": destination_ports,
        "source_ports": source_ports,
        "dpi_enabled": False,
        "dpi_profile": "",
        "ips_enabled": False,
        "ips_profile": "",
        "logging": False,
        "enabled": enabled,
        "hip_profiles": [],
        "hip_profiles_negate": False,
        "incoming_interface": "any",
        "outgoing_interface": "any",
        "protocol": protocol,
        "sources": sources_formatted,
        "timetable": timetable,
        "parent_id": parent_id
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        rule_id = result.get("id")
        print(f"✓ Step 5: FORWARD rule created: ID {rule_id}")
        print(f"  Action: {action}")
        print(f"  Protocol: {protocol}")
        return rule_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Error creating rule: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Server response: {e.response.text}")
        return None


def update_forward_rule(
    rule_id: int,
    action: str,
    source_addresses: list,
    destination_addresses: list,
    timetable: list,
    protocol: str = "protocol.tcp",
    source_ports: list = None,
    destination_ports: list = None,
    comment: str = "",
    enabled: bool = True,
    parent_id: str = "f3ffde22-a562-4f43-ac04-c40fcec6a88c"
) -> bool:
    """
    Step 6: Edit rule with time schedule
    
    Args:
        rule_id: Rule ID to edit
        action: Action ('accept' or 'drop')
        source_addresses: List of source IDs
        destination_addresses: List of destination IDs
        timetable: List of schedule IDs
        protocol: Protocol
        destination_ports: List of destination ports
        comment: Comment
        enabled: Whether the rule is enabled
        parent_id: Parent element ID
    
    Returns:
        True if successful
    """
    url = f"{BASE_URL}/firewall/rules/forward/{rule_id}"
    
    if source_ports is None:
        source_ports = ["any"]
    
    if destination_ports is None:
        destination_ports = ["any"]
    
    # Format sources and destinations as objects with addresses field
    sources_formatted = [{"addresses": source_addresses, "addresses_negate": False}]
    destinations_formatted = [{"addresses": destination_addresses, "addresses_negate": False}]
    
    data = {
        "action": action,
        "comment": comment,
        "destinations": destinations_formatted,
        "destination_ports": destination_ports,
        "source_ports": source_ports,
        "dpi_enabled": False,
        "dpi_profile": "",
        "ips_enabled": False,
        "ips_profile": "",
        "logging": False,
        "enabled": enabled,
        "hip_profiles": [],
        "hip_profiles_negate": False,
        "incoming_interface": "any",
        "outgoing_interface": "any",
        "protocol": protocol,
        "sources": sources_formatted,
        "timetable": timetable,
        "parent_id": parent_id
    }
    
    try:
        response = session.patch(url, json=data)
        response.raise_for_status()
        print(f"✓ Step 6: Rule {rule_id} updated successfully")
        print(f"  Schedule added: {timetable}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ Error updating rule: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Server response: {e.response.text}")
        return False


def main():
    """
    Main function - execute all example steps
    """
    print("=" * 70)
    print("Ideco NGFW API - Creating FORWARD Rule")
    print("=" * 70)
    print()
    
    # Step 1: Authentication
    print("Step 1: Administrator Authentication")
    print("-" * 70)
    if not login(USERNAME, PASSWORD):
        print("Authentication failed. Check credentials.")
        return
    print()
    
    # Step 2: Create IP address range
    print("Step 2: Creating IP Address Range")
    print("-" * 70)
    ip_range_id = create_ip_range(
        title="test ip range",
        comment="test ip range",
        start_ip="192.168.0.1",
        end_ip="192.168.0.20"
    )
    if not ip_range_id:
        print("Failed to create IP address range")
        return
    print()
    
    # Step 3: Create IP address list
    print("Step 3: Creating IP Address List")
    print("-" * 70)
    
    # Create two IP addresses
    ip_ids = []
    for ip in ["9.9.9.9", "9.9.9.10"]:
        ip_id = create_ip_address(
            title=f"IP {ip}",
            comment=f"IP address {ip}",
            ip_address=ip
        )
        if ip_id:
            ip_ids.append(ip_id)
    
    if len(ip_ids) != 2:
        print("Failed to create IP addresses")
        return
    
    # Create address list
    address_list_id = create_address_list(
        title="Source List",
        comment="9.9.9.9, 9.9.9.10",
        ip_ids=ip_ids
    )
    if not address_list_id:
        print("Failed to create address list")
        return
    print()
    
    # Step 4: Create time range
    print("Step 4: Creating Time Range")
    print("-" * 70)
    time_range_id = create_time_range(
        title="Working Hours",
        comment="Mon-Fri 09:00-18:00",
        weekdays=[1, 2, 3, 4, 5],  # Monday-Friday
        start_time="09:00",
        end_time="18:00"
    )
    if not time_range_id:
        print("Failed to create time range")
        return
    print()
    
    # Step 5: Create FORWARD rule
    print("Step 5: Creating FORWARD Firewall Rule")
    print("-" * 70)
    rule_id = create_forward_rule(
        action="drop",
        source_addresses=[address_list_id],
        destination_addresses=[ip_range_id],
        protocol="protocol.tcp",
        destination_ports=["any"],
        timetable=["any"],
        comment="",
        enabled=True
    )
    if not rule_id:
        print("Failed to create rule")
        return
    print()
    
    # Step 6: Edit rule - add schedule
    print("Step 6: Updating Rule - Adding Schedule")
    print("-" * 70)
    success = update_forward_rule(
        rule_id=rule_id,
        action="drop",
        source_addresses=[address_list_id],
        destination_addresses=[ip_range_id],
        timetable=[time_range_id],  # Now using the created schedule
        protocol="protocol.tcp",
        destination_ports=["any"],
        comment="",
        enabled=True
    )
    print()
    
    if success:
        print("=" * 70)
        print("✓ All steps completed successfully!")
        print("=" * 70)
        print()
        print("Created:")
        print(f"  - IP Range: {ip_range_id} (192.168.0.1-192.168.0.20)")
        print(f"  - Address List: {address_list_id} (9.9.9.9, 9.9.9.10)")
        print(f"  - Schedule: {time_range_id} (Mon-Fri 09:00-18:00)")
        print(f"  - FORWARD Rule: ID {rule_id}")
        print()
    else:
        print("Failed to complete all steps")


if __name__ == "__main__":
    # Configuration check
    if IDECO_HOST == "x.x.x.x" or USERNAME == "login" or PASSWORD == "password":
        print("⚠ WARNING: Configure connection parameters!")
        print()
        print("Update these variables in the script:")
        print("  - IDECO_HOST: Your Ideco NGFW IP address")
        print("  - USERNAME: Administrator login")
        print("  - PASSWORD: Administrator password")
        print()
        print("Example:")
        print('  IDECO_HOST = "192.168.1.1"')
        print('  USERNAME = "admin"')
        print('  PASSWORD = "your_password"')
        print()
    else:
        main()