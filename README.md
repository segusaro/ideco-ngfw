# Ideco NGFW API Scripts

Python scripts for automating Ideco NGFW management via REST API.

## Scripts

### 1. ideco-api-example.py
Demonstrates firewall rule creation and management.

**Features:**
- Creates IP ranges and address lists
- Creates time-based schedules
- Creates and updates FORWARD rules
- Full TLS 1.2/1.3 support

**Usage:**
```bash
# Configure credentials in the script first
python3 ideco-api-example.py
```

### 2. ideco-vce-manager.py
Manages Virtual Computing Environments (VCE) in Ideco NGFW.

**Features:**
- Create VCE (NGFW or VPP type)
- List all VCEs with detailed information
- Update VCE configuration
- Delete VCE
- Validates minimum requirements (4 CPU cores, 8GB RAM)

**VCE Types:**
- `ngfw` - Next-Generation Firewall VCE
- `vpp` - Vector Packet Processing VCE

**Usage:**
```bash
# Configure credentials in the script first
python3 ideco-vce-manager.py
```

**Example - Create VCE:**
```python
vce_id = create_vce(
    name="NGFW-VCE-01",
    vce_type="ngfw",
    enabled=True,
    comment="Production NGFW VCE",
    cpu_cores=4,
    ram=8589934592  # 8 GB
)
```

**Example - List VCEs:**
```python
vces = list_vces()  # Shows all details including management IPv6 address
```

### 3. check-python-ssl.py
Diagnostic tool to verify Python and SSL configuration.

**Usage:**
```bash
python3 check-python-ssl.py
```

## Requirements

```bash
pip install requests
```

## macOS Users

For TLS 1.3 support, use Homebrew Python instead of system Python:

```bash
# Install Homebrew Python
brew install python@3.11

# Install requests
/opt/homebrew/bin/python3.11 -m pip install requests

# Run scripts
/opt/homebrew/bin/python3.11 ideco-api-example.py
/opt/homebrew/bin/python3.11 ideco-vce-manager.py
```

## Configuration

Before running any script, update these variables:

```python
IDECO_HOST = "x.x.x.x"  # Replace with your Ideco NGFW IP address
IDECO_PORT = "8443"
USERNAME = "admin"  # Replace with your username
PASSWORD = "password"  # Replace with your password
```

## API Documentation

Based on Ideco NGFW API v21:
- Firewall Rules: https://docs.ideco.ru/v21/ru/ngfw/api/examples/creating-a-forward-rule
- VCE Management: https://docs.ideco.ru/v21/ru/ngfw/api/vce-api 


