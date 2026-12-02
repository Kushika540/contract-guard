# ContractGuard

ContractGuard reads a contract and tells you what is in it, what is missing, and how risky it looks. You upload a PDF, a Word file, a text file or even a photo of a printed contract. It splits the text into clauses, works out what kind of clause each one is, checks the contract against a set of written rules, and gives a risk score from 0 to 100. Every finding points to the exact sentence it is based on.

We built it as our Design Project I (E1CSA313) at Alliance University. The idea was a contract checker that a normal person can use, that runs on an ordinary laptop, and that never sends a contract to anyone else's server.

## What it does

- Reads PDF, DOCX, TXT, PNG and JPG files. Scanned pages and phone photos go through OCR.
- Finds clauses such as governing law, termination, liability caps, assignment, insurance and so on.
- Checks 40 rules and marks each one pass, fail or warn.
- Gives an overall risk score (Low, Medium, High, Critical).
- Has a separate rule set for Indian contracts (stamp duty, courts, arbitration, GST, TDS). It switches on by itself when the contract looks Indian.
- Explains findings in plain language.
- Has a chat box where you can ask questions about the contract you uploaded.
- Saves past analyses so you can open them again.

Everything runs on your own machine. There is no paid API and nothing is uploaded.

## How it works

The contract goes through these steps in order:

1. **Loading.** The file is turned into plain text. If a PDF has almost no real text, or the file is an image, RapidOCR reads it (offline). Rotated pages are straightened first.
2. **Segmenting.** The text is cut into clauses using numbering and headings.
3. **Classifying.** A TF-IDF plus LinearSVC model gives each clause one of 37 labels. It was trained on CUAD.
4. **Facts.** Regular expressions pull out dates, amounts and durations, and guess the contract type (commercial, NDA, employment, India and so on).
5. **Rules.** The rules are in YAML files. Each one says which contract types it applies to, how to test it, how serious it is, and what to tell the user if it fails.
6. **Risk score.** Failed rules are combined with a noisy-OR formula, so more problems push the score up but it never goes past 100.
7. **Storage and display.** Results are saved in SQLite and shown in a Streamlit dashboard.
8. **Assistant.** For questions, TF-IDF picks the passages of the contract closest to the question and a local Qwen 2.5 7B model (through Ollama) answers using only those passages.

## The rules

Rules live in `contractguard/rules/packs/`:

| File | Rules | Used for |
|---|---|---|
| general.yaml | 19 | most contracts |
| nda.yaml | 9 | confidentiality agreements |
| employment.yaml | 7 | employment contracts |
| india.yaml | 5 | contracts that look Indian |

A rule is just a block of text, so you can add or change one without touching Python. For example, a rule can say "a commercial contract should have a limitation of liability" and list the phrases that count as proof. The engine is in `contractguard/rules/engine.py`.

## How we checked it

We did not want to say "it works" just because a few examples looked fine, so `evaluate.py` runs four automatic checks:

1. **Agreement with experts.** For the six rules that match a CUAD label (governing law, expiration date, cap on liability, license grant, anti-assignment, insurance), we compare the app with the lawyers' labels in CUAD.
2. **Quotes.** Every sentence the app shows as evidence must appear word for word in the contract.
3. **Deleting a clause.** We remove the clause a rule found and check that the rule now fails.
4. **Scans.** We turn contracts into noisy page images, run OCR, and check that the rule results stay the same.

Results from our last run:

| Check | Result |
|---|---|
| Agreement with CUAD expert labels (433 contracts) | about 95% |
| Agreement on the 77 contracts the classifier never saw | 96.8% |
| Evidence quotes found word for word | 100% |
| Delete-a-clause test | 88% |
| Rule results unchanged after a scan round trip | 100% |
| OCR letters read correctly | about 96% |
| Clause classifier micro-F1 / macro-F1 | 0.628 / 0.546 |

Please read these numbers with the following in mind. The classifier was trained on most of those 433 contracts, so the score is a bit flattering. CUAD's experts also miss some clauses, so a few of our "errors" are really theirs. Only six of the 40 rules can be compared with CUAD at all, and the Indian rules were only checked by hand on a few contracts. The delete-a-clause test is strict in a way that is not always fair, because a second clause worded differently can still pass.

## Running it

You need Python 3.10 or newer and [Ollama](https://ollama.com) installed.

```
git clone https://github.com/Kushika540/contract-guard.git
cd contract-guard
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
ollama pull qwen2.5:7b
streamlit run app.py
```

The 7B model needs roughly 5 GB of free RAM and is slow on a laptop without a GPU. If it is too heavy, `qwen2.5:3b` also works, just with weaker answers (change the model name in `chat.py`).

### Training the classifier

The trained model file is not in this repository. To make your own, download CUAD from [atticusprojectai.org/cuad](https://www.atticusprojectai.org/cuad), put it where `train_baseline.py` expects it, and run:

```
python train_baseline.py
```

### Running the checks

```
python evaluate.py
```

It writes `evaluate_examples.txt` with real cases where the app and the experts disagreed. We used that file to improve the rules.

## Known problems

- Cap on liability is the weakest rule. It sometimes says "no limit found" when there is one.
- The classifier is modest. A transformer model would do better but we had no GPU.
- OCR on crumpled or very dark photos can still make mistakes. The dashboard lets you fix the text before analysing.
- English contracts only.
- The segmenter can split badly when a contract has unusual numbering.

## Not legal advice

ContractGuard is a student project. A pass means our rules did not find a problem, not that the contract is safe. Have a lawyer look at anything important.

## Team

Nandana P, Kushika Kumari, Aditi Thakur, Theertha S.
Supervisor: Dr Asha Kurian.

## Credits

CUAD dataset by The Atticus Project. OCR by RapidOCR. Language model by Qwen (Alibaba), run through Ollama.