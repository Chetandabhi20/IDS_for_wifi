import random, time

# RSA
def rsa(p=61, q=53, msg=42):
    n, phi = p*q, (p-1)*(q-1)
    e = 17
    d = pow(e, -1, phi)
    c = pow(msg, e, n)
    return msg, c, pow(c, d, n)

# PLAYFAIR
def playfair(key, plain):
    mat = list(dict.fromkeys((key+'ABCDEFGHIKLMNOPQRSTUVWXYZ').upper().replace('J','I')))
    grid = [mat[i:i+5] for i in range(0,25,5)]
    plain = (plain.upper().replace('J','I').replace(' ','')+('X' if len(plain)%2 else ''))
    pos = {c:(r,j) for r in range(5) for j,c in enumerate(grid[r])}
    cipher = ""
    for i in range(0, len(plain), 2):
        r1,c1 = pos[plain[i]]; r2,c2 = pos[plain[i+1]]
        if r1==r2: c1,c2 = (c1+1)%5, (c2+1)%5
        elif c1==c2: r1,r2 = (r1+1)%5, (r2+1)%5
        else: c1,c2 = c2,c1
        cipher += grid[r1][c1] + grid[r2][c2]
    return cipher

# COLUMNAR TRANSPOSITION
def columnar(text, key):
    order = sorted(range(len(key)), key=key.__getitem__)
    pad = len(key) - len(text)%len(key) if len(text)%len(key) else 0
    grid = [(text+'X'*pad)[i:i+len(key)] for i in range(0, len(text)+pad, len(key))]
    return ''.join(''.join(grid[j][col] for j in range(len(grid))) for col in order)

# DIFFIE-HELLMAN
def dh(p=23, g=5):
    xa, xb = random.randint(2,p-2), random.randint(2,p-2)
    ya, yb = pow(g,xa,p), pow(g,xb,p)
    k = pow(yb,xa,p) == pow(ya,xb,p)
    start = time.time()
    for x in range(1,p):
        if pow(g,x,p)==ya: return f"Found Xa={x} in {time.time()-start:.6f}s"

# RUN
if __name__=="__main__":
    print(f"RSA: msg={rsa()[0]}, cipher={rsa()[1]}, dec={rsa()[2]}\n")
    pf = playfair("SECURITY", "HELLOWORLD")
    print(f"Playfair: {pf}")
    print(f"Columnar: {columnar(pf, 'SECURITY')}\n")
    print(dh())
