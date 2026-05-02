
def generate_matrix(keyword):

    keyword = keyword.upper().replace('J', 'I')
    seen = set()
    matrix = []
    
    for char in keyword:
        if char.isalpha() and char not in seen:
            matrix.append(char)
            seen.add(char)
    
    for char in 'ABCDEFGHIKLMNOPQRSTUVWXYZ':
        if char not in seen:
            matrix.append(char)
   
    grid = [matrix[i:i+5] for i in range(0, 25, 5)]
    return grid


def print_matrix(grid):
    """Display the 5x5 matrix"""
    print("\n5×5 PLAYFAIR MATRIX:")
    print("   0 1 2 3 4")
    for i, row in enumerate(grid):
        print(f"  {i} {' '.join(row)}")

def find_pos(char, grid):
    """Find (row, col) of character in grid"""
    for i, row in enumerate(grid):
        for j, c in enumerate(row):
            if c == char:
                return (i, j)
    return None


def playfair_encrypt(plaintext, grid):
    """Encrypt plaintext using Playfair Cipher"""
    plaintext = plaintext.upper().replace('J', 'I').replace(' ', '')
    

    if len(plaintext) % 2 != 0:
        plaintext += 'X'
    
    print(f"\nPLAINTEXT: {plaintext}")
    
 
    digraphs = [plaintext[i:i+2] for i in range(0, len(plaintext), 2)]
    print(f"DIGRAPHS: {' '.join(digraphs)}")
    
    ciphertext = ""
    for digraph in digraphs:
        r1, c1 = find_pos(digraph[0], grid)
        r2, c2 = find_pos(digraph[1], grid)
        
        if r1 == r2:  
            c1 = (c1 + 1) % 5
            c2 = (c2 + 1) % 5
        elif c1 == c2:  
            r1 = (r1 + 1) % 5
            r2 = (r2 + 1) % 5
        else:  
            c1, c2 = c2, c1
        
        ciphertext += grid[r1][c1] + grid[r2][c2]
    
    return ciphertext


def columnar_transpose(text, keyword):
    """Apply Columnar Transposition Cipher"""
    keyword = keyword.upper().replace('J', 'I')
    key_len = len(keyword)
    

    if len(text) % key_len != 0:
        text += 'X' * (key_len - len(text) % key_len)
    
    grid = [text[i:i+key_len] for i in range(0, len(text), key_len)]
    
    print(f"\n\nCOLUMNAR TRANSPOSITION (Keyword: {keyword}):")
    print("Grid:")
    for row in grid:
        print('  ' + ' '.join(row))
    

    key_order = sorted(range(key_len), key=lambda i: keyword[i])
    print(f"Key order: {key_order}")
    
    ciphertext = ""
    for col_idx in key_order:
        for row in grid:
            ciphertext += row[col_idx]
    
    return ciphertext


def main():
    print("=" * 65)
    print("PLAYFAIR CIPHER + COLUMNAR TRANSPOSITION")
    print("=" * 65)
    
    keyword = input("\nEnter keyword (for matrix): ").strip()
    plaintext = input("Enter plaintext: ").strip()
    
    if not keyword or not plaintext:
        print("Error: Both keyword and plaintext required!")
        return
    
  
    print("\n" + "="*65)
    print("STEP 1: PLAYFAIR CIPHER (SUBSTITUTION)")
    print("="*65)
    
    grid = generate_matrix(keyword)
    print_matrix(grid)
    playfair_result = playfair_encrypt(plaintext, grid)
    print(f"\nPLAYFAIR CIPHERTEXT: {playfair_result}")
    
    print("\n" + "="*65)
    print("STEP 2: COLUMNAR TRANSPOSITION")
    print("="*65)
    
    final_result = columnar_transpose(playfair_result, keyword)
    
    print("\n" + "="*65)
    print("FINAL RESULTS")
    print("="*65)
    print(f"Original Plaintext:  {plaintext}")
    print(f"After Playfair:      {playfair_result}")
    print(f"Final Ciphertext:    {final_result}")
    print("="*65)

if __name__ == "__main__":
    main()
