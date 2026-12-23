"""Bounded contexts of the bookstore.

Each module exposes its public interface in ``api.py``. Other modules and the
routes use only that file; ``domain.py`` and ``repository.py`` are internal.
The rules are checked in CI by import-linter (see ``.importlinter``).
"""
