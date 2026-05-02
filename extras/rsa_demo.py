"""
RSA Algorithm Implementation with Educational Components
- User-provided p and q
- Automatic smallest e calculation
- Extended Euclidean Algorithm for private key d
- Brute force factoring simulation showing vulnerability
"""

import math
import time


def gcd(a, b):
    """Calculate Greatest Common Divisor"""
    while b:
        a, b = b, a % b
    return a


def extended_gcd(a, b):
    """
    Extended Euclidean Algorithm
    Returns: (gcd, x, y) where a*x + b*y = gcd
    """
    if a == 0:
        return b, 0, 1
    
    gcd_val, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    
    return gcd_val, x, y


def mod_inverse(e, phi):
    """
    Calculate modular inverse of e mod phi using Extended Euclidean Algorithm
    Returns d such that (e * d) mod phi = 1
    """
    gcd_val, x, y = extended_gcd(e, phi)
    
    if gcd_val != 1:
        return None  # Modular inverse doesn't exist
    
    return (x % phi + phi) % phi


def is_prime(n):
    """Simple primality test"""
    if n < 2:
        return False
    if n == 2:
        return True
    if n % 2 == 0:
        return False
    for i in range(3, int(math.sqrt(n)) + 1, 2):
        if n % i == 0:
            return False
    return True


def find_smallest_e(phi_n):
    """
    Find the smallest e such that gcd(e, phi(n)) = 1
    e must be at least 2
    """
    e = 2
    while gcd(e, phi_n) != 1:
        e += 1
    return e


def power_mod(base, exp, mod):
    """
    Efficient modular exponentiation
    Calculates (base^exp) mod mod
    """
    result = 1
    base = base % mod
    
    while exp > 0:
        if exp % 2 == 1:
            result = (result * base) % mod
        exp = exp >> 1
        base = (base * base) % mod
    
    return result


def generate_rsa_keys(p, q):
    """
    Generate RSA key pair from user-provided p and q
    
    Args:
        p, q: Prime numbers
    
    Returns:
        dict: Contains n, e, d (public: n,e | private: n,d)
    """
    # Calculate n
    n = p * q
    
    # Calculate phi(n) = (p-1)(q-1)
    phi_n = (p - 1) * (q - 1)
    
    # Find smallest e such that gcd(e, phi(n)) = 1
    e = find_smallest_e(phi_n)
    
    # Calculate d using Extended Euclidean Algorithm
    d = mod_inverse(e, phi_n)
    
    if d is None:
        raise ValueError("Could not find modular inverse")
    
    return {
        'n': n,
        'e': e,
        'd': d,
        'p': p,
        'q': q,
        'phi_n': phi_n,
        'public_key': (n, e),
        'private_key': (n, d)
    }


def encrypt(plaintext, n, e):
    """
    Encrypt plaintext using RSA
    C = M^e mod n
    """
    return power_mod(plaintext, e, n)


def decrypt(ciphertext, n, d):
    """
    Decrypt ciphertext using RSA
    M = C^d mod n
    """
    return power_mod(ciphertext, d, n)


def brute_force_factorization(n):
    """
    Brute force factorization - simulate attacker trying to factor n
    Returns: (p, q) or (None, None) if not found
    """
    print(f"\n{'='*70}")
    print("BRUTE FORCE ATTACK: Attacker knows n and e, trying to factor n")
    print(f"{'='*70}")
    print(f"\nTarget n = {n}")
    print(f"Searching for prime factors...")
    
    start_time = time.time()
    attempts = 0
    
    # Try dividing by small primes first
    for i in range(2, int(math.sqrt(n)) + 1):
        attempts += 1
        
        if n % i == 0:
            p = i
            q = n // i
            
            elapsed = time.time() - start_time
            
            print(f"\n✓ SUCCESS! Found factors after {attempts} attempts in {elapsed:.4f} seconds")
            print(f"  p = {p}")
            print(f"  q = {q}")
            print(f"  Verification: p × q = {p * q} (matches n)")
            
            return p, q
        
        # Progress indicator
        if attempts % 100000 == 0:
            print(f"  Attempts: {attempts:,}")
    
    elapsed = time.time() - start_time
    print(f"\n✗ FAILED to find factors after {attempts:,} attempts in {elapsed:.4f} seconds")
    return None, None


def recover_private_key(n, e, p, q):
    """
    Once p and q are known, recover the private key d
    """
    print(f"\n{'='*70}")
    print("PRIVATE KEY RECOVERY")
    print(f"{'='*70}")
    
    phi_n = (p - 1) * (q - 1)
    print(f"\nStep 1: Calculate phi(n) = (p-1)(q-1)")
    print(f"        phi({n}) = ({p}-1)({q}-1) = {phi_n}")
    
    d = mod_inverse(e, phi_n)
    print(f"\nStep 2: Calculate d = e^-1 mod phi(n) using Extended Euclidean Algorithm")
    print(f"        d = {d}")
    
    print(f"\nStep 3: Verify d is correct")
    print(f"        (e × d) mod phi(n) = ({e} × {d}) mod {phi_n} = {(e * d) % phi_n}")
    
    return d


def decrypt_with_recovered_key(ciphertext, n, d):
    """
    Decrypt message using recovered private key
    """
    print(f"\n{'='*70}")
    print("DECRYPTION WITH RECOVERED PRIVATE KEY")
    print(f"{'='*70}")
    
    plaintext = decrypt(ciphertext, n, d)
    
    print(f"\nCiphertext = {ciphertext}")
    print(f"Decryption: M = C^d mod n = {ciphertext}^{d} mod {n}")
    print(f"Plaintext = {plaintext}")
    
    return plaintext


