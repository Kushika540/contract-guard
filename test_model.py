from contractguard.classification.model import ClauseModel

m = ClauseModel()
tests = [
    "This Agreement shall be governed by and construed in accordance with the laws of the State of New York.",
    "Either party may terminate this Agreement for convenience upon thirty (30) days prior written notice.",
    "In no event shall either party's aggregate liability exceed the fees paid in the preceding twelve months.",
    "The weather today is sunny and the office will close early on Friday.",
]
for t, r in zip(tests, m.predict(tests)):
    print(t[:60], "->", r)