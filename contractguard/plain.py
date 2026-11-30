"""Plain-language wording for the dashboard: no legal jargon, short sentences.

Every rule id maps to five things:
  ask      - the check phrased as a question a normal person would ask
  ok       - what it means when the contract passes
  problem  - what is wrong when it fails (or what was found, for "watch out" rules)
  why      - why that matters, in one sentence
  todo     - what the reader can do about it
"""

SEVERITY = {"critical": "Very serious", "high": "Serious", "medium": "Worth checking", "low": "Minor"}
STATUS = {"pass": "Looks fine", "fail": "Needs attention", "warn": "Please double-check"}

LEVEL = {
    "low": "Low risk: nothing major stands out.",
    "moderate": "Some things should be fixed or checked before you sign.",
    "high": "Several serious gaps. Get this reviewed before you sign.",
    "critical": "Major problems. Do not sign without a lawyer's review.",
}

TYPES = {
    "services": "a services agreement (one side does work for the other)",
    "saas": "a software subscription agreement",
    "supply": "a supply agreement (one side provides goods)",
    "distribution": "a distribution agreement (one side sells the other's products)",
    "license": "a licence agreement (permission to use something)",
    "jv": "a joint venture agreement (two sides working together on a project)",
    "nda": "a confidentiality agreement (NDA)",
    "employment": "an employment agreement",
    "lease": "a lease (renting property or equipment)",
    "amendment": "an amendment (a change to an earlier contract)",
    "hosting": "a hosting agreement",
    "alliance": "a partnership or cooperation agreement",
    "sponsorship": "a sponsorship or endorsement agreement",
    "franchise": "a franchise agreement",
    "agency": "an agency agreement",
    "maintenance": "a maintenance or support agreement",
    "development": "a development agreement",
    "general": "a general business agreement",
}

FACTS = {
    "term_length": "How long the contract lasts",
    "governing_law": "Which law applies",
    "auto_renewal": "Renews on its own?",
    "renewal_notice": "Notice needed to stop it renewing",
}

