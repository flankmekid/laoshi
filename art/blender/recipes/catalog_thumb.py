"""Catalogue thumbnail for an experimental item: --set item=bonsai. Same angle and light as thumb.py."""
from extra import catalog


def catalog_thumbnail():
    section("item")
    item = choices["item"]
    if item == "curtain":
        with place(0, .05, 1.9):
            catalog.curtain()
        return
    build, category, _ = catalog.ITEMS[item]
    with place(0, 0, 1 if category == "scroll" else 0):
        build()


builders["catalog_thumb"] = catalog_thumbnail
