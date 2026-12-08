"""One unit of work for rebuild.py."""
from dataclasses import dataclass, field


@dataclass
class Step:
    id: str                    # "part:RV-306", "asm:RV-100", "export:RV-306", "fea:bracket", ...
    kind: str                  # "sw" (needs a SolidWorks session) or "py" (subprocess)
    action: tuple              # ("table", module, table_name, key) | ("script", script_file, args_tuple)
    outputs: list = field(default_factory=list)   # paths relative to ROOT (globs allowed)
    deps: list = field(default_factory=list)      # declared upstream step ids
    tags: set = field(default_factory=set)        # "dock", "robot", "fea", "media", "docs", "checks"
    touches: list = field(default_factory=list)   # other steps' files this step re-saves (set_masses -> parts)
