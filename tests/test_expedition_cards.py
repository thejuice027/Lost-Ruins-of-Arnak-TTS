"""Verify the Expedition Leaders card pool through the actual TTS bag and setup scripts."""
import json
from pathlib import Path

from lupa.lua52 import LuaRuntime

root = Path(__file__).resolve().parents[1]
objects = root / "objects"
bag = json.loads((objects / "AllCards.4bfea4.json").read_text(encoding="utf8"))
cards = []
for name in bag["ContainedObjects_order"]:
    card = json.loads((objects / bag["ContainedObjects_path"] / (name + ".json")).read_text(encoding="utf8"))
    card["GMNotes"] = (objects / card["GMNotes_path"]).read_text(encoding="utf8")
    cards.append(card)

script = (root / "src/Global.ttslua").read_text(encoding="utf8")
bag_script = (root / "src/AllCards.ttslua").read_text(encoding="utf8")


def check_pool(cards, script, bag_script):
    lua = LuaRuntime()
    lua.globals().cards = lua.table_from(cards, recursive=True)
    lua.globals().JSON = lua.table(decode=lambda s: lua.table_from(json.loads(s), recursive=True))

    def part(start, end):
        pos = script.index(start)
        return script[pos:script.index(end, pos)]

    lua.execute(bag_script)
    lua.execute(
        part("function setupArtifactsItemsFear()", "local function regularLeaderPool()")
        + part("function getVpValue(notes)", "function findPurpleSiteActionCard(")
        + part("function getMetaData(card)", "function Campaign.recordItemPurchase(")
        + """
        self = {getData=function() return {ContainedObjects=cards} end}
        local build = coroutine.create(buildIndex)
        repeat
          local ok, err = coroutine.resume(build)
          assert(ok, err)
        until coroutine.status(build)=='dead'
        AllCardsBag = {call=function(name, args) return _G[name](args) end}
        function wait() end
        function getCardBoardLocation(kind) return kind end
        function spawnObjectData(args)
          local deck=args.data
          deck.setName=function() end
          deck.shuffle=function() end
          return deck
        end
        seatedPlayers, seatedPlayerColors, BASIC_LEADERS, decks = {'Blue'}, {'Blue'}, {}, {}
        faceup, facedown = {}, {}
        for _,enabled in ipairs({false,true}) do
          options={expansions={expeditionLeaders=enabled}}
          setupArtifactsItemsFear()
          local deck=decks.artifacts
          assert(#deck.DeckIDs==(enabled and 47 or 35))
          assert(#decks.items.DeckIDs==(enabled and 58 or 40))
          local seen={}
          for i,card in ipairs(deck.ContainedObjects) do
            local name=card.Nickname
            if name=='Stone Candleholder' or name=='Ruby Candleholder' then
              assert(enabled and not seen[name])
              local value,kind,id=getVpValue(card.GMNotes)
              assert(kind=='Artifact' and value==1)
              local meta=getMetaData({type='Card',getGMNotes=function() return card.GMNotes end})
              assert(meta.plane==1 and meta.cost==2 and meta.resource=='compass')
              local sheet=deck.CustomDeck[tostring(math.floor(deck.DeckIDs[i]/100))]
              assert(sheet and sheet.FaceURL and sheet.BackURL)
              seen[name]={id=id,face=sheet.FaceURL,back=sheet.BackURL}
            end
          end
          if enabled then
            local stone,ruby=seen['Stone Candleholder'],seen['Ruby Candleholder']
            assert(stone.id~=ruby.id and stone.face~=ruby.face and stone.back==ruby.back)
          end
        end
        """
    )


if __name__ == "__main__":
    check_pool(cards, script, bag_script)
    print("Base and Expedition Leaders decks, both Candleholders, purchase cost and scoring passed")
