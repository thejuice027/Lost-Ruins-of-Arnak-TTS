"""Table controls tested without a running Tabletop Simulator instance."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

script = (Path(__file__).resolve().parents[1] / "src/Global.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


LuaRuntime().execute("""
local BoardSpaces,Hotseat={},{}
local disabled,cardPickups,returningCards={},{},{}
local lastActive
local function noop() end
local function isSeated(c)return c=='Blue' or c=='Green' or c=='Red' end
local function getSeatedPlayers()return {'Blue','Green'} end
local function checkSpawn()end
local function audit()end
function Hotseat.isCoop()return false end
Turns={turn_color='Blue'}
Player={Blue={steam_id='1'},Green={steam_id='2'}}
PLAYER_VARS={Blue={allZoneGuid='b'},Green={allZoneGuid='g'},Red={allZoneGuid='r'}}
seatedPlayerColors={'Blue','Green','Red'}
options={solo=true}
doneLoading,round=true,1
Wait={condition=function(callback,ready) assert(ready()) callback() end}
PlayermatApi={getZonePosition=function(color,name)
 assert(name=='Deck' and color~='Red')
 return {x=color=='Blue' and 25 or 37,z=1}
end}
""" + part('local function sharedSeatColor()', 'local function audit(') +
    part('local deckMenus =', 'local lastActive') +
    part('local function inDrawSlot(', 'local function allowed(') + """
local function deck(x)
 local obj={type='Deck',faces={'top','middle','bottom'},x=x}
 obj.getGUID=function()return 'card-stack' end
 obj.getPosition=function()return {x=obj.x,z=1} end
 obj.isDestroyed=function()return obj.gone end
 obj.isSmoothMoving=function()return false end
 obj.deal=function(n,c,index,fromBottom)
  assert(n==1 and index==1 and fromBottom)
  obj.recipient=c
  obj.dealt=table.remove(obj.faces)
 end
 obj.addContextMenuItem=function(label,callback)
  assert(label=='Draw from Bottom' and not obj.click)
  obj.click=callback
 end
 return obj
end
local zone={getGUID=function()return 'b'end}
local stack=deck(16)
onObjectEnterZone(zone,stack)
assert(not stack.click)
stack.x=25
onObjectEnterZone(zone,stack)
BoardSpaces.watchDrawDeck(stack)
stack.click('Green')
stack.click('Red')
assert(not stack.dealt)
stack.x=16
stack.click('Blue')
assert(not stack.dealt)
stack.x=25
stack.click('Blue')
assert(stack.dealt=='bottom' and stack.faces[1]=='top' and stack.recipient=='Blue')
onObjectDestroy(stack)
stack.gone=true
stack.click('Blue')
assert(#stack.faces==2)
local rebuilt=deck(25)
Player.Green.steam_id='1'
onObjectEnterZone(zone,rebuilt)
rebuilt.click('Green')
assert(rebuilt.recipient=='Blue' and rebuilt.dealt=='bottom')
print('Passed bottom draws, deck ownership, hotseat, moved stacks and rebuilt decks')
""")

LuaRuntime().execute("""
local function noop() end
local function isSeated(c)return c=='Blue' end
local function getPlayerName(c)return c end
local function Vector(...)return {...} end
local function broadcastToAll(msg) last=msg end
local function broadcastToColor(msg,c)assert(c=='Blue')warning=msg end
local function getObjectFromGUID(guid)
 if guid=='play' then return {getPosition=function()return {1,2,3}end} end
 return {
  getQuantity=function()return stock[guid] end,
  takeObject=function()
   assert(stock[guid]>0)
   stock[guid]=stock[guid]-1
   return guid
  end
 }
end
local function trashObject(c,obj)assert(c=='Blue' and obj)end
local function drawCardFromPosition()
 return {type='Card',getName=function()return 'Altar'end,getGMNotes=function()return md end}
end
JSON={decode=function(m)return m end}
Hotseat={actor=function(c)return c end}
Campaign={}
PLAYER_VARS={Blue={resourceBags={c='c',s='s'},playAreaZoneGuid='play'}}
SUITCASE_RESOURCE_BAG_GUIDS={s='bag'}
Wait={time=function(callback) callback() end}
DeckLib={placeOrMergeIntoDeck=function()moved=true end}
doneLoading,round,tableY=true,1,1
""" + part('function getMetaData(card)', '-- i goes from 1 to 6') + """
local cases=0
for id,cost in pairs({['3208']=4,['3209']=3,['3211']=2}) do
 md={id=id,type='Artifact',cost=cost}
 for coins=0,5 do for compasses=0,5 do for bag=0,4 do
  options={playerBoards={Blue=bag>0 and 4 or 3}}
  stock={c=coins,s=compasses,bag=bag}
  last,warning,moved=nil,nil,false
  local choices={}
  for n=0,cost do
   if n<=coins and cost-n<=compasses+bag then table.insert(choices,n) end
  end
  buyFromMarket('Blue',{},true)
  assert(moved==(#choices>0))
  if #choices==1 then
   local compassCost=cost-choices[1]
   assert(stock.c==coins-choices[1] and stock.s+stock.bag==compasses+bag-compassCost)
   assert(stock.bag==math.max(0,bag-compassCost))
   assert(last:find('spends') and not warning)
   if coins==2 and compasses==1 and bag==0 and cost==3 then assert(last:find('2 coins and 1 compass')) end
  else
   assert(stock.c==coins and stock.s==compasses and stock.bag==bag)
   if #choices==0 then assert(warning and not last)
   else assert(last:find('manually') and not warning) end
  end
  cases=cases+1
 end end end
end
stock={c=1,s=1,bag=0}
buyFromMarket('Blue',{},false)
assert(stock.c==1 and stock.s==1 and last:find('takes'))
print('Passed '..cases..' Tribute Altar payment cases and free Take')
""")
