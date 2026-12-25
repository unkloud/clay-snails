"""Tiny dependency-free YAML subset parser for the clay-snails pipeline.

Blender's bundled Python does not ship PyYAML, so pipeline configs use a
deliberate YAML subset that this module parses identically inside Blender and
with the system Python (for tests and docs tooling).

Supported:
  * nested mappings and block sequences (indentation based, spaces only)
  * flow sequences `[a, b]` and flow mappings `{k: v, d: e}` (may nest)
  * single / double quoted strings, plain scalars, ints, floats, booleans, null
  * `#` comments (whole line or trailing, never inside quotes)
  * `---` document marker (ignored)

Not supported: anchors, aliases, tags, folded/literal block scalars, multi-doc.
"""
import re

_INT_RE = re.compile(r'^[-+]?\d+$')
_FLOAT_RE = re.compile(r'^[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?$')


class YamlError(ValueError):
    pass


def _strip_comment(s):
    out = []
    quote = None
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if quote:
            out.append(c)
            if quote == '"' and c == '\\' and i + 1 < n:
                out.append(s[i + 1])
                i += 1
            elif c == quote:
                quote = None
        else:
            if c in ('"', "'"):
                quote = c
                out.append(c)
            elif c == '#' and (i == 0 or s[i - 1].isspace()):
                break
            else:
                out.append(c)
        i += 1
    return ''.join(out).rstrip()


def _find_key_colon(s):
    """Index of the first mapping colon (outside quotes, followed by space/end)."""
    quote = None
    i = 0
    while i < len(s):
        c = s[i]
        if quote:
            if quote == '"' and c == '\\':
                i += 2
                continue
            if c == quote:
                quote = None
        else:
            if c in ('"', "'"):
                quote = c
            elif c == ':' and (i + 1 == len(s) or s[i + 1].isspace()):
                return i
        i += 1
    return -1


