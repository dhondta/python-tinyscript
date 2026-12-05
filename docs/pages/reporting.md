# Report Generation

Tinyscript models a report as a list of elements (titles, paragraphs, tables, lists, code blocks, images, ...) that can be rendered to many formats from the same object.

The report classes live in `tinyscript.report`. They are not part of the star import, because they rely on [WeasyPrint](https://weasyprint.org/), which is slow to import:

```python
from tinyscript.report import *
```

When a tool uses `initialize(report_func=...)`, Tinyscript imports them into the tool's global scope (see [easy reporting](utility.md#easy-reporting)).

-----

## `Report` Class

`Report` is a subclass of `list` that holds report elements and names them, so that they can be told apart in some output formats.

```python
from tinyscript.report import *

r = Report(Title("My report"), filename="my-report")
r.append(Text("test"))
r.append(List("item1", "item2", name="mylist"))
print(r.md())
```

Its constructor takes the elements as positional arguments and the following options:

**Option** | **Default** | **Description**
--- | --- | ---
`filename` | `"report"` | base name of the output file (the extension is added by the output method)
`title` | `None` | report title
`theme` | `"default"` | PDF stylesheet theme, among the CSS files shipped in `tinyscript/report/` (see the `themes` property)
`css` | the theme's CSS file | path to a custom PDF stylesheet; a `ValueError` is raised if it does not exist
`size` | `"a4 portrait"` | PDF page size (CSS `@page` syntax)
`margins` | `"10.0mm 20.0mm 20.0mm 20.0mm"` | PDF page margins (CSS syntax)

!!! note "Free text"

    Plain strings can be used as elements: they are turned into `Text` elements.

Like a `list`, it supports:

- `append(*elements)`: unlike `list.append`, it takes several elements at once;
- `prepend(*elements)`: inserts elements at the beginning;
- `insert(index, element)`;
- `extend(list_of_elements)`;
- `copy()` and `clear()`;
- `count(element_class)`: counts the elements of a class, given its name in lowercase (e.g. `r.count("text")`); `counts()` returns all counts;
- `index(name)`: returns the position of an element given its name.

!!! note "Header and footer"

    The `Header` and `Footer` elements can be added only once. Any additional instance is ignored.

-----

## Report elements

**Class** | **HTML tag** | **Description**
--- | --- | ---
`Title(title, tag="h1")` | `h1` | big bold title line
`Section(title, tag="h2")` | `h2` | section title
`Subsection(title, tag="h3")` | `h3` | subsection title
`Subsubsection(title, tag="h4")` | `h4` | sub-subsection title
`Subsubsubsection(title, tag="h5")` | `h5` | sub-sub-subsection title
`Text(content, tag="p")` | `p` | text paragraph, or any other tag given with `tag`
`Blockquote(content)` | `blockquote` | quoted text block
`Code(code, language=None, hl_lines=None, line_numbers=False)` | `pre` | code block, with optional syntax highlighting, highlighted lines and line numbers
`List(*items, ordered=False)` | `ul`, `ol` | list of items (a single list argument is accepted as well)
`Table(data, column_headers="indices", row_headers=None, column_footers=None, title=None, flt_fmt="%.2g")` | `table` | table built from a list of rows; `"indices"` generates numeric headers, `None` disables them; floats are formatted with `flt_fmt`
`Data(data)` | | dictionary of data; its HTML is generated with [`json2html`](https://pypi.org/project/json2html/)
`Image(source, title=None, alt=None, width=None, height=None)` | `img` | image reference
`Rule()` | `hr` | horizontal rule
`Header(left="", center="", right="")` | | text displayed at the top of every PDF page, in three parts
`Footer(left="", center="", right="")` | | text displayed at the bottom of every PDF page, in three parts; `center` defaults to the page numbering (`page/pages`)

!!! note "Styling"

    All elements accept the following styling keyword arguments, used in the HTML and PDF outputs:

    - `size`: font size, in pixels;
    - `color`: font color;
    - `style`: font style (`normal`, `italic`, ...).

    Some elements have their own defaults (e.g. `Code` is grey with size 10, `Header` and `Footer` use size 9).

!!! note "Element naming"

    Each element gets a name, used as its key in the JSON, YAML and XML outputs. By default, it is the class name in lowercase. When a report holds several elements of the same class, they are numbered by order of insertion: a report with 2 `Text` elements and 1 `List` names them `text-1`, `text-2` and `list`.

    The name can be set explicitly with the `name` keyword argument. Elements of the same class without an explicit name are still numbered: in a report with `Text("...", name="intro")` and `Text("...")`, the second one is named `text-2`.

```pycon
>>> from tinyscript.report import *
>>> r = Report(Title("T"), Text("a"), Text("b"), List("x", "y"), Table([[1, 2]], column_headers=["a", "b"]))
>>> [p.name for p in r]
['title', 'text-1', 'text-2', 'list', 'table']
```

-----

## Output formats

Each output format is a method of `Report`:

**Method** | **Output**
--- | ---
`csv()` | the data of the `List` and `Table` elements, as CSV blocks
`html(indent=4)` | an HTML document
`json(indent=2, orient="split", data_only=False)` | a dictionary `{name: data}` of all elements (or only `Data`, `List` and `Table` with `data_only=True`)
`md()` | Markdown
`pdf()` | a PDF file named after `filename`, rendered with WeasyPrint from the HTML output and the stylesheet
`rst()` | reStructuredText
`xml(indent=2, data_only=False)` | XML, with elements named like in the JSON output
`yaml(indent=2, orient="records", data_only=False)` | same data as `json`, meant for YAML

```pycon
>>> print(r.md())
# T

a

b

- x
- y

a | b
--- | ---
1 | 2
>>> r.json()
{'title': 'T', 'text-1': 'a', 'text-2': 'b', 'list': ('x', 'y'), 'table': {'columns': ['a', 'b'], 'data': [[1, 2]]}}
>>> print(r.csv())
x
y

a,b
1,2
```

!!! tip "Saving to a file"

    Every output method returns its result, except `pdf()`, which always writes a file. Passing `save_to_file=True` writes the result to `[filename].[format]` instead (e.g. `report.md`). If the file exists, a number is appended (`report-2.md`, ...).

    ```python
    r.md(save_to_file=True)
    r.json(save_to_file=True)
    ```

!!! note "Output indentation"

    For the HTML and XML formats, the indentation is set with `indent` (4 and 2 spaces by default). `indent=None` produces a single line.
