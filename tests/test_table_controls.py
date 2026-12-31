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
local BoardSpaces,Hotseat={buttons={}},{checkSpawn=function()end}
local returningCards,options={}, {solo=true,playerBoards={Blue=9,Green=8}}
local TOKEN_GUIDS={MechanicMonkey='168247'}
local doneLoading,round,setupInProgress,finalScoresReady=true,1,false,false
local function Vector(x,y,z)
 return setmetatable({x=x,y=y,z=z},{__add=function(a,b)return Vector(a.x+b.x,a.y+b.y,a.z+b.z)end})
end
local faceup,facedown=Vector(0,180,0),Vector(0,180,180)
local hands,Player,assistants,blocked={Blue={},Green={},Red={}},{},{},{}
local function getObjectsWithTag(tag)assert(tag=='assistant')return assistants end
local SearchLib={atPosition=function(pos,filter)
 assert(filter=='isCardOrDeck')
 return blocked[pos] or {}
end}
local DeckLib={generateDeckDataFromCardList=function(cards)return {ContainedObjects=cards} end}
local pending={}
local Wait={condition=function(fn,ready,seconds,timeout)
 pending[#pending+1]={fn=fn,ready=ready,timeout=timeout}
end}
local function tick(expire)
 local events=pending
 pending={}
 for _,e in ipairs(events) do
  if e.ready() then e.fn()
  elseif expire then if e.timeout then e.timeout() end
  else pending[#pending+1]=e end
 end
end
local PlayermatApi={getPlayermats=function(color)
 local x=color=='Blue' and 50 or -50
 local snaps={{tags={'idol'}},{tags={'assistant'},position=Vector(x,1.58,15)},
   {tags={'assistant'},position=Vector(x,1.58,20)}}
 if color=='Green' then snaps[4]={tags={'assistant'},position=Vector(x-5,1.58,15.03)} end
 return {getScale=function()return Vector(1,1,1)end,getSnapPoints=function()return snaps end,
  positionToWorld=function(p)return p end,getButtons=function()return {} end,createButton=function()end}
end}
""" + part('function onObjectSpawn(', 'function onObjectStateChange(') +
    part('local assistantSlots =', '-- Use the same rule for the shared buttons') +
    part('local function setupDeckPile(', 'local function moveSetupCardsToTrack(') +
    part('function BoardSpaces.watchHandAssistant(', 'local function allowed(') + """
for _,color in ipairs({'Blue','Green'}) do
 Player[color]={getHandCount=function()return 1 end,getHandObjects=function(i)assert(i==1)return hands[color] end}
 BoardSpaces.addAssistantSlots(color)
end
local data={ContainedObjects={{Hands=false,Tags={'assistant'}},{Hands=false,Tags={'site1'}}}}
local pile=setupDeckPile(data,1,1,2)
assert(pile.ContainedObjects[1].Hands and not pile.ContainedObjects[2].Hands)
local hand={type='Hand'}
local function draw(color,kind,tag,id)
 local c={type=kind or 'Card',pos=Vector(0,4,0),locked=false,use_hands=false}
 c.hasTag=function(t)return t==(tag or 'assistant')end
 c.getGUID=function()return id or tostring(c)end
 c.isDestroyed=function()return c.gone end
 c.isSmoothMoving=function()return c.moving end
 c.getPosition=function()return c.pos end
 c.getLock=function()return c.locked end
 c.setLock=function(v)c.locked=v end
 c.setRotation=function(r)c.rot=r end
 c.setPositionSmooth=function(p,collide,fast)
  assert(c.locked and not c.use_hands and not collide and fast)
  c.target,c.moving=p,true
  for i,v in ipairs(hands[color]) do if v==c then table.remove(hands[color],i) break end end
 end
 if c.hasTag('assistant') then assistants[#assistants+1]=c end
 onObjectSpawn(c)
 onObjectEnterZone(hand,c)
 hands[color][#hands[color]+1]=c
 return c
end
local function arrive(c)
 c.pos,c.moving=c.target,false
 tick()
 assert(not c.locked and c.use_hands)
end

local a,b,extra=draw('Blue'),draw('Blue'),draw('Blue')
b.is_face_down=true
local other,deck=draw('Blue','Card','item'),draw('Blue','Deck')
assert(not other.use_hands and not deck.use_hands and #pending==3)
tick()
assert(a.target.x==50 and a.target.z==20 and a.rot==faceup)
assert(b.target.x==50 and b.target.z==15 and b.rot==facedown)
assert(extra.use_hands and not extra.target and not extra.locked)
arrive(a)
arrive(b)
a.rot=Vector(0,270,0)
local full=draw('Blue')
tick()
assert(not full.target and full.use_hands and not next(pending))
a.pos=Vector(0,2,0)
tick()
assert(not full.target)
onObjectEnterZone({type='Scripting'},full)
assert(not next(pending))
onObjectEnterZone(hand,full)
tick()
assert(full.target.z==20)
arrive(full)

-- The Mechanic has just two regular spaces, even while Rusty is waiting.
local first,second,third=draw('Green'),draw('Green'),draw('Green')
tick()
assert(first.target.x==-55 and second.target.x==-50 and second.target.z==15)
assert(not third.target and third.use_hands)
arrive(first)
arrive(second)
round=3
local rusty=draw('Green','Card','assistant',TOKEN_GUIDS.MechanicMonkey)
tick()
assert(rusty.target.x==-50 and rusty.target.z==20)
arrive(rusty)

-- Rusty cannot spill into an ordinary space on either player's board.
for _,card in ipairs({first,second,rusty,full}) do card.pos=Vector(0,2,0) end
blocked[assistantSlots.Green[1].pos]={{type='Deck'}}
rusty.target=nil
hands.Green={rusty}
onObjectEnterZone(hand,rusty)
tick()
assert(not rusty.target)
hands.Green={}
hands.Blue={rusty}
onObjectEnterZone(hand,rusty)
tick()
assert(not rusty.target)
hands.Blue={}

-- A stack or another card can block either regular space.
blocked={}
blocked[assistantSlots.Green[2].pos]={{type='Deck'}}
blocked[assistantSlots.Green[3].pos]={{type='Card'}}
local blockedCard=draw('Green')
tick()
assert(not blockedCard.target)
blocked[assistantSlots.Green[3].pos]=nil
local delayed=draw('Green')
delayed.moving=true
hands.Green={}
tick()
delayed.moving=false
tick()
assert(not delayed.target)
hands.Green={delayed}
tick()
assert(delayed.target.x==-50 and delayed.target.z==15)
tick(true)
assert(delayed.use_hands and not delayed.locked and not assistantSlots.Green[3].pending)
blocked={}
local held=draw('Green')
held.held_by_color='Green'
tick()
assert(not held.target)
held.held_by_color=nil
hands.Green={}
tick(true)
assert(not held.target)
local gone,returned,rival=draw('Green'),draw('Green'),draw('Red')
gone.gone=true
returningCards[returned.getGUID()]='Blue'
setupInProgress=true
local setup=draw('Green')
setupInProgress=false
finalScoresReady=true
local final=draw('Green')
finalScoresReady=false
tick(true)
assert(not gone.target and not returned.target and not rival.target and not setup.target and not final.target)
print('Passed assistant hand entry, ownership, occupied slots, simultaneous deals, release and cleanup')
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

# Exercise the same Global drop callback, Wheel script and board arrow used in TTS.
src = Path(__file__).resolve().parents[1] / 'src'
global_code = (src / 'Global.ttslua').read_text(encoding='utf8')
mechanic_setup = global_code.split('elseif playerBoardState == 8 then -- Setup for the mechanic')[1].split('-- add two fear cards')[0]
assert 'MechanicGoldTokenAttacher' not in mechanic_setup and 'MechanicGoldTokens' in mechanic_setup
assert 'MechanicWheel' in mechanic_setup and 'leaderPieceOwners[piece.guid]' in mechanic_setup
LuaRuntime().execute("""
local playerColor = 'Blue'
local tips,locked = 0,false
local Player = {Blue={seated=true,print=function(msg)
  assert(msg:find('empty wheel slot') and msg:find('right-click the rim',1,true) and msg:find('Unattach Teeth'))
  tips = tips + 1
end}}
local TOKEN_GUIDS = {MechanicWheel='wheel'}
local boardLocation = 0
local function Vector() return 0 end
local tokenBag = {takeObject=function(args)
  assert(args.guid=='wheel')
  args.callback_function({setLock=function(v) locked=v end})
end}
""" + part('local mechanic = Player[playerColor]', '        end\n      end\n\n      -- add two fear cards') + """
assert(locked and tips==1)
""")
drop_code = global_code[global_code.index('function onObjectDrop('):global_code.index('local lastTurnEnd =')]
LuaRuntime().execute("""
local mt={__add=function(a,b)return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end}
function Vector(x,y,z)return setmetatable({x=x,y=y,z=z},mt)end
local function noop()end
local function alive()return false end
local menu,warning,children,finish,turning={},nil,{},nil,false
local center,yaw=Vector(64.88,1.58,-22.09),316.32
local function rotate(p,angle,scale)
 local c,s=math.cos(math.rad(angle)),math.sin(math.rad(angle))
 return Vector((p.x*c+p.z*s)*scale,p.y*scale,(p.z*c-p.x*s)*scale)
end
local wheel={
 getPosition=function()return center end,
 getRotation=function()return Vector(0,yaw,0) end,
 setRotationSmooth=function(r,collide,fast) assert(collide==false and fast==false) yaw=r.y%360 end,
 isSmoothMoving=function()return turning end,
 getData=function()return {ChildObjects=children} end,
 positionToWorld=function(localPos)return center+rotate(localPos,yaw,3.25)end,
 getVar=function(k)return _G[k]end,
 addContextMenuItem=function(label,fn)menu[label]=fn end,
 removeAttachments=function()children={}end,
 addAttachment=function(w)
  assert(not w.locked and not w.moving and not w.dead)
  local p=w.getPosition()
  local r=rotate(Vector(p.x-center.x,p.y-center.y,p.z-center.z),-yaw,1/3.25)
  children[#children+1]={Transform={posX=r.x,posY=r.y,posZ=r.z}}
  w.attached=true
 end,
 call=function(fn,args)assert(fn=='dropWidget') dropWidget(args)end
}
local function widget(guid,x,z)
 local w={type='Card',pos=center+Vector(x,5,z),rot=Vector(0,23,180),getGUID=function()return guid end}
 w.getPosition=function()return w.pos end
 w.setLock=function(b)w.locked=b end
 w.setPositionSmooth=function(p,c,f)
  assert(w.locked and c==false and f==true)
  w.pos,w.moving=p,true
 end
 w.setRotationSmooth=function(r,c,f)assert(w.locked and c==false and f==true) w.rot=r end
 w.isSmoothMoving=function()return w.moving end
 w.isDestroyed=function()return w.dead==true end
 return w
end
function broadcastToColor(m,c)assert(c=='Blue') warning=m end
function getObjectsWithTag(tag)assert(tag=='Wheel') return {wheel}end
local loose={}
function getObjectFromGUID(id)if id=='d3657d' then return wheel end return loose[id]end
Wait={time=function(fn)fn()end,condition=function(fn,ready)
 if ready() then fn() else
  assert(not finish)
  finish=function()assert(ready()) finish=nil fn()end
 end
end}
local savedData
JSON={encode=function(t)savedData=t return 'saved' end,decode=function(s)assert(s=='saved')return savedData end}
local self=wheel
""" + (src/'Wheel.ttslua').read_text(encoding='utf8') + """
local loadWheel=onLoad
loadWheel('')
""" + (src/'MechanicBoard.ttslua').read_text(encoding='utf8') + """
local owners={a='Blue',b='Blue',c='Blue',d='Blue',paper='Green'}
options={leaderPieceOwners=owners,playerBoards={Blue=8,Green=7}}
TOKEN_GUIDS={MechanicWheel='d3657d'}
Campaign={weaponDropped=noop}
BoardSpaces={watchDrawDeck=noop}
local active
Hotseat={actor=function(c)return active or c end}
local function hotseatColor()return active end
local function areaOwner()return 'Blue' end
local function playedCardName()end
local function subject()return 'widget'end
local audit,checkSpawn=noop,noop
local cardPickups,tunnelPickups={},{}
round,doneLoading=1,true
""" + drop_code + """
local function ignore(w,seat)
 onObjectDrop(seat or 'Blue',w)
 assert(not w.locked and not w.moving and not w.attached)
end
ignore(widget('card',0,3.9))
ignore(widget('paper',0,3.9),'Green')
ignore(widget('a',0,3.9),'Green')
local stack=widget('a',0,3.9) stack.type='Deck' ignore(stack)
ignore(widget('a',0,0))
ignore(widget('a',2.8,2.8))
ignore(widget('a',0,7.2))
setupInProgress=true ignore(widget('a',0,3.9)) setupInProgress=false
turning=true ignore(widget('a',0,3.9)) turning=false
assert(warning:find('Wait'))
local function place(w,x,z,angle,reload)
 local count,oldYaw=#children,yaw
 cardPickups[w.getGUID()]='Blue'
 onObjectDrop(active and 'White' or 'Blue',w)
 assert(not cardPickups[w.getGUID()] and w.locked and w.moving and #children==count)
 rotateWheel(nil,'Blue',false)
 assert(yaw==oldYaw)
 assert(w.rot.x==0 and w.rot.z==0 and w.rot.y==angle)
 assert(w.pos.x==center.x+x and w.pos.y==center.y+.18 and w.pos.z==center.z+z)
 if reload then
  local state=onSave()
  assert(state~='')
  loose[w.getGUID()]=w
  finish,fittingWidget,w.moving=nil,nil,false
  loadWheel(state)
 end
 w.moving=false
 finish()
 assert(w.attached and not w.locked and #children==count+1 and onSave()=='')
end
active='Blue'
local a=widget('a',.7,4.4)
place(a,0,3.9,180,true)
active=nil
rotateWheel(nil,'Blue',false)
assert(math.abs(yaw-46.32)<.01)
ignore(widget('b',3.9,0))
assert(warning:find('slot is full'))
place(widget('b',0,3.6),0,3.9,180)
place(widget('c',-3.9,0),-3.9,0,90)
place(widget('d',0,-4.2),0,-3.9,0)
assert(#children==4)
menu['Unattach Teeth']('Blue')
assert(#children==0)
a.attached,a.pos=false,center+Vector(4.4,2,.6)
place(a,3.9,0,270)
rotateWheel(nil,'Blue',true)
ignore(widget('b',0,3.9))
assert(#children==1)
print('Passed direct gold widget drops, all four orientations, rotation, occupancy, hotseat, save and reattachment')
""")
