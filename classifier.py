ORDER = ["Marketing","PR/Media","General","HR","Editorial","Staff"]

def classify(email: str) -> str:
    local = email.split("@",1)[0].lower()
    if any(k in local for k in ["marketing","advertis","brand","growth"]): return "Marketing"
    if any(k in local for k in ["press","media","newsroom","pr","comms"]): return "PR/Media"
    if any(k in local for k in ["hr","talent","recruit","careers"]): return "HR"
    if any(k in local for k in ["editor","newsdesk","tips"]): return "Editorial"
    if any(k in local for k in ["info","hello","contact","support","sales"]): return "General"
    return "Staff"

def rank_key(email: str) -> int:
    c = classify(email)
    return ORDER.index(c) if c in ORDER else 999
