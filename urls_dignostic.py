#!/usr/bin/env python
"""
Django URL Configuration Diagnostic Script
==========================================
Run this to diagnose URL routing issues
"""

import os
import sys
from pathlib import Path

def check_django_setup():
    """Check Django configuration"""
    print("=" * 60)
    print("DJANGO URL CONFIGURATION DIAGNOSTICS")
    print("=" * 60)
    
    # 1. Check if manage.py exists
    manage_py = Path('manage.py')
    if not manage_py.exists():
        print("❌ ERROR: manage.py not found!")
        print("   Run this script from your project root directory")
        return False
    print("✅ manage.py found")
    
    # 2. Check BASE_DIR
    base_dir = Path(__file__).resolve().parent
    print(f"📁 BASE_DIR: {base_dir}")
    
    # 3. Check quiz_app directory
    quiz_app_dir = base_dir / 'quiz_app'
    if not quiz_app_dir.exists():
        print(f"❌ ERROR: quiz_app directory not found at {quiz_app_dir}")
        return False
    print(f"✅ quiz_app directory found")
    
    # 4. Check for urls.py or api_urls.py
    urls_py = quiz_app_dir / 'urls.py'
    api_urls_py = quiz_app_dir / 'api_urls.py'
    
    if urls_py.exists():
        print(f"✅ urls.py found at {urls_py}")
        url_file = 'urls'
    elif api_urls_py.exists():
        print(f"⚠️  WARNING: Found api_urls.py but settings expects urls.py")
        print(f"   Location: {api_urls_py}")
        url_file = 'api_urls'
    else:
        print(f"❌ ERROR: Neither urls.py nor api_urls.py found!")
        return False
    
    # 5. Check settings.py
    settings_py = quiz_app_dir / 'settings.py'
    if not settings_py.exists():
        print(f"❌ ERROR: settings.py not found at {settings_py}")
        return False
    print(f"✅ settings.py found")
    
    # 6. Check ROOT_URLCONF in settings.py
    try:
        with open(settings_py, 'r') as f:
            settings_content = f.read()
            
        if 'ROOT_URLCONF' in settings_content:
            # Extract ROOT_URLCONF value
            for line in settings_content.split('\n'):
                if 'ROOT_URLCONF' in line and '=' in line:
                    print(f"📝 Found: {line.strip()}")
                    
                    if url_file == 'api_urls' and 'ROOT_URLCONF = \'quiz_app.urls\'' in line:
                        print("❌ ERROR: ROOT_URLCONF mismatch!")
                        print(f"   Settings says: quiz_app.urls")
                        print(f"   But file is: quiz_app.api_urls")
                        print("\n🔧 FIX: Change settings.py to:")
                        print("   ROOT_URLCONF = 'quiz_app.api_urls'")
                        return False
        else:
            print("❌ ERROR: ROOT_URLCONF not found in settings.py")
            return False
            
    except Exception as e:
        print(f"❌ ERROR reading settings.py: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("CHECKING DJANGO SETTINGS")
    print("=" * 60)
    
    # 7. Try to import Django
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quiz_app.settings')
        import django
        django.setup()
        print("✅ Django initialized successfully")
    except Exception as e:
        print(f"❌ ERROR initializing Django: {e}")
        return False
    
    # 8. Check URL configuration
    try:
        from django.conf import settings
        print(f"✅ Settings loaded")
        print(f"   ROOT_URLCONF: {settings.ROOT_URLCONF}")
        print(f"   DEBUG: {settings.DEBUG}")
        print(f"   ALLOWED_HOSTS: {settings.ALLOWED_HOSTS}")
        
    except Exception as e:
        print(f"❌ ERROR loading settings: {e}")
        return False
    
    # 9. Try to import URLconf
    try:
        from django.urls import get_resolver
        resolver = get_resolver()
        print(f"✅ URL resolver loaded")
        
        # List some URLs
        print("\n📋 Available URL patterns (first 20):")
        patterns = []
        for pattern in resolver.url_patterns[:20]:
            try:
                patterns.append(str(pattern.pattern))
            except:
                pass
        
        for i, pattern in enumerate(patterns, 1):
            print(f"   {i}. {pattern}")
            
    except ImportError as e:
        print(f"❌ ERROR: Cannot import URLconf: {e}")
        print("\n🔧 Possible fixes:")
        print("   1. Check if urls.py exists in quiz_app/")
        print("   2. Check ROOT_URLCONF in settings.py")
        print("   3. Check for syntax errors in urls.py")
        return False
    except Exception as e:
        print(f"❌ ERROR loading URL patterns: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("CHECKING SERVER START")
    print("=" * 60)
    
    # 10. Check if server can start
    print("💡 Try running: python manage.py runserver")
    print("   If you see errors, they will point to the issue")
    
    print("\n" + "=" * 60)
    print("✅ ALL CHECKS PASSED!")
    print("=" * 60)
    
    return True


if __name__ == '__main__':
    try:
        success = check_django_setup()
        if not success:
            print("\n❌ Diagnostic found issues. Please fix them and try again.")
            sys.exit(1)
        else:
            print("\n✅ Configuration looks good!")
            sys.exit(0)
    except KeyboardInterrupt:
        print("\n\n⚠️  Diagnostic interrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)