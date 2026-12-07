"""KDS - Knowledge Distillation System.

A configurable, reusable pipeline that distills structured knowledge
(entities, relations, graphs) from raw documents and bibliographic records.

Modules are intentionally dependency-light: the core runs on the Python
standard library. Optional backends (LLM extractors, networkx analytics)
are activated only when their extra dependencies are installed.
"""

__version__ = "1.0.0"
__all__ = ["models", "config", "pipeline", "cli"]
