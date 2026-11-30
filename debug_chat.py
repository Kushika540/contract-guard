import sys
from contractguard.pipeline import Analyzer
from contractguard.parsing.loader import load_bytes
from contractguard.chat import ContractChat

text = load_bytes(open(sys.argv[1], "rb").read(), sys.argv[1])
chat = ContractChat(text, Analyzer().analyze_text(text, "c"))
for h in chat.retrieve("Can I cancel this contract?", k=6):
    print(f"[{h['n']}] {h['score']:.2f} has the termination sentence: {'determine and terminate' in h['text']}")
    print("   ", repr(h["text"][:400]), "\n")
for i, c in enumerate(chat.clauses, 1):
    if "determine and terminate" in c["text"]:
        print(i, repr(c["text"][:300]))