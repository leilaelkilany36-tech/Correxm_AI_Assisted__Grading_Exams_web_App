"""
Password hashing utilities using scrypt (same as Better Auth)
Better Auth uses scrypt with the following format:
salt:hashedPassword (hex encoded)
"""

import hashlib
import os
import secrets


def hash_password(password: str, salt: str | None = None) -> str:
    """
    Hash a password using scrypt algorithm (same as Better Auth)
    
    Args:
        password: The plain text password to hash
        salt: Optional salt (hex string). If not provided, a random salt is generated
        
    Returns:
        A string in format: salt:hashedPassword (both hex encoded)
    """
    # Generate a random salt if not provided (16 bytes = 32 hex chars)
    if salt is None:
        salt = secrets.token_hex(16)
    else:
        # If salt is provided, ensure it's in the correct format
        salt = salt if isinstance(salt, str) else salt.hex()
    
    # Convert salt from hex to bytes
    salt_bytes = bytes.fromhex(salt)
    
    # Hash the password using scrypt
    # Parameters match Better Auth/Node.js defaults:
    # N=16384 (cost factor), r=8 (block size), p=1 (parallelization), dklen=64 (derived key length)
    hashed = hashlib.scrypt(
        password.encode('utf-8'),
        salt=salt_bytes,
        n=16384,  # CPU/memory cost parameter
        r=8,      # Block size
        p=1,      # Parallelization parameter
        dklen=64  # Length of derived key
    )
    
    # Return in format: salt:hashedPassword (both hex encoded)
    return f"{salt}:{hashed.hex()}"


def verify_password(password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash
    
    Args:
        password: The plain text password to verify
        hashed_password: The hashed password in format salt:hash
        
    Returns:
        True if password matches, False otherwise
    """
    try:
        # Split the stored hash into salt and hash
        salt, stored_hash = hashed_password.split(':')
        
        # Hash the provided password with the same salt
        new_hash = hash_password(password, salt)
        
        # Compare the hashes (constant time comparison to prevent timing attacks)
        return secrets.compare_digest(new_hash, hashed_password)
    except Exception as e:
        print(f"Password verification error: {e}")
        return False
