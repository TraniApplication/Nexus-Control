class Context:
    """Objeto compartilhado entre as telas (injeção simples de dependências)."""
    settings = db = sampler = sensors = shortcuts = hotkeys = None
    toast = None          # callable(msg, kind="ok"|"erro"|"info")
    apply_theme = None    # callable()
    open_customize = None # callable()
