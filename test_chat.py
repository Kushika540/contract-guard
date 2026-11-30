from contractguard.pipeline import Analyzer
from contractguard.parsing.loader import load_bytes
from contractguard.chat import ContractChat

text = load_bytes(open("contract.pdf", "rb").read(), "contract.pdf")
r = Analyzer().analyze_text(text, "contract.pdf")
chat = ContractChat(text, r)

for q in ["Can I cancel this contract?", "Which country's law applies?", "Who is responsible if something goes wrong?"]:
    hits, stream = chat.ask(q)
    print("\nQ:", q)
    print("Used clauses:", [h["n"] for h in hits])
    print("A:", "".join(stream))