def get_prime_input(prompt):
    """Get prime number input from user"""
    while True:
        try:
            num = int(input(prompt))
            if is_prime(num) and num > 1:
                return num
            else:
                print("⚠ Please enter a prime number greater than 1")
        except ValueError:
            print("⚠ Please enter a valid integer")


def text_to_number(text, max_val):
    """Convert text to number (simplified)"""
    num = sum(ord(c) * (256 ** i) for i, c in enumerate(text))
    if num >= max_val:
        # If too large, use modulo
        num = num % (max_val - 1)
    return max(num, 1)  # Ensure at least 1


def number_to_text(num):
    """Convert number back to text (simplified)"""
    text = ""
    while num > 0:
        text = chr(num % 256) + text
        num //= 256
    return text.strip() if text else ""


def main():
    """Main RSA demonstration"""
    
    print("\n" + "="*70)
    print("RSA ALGORITHM IMPLEMENTATION & SECURITY ANALYSIS")
    print("="*70)
    
    # Get user input
    print("\n[STEP 1: KEY GENERATION]")
    print("-" * 70)
    
    p = get_prime_input("Enter prime number p: ")
    q = get_prime_input("Enter prime number q (different from p): ")
    
    while p == q:
        print("⚠ p and q must be different!")
        q = get_prime_input("Enter prime number q: ")
    
    # Generate RSA keys
    print(f"\nGenerating RSA key pair...")
    keys = generate_rsa_keys(p, q)
    
    print(f"\nRSA Key Parameters:")
    print(f"  p = {keys['p']}")
    print(f"  q = {keys['q']}")
    print(f"  n = p × q = {keys['n']}")
    print(f"  φ(n) = (p-1)(q-1) = {keys['phi_n']}")
    print(f"  e (smallest valid) = {keys['e']} [gcd(e, φ(n)) = {gcd(keys['e'], keys['phi_n'])}]")
    print(f"  d (via Extended GCD) = {keys['d']}")
    print(f"\n  Public Key:  (n={keys['n']}, e={keys['e']})")
    print(f"  Private Key: (n={keys['n']}, d={keys['d']})")
    
    # Verification
    print(f"\nVerification: (e × d) mod φ(n) = {(keys['e'] * keys['d']) % keys['phi_n']}")
    
    # Encryption step
    print(f"\n{'='*70}")
    print("[STEP 2: ENCRYPTION]")
    print("-" * 70)
    
    message = input("\nEnter message to encrypt: ")
    plaintext = text_to_number(message, keys['n'])
    
    print(f"Message: '{message}'")
    print(f"Converted to number: {plaintext}")
    
    ciphertext = encrypt(plaintext, keys['n'], keys['e'])
    print(f"\nEncryption: C = M^e mod n = {plaintext}^{keys['e']} mod {keys['n']}")
    print(f"Ciphertext: {ciphertext}")
    
    # Normal decryption
    print(f"\n{'='*70}")
    print("[STEP 3: LEGITIMATE DECRYPTION]")
    print("-" * 70)
    
    decrypted = decrypt(ciphertext, keys['n'], keys['d'])
    print(f"\nUsing private key to decrypt:")
    print(f"M = C^d mod n = {ciphertext}^{keys['d']} mod {keys['n']}")
    print(f"Decrypted number: {decrypted}")
    print(f"Decrypted message: '{number_to_text(decrypted)}'")
    
    # Brute force attack
    print(f"\n{'='*70}")
    print("[STEP 4: ATTACK SIMULATION]")
    print("-" * 70)
    print(f"\nScenario: Attacker intercepts:")
    print(f"  - Ciphertext: {ciphertext}")
    print(f"  - Public Key: n={keys['n']}, e={keys['e']}")
    print(f"\nAttacker's goal: Recover plaintext without private key")
    
    # Only do brute force for small n
    if keys['n'] < 1000000:
        p_found, q_found = brute_force_factorization(keys['n'])
        
        if p_found and q_found:
            # Recover private key
            d_recovered = recover_private_key(keys['n'], keys['e'], p_found, q_found)
            
            # Decrypt with recovered key
            plaintext_recovered = decrypt_with_recovered_key(ciphertext, keys['n'], d_recovered)
            message_recovered = number_to_text(plaintext_recovered)
            
            print(f"\n{'='*70}")
            print("ATTACK SUMMARY")
            print(f"{'='*70}")
            print(f"✓ Original Message: '{message}'")
            print(f"✓ Recovered Message: '{message_recovered}'")
            
            if plaintext == plaintext_recovered:
                print("\n⚠ WARNING: RCT VIOLATED!")
                print("  The attacker successfully decrypted the message by factoring n!")
            else:
                print("\n✓ Decryption failed - something went wrong")
    else:
        print(f"\n⚠ n = {keys['n']} is too large for brute force factorization demo")
        print(f"  This demonstrates why RSA is secure with large primes!")
        print(f"  Factoring large n is computationally infeasible.")
    
    print(f"\n{'='*70}")
    print("SECURITY LESSON")
    print(f"{'='*70}")
    print("""
RSA Security depends on:
1. Large prime numbers: Makes factorization computationally infeasible
2. One-way functions: Easy to encrypt, hard to decrypt without key
3. Trapdoor function: Private key is the trapdoor for decryption

Why n must be hard to factor:
- If attacker factors n = p × q, they can compute φ(n)
- From φ(n) and e, they can find d using Extended Euclidean Algorithm
- With d, they can decrypt all messages
    """)
    print("="*70)


if __name__ == "__main__":
    main()
