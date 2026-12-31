"""Special Delivery through the item's context menu, without a live table."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

script = (Path(__file__).resolve().parents[1] / "src/Global.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


LuaRuntime().execute("""
local function noop() end
local function same(c) return c end
local function vec(x,y,z) return {x=x,y=y,z=z,x,y,z} end
Vector=setmetatable({lerp=function(a,b,t)return vec(a.x+(b.x-a.x)*t,a.y,a.z)end},
 {__call=function(_,...)return vec(...)end})
BoardSpaces,Campaign,Hotseat={},{showProgress=noop},{actor=same}
JSON={decode=same}
getPlayerName,broadcastToColor,trashObject=same,noop,noop
doneLoading,round,turn,tableY,faceup=true,1,'Blue',1,'up'
Turns={enable=true,turn_color='Blue'}
options={campaign=true,solo=true,chapter=1,itemCoins=5,playerBoards={Blue=3,Green=2}}
seatedPlayerColors={'Blue','Red'}
SPECIAL_DELIVERY_GUID='49e35e'
local passed=false
local function hasPassed(c)return passed end
local function allowed()return true end
local chat,pending,hints,canceled={},{},{},0
function broadcastToAll(msg)chat[#chat+1]=msg end
Wait={time=function(fn)table.insert(pending,fn) end}
local function settle()while #pending>0 do table.remove(pending,1)() end end
""" + part('MAIN_BOARD_DATA ', '-- global offsets') +
    part('Campaign.achievementNames =', 'Campaign.earned =') +
    part('function Campaign.trackAchievement(', '-- Chapter 2 begins') +
    part('function isSeated(playerColor)', 'function listToText') +
    part('function getMetaData(card)', '-- i goes from 1 to 7') +
    part('local function findSpecialDelivery(cards)', 'local function resetTent(') +
    part('function addExileMenu(object)', 'function addGetRewardsMenu(object)') + """
local funds,deals,plays,rewards=2,0,0,0
local objects={coins={getQuantity=function()return funds end,takeObject=function()
 assert(funds>0) funds=funds-1 return {} end},
 area={getPosition=function()return vec(40,1,-10)end,getScale=function()return vec(42,2,10)end}}
PLAYER_VARS={Blue={resourceBags={c='coins'},playAreaZoneGuid='area'}}
function getObjectFromGUID(id)return objects[id]end
function getBoardData()return MAIN_BOARD_DATA.base end
local soda={isDestroyed=noop}
local available=true
function soda.removeTag(tag)assert(tag=='chapterOneSodaPop') available=false end
function getObjectsWithTag(tag)return tag=='chapterOneSodaPop' and available and {soda} or {} end
function Campaign.putOnDeck(c,obj)assert(c=='Blue' and obj==soda) rewards=rewards+1 end

local label='Purchase using Special Delivery'
local function card(id,name,kind,cost,slot)
 local obj={type='Card',menu={},pos=slot and getMarketPos(slot) or vec(42,1,-20)}
 objects[id]=obj
 obj.getGUID=function()return id end
 obj.getName=function()return name end
 obj.getPosition=function()return obj.pos end
 obj.getGMNotes=function()return {id=id,type=kind,cost=cost} end
 obj.isDestroyed,obj.isSmoothMoving=noop,function()return obj.moving end
 obj.getTags,obj.hasTag=function()return {}end,noop
 obj.clearContextMenu=function()obj.menu={} end
 obj.addContextMenuItem=function(key,fn)
  assert(not obj.menu[key],'Duplicate '..key)
  obj.menu[key]=fn
 end
 addExileMenu(obj)
 return obj
end
local delivery=card(SPECIAL_DELIVERY_GUID,'Special Delivery','Starter')
local item=card('item','Motorboat','Item',2,6)
local expensive=card('dear','Pack Donkey','Item',4,4)
local artifact=card('art','Owl Idol','Artifact',1,1)
local own=card('own','Gold Pan','Item',1)
local hand={own,delivery}
Player={Blue={seated=true,getHandObjects=function()return hand end,
 print=function(msg)
   if msg:find('No coins spent',1,true) then canceled=canceled+1
   else hints[#hints+1]=msg end
 end},
 Green={seated=true,getHandObjects=function()return {} end,
 print=function()error('Special Delivery hint sent to another seat')end}}
local full=false
SearchLib={atPosition=function(p)
 if full and p.z==-10 then return {own} end
 for _,obj in ipairs({artifact,expensive,item}) do
  if obj.pos.x==p.x and obj.pos.z==p.z then return {obj} end
 end
 return {}
end}
-- The hand and play-area trigger update independently, after a move request.
local inArea,mode,locked=false,'ok',false
delivery.use_hands=true
delivery.getLock=function()return locked end
delivery.setLock=function(v)locked=v end
objects.area.isDestroyed=noop
objects.area.getObjects=function()return inArea and {delivery} or {} end
function delivery.setRotationSmooth(r,collide)
 assert(r==faceup and collide==false)
 delivery.up=true
end
function delivery.setPositionSmooth(p,collide)
 assert(collide==false and locked and not delivery.use_hands)
 delivery.moving=true
 assert(math.abs(p.x-40)<=17.5 and math.abs(p.z+10)<5)
 plays=plays+1
 inArea=false
end
function delivery.deal(n,c)
 assert(n==1 and c=='Blue' and delivery.use_hands and not locked)
 delivery.moving=false
 inArea=false
 hand={own,delivery}
end
function Wait.condition(done,ready,seconds,timeout)
 assert(delivery.moving and not ready() and locked and not delivery.use_hands)
 table.insert(pending,function()
  if mode~='stuck' then hand={own} end
  assert(not ready(),'Leaving the hand alone is not enough')
  inArea=mode~='outside' and mode~='retry'
  assert(not ready(),'Entering the play zone before arrival must not trigger payment')
  delivery.moving=mode=='timeout'
  if mode=='retry' then mode='ok' end
  if ready() then done() else timeout() end
 end)
end
function item.deal(n,c)
 assert(n==1 and c=='Blue' and inArea and not findSpecialDelivery(hand))
 assert(not delivery.moving and delivery.up and delivery.use_hands and not locked)
 deals=deals+1 hand[#hand+1]=item
end
local function refresh(show)
 BoardSpaces.refreshDelivery()
 BoardSpaces.refreshDelivery()
 assert(item.menu.Exile and (item.menu[label]~=nil)==show)
 for _,other in ipairs({expensive,artifact,own}) do assert(not other.menu[label]) end
end

-- Standard multiplayer follows the active TTS seat, even outside campaign turns.
options.campaign,options.solo=false,false
seatedPlayerColors={'Blue','Green'}
Turns.turn_color='Green' refresh(false)
Turns.turn_color='Blue'
funds=1 refresh(false)
funds=2 hand={own} refresh(false)
hand={own,delivery} Player.Blue.seated=false refresh(true)
assert(#hints==0 and #chat==0)
Player.Blue.seated=true refresh(true)
assert(#hints==1 and #chat==0 and hints[1]:find('Right-click',1,true) and hints[1]:find(label,1,true))
options.playerBoards.Blue=2 refresh(false)
options.playerBoards.Blue=3
options.campaign,options.solo=true,true
seatedPlayerColors={'Blue','Red'}
refresh(true)
artifact.pos=getMarketPos(3) refresh(true)
item.is_face_down=true refresh(false)
item.is_face_down=false refresh(true)
local buy=item.menu[label]
buy('Green')
turn='Green' buy('Blue') refresh(false)
turn='Blue' refresh(true)
passed=true refresh(false)
passed=false delivery.held_by_color='Blue' refresh(false)
delivery.held_by_color=nil delivery.moving=true refresh(false)
delivery.moving=false refresh(true)
hand={own} item.menu[label]('Blue') refresh(false)
hand={own,delivery} refresh(true)
funds=1 item.menu[label]('Blue') refresh(false)
funds=2 refresh(true)
item.pos=vec(33,1,0) item.menu[label]('Blue') refresh(false)
settle()
assert(plays==0 and deals==0 and funds==2 and options.itemCoins==5)
-- No payment or award if TTS keeps the card in hand or misses the play area.
item.pos=getMarketPos(6)
full=true refresh(true) item.menu[label]('Blue') full=false
assert(plays==0 and funds==2 and deals==0 and not movingRow)
assert(#hints==2 and hints[2]:find('Make room',1,true))
table.remove(hints)
for _,failure in ipairs({'stuck','outside','timeout','turn changed','sold'}) do
 mode=failure
 refresh(true)
 item.menu[label]('Blue')
 assert(movingRow and deals==0 and options.itemCoins==5)
 if mode=='turn changed' then turn='Green' end
 if mode=='sold' then item.pos=vec(33,1,0) end
 settle()
 assert(not movingRow and not locked and delivery.use_hands and findSpecialDelivery(hand))
 assert(funds==2 and deals==0 and options.itemCoins==5 and rewards==0 and #chat==0)
 turn='Blue' item.pos=getMarketPos(6)
end
assert(canceled==5)
-- Both solo and co-op award Soda Pop once at their own threshold.
for _,target in ipairs({7,14}) do
 seatedPlayerColors=target==7 and {'Blue','Red'} or {'Blue','Green','Red'}
 options.itemCoins,options.achievements=target-2,nil
 available,chat,hand=true,{}, {own,delivery}
 funds,deals,plays,rewards=2,0,0,0
 item.pos=getMarketPos(6) refresh(true)
 buy=item.menu[label]
 mode=target==7 and 'retry' or 'ok'
 buy('Blue') buy('Blue')
 assert(funds==2 and deals==0 and options.itemCoins==target-2 and rewards==0 and #chat==0)
 settle()
 refresh(false)
 assert(funds==0 and plays==(target==7 and 2 or 1) and delivery.up and deals==1)
 assert(options.itemCoins==target and options.achievements['2106'] and rewards==1)
 local msg=table.concat(chat,' ')
 assert(msg:find('Special Delivery',1,true) and msg:find(target..'/'..target,1,true) and msg:find('Soda Pop',1,true))
 local _,announcements=msg:gsub('Customer of the Year','')
 assert(announcements==1)
end
-- A delivery in Chapter Five is a paid Buy, not a free Take or a reminder.
local pushes,loupes=0,0
options.chapter,options.marketCount,options.achievements=5,5,nil
seatedPlayerColors={'Blue','Red'}
funds,deals,plays,hand,chat=4,0,0,{own,delivery},{}
expensive.deal=item.deal
function Campaign.convoyPurchase(slot,reminder)
 assert(slot==4 and not reminder)
 pushes=pushes+1
end
function Campaign.loupePosition()return 'reward' end
function Campaign.earnedNow(row,pos)
 assert(row==1 and pos=='reward')
 return function()assert(deals==1) loupes=loupes+1 end
end
BoardSpaces.refreshDelivery()
assert(item.menu[label] and expensive.menu[label])
expensive.menu[label]('Blue')
assert(not item.menu[label] and not expensive.menu[label])
settle()
assert(funds==0 and pushes==1 and loupes==1 and deals==1 and plays==1)
assert(options.marketCount==6 and options.itemCoins==14)
assert(chat[#chat]:find('Special Delivery',1,true) and chat[#chat]:find('Big Spender',1,true))
assert(#hints==1,'The private tip should only appear once per game')
print('Passed private tip, Special Delivery availability, stale clicks, payment, Soda Pop, convoy and Big Spender')
""")
