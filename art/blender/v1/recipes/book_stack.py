"""Example standalone object. Coordinates in metres relative to the supporting surface."""
def books(x=0, y=0, z=0):
    for i, cover in enumerate([jade, clay, dark]):
        w = .28 - .018*i
        h = z + .04*i
        box(x,y,h+.003,w,.19,.006,cover)
        box(x,y,h+.02,w-.012,.182,.028,ivory)
        box(x,y,h+.037,w,.19,.006,cover)
        box(x-w/2+.004,y,h+.02,.008,.19,.04,cover)


builders["book_stack"] = books
