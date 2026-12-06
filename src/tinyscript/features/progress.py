"""Module for defining progress mode logic.

"""
lazy_load_module("tqdm")


__all__ = ["set_progress_items"]


def set_progress_items(glob):
    """ This function prepares the progress items for inclusion in main script's global scope.
    
    :param glob: main script's global scope dictionary reference
    """
    a = glob['args']
    enabled = getattr(a, a._collisions.get("progress") or "progress", False)
    # Progress manager, for providing an interface to tqdm progress bar class
    class __ProgressManager:
        """ Simple progress bar manager, relying on tqdm module. """
        def __init__(self):
            c = a._collisions
            self._tqdm = None
        
        def __getattr__(self, name):
            if enabled:
                try:
                    return self.__getattribute__(name)
                except AttributeError:
                    pass
                if hasattr(tqdm.tqdm, name) and self._tqdm is not None:
                    return getattr(self._tqdm, name)
                raise AttributeError("ProgressManager instance has no attribute '{}'".format(name))
            # without the progress mode, the methods of the progress bar (e.g. update) do nothing
            return lambda *a, **kw: None
        
        def range(self, *args, **kwargs):
            """ Dummy alias to trange ; without the progress mode, this is a simple range. """
            if enabled:
                self._tqdm = tqdm.trange(*args, **kwargs)
                return self._tqdm
            return range(*args)
        
        def start(self, *args, **kwargs):
            """ Start a progress bar over an iterable ; without the progress mode, return the iterable itself. """
            if enabled:
                self.stop()
                self._tqdm = tqdm.tqdm(*args, **kwargs)
                return self._tqdm
            return args[0] if len(args) > 0 else kwargs.get('iterable')
        
        def stop(self):
            """ Closing method. """
            if enabled:
                if self._tqdm is not None:
                    self._tqdm.close()
                self._tqdm = None
    glob['progress_manager'] = manager = __ProgressManager()
    # shortcut function to range-based progress bar
    def progressbar(*args, **kwargs):
        """ Range-based progress bar relying on tqdm. """
        try:
            iter(args[0])
            return manager.start(*args, **kwargs)
        except TypeError as te:
            return manager.range(*args, **kwargs)
    glob['progressbar'] = progressbar

