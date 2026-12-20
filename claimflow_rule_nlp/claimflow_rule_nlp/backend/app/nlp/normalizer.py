import re
def normalize(text): return re.sub(r"\s+"," ",re.sub(r"[^a-z0-9\s-]"," ",text.lower().strip())).strip()
