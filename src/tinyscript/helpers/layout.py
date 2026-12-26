"""CLI layout objects.

"""
import textwrap
from unicodedata import east_asian_width

from .termsize import get_terminal_size
from .text import ansi_seq_strip


__all__ = __features__ = ["BorderlessTable", "NameDescription"]


def _cell_lines(cell):
    """ Split the content of a cell into lines. """
    cell = str(cell)
    return (cell.splitlines() or [""]) + ([""] if cell.endswith("\n") else [])


def _visible_width(text):
    """ Width of a text once displayed, that is, without ANSI sequences and with wide characters using 2 columns. """
    return sum(2 if east_asian_width(c) in "FW" else 1 for c in ansi_seq_strip(text))


class _NoBorder:
    """ Table with no border ; cells are left-aligned, padded with 1 space on each side and can be multi-line. """
    def __init__(self, table_data):
        self.table_data = table_data
    
    def __str__(self):
        t = self.table
        return "\n" + t + "\n" if len(t) > 0 else ""
    
    def column_max_width(self, column_number):
        """ Maximum width a column can have so that the table fits in the terminal. """
        widths = self.column_widths
        return get_terminal_size()[0] - (sum(widths) - widths[column_number]) - 2 * len(widths)
    
    @property
    def column_widths(self):
        """ Width of each column, without padding. """
        widths = [0] * max(map(len, self.table_data), default=0)
        for row in self.table_data:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], *map(_visible_width, _cell_lines(cell)))
        return widths
    
    @property
    def table(self):
        """ Text of the table. """
        widths, lines = self.column_widths, []
        for row in self.table_data:
            cells = [_cell_lines(cell) for cell in row] + [[""]] * (len(widths) - len(row))
            for n in range(max(map(len, cells), default=0)):
                line = ""
                for cell, width in zip(cells, widths):
                    text = cell[n] if n < len(cell) else ""
                    line += " " + text + " " * (width - _visible_width(text) + 1)
                lines.append(line)
        return "\n".join(lines)


class BorderlessTable(_NoBorder):
    """ Custom table with no border. """
    def __init__(self, data, title=None, title_ul_char="=", header_ul_char="-", header=True, indent=3):
        if len(data) == 0:
            raise ValueError("Invalid data ; should be a non-empty")
        self.data = data
        if data is None or not isinstance(data, list) or not all(isinstance(r, list) for r in data):
            raise ValueError("Invalid data ; should be a non-empty list of lists")
        if header:
            # add a row with underlining for the header row
            data.insert(1, [len(_) * header_ul_char for _ in data[0]])
        if len(data) < 2:
            raise ValueError("Invalid data ; should be a non-empty")
        # now insert an indentation column
        if (indent or 0) > 0:
            for row in data:
                row.insert(0, max(0, indent - 3) * " ")
        # then initialize the table
        super().__init__(data)
        # wrap the text for every column that has a width above the average
        n_cols, sum_w, c_widths = len(self.column_widths), sum(self.column_widths), []
        try:
            width, _ = get_terminal_size()
        except TypeError:
            width = 80
        width -= n_cols * 2  # take cell padding into account
        max_w = round(float(width) / n_cols)
        rem = width - sum(w for w in self.column_widths if w <= max_w)
        c_widths = [w if w <= max_w else max(round(float(w) * width / sum_w), max_w) for w in self.column_widths]
        if sum(c_widths) >= width:
            c_widths[c_widths.index(max(c_widths))] -= sum(c_widths) - width
        for row in self.table_data:
            for i, v in enumerate(row):
                if len(str(v)) > 0:
                    row[i] = "\n".join(textwrap.wrap(str(v), max(1, c_widths[i])))
        # configure the title
        self.title_ = title  # define another title to format it differently
        self.title_ul_char = title_ul_char
    
    def __str__(self):
        return self.table
    
    @property
    def table(self):
        t = self.title_
        s = ("\n{}\n{}\n".format(t, len(t) * self.title_ul_char) if t is not None else "") + "\n{}\n"
        return s.format(super().table)


class NameDescription(_NoBorder):
    """ Row for displaying a name-description pair, with details if given. """
    indent = 4
    
    def __init__(self, name, descr, details=None, nwidth=16):
        # compute the name column with to a defined width
        n = "{n: <{w}}".format(n=name, w=nwidth)
        # then initialize the table, adding an empty column for indentation
        super().__init__([[" " * max(0, self.indent - 3), n, ""]])
        # now wrap the text of the last column
        max_w = max(1, self.column_max_width(-1))
        self.table_data[0][2] = "\n".join(textwrap.wrap(descr, max_w))
        self._details = details
    
    def __str__(self):
        s = super().__str__()
        if self._details:
            s += str(NameDescription(" ", self._details, nwidth=self.indent-2))
        return s
