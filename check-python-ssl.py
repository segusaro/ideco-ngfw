#!/usr/bin/env python3
"""
Diagnostic script to check Python, SSL, and urllib3 configuration
"""

import sys
import ssl

print("=" * 70)
print("Python and SSL Configuration Check")
print("=" * 70)
print()

# 1. Python version
print("1. Python Version:")
print("-" * 70)
print(f"   Version: {sys.version}")
print(f"   Executable: {sys.executable}")
print()

# 2. SSL/TLS information
print("2. SSL/TLS Configuration:")
print("-" * 70)
print(f"   SSL Version: {ssl.OPENSSL_VERSION}")
print(f"   SSL Version Info: {ssl.OPENSSL_VERSION_INFO}")

# Check if it's LibreSSL or OpenSSL
if "LibreSSL" in ssl.OPENSSL_VERSION:
    print(f"   ⚠ Using LibreSSL (limited TLS 1.3 support)")
else:
    print(f"   ✓ Using OpenSSL")

# Check supported TLS versions
print(f"\n   Supported TLS versions:")
if hasattr(ssl, 'TLSVersion'):
    print(f"   - TLS 1.0: {hasattr(ssl.TLSVersion, 'TLSv1')}")
    print(f"   - TLS 1.1: {hasattr(ssl.TLSVersion, 'TLSv1_1')}")
    print(f"   - TLS 1.2: {hasattr(ssl.TLSVersion, 'TLSv1_2')}")
    print(f"   - TLS 1.3: {hasattr(ssl.TLSVersion, 'TLSv1_3')}")
else:
    print(f"   - TLSVersion enum not available (Python < 3.7)")

print()

# 3. Check urllib3
print("3. urllib3 Package:")
print("-" * 70)
try:
    import urllib3
    print(f"   ✓ urllib3 installed")
    print(f"   Version: {urllib3.__version__}")
    
    # Check if it's v2.x
    major_version = int(urllib3.__version__.split('.')[0])
    if major_version >= 2:
        print(f"   ⚠ urllib3 v2.x detected")
        if "LibreSSL" in ssl.OPENSSL_VERSION:
            print(f"   ⚠ WARNING: urllib3 v2.x + LibreSSL may cause issues")
            print(f"   Recommendation: pip3 install 'urllib3<2.0' --force-reinstall")
    else:
        print(f"   ✓ urllib3 v1.x (good compatibility)")
except ImportError:
    print(f"   ✗ urllib3 NOT installed")
    print(f"   Install with: pip3 install urllib3")
print()

# 4. Check requests
print("4. requests Package:")
print("-" * 70)
try:
    import requests
    print(f"   ✓ requests installed")
    print(f"   Version: {requests.__version__}")
except ImportError:
    print(f"   ✗ requests NOT installed")
    print(f"   Install with: pip3 install requests")
print()

# 5. Test SSL context creation
print("5. SSL Context Test:")
print("-" * 70)
try:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    
    # Try to set TLS 1.2
    if hasattr(ssl, 'TLSVersion'):
        try:
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            print(f"   ✓ Can set TLS 1.2 as minimum version")
        except Exception as e:
            print(f"   ✗ Cannot set TLS 1.2: {e}")
    else:
        print(f"   ⚠ TLSVersion not available (old Python version)")
    
    print(f"   ✓ SSL context created successfully")
except Exception as e:
    print(f"   ✗ Error creating SSL context: {e}")
print()

# 6. Recommendations
print("6. Recommendations:")
print("-" * 70)

if "LibreSSL" in ssl.OPENSSL_VERSION:
    print("   Your system uses LibreSSL (common on macOS)")
    print()
    print("   Option 1 (Recommended): Install Python with OpenSSL via Homebrew")
    print("   $ brew install python@3.11")
    print("   $ /usr/local/bin/python3.11 ideco-api-example.py")
    print()
    print("   Option 2: Downgrade urllib3 to v1.x")
    print("   $ pip3 install 'urllib3<2.0' --force-reinstall")
    print()
    print("   Option 3: Use curl directly (as in Ideco documentation)")
else:
    print("   ✓ Your system uses OpenSSL - should work fine!")
    
    try:
        import urllib3
        major_version = int(urllib3.__version__.split('.')[0])
        if major_version >= 2:
            print("   ✓ urllib3 v2.x with OpenSSL should work")
    except:
        pass

print()
print("=" * 70)
print("Diagnostic Complete")
print("=" * 70)