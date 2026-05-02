import math, time

def gcd(a, b):
    while b: a, b = b, a % b
    return a

def ext_gcd(a, b):
    if a == 0: return b, 0, 1
    g, x1, y1 = ext_gcd(b % a, a)
    return g, y1 - (b // a) * x1, x1

p = int(input("Enter prime p: "))
q = int(input("Enter prime q: "))

n = p * q
phi = (p - 1) * (q - 1)

# Find smallest e where gcd(e, phi) = 1
e = 2
while gcd(e, phi) != 1: e += 1

# Calculate d using Extended Euclidean Algorithm
_, d, _ = ext_gcd(e, phi)
d = (d % phi + phi) % phi

msg = int(input("Enter message (number): "))
c = pow(msg, e, n)

print(f"\nRSA Keys: n={n}, e={e}, d={d}")
print(f"Plaintext: {msg}, Ciphertext: {c}")
print(f"Decrypted: {pow(c, d, n)}")

# Brute Force Factorization
print(f"\nBrute Force Attack (attacker knows n={n}, e={e}):")
if n < 10000000:
    start = time.time()
    for i in range(2, int(math.sqrt(n)) + 1):
        if n % i == 0:
            p_found, q_found = i, n // i
            elapsed = time.time() - start
            phi_found = (p_found - 1) * (q_found - 1)
            d_found = pow(e, -1, phi_found)
            dec = pow(c, d_found, n)
            print(f"✓ Factored: p={p_found}, q={q_found} in {elapsed:.6f}s")
            print(f"✓ Recovered d={d_found}, Decrypted: {dec}")
            break
else:
    print(f"⚠ n={n} too large for brute force")
