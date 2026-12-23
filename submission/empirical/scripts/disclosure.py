"""Price-independent disclosure and usage statement extraction.

The outputs concern publicly stated constraints. An unobserved statement is
never treated as an assertion about actual delivery or a legal permission.
"""
import hashlib
import re

import pandas as pd

DIMENSIONS = {
    "GRANULARITY": r"\b(?:limited (?:to )?|subset of|selection of|fewer|reduced|excluded|removed|omitted|missing|only (?:a few|\d+)) (?:the |available |data )?(?:fields|columns|attributes|variables)\b|\b(?:fields|columns|attributes)\b.{0,28}(?:excluded|removed|omitted|withheld)\b",
    "TEMPORAL": r"\b(?:sample|trial|limited to|only|subset)\b.{0,65}?(?:\d+[ -](?:day|week|month|year)s?\b|from (?:[a-z]+ )?\d{1,4}.{1,18}(?:through|to|until) )",
    "VOLUME": r"\b(?:sample|trial|subset|limited to)\b.{0,50}?\b\d[\d,.]*[km+]* (?:sample )?(?:rows|records|observations|cases|entries|lines)\b|\b\d[\d,.]*[km+]* (?:record|row)s? sample\b",
    "AUTHENTICITY": r"\b(?:data|dataset|records|information|transactions|identifiers)\b.{0,30}\b(?:anonymi[sz]ed|de[- ]?identified|synthetic|obfuscated|masked|redacted|pseudonymi[sz]ed)\b|\b(?:anonymi[sz]ed|de[- ]?identified|synthetic|obfuscated|masked|redacted|pseudonymi[sz]ed)\s+(?:data|dataset|records|information|transactions|identifiers)\b",
    "GEOGRAPHIC": r"\b(?:limited to|only covers|restricted to) (?:the )?(?:us\b|usa\b|united states|uk\b|[a-z]+ (?:states|countries|regions|cities))|\b(?:two|three|\d+) samples from (?:the )?(?:greater )?[a-z][a-z -]{1,35} region\b",
    "FRESHNESS": r"\b(?:static (?:sample|dataset|data set|snapshot)|(?:not|never|no longer) (?:be |frequently )?updated|no updates|\d+[ -](?:day|month|hour)s? (?:delay|lag)|delayed by \d+)\b",
}
# Separate explicit grants from prohibitions. Context with both polarities is conditional.
RIGHTS = {
    "Evaluation": (r"\b(?:evaluation|testing|research|non[- ]production)(?: purposes)? only\b", r"\b(?:no|not for|prohibited for) (?:evaluation|testing|research)\b", r"\b(?:may|can) (?:be )?use[d]? for (?:evaluation|testing|research)\b"),
    "Internal": (r"\binternal (?:business )?use only\b", r"\b(?:no|not for) internal (?:business )?use\b", r"\b(?:may|can) (?:be )?use[d]? for internal (?:business )?use\b"),
    "Redistribution": (r"\bredistribution (?:requires|subject to)\b", r"\bno redistribution\b|\bmay not (?:be )?redistribut\w*|\bnot (?:for|to be) (?:resale|redistribut\w*)", r"\bredistribution (?:is )?(?:permitted|allowed)\b"),
    "Commercial": (r"\bcommercial use (?:requires|subject to)\b", r"\bnon[- ]commercial (?:use|purposes)\b|\bcommercial use (?:is )?(?:prohibited|not allowed|not permitted)\b", r"\bcommercial use (?:is )?(?:permitted|allowed)\b"),
    "Derivative": (r"\bderivative (?:works|use) (?:requires|subject to)\b", r"\b(?:may not|cannot|prohibited from) (?:create|creating) derivative works\b", r"\bderivative (?:works|use) (?:is|are) (?:permitted|allowed)\b"),
    "Training": (r"\b(?:model training|training models) (?:requires|subject to)\b", r"\b(?:may not|cannot|prohibited from).{0,35}train(?:ing)? (?:a |any )?(?:model|ai|machine)\b", r"\b(?:model training|training models) (?:is )?(?:permitted|allowed)\b"),
    "Download": (r"\bdownload(?:ing)? (?:requires|subject to)\b", r"\b(?:no downloads?|may not download|download(?:ing)? (?:is )?prohibited)\b", r"\bdownload(?:ing)? (?:is )?(?:permitted|allowed)\b"),
    "Query": (r"\b(?:query|access) (?:requires|subject to) (?:prior |user )?(?:authorization|consent|permission)\b", r"\b(?:query|access) (?:is )?prohibited\b", r"\b(?:query|access) (?:is )?(?:permitted|allowed)\b"),
}
STATES = ("conditional", "prohibited", "allowed")