class _FlowParser:
    def __init__(self, text, line_no):
        self.s = text
        self.i = 0
        self.line_no = line_no

    def error(self, msg):
        raise YamlError(f'line {self.line_no}: {msg} (in flow value {self.s!r})')

    def ws(self):
        while self.i < len(self.s) and self.s[self.i].isspace():
            self.i += 1

    def parse(self):
        self.ws()
        val = self.value()
        self.ws()
        if self.i != len(self.s):
            self.error('unexpected trailing characters')
        return val

    def value(self):
        self.ws()
        if self.i >= len(self.s):
            return None
        c = self.s[self.i]
        if c == '[':
            return self.seq()
        if c == '{':
            return self.mapping()
        if c in ('"', "'"):
            return self.quoted()
        return self.plain(stop=',]}')

    def quoted(self):
        q = self.s[self.i]
        self.i += 1
        out = []
        while self.i < len(self.s):
            c = self.s[self.i]
            if q == '"' and c == '\\' and self.i + 1 < len(self.s):
                nxt = self.s[self.i + 1]
                mapping = {'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\', '/': '/'}
                out.append(mapping.get(nxt, nxt))
                self.i += 2
                continue
            if c == q:
                if q == "'" and self.i + 1 < len(self.s) and self.s[self.i + 1] == "'":
                    out.append("'")
                    self.i += 2
                    continue
                self.i += 1
                return ''.join(out)
            out.append(c)
            self.i += 1
        self.error('unterminated quoted string')

    def plain(self, stop):
        start = self.i
        while self.i < len(self.s) and self.s[self.i] not in stop:
            self.i += 1
        raw = self.s[start:self.i].strip()
        return _plain_scalar(raw, self.line_no)

    def seq(self):
        self.i += 1
        out = []
        self.ws()
        if self.i < len(self.s) and self.s[self.i] == ']':
            self.i += 1
            return out
        while True:
            out.append(self.value())
            self.ws()
            if self.i >= len(self.s):
                self.error('unterminated flow sequence')
            if self.s[self.i] == ',':
                self.i += 1
                self.ws()
                if self.i < len(self.s) and self.s[self.i] == ']':
                    self.i += 1
                    return out
                continue
            if self.s[self.i] == ']':
                self.i += 1
                return out
            self.error('expected , or ]')

    def mapping(self):
        self.i += 1
        out = {}
        self.ws()
        if self.i < len(self.s) and self.s[self.i] == '}':
            self.i += 1
            return out
        while True:
            self.ws()
            if self.i < len(self.s) and self.s[self.i] in ('"', "'"):
                key = self.quoted()
            else:
                start = self.i
                while self.i < len(self.s) and self.s[self.i] not in ':}':
                    self.i += 1
                key = self.s[start:self.i].strip()
            self.ws()
            if self.i >= len(self.s) or self.s[self.i] != ':':
                self.error('expected : in flow mapping')
            self.i += 1
            out[key] = self.value()
            self.ws()
            if self.i >= len(self.s):
                self.error('unterminated flow mapping')
            if self.s[self.i] == ',':
                self.i += 1
                continue
            if self.s[self.i] == '}':
                self.i += 1
                return out
            self.error('expected , or }')


def _plain_scalar(raw, line_no=0):
    if raw == '':
        return None
    if raw[0] in ('[', '{'):
        return _FlowParser(raw, line_no).parse()
    if raw[0] in ('"', "'"):
        return _FlowParser(raw, line_no).parse()
    low = raw.lower()
    if low in ('null', '~'):
        return None
    if low == 'true':
        return True
    if low == 'false':
        return False
    if _INT_RE.match(raw):
        return int(raw)
    if _FLOAT_RE.match(raw) and any(ch in raw for ch in '.eE'):
        return float(raw)
    return raw


class _Line:
    __slots__ = ('indent', 'content', 'no')

    def __init__(self, indent, content, no):
        self.indent = indent
        self.content = content
        self.no = no


def _tokenize(text):
    lines = []
    for no, raw in enumerate(text.splitlines(), 1):
        if '\t' in raw[:len(raw) - len(raw.lstrip(' \t'))]:
            raise YamlError(f'line {no}: tabs are not allowed for indentation')
        stripped = _strip_comment(raw)
        if not stripped.strip():
            continue
        if stripped.strip() in ('---', '...'):
            continue
        indent = len(stripped) - len(stripped.lstrip(' '))
        lines.append(_Line(indent, stripped.strip(), no))
    return lines


def _is_seq_line(content):
    return content == '-' or content.startswith('- ')


def _split_mapping(content, line_no):
    idx = _find_key_colon(content)
    if idx < 0:
        raise YamlError(f'line {line_no}: expected "key: value", got {content!r}')
    key = content[:idx].strip()
    if key and key[0] in ('"', "'"):
        key = _FlowParser(key, line_no).parse()
    val_str = content[idx + 1:].strip()
    return key, val_str


def _parse_mapping(lines, idx, indent, first=None):
    result = {}
    line_no = lines[idx].no if idx < len(lines) else 0

    def put(key, val_str, key_line_no):
        nonlocal idx
        if val_str == '':
            if idx < len(lines) and lines[idx].indent > indent:
                val, idx = _parse_block(lines, idx, lines[idx].indent)
            else:
                val = None
            result[key] = val
        elif val_str[0] in ('|', '>'):
            raise YamlError(f'line {key_line_no}: block scalars (| and >) are not supported')
        else:
            try:
                result[key] = _plain_scalar(val_str, key_line_no)
            except YamlError as exc:
                raise YamlError(f'line {key_line_no}: {exc}') from None

    if first is not None:
        key, val_str, key_line_no = first
        put(key, val_str, key_line_no)

    while idx < len(lines):
        ln = lines[idx]
        if ln.indent < indent:
            break
        if ln.indent > indent:
            raise YamlError(f'line {ln.no}: unexpected indentation (expected {indent} spaces)')
        if _is_seq_line(ln.content):
            break
        key, val_str = _split_mapping(ln.content, ln.no)
        idx += 1
        put(key, val_str, ln.no)
    return result, idx


def _parse_sequence(lines, idx, indent):
    out = []
    while idx < len(lines):
        ln = lines[idx]
        if ln.indent != indent or not _is_seq_line(ln.content):
            break
        rest = ln.content[1:].lstrip()
        idx += 1
        if rest == '':
            if idx < len(lines) and lines[idx].indent > indent:
                val, idx = _parse_block(lines, idx, lines[idx].indent)
            else:
                val = None
            out.append(val)
            continue
        if rest[0] in ('[', '{'):
            out.append(_plain_scalar(rest, ln.no))
            continue
        if _find_key_colon(rest) >= 0 and rest[0] not in ('"', "'"):
            key, val_str = _split_mapping(rest, ln.no)
            item_indent = indent + 2
            if idx < len(lines):
                if lines[idx].indent < item_indent:
                    item_indent = indent + 2
                elif lines[idx].indent > item_indent:
                    # continuation mapping is indented deeper than the dash + 2
                    item_indent = lines[idx].indent
                elif _is_seq_line(lines[idx].content):
                    pass
            item, idx = _parse_mapping(lines, idx, item_indent, first=(key, val_str, ln.no))
            out.append(item)
            continue
        out.append(_plain_scalar(rest, ln.no))
    return out, idx


def _parse_block(lines, idx, indent):
    ln = lines[idx]
    if _is_seq_line(ln.content):
        return _parse_sequence(lines, idx, indent)
    if _find_key_colon(ln.content) >= 0:
        return _parse_mapping(lines, idx, indent)
    idx += 1
    return _plain_scalar(ln.content, ln.no), idx


def loads(text):
    lines = _tokenize(text)
    if not lines:
        return None
    value, idx = _parse_block(lines, 0, lines[0].indent)
    if idx != len(lines):
        ln = lines[idx]
        raise YamlError(f'line {ln.no}: could not parse {ln.content!r}')
    return value


def load_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return loads(f.read())
