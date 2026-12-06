"""Pseudo-shell helper, wrapping a remote command execution (e.g. a Web shell) into an interactive shell.

"""
from signal import default_int_handler, getsignal, signal, SIGINT

from .common import ensure_str


__all__ = __features__ = ["PseudoShell"]


class PseudoShell:
    """ Interactive shell-like loop that delegates the execution of commands to user-defined functions, e.g. for
         interacting with a Web shell as if it were a local shell.

    Local commands can be added by subclassing and defining do_[name](self, args) methods ; a method returning True
     stops the shell. Like in a real shell, Ctrl+C cancels the current line or command instead of stopping the script.

    :param input_func:    function sending a command to the target ; it returns the output of the command (str or
                           bytes), or None if the output is retrieved separately with output_func
    :param output_func:   function retrieving the output of the last command, called after input_func (e.g. for a
                           Web shell whose output is fetched with a second request)
    :param prompt:        prompt string, or function returning it (e.g. for showing the remote working directory)
    :param banner:        message displayed when the shell starts
    :param exitmsg:       message displayed when the shell stops
    :param history:       path to the file where the command history is kept (only with the default read function)
    :param exit_commands: commands that stop the shell (Ctrl+D also stops it)
    :param read:          function reading a line from the user, taking the prompt as argument (defaults to input)
    :param write:         function displaying a text to the user (defaults to print)
    """
    def __init__(self, input_func, output_func=None, prompt="$ ", banner=None, exitmsg=None, history=None,
                 exit_commands=("exit", "quit"), read=None, write=None):
        if not callable(input_func):
            raise ValueError("input_func must be callable")
        if output_func is not None and not callable(output_func):
            raise ValueError("output_func must be callable")
        self.input_func, self.output_func = input_func, output_func
        self.prompt, self.banner, self.exitmsg, self.history = prompt, banner, exitmsg, history
        self.exit_commands = tuple(exit_commands)
        self.read, self.write = read or input, write or print

    @property
    def local_commands(self):
        """ Names of the commands handled locally, without being sent to the target. """
        return sorted(set(self.exit_commands) | {n[3:] for n in dir(self) if n.startswith("do_") and n != "do_"})

    def error(self, exc):
        """ Display an exception raised while executing a command, without stopping the shell. """
        self.write(f"{exc.__class__.__name__}: {exc}" if str(exc) else exc.__class__.__name__)

    def execute(self, command):
        """ Send a command to the target and return its output as a string (or None if there is no output). """
        out = self.input_func(command)
        if self.output_func is not None:
            out = self.output_func()
        return None if out is None else ensure_str(out)

    def onecmd(self, line):
        """ Handle a single line of input, displaying the output if any ; returns True if the shell must stop. """
        line = line.strip()
        if line == "":
            return False
        name, _, args = line.partition(" ")
        if name in self.exit_commands:
            return True
        if name in self.local_commands:
            return bool(getattr(self, f"do_{name}")(args.strip()))
        try:
            out = self.execute(line)
        except KeyboardInterrupt:
            self.write("")
            return False
        except Exception as e:
            self.error(e)
            return False
        if out is not None and (out := out.rstrip("\r\n")) != "":
            self.write(out)
        return False

    def run(self):
        """ Run the shell until an exit command or Ctrl+D is entered. """
        rl, sigint = self.__readline_setup(), self.__sigint_setup()
        if self.banner is not None:
            self.write(self.banner)
        try:
            while True:
                try:
                    line = self.read(self.prompt() if callable(self.prompt) else self.prompt)
                except KeyboardInterrupt:
                    self.write("")
                    continue
                except EOFError:
                    self.write("")
                    break
                if self.onecmd(line):
                    break
        finally:
            self.__readline_teardown(rl)
            if sigint is not None:
                signal(SIGINT, sigint)
        if self.exitmsg is not None:
            self.write(self.exitmsg)
    cmdloop = run

    @staticmethod
    def __sigint_setup():
        """ Make Ctrl+C raise KeyboardInterrupt (instead of e.g. Tinyscript's handler exiting the script) ; this is only
             possible in the main thread. """
        try:
            handler = getsignal(SIGINT)
            signal(SIGINT, default_int_handler)
            return handler
        except ValueError:  # pragma: no cover
            return
    
    def __readline_setup(self):
        """ Enable the history and the completion of local commands when reading with the built-in input function. """
        if self.read is not input:
            return
        try:
            import readline
        except ImportError:  # pragma: no cover
            return
        state = (readline.get_completer(), readline.get_completer_delims())
        cmds = self.local_commands

        def _complete(text, i):
            if readline.get_line_buffer()[:readline.get_begidx()].strip() != "":
                return
            matches = [c + " " for c in cmds if c.startswith(text)]
            return matches[i] if i < len(matches) else None

        readline.set_completer(_complete)
        readline.set_completer_delims(" \t\n")
        readline.parse_and_bind("tab: complete")
        if self.history is not None:
            readline.clear_history()
            try:
                readline.read_history_file(str(self.history))
            except OSError:
                pass
            readline.set_history_length(1000)
        return readline, state

    def __readline_teardown(self, rl):
        if rl is None:
            return
        readline, (completer, delims) = rl
        if self.history is not None:
            try:
                readline.write_history_file(str(self.history))
            except OSError:
                pass
        readline.set_completer(completer)
        readline.set_completer_delims(delims)
