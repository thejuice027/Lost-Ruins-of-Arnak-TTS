"""Chapter Six terrain and White Tree actions using the mod's board and track data."""
from pathlib import Path
from lupa.lua52 import LuaRuntime

src = Path(__file__).resolve().parents[1] / "src"
script = (src / "Global.ttslua").read_text(encoding="utf8")


def part(start, end):
    i = script.index(start)
    return script[i:script.index(end, i)]


lua = LuaRuntime()
lua.execute("""
local mt={__add=function(a,b)return Vector(a.x+b.x,a.y+b.y,a.z+b.z)end}
Vector=setmetatable({}, {__call=function(_,x,y,z)
  if type(x)=='table' then x,y,z=x[1],x[2],x[3] end
  return setmetatable({x=x,y=y,z=z,[1]=x,[2]=y,[3]=z},mt)
end})
function Vector.lerp(a,b,t)
  return Vector(a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t,a.z+(b.z-a.z)*t)
end
function nop()end
function still()return false end
wait=nop
tileY=1.6
Wait={time=function(f)f()end}
Campaign,BoardSpaces,Hotseat={},{},{}
faceup,facedown='up','down'
BAG_GUIDS={campaignItems='bag',solo='extras',fear='fear'}
DECK_ZONE_GUIDS={guardians='guardianZone'}
function getBoardData()return MAIN_BOARD_DATA.base end
""")
lua.globals().RESEARCH_TRACK_DATA = lua.execute((src / "ResearchTrackData.ttslua").read_text(encoding="utf8"))
lua.execute(
    part("MAIN_BOARD_DATA ", "soloStatus ") +
    part("Campaign.tracks =", "Campaign.rewards =") +
    part("-- Each route runs out", "-- Keep the artwork and hit targets") + "end\n" +
    part("function Campaign.configure()", "function Campaign.lastRound()") +
    part("local function campaignTake(", "function Campaign.prepare()") +
    part("function Campaign.sites(", "local function campaignFigure(") + """
-- Each unfinished route is just one mark short, even at shared intersections.
local ends={'m6','t5','f8','p8','a9','h9','d7','s7'}
local symbols={'Mask','Hat','Feather','Paw','Amber','Heart','Drop','Stone'}
-- The board starts at camp. The diagram starts with the upper row.
local expected={'4c8cfe','fe4826','c242bb','9c79cf','e11914','88d9da','782562','f8f0df'}
local board=getBoardData()
for _,coop in ipairs({false,true}) do
  seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
  for mask=-1,255 do
    local marks=mask==-1 and {} or Campaign.unpackPaths(21772799)
    local done={}
    for j,key in ipairs(ends) do
      assert(Campaign.paths[j]==symbols[j])
      done[j]=mask>=0 and math.floor(mask/2^(j-1))%2==1
      if not done[j] then marks[key]=nil end
    end
    if coop then marks=Campaign.unpackPaths(Campaign.packPaths(marks)) end
    options={campaign=true,chapter=6,storyMarks=marks}
    Campaign.configure()
    assert(options.board==2 and options.researchTrack==5)
    local pieces,available,returned={},{},0
    local remaining=8
    local function make(id)
      local card={id=id,type='Card'}
      card.setRotation=function(r)card.rot=r end
      card.setPosition=function(p)card.pos=p end
      card.addTag=function(t)
        assert(t=='chapterEncounter' and not pieces[id])
        pieces[id]=card
      end
      return card
    end
    for _,id in ipairs(expected)do available[id]=make(id) end
    local enc={type='Deck',getQuantity=function()return remaining end,isDestroyed=function()return remaining<2 end}
    function enc.takeObject(args)
      local id=args.guid
      local card=assert(available[id])
      assert(remaining>=2)
      available[id]=nil
      remaining=remaining-1
      if remaining==1 then enc.remainder=available[next(available)] end
      card.setPosition(args.position)
      card.setRotation(args.rotation)
      return card
    end
    function getObjectFromGUID(id)
      if id=='bag' then return {putObject=function(obj)
        assert(obj==enc or (remaining==1 and obj==enc.remainder))
        returned=returned+remaining
      end} end
      -- The loose card may not be visible by GUID yet.
    end
    local idols={}
    decks={idols={takeObject=function(args)
      local p=args.position
      assert(not idols[p.x])
      idols[p.x]=args
    end}}
    assert(Campaign.sites(enc))
    local count=0
    for i,site in ipairs(board.lvl1) do
      local p=site.pos
      local j=i<=4 and i+4 or i-4
      local c=pieces[expected[i]]
      if done[j] then
        count=count+1
        assert(c and c.rot.y==90 and c.rot.z==180 and not idols[p.x])
        assert(c.pos.x==p.x and math.abs(c.pos.z-p.z-1.1)<0.001)
      else
        assert(not c and idols[p.x].rotation==facedown)
      end
    end
    assert(returned==8-count)
    for _,site in ipairs(board.lvl2) do
      assert(idols[site.pos.x-1].rotation==faceup and idols[site.pos.x+1].rotation==facedown)
    end
  end
end
print('Knowledge of the Terrain passed all 256 combinations plus an empty sheet in both modes')
""")

