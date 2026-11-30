import requests, time, json

t = time.time()
first = None
with requests.post("http://localhost:11434/api/chat", json={
    "model": "qwen2.5:3b",
    "stream": True,
    "messages": [
        {"role": "system", "content": "Explain in very simple words, like to a teenager. Use at most 3 short sentences."},
        {"role": "user", "content": "What is a limitation of liability clause?"},
    ],
}, stream=True, timeout=600) as r:
    for line in r.iter_lines():
        if not line:
            continue
        piece = json.loads(line).get("message", {}).get("content", "")
        if piece and first is None:
            first = time.time() - t
        print(piece, end="", flush=True)

print(f"\n\nfirst word after {first:.1f} s, finished after {time.time() - t:.1f} s")