PLAIN = {
    "GEN-001": dict(
        ask="Does the contract say which law applies?",
        ok="Yes, the contract names the law that applies.",
        problem="The contract does not say which country's or state's law applies.",
        why="If you ever disagree, you could lose time and money arguing about whose rules to follow.",
        todo="Add one sentence naming the country or state whose law covers the contract."),
    "GEN-002": dict(
        ask="Does it say where disagreements will be settled?",
        ok="Yes, it names a court or a way to settle disagreements.",
        problem="The contract does not say which court (or arbitration process) will handle a dispute.",
        why="Without this, a disagreement can turn into a fight about where to even start.",
        todo="Name the court or arbitration process and the city where disputes will be handled."),
    "GEN-003": dict(
        ask="Does it say how long the contract lasts?",
        ok="Yes, the length of the contract is stated.",
        problem="The contract does not clearly say how long it lasts or when it ends.",
        why="You could be tied in for longer than you expect, or lose protection earlier than you expect.",
        todo="State the start date and the length of the contract, and explain what happens at the end."),
    "GEN-004": dict(
        ask="Can you end the contract if the other side seriously breaks it?",
        ok="Yes, there is a way to end the contract if the other side breaks it.",
        problem="The contract does not say you can end it if the other side seriously breaks the rules.",
        why="You could be stuck with a partner who is not doing their part.",
        todo="Add a clause that lets either side end the contract after written warning and a short time to fix the problem."),
    "GEN-005": dict(
        ask="Is there a limit on how much you could owe if something goes wrong?",
        ok="Yes, there is a limit on how much one side can be made to pay.",
        problem="There is no cap on how much one side could be made to pay if something goes wrong.",
        why="One mistake could lead to a bill far bigger than what the contract is worth.",
        todo="Add a cap, commonly set at the fees paid in the last 12 months, that applies to both sides."),
    "GEN-006": dict(
        ask="Does anyone take on unlimited responsibility?",
        ok="Nothing suggests unlimited responsibility.",
        problem="The contract seems to make one side responsible for unlimited losses.",
        why="Unlimited responsibility means no upper limit on what you could have to pay.",
        todo="Add a cap on what you could owe, or allow unlimited responsibility only for a few clear cases."),
    "GEN-007": dict(
        ask="Does one side promise to cover the other's losses from certain claims?",
        ok="Yes, the contract says who covers losses from certain claims.",
        problem="The contract does not say who pays if an outsider sues because of the work or product.",
        why="If a third party makes a claim, you may end up paying for something that was not your fault.",
        todo="Add a clause saying who covers the cost of claims from outsiders, such as copyright claims."),
    "GEN-008": dict(
        ask="Does the contract keep private information private?",
        ok="Yes, there are rules about keeping information confidential.",
        problem="The contract has no rules about keeping shared information private.",
        why="Business plans, prices or customer details shared during the work could be passed on freely.",
        todo="Add a confidentiality clause saying what is private, how it can be used, and how long it stays private."),
    "GEN-009": dict(
        ask="If the contract renews by itself, can you stop it in time?",
        ok="Either it does not renew by itself, or it says how and when to stop it.",
        problem="The contract renews by itself, but it does not say how much notice you must give to stop it.",
        why="You can easily miss the date and get locked in for another full term.",
        todo="Find out the last day to give notice, and put a reminder in your calendar."),
    "GEN-010": dict(
        ask="Does it say how much to pay and when?",
        ok="Yes, the payment terms are stated.",
        problem="The contract does not say how much is paid, how invoices work, or when payment is due.",
        why="Payment disagreements are among the most common reasons for contract fights.",
        todo="State the price, how and when invoices are sent, the due date, and what happens if payment is late."),
    "GEN-011": dict(
        ask="Is the time allowed to pay reasonable?",
        ok="The payment period is not unusually long.",
        problem="The contract allows a very long time to pay (over 60 days).",
        why="Long payment periods can hurt the cash flow of the side waiting to be paid.",
        todo="Consider asking for a shorter payment period, such as 30 days."),
    "GEN-012": dict(
        ask="Does it say who owns the work or ideas created?",
        ok="Yes, ownership or licensing of ideas and work is covered.",
        problem="The contract does not say who owns the work, designs or ideas created.",
        why="You could pay for something and still not own it, or lose the right to reuse your own work.",
        todo="State who owns what existed before and what is created during the contract."),
    "GEN-013": dict(
        ask="Can the contract be handed over to someone else without your consent?",
        ok="Yes, there are limits on passing the contract to someone else.",
        problem="Nothing stops the other side from passing the contract to a different company.",
        why="You could suddenly be dealing with a stranger or a competitor.",
        todo="Require written consent before either side can hand the contract over to someone else."),
    "GEN-014": dict(
        ask="What happens if something outside anyone's control stops the work?",
        ok="Yes, the contract covers events outside anyone's control.",
        problem="The contract does not cover events no one can control, such as floods, strikes or war.",
        why="Without it, a side can be blamed or penalised for things it could not prevent.",
        todo="Add a clause for events beyond reasonable control, with notice and a right to end the contract if it lasts too long."),
    "GEN-015": dict(
        ask="Does the contract say it is the whole agreement and that changes need to be in writing?",
        ok="Yes, it says it is the whole agreement and that changes must be written.",
        problem="The contract does not say it is the complete agreement or that changes must be in writing.",
        why="Someone could later claim there was a verbal promise that is not written here.",
        todo="Add a sentence saying this contract is the whole agreement and any change must be written and signed by both sides."),
    "GEN-016": dict(
        ask="Is anything still left blank?",
        ok="No blanks or placeholders were found.",
        problem="The document still has blanks or placeholders (like ____ or [  ]) that need filling in.",
        why="A contract signed with blanks can be filled in later by someone else, or be unclear in court.",
        todo="Fill in every blank and remove drafting notes before anyone signs."),
    "GEN-017": dict(
        ask="Is there a place to sign?",
        ok="Yes, there is a signature section.",
        problem="No signature section was found.",
        why="A contract usually needs signatures to prove both sides agreed.",
        todo="Make sure the final version has signature lines for every party."),
    "GEN-018": dict(
        ask="Does the contract name more than one law?",
        ok="Only one law is named.",
        problem="The contract names more than one country's or state's law.",
        why="Two different laws can pull in different directions and cause confusion.",
        todo="Keep a single governing law, or state clearly which law covers which part."),
    "GEN-019": dict(
        ask="Is the service provider required to have insurance?",
        ok="Yes, an insurance requirement is included.",
        problem="The contract does not require the service provider to carry insurance.",
        why="If something goes wrong, there may be no money available to cover the damage.",
        todo="Require suitable insurance with a minimum cover amount."),
    "GEN-020": dict(
        ask="Can one side make decisions however it likes?",
        ok="No one-sided \"sole discretion\" wording was found.",
        problem="One side is given \"sole discretion\", meaning it can decide however it likes.",
        why="That puts you at the mercy of the other side's decision, with no fair standard.",
        todo="Ask for a reasonableness standard, such as \"acting reasonably\", or make the right apply to both sides."),
    "NDA-001": dict(
        ask="Does it clearly say what counts as secret information?",
        ok="Yes, the secret information is clearly defined.",
        problem="The agreement does not clearly define what counts as confidential information.",
        why="If it is vague, it is hard to prove later that someone leaked something they should have kept secret.",
        todo="Define it clearly, such as all non-public information shared in any form, and say whether it must be marked."),
    "NDA-002": dict(
        ask="Does it list what is NOT secret?",
        ok="Yes, the usual exceptions are listed.",
        problem="The agreement lists fewer than two of the four usual exceptions (already public, already known, built independently, received from someone else).",
        why="Without these, you could be blocked from using information you legitimately had all along.",
        todo="Add the standard exceptions."),
    "NDA-003": dict(
        ask="Can the secret information only be used for a stated purpose?",
        ok="Yes, use is limited to a stated purpose.",
        problem="The agreement does not clearly limit what the receiving side can use the information for.",
        why="They could use your information for something else, like building a competing product.",
        todo="State the purpose and ban any other use."),
    "NDA-004": dict(
        ask="Does it say how long the secrecy lasts?",
        ok="Yes, the length of the secrecy duty is stated.",
        problem="The agreement does not say how long information must stay secret.",
        why="It could end too early, or last forever, which a court might not accept.",
        todo="State how long the contract lasts and how many years secrecy continues after it (often 2 to 5)."),
    "NDA-005": dict(
        ask="Must secret material be returned or destroyed at the end?",
        ok="Yes, material must be returned or destroyed.",
        problem="Nothing requires the other side to give back or delete your information when the relationship ends.",
        why="Your documents and data could stay in someone else's files indefinitely.",
        todo="Require return or certified deletion on request or at the end."),
    "NDA-006": dict(
        ask="What if the law forces someone to reveal the information?",
        ok="Yes, there is a rule for legally required disclosure.",
        problem="The agreement does not cover cases where a court or regulator forces the information out.",
        why="Someone could be in breach of the NDA simply for obeying the law.",
        todo="Allow disclosure that the law requires, with prompt notice to the other side where possible."),
    "NDA-007": dict(
        ask="Can you get a court order to stop a leak quickly?",
        ok="Yes, a quick court order is mentioned.",
        problem="The agreement does not mention asking a court to stop a leak quickly.",
        why="Money after the fact may not fix a leak; stopping it fast often matters more.",
        todo="State that a breach may cause harm that money cannot fix and that court orders to stop it are allowed."),
    "NDA-008": dict(
        ask="Does it say sharing information does not give away ownership?",
        ok="Yes, ownership stays with the sharing side.",
        problem="The agreement does not say that sharing information gives the other side no ownership or licence.",
        why="The other side could later argue they have a right to use your ideas.",
        todo="State that the information stays the owner's property and no licence is given."),
    "NDA-009": dict(
        ask="Does this NDA also stop people competing or hiring staff?",
        ok="No hidden rules against competing or hiring were found.",
        problem="This NDA also contains rules against competing or hiring away staff, which goes beyond keeping secrets.",
        why="Such extra rules can be hard to enforce and may surprise the person signing.",
        todo="Put those rules in a separate agreement and check whether they are valid where you live."),
    "EMP-001": dict(
        ask="Does it say how much you will be paid?",
        ok="Yes, pay is stated.",
        problem="No salary or pay details were found.",
        why="Pay is the most basic part of a job offer.",
        todo="State base pay, how often it is paid, bonuses, benefits and any deductions."),
    "EMP-002": dict(
        ask="Does it say how much notice is needed to leave or be let go?",
        ok="Yes, a notice period is stated.",
        problem="No notice period for ending the job was found.",
        why="Either side could leave or fire the other suddenly without a fair warning time.",
        todo="State the notice period (or pay instead of notice) for both the employer and the employee."),
    "EMP-003": dict(
        ask="Is the employee asked to keep company information private?",
        ok="Yes, confidentiality is covered.",
        problem="No confidentiality rules were found.",
        why="Company and customer information could be shared freely.",
        todo="Add confidentiality terms that continue after the job ends."),
    "EMP-004": dict(
        ask="Does the company own what the employee creates at work?",
        ok="Yes, work created in the job belongs to the company.",
        problem="Nothing says that work or inventions created in the job belong to the employer.",
        why="Without it, ownership of what you build can be unclear.",
        todo="Add a clause giving the company ownership of work created in the course of the job."),
    "EMP-005": dict(
        ask="Is the employee banned from competing after leaving?",
        ok="No ban on competing after leaving was found.",
        problem="The contract tries to stop the employee from competing. In India, bans that apply after the job ends are generally not enforceable.",
        why="A rule that cannot be enforced gives false comfort, and may be unfair to the employee.",
        todo="Limit the ban to the period of employment and rely on confidentiality and ownership clauses, or ask a lawyer."),
    "EMP-006": dict(
        ask="If there is a ban on competing, is it for a reasonable time?",
        ok="Any ban on competing is for a reasonable time.",
        problem="The ban on competing lasts more than 12 months.",
        why="Long bans on working elsewhere are often seen as unfair.",
        todo="Shorten it, or ask a lawyer whether it is acceptable."),
    "EMP-007": dict(
        ask="Does it explain the trial period and the reasons someone can be dismissed?",
        ok="Yes, probation or reasons for dismissal are described.",
        problem="The contract does not describe a trial period or the reasons for dismissal.",
        why="Both sides should know what the rules are before problems come up.",
        todo="Describe the trial period, the reasons for dismissal, and how the process works."),
}