lua.execute(
    part("function BoardSpaces.pawnLanding(", "-- The Captain's specialist space") +
    part("  local function settled(obj)", "  local function tidePosition(") +
    part("  local function chambersFilled(needed)", "  local function artifactsInPlay(") +
    part("  function Campaign.checkAchievements(final)", "\nend\n\nfunction Campaign.history(") + "\n" +
    part("function Campaign.havranStack()", "function Campaign.repopulateSites()") +
    part("-- Chapter 6, pp. 33-34", "-- helper function to detect if a player has") +
    part("function Campaign.resolveRivalAction()", "function rivalHandleSpiderTempleAction()") +
    part("function BoardSpaces.hideDiscovery(", "function BoardSpaces.discover(") + """
local track=RESEARCH_TRACK_DATA[5]
local objects,tablePieces,guardians,figure,stack,zone,draws,removed,artifacts,fearCards,owned
Campaign.checkRescues,Campaign.earnedNow,Campaign.progress=nop,nop,nop
function Campaign.achievementId(i)return i end
function columns()return 0 end
local remaining,action,nextArrow,final,hidden
Physics={cast=function()return {} end}
local function piece(id,tag,p)
  local o={type='Card',pos=p,getGUID=function()return id end,hasTag=function(t)return t==tag end,
    isDestroyed=still,isSmoothMoving=still,getName=function()return id end}
  o.getPosition=function()return o.pos end
  o.setVelocity,o.setAngularVelocity,o.setRotationSmooth=nop,nop,nop
  o.getBoundsNormalized=function()return {size={y=2.088},offset={y=0}} end
  o.setPosition=function(v)assert(tag~='campaign' and tag~='guardian') o.pos=v end
  o.setPositionSmooth=function(v,collide,fast)
    assert(collide==false and fast and (tag=='campaign' or tag=='guardian'))
    o.pos=v
  end
  o.setRotation=function(rot)o.is_face_down=rot==facedown end
  objects[id]=o
  return o
end
function getResearchToken(kind,color)
  assert(kind=='magnifying' and color~='Red')
  return objects[color..' Magnifying Glass']
end
function getObjectFromGUID(id)return objects[id]end
function getObjectsWithTag(tag)
  if tag=='campaign' then return {figure} end
  if tag=='havranGuardians' then return remaining>1 and {stack} or {} end
  if tag=='guardian' then return guardians end
  return {}
end
SearchLib={inArea=function()return tablePieces end}
function campaignFear(p,rot)
  assert(rot==faceup)
  local t=piece('Fear','tile',p)
  t.type='Tile'
  table.insert(tablePieces,t)
  return t
end
function getCardBoardLocation(name)assert(name=='Artifact')return 'supply' end
function drawCardFromPosition(from,to,rot)
  assert(from=='supply' and to==solo.acquiredStuffPositions.buy and rot==faceup)
  artifacts=artifacts+1
  return {}
end
function getFearCard(c)fearCards[c]=fearCards[c]+1 end
function isSeated(c)return c=='Blue' or c=='Green' end
function BoardSpaces.hide(name,value)hidden[name]=value end
function broadcastToAll()end
function refillRowCoroutine()end
function getDecisionArrow()return currentDecisionArrow or 'left' end
local guide={only='one',both='both'}
local function rival(kind,arrow,last)
  action,nextArrow,final=kind,arrow,last
  assert(Campaign.resolveRivalAction())
end
function getRivalDrawStack()return 'actions'end
function readRivalStack(p)
  if not p then return {} end
  return {{guid='now'},not final and {guid='next',arrow=nextArrow} or nil}
end
function drawCard(z)
  if z==solo.zones.discard then return end
  return {getGUID=function()return 'now'end,getDescription=function()return action end,
    getGMNotes=function()return action=='research' and 'green' or 'red' end}
end
local function research(color)
  local card=piece(color,'action',Vector(5,2,0))
  card.getDescription=function()return 'research' end
  card.getGMNotes=function()return color end
  return card
end
local function actionDeck()
  local deck=piece('actions','deck',Vector(-60,2,17))
  deck.type='Deck'
  local list={{guid='red',description='research',gm_notes='red'},
              {guid='green',description='research',gm_notes='green'}}
  deck.getObjects=function()return list end
  deck.takeObject=function(args)
    for i,c in ipairs(list) do
      if args.guid==c.guid then
        table.remove(list,i)
        return research(c.guid)
      end
    end
    error('wrong action')
  end
  deck.shuffle=function()deck.shuffled=true end
  deck.putObject=function(card)
    assert(deck.shuffled and card.getGUID()=='red' and card.pos.y<deck.pos.y)
    deck.bottom='red'
  end
  return deck
end
function BoardSpaces.drawSmooth(deck,p,rot)
  return deck.takeObject({position=p,rotation=rot,smoothViaHelper=true})
end
local function start(coop,count)
  options={campaign=true,chapter=6,researchTrack=5,whiteTree={row=1},objectives=0}
  soloStatus={}
  seatedPlayerColors=coop and {'Blue','Green','Red'} or {'Blue','Red'}
  objects,tablePieces,guardians,draws,removed,artifacts,fearCards,hidden={},{},{},0,0,0,{Blue=0,Green=0},{}
  round,remaining=1,count
  figure=piece('Doctor Havran','campaign',Vector(10,2,12))
  zone=piece('guardianZone','zone',Vector(16,2,12))
  stack=piece('stack','guardian',zone.pos)
  stack.type='Deck'
  local frames=0
  stack.isSmoothMoving=function()return frames>0 end
  local slide=stack.setPositionSmooth
  stack.setPositionSmooth=function(...)
    slide(...)
    frames=3
  end
  wait=function()frames=math.max(0,frames-1) end
  zone.setPosition=function(p)assert(frames==0) zone.pos=p end
  stack.getQuantity=function()return remaining end
  stack.takeObject=function(args)
    assert(remaining>1 and args.rotation==faceup and args.smoothViaHelper)
    remaining=remaining-1
    draws=draws+1
    local card=piece('guard'..draws,'guardian',args.position)
    table.insert(guardians,card)
    if remaining==1 then
      stack.remainder=piece('last','guardian',stack.pos)
      stack.remainder.is_face_down=true
      table.insert(guardians,stack.remainder)
    end
    return card
  end
  local discard=actionDeck()
  local loose=research('green')
  objects[solo.zones.discard]={getObjects=function()return coop and {discard} or {}end}
  objects[solo.zones.deck]={getObjects=function()return coop and {} or {loose} end}
  if not coop then soloStatus.decisionCardGuid='green' end
  objects.extras={putObject=function(card)
    assert(card.getGUID()=='green')
    removed=removed+1
  end}
  PLAYER_VARS={Blue={allZoneGuid='B'},Green={allZoneGuid='G'}}
  local g=piece('owned','guardian',Vector(40,2,0))
  g.is_face_down=true
  owned={g}
  objects.B={getObjects=function()return owned end}
  objects.G={getObjects=function()return {{type='Deck',isSmoothMoving=still,
    getObjects=function()return {{guid='g1',tags={'guardian'}},{guid='g2',tags={'guardian'}}}end}} end}
  return options.whiteTree
end
local function idol(row,i,id)
  local o=piece(id,'idol',Vector(track.rows[row].paths[i].pos))
  table.insert(tablePieces,o)
  return o
end
local function checkHavranPosition(row)
  local p=figure.pos
  assert(trackRow(p)==row and p.y>2.603 and p.y<2.67)
  if row==4 then
    assert(p.x==13.215 and p.z==-6.354)
  elseif row==6 then
    assert(p.x==13.183 and p.z==-16.813)
  else
    assert(p.x==13.15 and p.z==track.rows[row].paths[2].pos[3])
  end
end
local function descend()
  BoardSpaces.hideDiscovery(guide,false)
  assert(not hidden.one and not hidden.both)
  for n=1,5 do
    round=math.ceil(n/3)
    rival(n%2==0 and 'guardian' or 'research','left')
    local z=track.rows[n+1].paths[2].pos[3]
    checkHavranPosition(n+1)
    assert(remaining==0 or (stack.pos.z==z and zone.pos==stack.pos))
    assert(options.whiteTree.row==n+1 and #tablePieces==0)
  end
  assert(not options.whiteTree.escaped)
end
local function drop(o)
  Campaign.treeDrop('Blue',o)
  Campaign.treeDrop('Blue',o)
end
-- Glasses stay above the new Fear tile and any idol, including at a slot edge.
do
  start(true,0)
  descend()
  local function glass(color,pos)
    local o=piece(color..' Magnifying Glass','research',pos)
    o.getLock=still
    return o
  end
  local first=idol(6,1,'first')
  idol(6,3,'second')
  local p=first.pos
  local a=glass('Blue',p)
  local b=glass('Green',p+Vector(1.1,0,0))
  rival('research','left')
  assert(a.pos.y>first.pos.y and b.pos.y>a.pos.y and a.pos.x==p.x and a.pos.z==p.z)
  assert(b.pos.x==p.x+1.1 and b.pos.z==p.z and fearCards.Blue==0)
  local before=a.pos
  b.held_by_color='Green'
  local held=b.pos
  rival('research','left')
  assert(a.pos==before and b.pos==held)
  rival('research','left')
  rival('research','left')
  a.pos=Vector(track.rows[4].paths[4].pos)
  local upper=a.pos
  rival('research','right')
  assert(a.pos.y>upper.y and a.pos.x==upper.x and a.pos.z==upper.z)
end
-- Each chamber slot resolves once for the whole team, even if an idol
-- changes identity or a second player drops a different one on the same tile.
do
  local tree=start(true,0)
  descend()
  local first=idol(6,1,'first')
  rival('research','left')
  first.pos=Vector(42,2,0)
  drop(idol(6,1,'replacement'))
  assert(fearCards.Blue==0) -- Fear added under an idol remains free
  rival('research','left')
  local paid=idol(6,2,'paid')
  drop(paid)
  paid.pos=Vector(42,2,0)
  Campaign.treeDrop('Green',idol(6,2,'second'))
  assert(fearCards.Blue==2 and fearCards.Green==0)
  rival('research','left')
  Campaign.treeDrop('Green',idol(6,3,'third'))
  assert(fearCards.Green==2)
  rival('research','left')
  assert(tree.escaped)
  rival('research','left')
  rival('research','left')
  drop(idol(4,2,'upper'))
  assert(fearCards.Blue==4) -- same column, different chamber
end
do
  local tree=start(false,0)
  tree.covered={oldIdol=61} -- previously saved by idol GUID
  campaignFear(Vector(track.rows[6].paths[1].pos),faceup)
  drop(idol(6,1,'newIdol'))
  assert(fearCards.Blue==0)
end
local standings={{color='Red',templeOrder=1},{color='Blue',templeOrder=2}}
for _,coop in ipairs({false,true})do
  local tree=start(coop,5)
  descend()
  local first=idol(6,1,'first')
  rival('guardian','left')
  assert(tablePieces[2].pos.x==first.pos.x and first.pos.y>2)
  drop(first)
  assert(fearCards.Blue==0)
  round=3
  rival('research','right')
  assert(tablePieces[3].pos.x==track.rows[6].paths[4].pos[1])
  if coop then
    drop(idol(6,4,'second'))
    assert(fearCards.Blue==2 and fearCards.Green==0)
  end
  rival('research','left')
  assert(not tree.escaped and artifacts==0)
  rival('guardian','right')
  assert(tree.escaped and not options.chapterLossRound and tree.row==4)
  checkHavranPosition(4)
  assert(stack.pos.z==track.rows[6].paths[2].pos[3])
  assert(artifacts==(coop and 2 or 4) and removed==1 and not soloStatus.decisionCardGuid)
  BoardSpaces.hideDiscovery(guide,false)
  assert(not hidden.one and hidden.both)
  assert(draws==3 and remaining==2 and not tree.cleared)
  local held=objects[tree.revealed.slot2]
  held.held_by_color='Blue'
  held.pos=Vector(41,3,0)
  options.achievements={true,true,true}
  table.insert(owned,held)
  Campaign.checkAchievements()
  assert(draws==3)
  held.held_by_color=nil
  table.remove(owned)
  Campaign.checkAchievements() -- moved, but not yet in a player area
  assert(draws==3)
  table.insert(owned,held)
  Campaign.checkAchievements()
  assert(draws==4 and remaining==1)
  local merged=tree.revealed.slot1
  objects[merged]=nil
  table.insert(owned,{type='Deck',isSmoothMoving=still,is_face_down=true,
    getObjects=function()return {{tags={'guardian'},guid=merged}}end})
  Campaign.checkAchievements()
  assert(tree.revealed.slot1=='last' and not stack.remainder.is_face_down)
  for _,id in pairs(tree.revealed)do table.insert(owned,objects[id]) end
  Campaign.checkAchievements()
  assert(tree.cleared)
  local deck=actionDeck()
  Campaign.shuffleTreeActions(deck,5)
  assert(deck.bottom=='red' and removed==2)
  round=4
  rival('guardian','right')
  rival('research','right')
  round=5
  rival('guardian','left')
  assert(not tree.complete and not options.chapterLossRound)
  idol(4,1,'upper')
  if coop then idol(4,4,'other') end
  rival('research','left',true)
  assert(tree.complete and not options.chapterLossRound)
  assert(Campaign.goalMet(standings,coop and 2 or 1))
  options.chapterMode='Arnakologist'
  assert(not Campaign.goalMet({{color='Blue'}},1))
end
for _,coop in ipairs({false,true}) do
  for _,lost in ipairs({3,5})do
    local tree=start(coop,0)
    descend()
    round=3
    -- Reserve idols and two idols in one slot cannot fill the chamber.
    table.insert(tablePieces,piece('spare','idol',Vector(track.idolPositions[1])))
    if coop then idol(6,1,'one') idol(6,1,'duplicate') end
    if lost==5 then idol(6,2,'extra') end
    for i=1,4 do rival('research','left') end
    if lost==5 then
      assert(tree.escaped and tree.cleared and artifacts==0 and not options.chapterLossRound)
      if coop then idol(4,2,'upper') end
      round=5
      rival('research','right',true)
    end
    assert(options.chapterLossRound==lost and not tree.complete)
    assert(not Campaign.goalMet(standings,1))
    if lost==3 then assert(not tree.escaped and removed==0 and artifacts==0) end
  end
end
print('White Tree actions, arrows, Fear, confrontations, escape, guardian refills and Round V passed')
""")
