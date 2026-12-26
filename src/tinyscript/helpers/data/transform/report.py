"""Report data transformation functions.

"""
from collections.abc import Iterable
from datetime import date, datetime, time
from decimal import Decimal
from functools import lru_cache
from html import escape as html_escape
from json import loads
from numbers import Number
from random import randint

from ....preimports import inspect, re

lazy_load_module("xmltodict")


__all__ = __features__ = ["dict2html", "dict2toml", "dict2xml", "json2html", "json2toml", "json2xml", "report2objects",
                          "xml2dict", "xml2json"]


def dict2html(json="", table_attributes='border="1"', clubbing=True, encode=False, escape=True):
    """ Convert a dictionary, a list or a JSON string to HTML tables and lists.
    
    :param json:             data to be converted
    :param table_attributes: attributes of the HTML tables
    :param clubbing:         convert a list of dictionaries having the same keys to a single table with a header
    :param encode:           return ASCII bytes, with the other characters as XML references
    :param escape:           escape HTML special characters
    """
    def _convert(node):
        if isinstance(node, str):
            return html_escape(node) if escape else str(node)
        if hasattr(node, "items"):
            rows = "</tr><tr>".join(f"<th>{_convert(k)}</th><td>{_convert(v)}</td>" for k, v in node.items())
            return f"<table {table_attributes}><tr>{rows}</tr></table>" if node else ""
        if hasattr(node, "__iter__") and hasattr(node, "__getitem__"):
            return _convert_list(node) if node else ""
        return str(node)
    
    def _convert_list(nodes):
        if clubbing and all(hasattr(n, "keys") for n in nodes):
            headers = list(nodes[0].keys())
            if all(len(n) == len(headers) and all(h in n for h in headers) for n in nodes):
                head = "</th><th>".join(map(_convert, headers))
                body = "".join("<tr><td>" + "</td><td>".join(_convert(n[h]) for h in headers) + "</td></tr>" \
                               for n in nodes)
                return f"<table {table_attributes}><thead><tr><th>{head}</th></tr></thead><tbody>{body}</tbody></table>"
        return "<ul><li>" + "</li><li>".join(map(_convert, nodes)) + "</li></ul>"
    
    if isinstance(json, str) and json:
        try:
            json = loads(json)
        except ValueError as e:
            # malformed JSON object ; any other string is considered as simple text
            if "Expecting property name" in str(e):
                raise
    html = _convert(json or {})
    return html.encode("ascii", "xmlcharrefreplace") if encode else html
json2html = dict2html


# adapted from the encoder of toml (https://github.com/uiri/toml), MIT License ; see NOTICE
def dict2toml(obj):
    """ Convert a dictionary to TOML. As TOML has no null value, the keys whose value is None are left out.
    
    :param obj: dictionary to be converted
    """
    def _check(node, parents=()):
        if isinstance(node, (dict, list, tuple)):
            if id(node) in parents:
                raise ValueError("Circular reference detected")
            for n in (node.values() if isinstance(node, dict) else node):
                _check(n, parents + (id(node), ))
    
    def _string(value):
        # repr escapes the same characters as TOML, except double quotes and its "\\x.." notation
        return '"' + "".join('\\"' if c == '"' else re.sub(r"^\\x", r"\\u00", repr(c)[1:-1]) for c in value) + '"'
    
    _key = lambda k: k if re.match(r"^[A-Za-z0-9_-]+\Z", k) else _string(k)
    
    def _value(value):
        if isinstance(value, str):
            return _string(value)
        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, int):
            return str(int(value))
        if isinstance(value, (float, Decimal)):
            return format(value).replace("e+0", "e+").replace("e-0", "e-")
        if isinstance(value, datetime):
            return value.isoformat().replace("+00:00", "Z")
        if isinstance(value, time):
            return value.replace(tzinfo=None).isoformat()  # TOML only has local times
        if isinstance(value, date):
            return value.isoformat()
        if isinstance(value, dict):
            items = ", ".join(f"{_key(str(k))} = {_value(v)}" for k, v in value.items() if v is not None)
            return f"{{ {items} }}" if items else "{}"
        if hasattr(value, "__iter__"):
            return "[" + "".join(f" {_value(v)}," for v in value) + "]"
        return _string(repr(value))
    
    def _table(table, name=""):
        """ Get the text of the values and arrays of tables, then the sub-tables that remain to be converted. """
        values, arrays, tables = "", "", {}
        for k, v in table.items():
            key = _key(str(k))
            path = f"{name}.{key}" if name else key
            if isinstance(v, dict):
                tables[path] = v
            elif isinstance(v, list) and v and all(isinstance(i, dict) for i in v):
                for item in v:
                    text, subtables = _table(item, path)
                    end = "\n"
                    if text.startswith("["):
                        text, end = "", end + text
                    while subtables:
                        following = {}
                        for p, t in subtables.items():
                            subtext, others = _table(t, p)
                            if subtext or not others:
                                end += f"[{p}]\n{subtext}"
                            following.update(others)
                        subtables = following
                    arrays += f"[[{path}]]\n{text}{end}"
            elif v is not None:
                values += f"{key} = {_value(v)}\n"
        return values + arrays, tables
    
    _check(obj)
    toml, tables = _table(obj)
    while tables:
        following = {}
        for path, table in tables.items():
            text, subtables = _table(table, path)
            if text or not subtables:
                toml += "\n" if toml and not toml.endswith("\n\n") else ""
                toml += f"[{path}]\n{text}"
            following.update(subtables)
        tables = following
    return toml
json2toml = dict2toml