GLOSSARY = {
    "Governing law": "Which country's or state's laws apply to the contract.",
    "Liability cap": "A limit on how much one side can be made to pay if something goes wrong.",
    "Indemnity": "A promise by one side to cover the other's losses from certain claims.",
    "Force majeure": "Events nobody can control, like floods, wars or strikes, that excuse a side from its duties.",
    "Auto-renewal": "The contract continues for another term on its own unless someone stops it in time.",
    "Non-compete": "A rule that stops someone from working for a competitor.",
    "Confidential information": "Private information that must not be shared with others.",
    "Assignment": "Handing the contract over to another person or company.",
    "Sole discretion": "The right to decide however you like, without having to be reasonable.",
    "Entire agreement": "A statement that the written contract is the full deal, with no other promises.",
    "Term": "How long the contract lasts.",
    "Breach": "Breaking the rules of the contract.",
}


def plain_for(f):
    """Plain wording for a finding. Falls back to the technical text for rules without an entry."""
    p = PLAIN.get(f["rule_id"], {})
    return {
        "ask": p.get("ask") or f["title"],
        "ok": p.get("ok") or "Nothing of concern was found.",
        "problem": p.get("problem") or f["message"],
        "why": p.get("why") or "",
        "todo": p.get("todo") or (f.get("remediation") or ""),
    }


