"""Audit rival actions in the source project or a supplied unplayed TTS save.

Run python tests/test_rival_card_ids.py [path/to/Arnak.json] after updating artwork.
"""
import json
import sys
from pathlib import Path


def read_object(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    if "ContainedObjects_path" in obj:
        folder = path.parent / obj["ContainedObjects_path"]
        obj["ContainedObjects"] = [
            read_object(folder / (name + ".json")) for name in obj["ContainedObjects_order"]
        ]
    return obj


def check_rival_ids(bag):
    # Separate source decks are combined when the rival is set up. Check their union.
    owners, sheets, issues = {}, {}, []
    for obj in bag["ContainedObjects"]:
        cards = obj.get("ContainedObjects", [obj])
        for i, card in enumerate(cards):
            if card.get("Nickname") != "Action":
                continue
            name = (card.get("GMNotes", "") + " " + card["Description"]).strip()
            cid = card["CardID"]
            key = str(cid // 100)
            if cid in owners:
                issues.append(f"CardID {cid} is shared by {owners[cid]} and {name}")
            owners[cid] = name
            sheet = card.get("CustomDeck", {}).get(key)
            if obj is not card:
                if obj["DeckIDs"][i] != cid:
                    issues.append(f"{name} has CardID {cid} but its deck lists {obj['DeckIDs'][i]}")
                parent = obj["CustomDeck"].get(key)
                if not parent or (sheet is not None and parent != sheet):
                    issues.append(f"{name} and its deck disagree on sheet {key}")
                sheet = parent
            if not sheet:
                issues.append(f"{name} has no artwork for sheet {key}")
            elif sheets.setdefault(key, sheet) != sheet:
                issues.append(f"{name} reuses sheet {key} with different artwork")
    if issues:
        raise AssertionError("\n".join(issues))
    assert len(owners) == 22, f"Expected 22 rival actions, found {len(owners)}"


def test_rival_card_ids():
    objects = Path(__file__).resolve().parents[1] / "objects"
    check_rival_ids(read_object(objects / "SoloComponents.cabb5b.json"))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        test_rival_card_ids()
    else:
        save = read_object(Path(sys.argv[1]))
        (bag,) = (o for o in save["ObjectStates"] if o.get("Nickname") == "Solo Components")
        check_rival_ids(bag)
    print("Passed rival action IDs, artwork and deck references")
