"""Pins the package's wiring: it imports, and it imports nothing it must not."""

import importlib
import pkgutil

import contrai_stats


class TestWiring:
    def test_every_exported_name_resolves(self):
        # ``__all__`` is the package's whole public surface; a name listed
        # but not bound is an import error for somebody else.
        for name in contrai_stats.__all__:
            assert hasattr(contrai_stats, name), name

    def test_the_public_surface_is_listed(self):
        # The converse: a symbol re-exported but left off ``__all__`` is
        # invisible to ``from contrai_stats import *`` and to the API docs.
        public = {
            name
            for name in vars(contrai_stats)
            if not name.startswith("_")
            and getattr(
                getattr(contrai_stats, name), "__module__", ""
            ).startswith("contrai_stats")
        }
        assert public <= set(contrai_stats.__all__)

    def test_depends_on_neither_the_engine_nor_the_scraper(self):
        # The edge is core <- data <- stats, beside the engine and the
        # scraper, never on top of them: a report reads records, it does not
        # play or observe games. Walk every module and read its imports off
        # the module object rather than parsing source.
        forbidden = {"contrai_engine", "contrai_scraper", "contrai_analyzer"}
        for info in pkgutil.walk_packages(
            contrai_stats.__path__, prefix="contrai_stats."
        ):
            module = importlib.import_module(info.name)
            imported = {
                getattr(value, "__module__", "").split(".")[0]
                for value in vars(module).values()
            }
            imported |= {
                getattr(value, "__name__", "").split(".")[0]
                for value in vars(module).values()
            }
            assert not (imported & forbidden), f"{info.name} imports {imported & forbidden}"
