import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Python path:", sys.path[0])
print("Files in backend folder:", os.listdir('.'))

try:
    from routes.auth import auth_bp
    print("✅ routes.auth loaded")
except Exception as e:
    print("❌ routes.auth failed:", e)

try:
    from routes.converter import converter_bp
    print("✅ routes.converter loaded")
except Exception as e:
    print("❌ routes.converter failed:", e)

try:
    from app import create_app
    app = create_app()
    print("\n✅ App created successfully")
    print("\nRegistered routes:")
    for rule in app.url_map.iter_rules():
        print(" ", rule)
except Exception as e:
    print("❌ App creation failed:", e)