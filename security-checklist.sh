# security-checklist.sh (NEW FILE)
#!/bin/bash

echo "=== Django Security Checklist ==="
echo ""

echo "1. Running Django security check..."
python manage.py check --deploy

echo ""
echo "2. Checking for exposed secrets..."
git secrets --scan

echo ""
echo "3. Running dependency security audit..."
pip-audit

echo ""
echo "4. Checking for SQL injection vulnerabilities..."
bandit -r . -f json -o security-report.json

echo ""
echo "5. Checking HTTPS configuration..."
# Add your domain
curl -I https://yourdomain.com | grep -i strict-transport-security

echo ""
echo "=== Security Checklist Complete ==="