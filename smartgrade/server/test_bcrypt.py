from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

password = "password123"
print(f"Password: {password}")
print(f"Password length: {len(password)} characters")
print(f"Password bytes: {len(password.encode('utf-8'))} bytes")

try:
    hashed = pwd_context.hash(password)
    print(f"Hashed successfully: {hashed}")
    
    # Verify
    is_valid = pwd_context.verify(password, hashed)
    print(f"Verification: {is_valid}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