@lru_cache(maxsize=1024)
def _is_xml_name(name):
    """ Check if the given string can be used as the name of an XML element. """
    from xml.dom.minidom import parseString
    try:
        parseString(f"<{name}>foo</{name}>")
        return True
    except Exception:
        return False


def _xml_escape(value):
    """ Escape XML special characters. """
    return html_escape(str(value)).replace("&#x27;", "&apos;")


def _xml_name(key):
    """ Get a valid element name from a dictionary key, with the related attributes if the key cannot be used. """
    key = _xml_escape(key)
    if _is_xml_name(key):
        return key, {}
    if key.isdigit():
        return f"n{key}", {}
    try:
        return f"n{float(key)}", {}
    except ValueError:
        pass
    if _is_xml_name(key.replace(" ", "_")):
        return key.replace(" ", "_"), {}
    return "key", {'name': key}


def dict2xml(obj, root=True, custom_root="root", xml_declaration=True, ids=False, attr_type=True,
             item_func=lambda parent: "item", cdata=False, include_encoding=True, encoding="UTF-8", return_bytes=True):
    """ Convert a dictionary, a list or a simple value to XML.
    
    :param obj:              data to be converted
    :param root:             whether the output is wrapped in a root element
    :param custom_root:      name of the root element
    :param xml_declaration:  start with the XML declaration (only with a root element)
    :param ids:              add a unique identifier to the elements
    :param attr_type:        add the data type of the elements as an attribute
    :param item_func:        function giving the name of the items of a list from the name of its parent
    :param cdata:            wrap values in CDATA sections
    :param include_encoding: mention the encoding in the XML declaration
    :param encoding:         encoding to be mentioned
    :param return_bytes:     return UTF-8 bytes instead of a string
    """
    used = set()
    
    def _id(name):
        while (i := f"{name}_{randint(100000, 999999999)}") in used:
            pass
        used.add(i)
        return i
    
    def _type(value):
        if value is None:
            return "null"
        for t in [bool, str, int, float]:
            if type(value) is t:
                return t.__name__
        return "number" if isinstance(value, Number) else "dict" if isinstance(value, dict) else "list"
    
    def _element(name, value, parent, attrs):
        if hasattr(value, "isoformat"):  # date, datetime, time
            value = value.isoformat()
        if value is None:
            content = ""
        elif isinstance(value, bool):
            content = str(value).lower()
        elif isinstance(value, (str, Number)):
            content = "<![CDATA[" + str(value).replace("]]>", "]]]]><![CDATA[>") + "]]>" if cdata else \
                      _xml_escape(value)
        else:
            content = _children(value, parent)
        if attr_type:
            attrs['type'] = _type(value)
        return f"<{name}" + "".join(f' {k}="{v}"' for k, v in attrs.items()) + f">{content}</{name}>"
    
    def _children(value, parent):
        r = ""
        if isinstance(value, dict):
            for k, v in value.items():
                name, attrs = _xml_name(k)
                if ids:
                    attrs = {'id': _id(parent), **attrs}
                r += _element(name, v, name, attrs)
        elif isinstance(value, Iterable):
            name, list_id = item_func(parent), _id(parent) if ids else None
            for i, v in enumerate(value):
                # the parent of nested items is the item itself, unless this is a dictionary
                attrs = {'id': f"{list_id}_{i+1}"} if ids else {}
                r += _element(name, v, parent if isinstance(v, dict) else name, attrs)
        else:
            raise TypeError(f"Unsupported data type: {value} ({type(value).__name__})")
        return r
    
    parent = custom_root if root else ""
    if obj is None or isinstance(obj, (str, Number)) or hasattr(obj, "isoformat"):
        xml = _element(item_func(parent), obj, parent, {})
    else:
        xml = _children(obj, parent)
    if root:
        xml = f"<{custom_root}>{xml}</{custom_root}>"
        if xml_declaration:
            xml = '<?xml version="1.0"' + (f' encoding="{encoding}"' if include_encoding else "") + f" ?>{xml}"
    return xml.encode("utf-8") if return_bytes else xml
json2xml = dict2xml


xml2json = xml2dict = lazy_object(lambda: xmltodict.parse)


def report2objects(text, header_sep=None, footer_sep=None):
    """ Convert a raw text report (i.e. WPScan-like) to Tinyscript report objects. """
    glob = inspect.currentframe().f_back.f_globals
    o = glob.get('Report', list)()
    if header_sep:
        parts = re.split("[" + re.escape(header_sep) + "]{10,}", text)
        if len(parts) > 1:
            header = parts.pop(0).strip()
            while len(parts) > 0 and header == "":
                header = parts.pop(0).strip()
            if header != "":
                Header = glob.get('Header', None)
                o.append(("Header", header) if Header is None else Header(header))
                text = parts[0]
    if footer_sep:
        parts = re.split("[" + re.escape(footer_sep) + "]{10,}", text)
        if len(parts) > 1:
            footer = parts.pop().strip()
            while len(parts) > 0 and footer == "":
                footer = parts.pop().strip()
            if footer != "":
                Footer = glob.get('Footer', None)
                o.append(("Footer", footer) if Footer is None else Footer(footer))
                text = parts[0]
    blocks = list(re.split(r"(?:\r?\n){2,}", text))
    for i, block in enumerate(blocks):
        block = block.strip()
        lines = re.split(r"\r?\n", block)
        if len(lines) == 1:
            if re.match(r"\[.\]\s", block):
                Subsection = glob.get('Subsection', None)
                o.append(("Subsection", block[4:]) if Subsection is None else Subsection(block[4:]))
            else:
                Section = glob.get('Section', None)
                o.append(("Section", block) if Section is None else Section(block))
        else:
            Text = glob.get('Text', None)
            o.append(("Text", block) if Text is None else Text(block))
    return o