def safe_context(text):
    """Keep a minimal quoted phrase without unnecessary examples or endpoints."""
    text = re.sub(r"https?://[^\s]+", "[URL]", text)
    text = re.sub(r"\b[^\s@]+@[^\s@]+\.[^\s@]+\b", "[EMAIL]", text)
    return re.sub(r"\b\d{7,}\b|\b[A-Za-z0-9_-]{24,}\b", "[VALUE]", text)


def encode(listings):
    evidence = []
    rights_rows = []
    hits_by_dim = {name: [] for name in DIMENSIONS}
    rights_by_dim = {name: [] for name in RIGHTS}
    for row in listings.itertuples():
        text = re.sub(r"\s+", " ", row.description)
        digest = hashlib.sha256(text.encode()).hexdigest()
        for name, pattern in DIMENSIONS.items():
            match = None
            for candidate in re.finditer(pattern, text, flags=re.I):
                lead = text[max(0, candidate.start()-30):candidate.start()]
                tail = text[candidate.end():candidate.end()+45]
                excluded = ""
                if re.search(r"\b(?:not|never|no)\s+(?:\w+\s+){0,2}$", lead, re.I):
                    excluded = "negated"
                elif name == "GRANULARITY" and re.search(r"^\s*(?:are |is )?(?:needed|required|as (?:an? )?input)\b", tail, re.I):
                    excluded = "input_requirement"
                elif name == "AUTHENTICITY" and re.search(r"\b(?:can|may|could|optionally)\b", candidate.group(), re.I):
                    excluded = "optional_processing"
                elif name == "GEOGRAPHIC" and re.search(r"^\s*(?:residents?|customers?|subscribers?|buyers?|users?)\b", tail, re.I):
                    excluded = "access_eligibility"
                elif name == "TEMPORAL" and re.search(r"\.\s+[A-Z]", candidate.group()):
                    excluded = "cross_sentence"
                if excluded:
                    context = text[max(0,candidate.start()-65):candidate.end()+65]
                    evidence.append([row.id,name,safe_context(candidate.group()),safe_context(context),"excluded",candidate.start(),candidate.end(),digest,excluded])
                    continue
                match = candidate
                break
            hits_by_dim[name].append(int(match is not None))
            if match:
                context = text[max(0, match.start()-65):match.end()+65]
                scope = "trial_context" if re.search(r"\b(?:sample|trial|preview|demo)\b", context, re.I) else "product_context_unspecified"
                evidence.append([row.id, name, safe_context(match.group()), safe_context(context), scope, match.start(), match.end(), digest,"included_statement"])
        for name, expressions in RIGHTS.items():
            matches = [(state, m) for state, pattern in zip(STATES, expressions) for m in re.finditer(pattern, text, flags=re.I)]
            states = {state for state, _ in matches}
            status = "unknown" if not states else next(iter(states)) if len(states)==1 else "conditional"
            rights_by_dim[name].append(status)
            for state, match in matches:
                rights_rows.append([row.id, name, status, state, safe_context(match.group()), match.start(), match.end(), digest])
            if not matches:
                rights_rows.append([row.id, name, "unknown", "unknown", "", None, None, digest])
    for name, values in hits_by_dim.items():
        listings[name] = values
    for name, values in rights_by_dim.items():
        listings[name + "_state"] = values
        listings[name] = listings[name + "_state"].ne("unknown").astype(int)
    listings["count6"] = listings[list(DIMENSIONS)].sum(axis=1)
    listings["explicit"] = listings.count6.gt(0).astype(int)
    listings["license"] = listings[list(RIGHTS)].max(axis=1)
    return (
        pd.DataFrame(evidence, columns=["id","code","hit","context","scope","start","end","description_sha256","decision"]),
        pd.DataFrame(rights_rows, columns=["id","right","state","matched_polarity","hit","start","end","description_sha256"]),
    )
