import random, time

p = int(input("Enter prime p: "))
g = int(input("Enter primitive root g: "))

xa = random.randint(2, p-2)
xb = random.randint(2, p-2)
ya = pow(g, xa, p)
yb = pow(g, xb, p)
k = pow(yb, xa, p) == pow(ya, xb, p)

print(f"\nXa={xa}, Ya={ya} | Xb={xb}, Yb={yb}")
print(f"Shared Secret Match: {k}")

if p < 100000:
    start = time.time()
    for x in range(1, p):
        if pow(g, x, p) == ya:
            print(f"\nBrute Force: Found Xa={x} in {time.time()-start:.6f}s ({x} attempts)")
            break
else:
    print(f"\np={p} too large for brute force (O(p) infeasible)")
