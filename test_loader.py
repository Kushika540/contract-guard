import sys
from contractguard.parsing.loader import load_bytes
from contractguard.parsing.segmenter import segment

path = sys.argv[1]
with open(path, "rb") as f:
    text = load_bytes(f.read(), path)

print("characters:", len(text))
print("first 500 characters:")
print(repr(text[:500]))
print("clauses:", len(segment(text)))