def fact_rows(r):
    """Rows for the 'Key facts' table: what we found, the answer, the exact words."""
    rows = []
    eff = r.get("effective_date")
    if eff:
        rows.append({"What we found": "Start date", "Answer": str(eff), "Exact words from the contract": ""})
    for f in r.get("facts", []):
        kind = f["kind"]
        label = FACTS.get(kind, kind.replace("_", " ").capitalize())
        if kind == "auto_renewal":
            value = "Yes, it renews by itself"
        elif kind == "renewal_notice":
            value = f"{f.get('text') or str(f['value']) + ' days'} before the end"
        else:
            value = str(f.get("text") or f["value"])
        rows.append({"What we found": label, "Answer": value,
                     "Exact words from the contract": f["evidence"][:200]})
    return rows


_ORDER = {"fail": 0, "warn": 1, "pass": 2}
_SEV = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def summary(r, about=""):
    """A short, plain-English overview shown at the top of the results."""
    types = r.get("types") or ["general"]
    kind = TYPES.get(types[0], f"a {types[0]} agreement")
    level = str((r.get("risk") or {}).get("level", "")).lower()
    out = [f"**About this contract:** {about}"] if about else []
    out.append(f"**This looks like {kind}.** {LEVEL.get(level, '')}")
    issues = [f for f in r["findings"] if f["status"] != "pass"]
    issues.sort(key=lambda f: (_ORDER.get(f["status"], 1), _SEV.get(str(f["severity"]).lower(), 9)))
    if issues:
        lines = ["**What needs attention:**"]
        lines += [f"- {plain_for(f)['problem']}" for f in issues[:3]]
        if len(issues) > 3:
            lines.append(f"- ...and {len(issues) - 3} more. See the Findings tab.")
        out.append("\n".join(lines))
    else:
        out.append("**Good news:** none of our checks found a problem.")
    obs = r.get("obligations") or []
    if obs:
        out.append("**Dates to remember:** " + " ".join(f"{o['due_date']}: {o['description']}" for o in obs[:3]))
    else:
        out.append("**Dates to remember:** none found. We need a start date and a contract length to work them out.")
    return "\n\n".join(out)
