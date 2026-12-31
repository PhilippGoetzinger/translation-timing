"""Select dated reads using only an SVN changed-path log and a cutoff revision."""
from xml.etree import ElementTree as ET


def po_path(slug, version, locale):
    return ("plugins", slug, version, locale, f"{slug}-{locale}.po")


def trace(tree, slug, paths, limit):
    pattern = {"{svn:}" + op + "-path": op for op in ("added", "deleted", "replaced", "modified")}
    events = {path: [] for path in paths}
    parents = {path[:n] for path in paths for n in range(1, len(path))}
    items = tree.findall(".//{svn:}log-item")
    if not items:
        raise ValueError("No log entries")
    for item in items:
        rev = int(item.findtext("{DAV:}version-name"))
        if not 0 < rev <= limit:
            raise ValueError("Revision out of bounds")
        for el in item:
            if not el.tag.endswith("-path"):
                continue
            if el.tag not in pattern or not el.text:
                raise ValueError("Unsupported log entry")
            path = tuple(el.text.strip("/").split("/"))
            if path[:2] != ("plugins", slug) and path != ("plugins",):
                continue
            if path in events:
                events[path].append((rev, "deleted" if pattern[el.tag] == "deleted" else "present"))
            if path in parents and pattern[el.tag] != "modified":
                for target in events:
                    if target[:len(path)] == path:
                        events[target].append((rev, "parent"))
    return events


def select(events, cutoff):
    """Missing or ambiguous historical path evidence always triggers an archive read."""
    if not events:
        return "unknown"
    last = max((rev for rev, kind in events if kind == "present" and rev <= cutoff), default=0)
    if not last or any(last < rev <= cutoff and kind != "present" for rev, kind in events):
        return "unknown"
    return "later" if any(rev > cutoff for rev, _ in events) else "reuse"


def test():
    path = po_path("demo", "1.0", "fr_FR")
    first = "/"+"/".join(path)
    def example(new):
        xml = '<S:log-report xmlns:S="svn:" xmlns:D="DAV:">'
        for r, op, p in [(1, "added", first), *new]:
            xml += f'<S:log-item><D:version-name>{r}</D:version-name><S:{op}-path>{p}</S:{op}-path></S:log-item>'
        xml += '</S:log-report>'
        return select(trace(ET.fromstring(xml), "demo", [path], 10)[path], 3)
    assert example([]) == "reuse" and example([(3, "modified", first)]) == "reuse"
    assert example([(4, "modified", first)]) == "later"
    assert example([(4, "deleted", "/plugins/demo/1.0")]) == "later"
    assert example([(4, "added", "/plugins/demo/1.01")]) == "reuse"
    assert example([(4, "modified", first+".bak")]) == "reuse"
    assert example([(2, "deleted", first)]) == "unknown"
    assert select([], 1) == select(None, 1) == "unknown"


if __name__ == "__main__":
    test()
