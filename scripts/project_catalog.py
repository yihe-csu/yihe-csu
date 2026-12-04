"""Discovery and presentation policy, independent from curated release activity."""
import re

from update_activity import OWNER

DISPLAY_LIMIT = 7
CATEGORIES = ("Research software", "AI developer tool", "Other projects")
RESEARCH_PROJECTS = {"sage", "stedge", "coprojnet", "nichemap"}
DEVELOPER_PROJECTS = {"agentbar", "agentnotifier", "codexhud", "gravityhud"}


def valid_name(name):
    return isinstance(name, str) and name not in {".", ".."} and re.fullmatch(r"[A-Za-z0-9_.-]+", name) is not None


def category_for(name):
    stem = name.casefold().removesuffix("_tutorials")
    if stem in RESEARCH_PROJECTS:
        return CATEGORIES[0]
    if stem in DEVELOPER_PROJECTS:
        return CATEGORIES[1]
    return CATEGORIES[2]


def owned_public_source(info):
    if not isinstance(info, dict) or info.get("private") is not False or info.get("fork") is not False:
        return False
    owner = info.get("owner")
    return isinstance(owner, dict) and isinstance(owner.get("login"), str) and owner["login"].casefold() == OWNER.casefold()


def projects(history):
    """Return the current cohort; keep inactive archives outside presentation."""
    records = history.get("repositories", {})
    names = history.get("tracked_repositories")
    if names is None:  # Schema-1 histories from the former fixed-list collector.
        names = [name for name, row in records.items() if row.get("active", True)]
    result = []
    for name in sorted(set(names), key=str.casefold):
        if valid_name(name) and name in records:
            category = records[name].get("category", category_for(name))
            result.append((name, category if category in CATEGORIES else CATEGORIES[2]))
    return result


def discover(api):
    """Read only public user-repository pages; reject forks and foreign owners."""
    found = {}
    page = 1
    while True:
        batch = api.get(f"/users/{OWNER}/repos?per_page=100&page={page}")
        if not isinstance(batch, list) or any(not isinstance(item, dict) for item in batch):
            raise ValueError("Invalid repository listing")
        for item in batch:
            owner = item.get("owner")
            if not isinstance(owner, dict) or not isinstance(owner.get("login"), str):
                raise ValueError("Invalid repository owner")
            if not owned_public_source(item):
                continue
            name = item.get("name")
            if not valid_name(name):
                raise ValueError("Invalid repository name")
            found[name.casefold()] = name
        if len(batch) < 100:
            break
        page += 1
    return [(name, category_for(name)) for name in sorted(found.values(), key=str.casefold)]
