"""Keyboard listener, reading the keys from the terminal.

"""
import atexit
import os
import sys
import threading


__all__ = __features__ = ["KeyListener"]


# escape sequences sent by terminals, without the leading "ESC [" or "ESC O"
SEQUENCES = {
    'A': "up", 'B': "down", 'C': "right", 'D': "left", 'F': "end", 'H': "home", 'P': "f1", 'Q': "f2", 'R': "f3",
    'S': "f4", '1~': "home", '2~': "insert", '3~': "delete", '4~': "end", '5~': "page_up", '6~': "page_down",
    '11~': "f1", '12~': "f2", '13~': "f3", '14~': "f4", '15~': "f5", '17~': "f6", '18~': "f7", '19~': "f8",
    '20~': "f9", '21~': "f10", '23~': "f11", '24~': "f12",
}
CONTROLS = {'\t': "tab", '\n': "enter", '\r': "enter", '\x08': "backspace", '\x1b': "esc", ' ': "space",
            '\x7f': "backspace"}
# second code given by msvcrt.getwch for special keys
WINDOWS_KEYS = {
    'H': "up", 'P': "down", 'K': "left", 'M': "right", 'G': "home", 'O': "end", 'R': "insert", 'S': "delete",
    'I': "page_up", 'Q': "page_down", ';': "f1", '<': "f2", '=': "f3", '>': "f4", '?': "f5", '@': "f6", 'A': "f7",
    'B': "f8", 'C': "f9", 'D': "f10", '\x85': "f11", '\x86': "f12",
}


def _key_name(char):
    """ Get the name of a key from its character, e.g. 'a', 'enter' or 'ctrl+e'. """
    return CONTROLS.get(char) or (f"ctrl+{chr(ord(char) + 96)}" if 0 < ord(char) < 27 else char)


def _parse_keys(text):
    """ Yield the names of the keys from the text sent by a terminal ; unknown escape sequences are ignored. """
    i = 0
    while i < len(text):
        if text[i] == "\x1b" and text[i+1:i+2] in ["[", "O"] and len(text) > i + 2:
            j = i + 2
            # a sequence ends with a letter or a tilde
            while j < len(text) - 1 and not "@" <= text[j] <= "~":
                j += 1
            if name := SEQUENCES.get(text[i+2:j+1]):
                yield name
            i = j + 1
        else:
            yield _key_name(text[i])
            i += 1


class KeyListener:
    """ Listen to the keys typed in the terminal, in a background thread. Nothing is done if there is no terminal, e.g.
         when the input is redirected.
    
    :param on_press: function called for each key with its name: the character itself, a special key (e.g. 'enter',
                      'esc', 'space', 'up', 'f1') or a combination with Ctrl (e.g. 'ctrl+e')
    :param stream:   terminal to be read (default: sys.stdin)
    
    While listening, typed keys are not displayed. Use the listener as a context manager or call pause() and resume()
     around code that reads the terminal by itself, e.g. with input().
    """
    def __init__(self, on_press, stream=None):
        self.on_press = on_press
        self._stream = stream
        self._lock = threading.RLock()  # held while reading the terminal or changing its mode
        self._pauses, self._mode, self._thread, self._stopped = 0, None, None, threading.Event()
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, *args):
        self.stop()
    
    def _foreground(self):
        """ Check that the process can use the terminal ; if in the background, this would suspend it. """
        try:
            return os.tcgetpgrp(self._fd) == os.getpgrp()
        except (AttributeError, OSError):  # Windows or not the controlling terminal
            return True
    
    def _set_mode(self, listen):
        """ Make the terminal give the keys without waiting for Enter nor displaying them, or restore its mode. """
        if sys.platform == "win32":
            return
        import termios
        try:
            if listen and self._mode is None and self._foreground():
                self._mode = termios.tcgetattr(self._fd)
                mode = termios.tcgetattr(self._fd)
                mode[3] &= ~(termios.ICANON | termios.ECHO)  # signals (e.g. Ctrl+C) are still handled by the terminal
                termios.tcsetattr(self._fd, termios.TCSANOW, mode)
            elif not listen and self._mode is not None:
                mode, self._mode = self._mode, None
                if self._foreground():
                    termios.tcsetattr(self._fd, termios.TCSANOW, mode)
        except termios.error:  # e.g. the terminal was closed
            pass
    
    def _read(self):
        """ Get the names of the pressed keys, waiting at most 50 milliseconds. """
        if sys.platform == "win32":
            from msvcrt import getwch, kbhit
            keys = []
            while kbhit():
                char = getwch()
                keys.append(WINDOWS_KEYS.get(getwch()) if char in "\0\xe0" else _key_name(char))
            return [k for k in keys if k]
        from select import select
        if self._mode is None or not self._foreground() or not select([self._fd], [], [], .05)[0]:
            return []
        data = os.read(self._fd, 1024)
        if not data:
            raise EOFError
        return list(_parse_keys(self._decoder.decode(data)))
    
    def _run(self):
        try:
            while not self._stopped.is_set():
                with self._lock:
                    try:
                        keys = [] if self._pauses else self._read()
                    except (EOFError, OSError, ValueError):  # the terminal was closed
                        return
                for key in keys:
                    if self._stopped.is_set():
                        break
                    self.on_press(key)
                if not keys:
                    self._stopped.wait(.01)
        finally:
            with self._lock:
                self._set_mode(False)
    
    def pause(self):
        """ Stop reading the terminal and restore its mode, until resume() is called as many times as pause(). """
        with self._lock:
            self._pauses += 1
            if self.running:
                self._set_mode(False)
    
    def resume(self):
        """ Read the terminal again. """
        with self._lock:
            self._pauses = max(0, self._pauses - 1)
            if self._pauses == 0 and self.running:
                self._set_mode(True)
    
    def start(self):
        """ Start listening.
        
        :return: whether the listener is started, that is, whether there is a terminal
        """
        if self.running:
            return True
        self._input = self._stream or sys.stdin
        try:
            if not self._input.isatty():
                return False
            self._fd = self._input.fileno()
        except (AttributeError, OSError, ValueError):  # no input, closed or replaced by an object that is not a file
            return False
        from codecs import getincrementaldecoder
        self._decoder = getincrementaldecoder("utf-8")("ignore")
        self._stopped.clear()
        with self._lock:
            if not self._pauses:
                self._set_mode(True)
        self._thread = threading.Thread(target=self._run, name="KeyListener", daemon=True)
        self._thread.start()
        atexit.register(self.stop)  # do not leave the terminal in a bad state
        return True
    
    def stop(self):
        """ Stop listening and restore the mode of the terminal. """
        self._stopped.set()
        atexit.unregister(self.stop)
        thread, self._thread = self._thread, None
        if thread and thread is not threading.current_thread():
            thread.join(1)
        if thread:
            with self._lock:
                self._set_mode(False)
    
    @property
    def running(self):
        """ Whether the listener is started (possibly paused). """
        return self._thread is not None and self._thread.is_alive()
