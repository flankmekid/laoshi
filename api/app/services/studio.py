"""What the studio can hold: where things go, what they cost and which chapters give them."""
from fastapi import HTTPException


def require(condition, detail="This choice is unavailable."):
    if not condition:
        raise HTTPException(422, detail)


STARTER = {"desk": "back_center", "bed": "left", "lamp": "desk_left", "books": "right", "seat": "desk_front"}
SLOTS = {
    "desk": ["back_center"], "bed": ["left"], "books": ["right"], "seat": ["desk_front"],
    "lamp": ["desk_left", "desk_right"], "tea": ["desk_right", "desk_left"], "decor": ["desk_right", "desk_left"],
    "rug": ["center"], "plant": ["floor_right", "floor_left"], "scroll": ["wall_back", "wall_left"],
    "curtain": ["window"], "renovation_trim": ["trim"],
}
# Each place holds one thing. The plain version of a place has the name of the place.
GOODS = {
    "desk": ("desk", 0), "desk_minimal": ("desk", 220), "desk_traditional": ("desk", 260),
    "seat": ("seat", 0), "chair_wooden": ("seat", 140), "chair_upholstered": ("seat", 160),
    "bed": ("bed", 0), "bed_cream": ("bed", 180), "bed_navy": ("bed", 180),
    "books": ("books", 0),
    "rug": ("rug", 150), "rug_woven": ("rug", 160), "rug_patterned": ("rug", 200),
    "plant": ("plant", 100), "pothos": ("plant", 110), "bamboo": ("plant", 120), "bonsai": ("plant", 160),
    "lamp": ("lamp", 0), "lamp_modern": ("lamp", 140), "lantern": ("lamp", 0),
    "tea": ("tea", 0), "photo_frame": ("decor", 0), "novels": ("decor", 0), "vase": ("decor", 90),
    "textbooks": ("decor", 60), "dictionaries": ("decor", 60),
    "scroll": ("scroll", 120), "calligraphy": ("scroll", 140),
    "curtain": ("curtain", 0), "renovation_trim": ("renovation_trim", 250),
}
# Gifts are never sold. Grandma's tea set comes from helping at her stall.
GIFTS = {"photo_frame": "a01", "curtain": "a02", "novels": "w04", "lantern": "w06", "tea": "visit"}


def owned(state):
    done = state.get("done", [])
    gifts = {item for item, chapter in GIFTS.items() if chapter in done}
    if "celadon" in state.get("keepsakes", []):
        gifts.add("tea")
    return gifts | set(state.get("owned", [])) | set(STARTER)


def put(state, item, slot=""):
    """Place an item. Whatever was in the way swaps sides or goes into storage."""
    place = GOODS[item][0]
    layout, styles = state["layout"], state.setdefault("styles", {})
    require(not slot or slot in SLOTS[place])
    if not slot:
        taken = {s for p, s in layout.items() if p != place}
        free = [s for s in SLOTS[place] if s not in taken]
        # The lamp keeps its side of the desk when both sides are full.
        slot = layout.get(place) or next(iter(free), "") or next(
            s for s in SLOTS[place] if s != layout.get("lamp"))
    before = layout.get(place)
    other = next((p for p, s in layout.items() if s == slot and p != place), None)
    if other and before:
        layout[other] = before
    elif other:
        store(state, other)
    layout[place] = slot
    if item == place:
        styles.pop(place, None)
    else:
        styles[place] = item


def store(state, place):
    require(place not in STARTER or place == "lamp")
    state["layout"].pop(place, None)
    state.get("styles", {}).pop(place, None)


def give(state, chapter):
    """Put a chapter's gift in the room if its spot is free. Otherwise it waits in storage."""
    taken = state["layout"].values()
    for item, source in GIFTS.items():
        place = GOODS[item][0]
        if source == chapter and place not in state["layout"] and set(SLOTS[place]) - set(taken):
            put(state, item)


def public(state):
    return {
        # Older saves used other names for the desk and seat positions.
        "layout": {**state["layout"], "desk": STARTER["desk"], "seat": STARTER["seat"]},
        "styles": state.get("styles", {}),
        "owned": sorted(owned(state)),
    }


def shelf():
    return {item: {"place": place, "price": price, "slots": SLOTS[place],
                   **({"gift": GIFTS[item]} if item in GIFTS else {})}
            for item, (place, price) in GOODS.items()}
