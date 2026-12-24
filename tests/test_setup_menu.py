"""Offline startup and component selection checks with a small TTS UI stub."""
from pathlib import Path
from lupa.lua52 import LuaRuntime
s = (Path(__file__).resolve().parents[1] / 'src/Global.ttslua').read_text(encoding='utf8')
def part(a,b):
    i = s.index(a)
    return s[i:s.index(b,i)]
lua=LuaRuntime()
setup = ''.join([
    part('local leaderDraftOffers,','local BASIC_LEADERS'),
    part('DECK_ZONE_GUIDS ', 'BUTTON_BLOCK_GUID '),
    part('local SETUP_LABEL_COLOR','-- MARK: SETUP\n'),
    part('local function readCardExpansions()', 'function optionOverride()'),
    part('local function regularLeaderPool()', '-- Deck setup uses'),
    part('local function draftIsReady(', 'local function ownsManualSeat('),
    part('function menuStart(_,','function drawPlayAreas()'),
    part('function setupDecks()', 'local hotseatCoverSteamId'),
    part('function setupMiscThings()', '  -- distribute blocking') + 'end\n',
    part('local function placeSetupIdol(', 'function setupBoard()'),
    part('function detectSeatedPlayers()', '-- With exactly 16 idols'),
    part('function optionOverride()', 'local function getCardBackArrow'),
])
lua.execute("""
Campaign={}
COLOR_LIST={'Blue','Red','Yellow','Green'}
Turns={}
getSeatedPlayers=function()return {'Blue'} end
TEST_VARS={hideSplash=false}
options={expansions={}}
round=0
local function run(f) f() end
local function noop() end
Wait={frames=run,condition=run,time=run}
Hotseat={refresh=noop}
drawPlayAreas,setupButtons,createBoardButtons,addAssistantCycleMenu=noop,noop,noop,noop
getObjects=function()return{}end
local a,clicks
local function register(nodes)
  if not nodes then return end
  if nodes.tag then nodes={nodes} end
  for _,node in ipairs(nodes) do
    local at=node.attributes or {}
    if at.id=='optionsMenu' or at.id=='continueMenu' or at.id=='historyPaper' then
      for _,child in ipairs(node.children) do assert(child.attributes.image~='icon-idols') end
    end
    if at.id then a[at.id]=at end
    if at.onClick then clicks[at.onClick]=true end
    assert(node.tag~='Toggle' and node.tag~='ToggleGroup' and node.tag~='ToggleButton')
    register(node.children)
  end
end
local images={}
UI={getCustomAssets=function()return {}end,setCustomAssets=function(assets)
    for _,asset in ipairs(assets) do images[asset.name]=asset.url end
  end,
  setXmlTable=function(roots) a,clicks={},{} register(roots) end,
  setAttribute=function(id,k,v)
    assert(a[id],id)
    a[id][k]=v
  end,
  getAttribute=function(id,k) return assert(a[id],id)[k] end}
""" + setup + """
local function loadMenu()
""" + part('  createGlobalXml(function()', '  -- This one formatter') + """
end
loadMenu()
assert(a.SplashScreen.active and not a.optionsMenu.active and not Turns.enable)
assert(a.optionsMenu.width==a.continueMenu.width and a.optionsMenu.height==a.continueMenu.height)
assert(a.optionsMenu.color==a.continueMenu.color and a.optionsMenuTitle.fontSize==a.continueMenuTitle.fontSize)
for _,page in ipairs({'optionsMenu','continueMenu','historyPaper'}) do
  local title=a[page..'Title']
  assert(title.rectAlignment=='UpperCenter' and title.offsetXY=='0 -10' and title.alignment=='MiddleCenter',page)
end
assert((a.historyPaper.width-a.historyPaperTitle.width)/2 >= a.scenarioNumber.width+24)
assert(a.manualContinueBlue.width==384 and a.manualContinueBlue.color=='#623820')
assert(a.chapterCodeFrame.width==780 and a.chapterCodeFrame.height==40)
assert(clicks.closeSplashScreen and clicks['menuStart(1)'] and clicks['menuStart(2)'] and not clicks.resetSetupOptions and not clicks.baseGameOnly)
menuOptions()
assert(not a.optionsMenu.active)
closeSplashScreen()
assert(not a.SplashScreen.active and a.optionsMenu.active and a.optionsMenu.rectAlignment=='MiddleCenter')
uiOff()
closeSplashScreen()
assert(not a.optionsMenu.active)
menuOptions()
local switches={'expeditionLeaders','missingExpedition','surpriseShipment','promos',
  'expeditionLeaders_components','missingExpedition_components','twistedPaths_components','surpriseShipment_components','campaignSites_components'}
for _,id in ipairs(switches) do assert(checkToggle(id),id) end
assert(images.arnakSetupIdol:find('2EB5C4C210DE7B65E9797AAB2C52DFFB7ABDC13D'))
local function checkIdol(id)
  local icon,hit,label=a[id..'Idol'],a[id..'Hit'],a[id..'Label']
  assert(icon.image=='arnakSetupIdol' and icon.preserveAspect and icon.height<=a[id].height,id)
  if a[id].height==31 then
    assert(icon.width==23 and icon.height==28,id)
  elseif not label then
    assert(icon.width==21 and icon.height==26,id)
  else
    assert(icon.width==20 and icon.height==24,id)
  end
  assert(icon.color==(checkToggle(id) and '#FFFFFF' or '#00000040'),id)
  assert(not icon.raycastTarget and hit.color=='#FFFFFF00' and hit.onClick=='clickSetupIdol')
  assert(hit.width=='100%' and hit.height=='100%')
  if label then
    assert(icon.rectAlignment=='MiddleLeft' and label.offsetXY==(icon.width+6)..' 0' and not label.raycastTarget)
  else
    assert(icon.rectAlignment=='MiddleCenter' and a[id].width==26)
  end
end
for _,sections in ipairs(setupColumns) do
  for _,section in ipairs(sections) do
    for _,choice in ipairs(section.choices) do checkIdol(choice[1]) end
  end
end
for _,id in ipairs(switches) do checkIdol(id) end
for _,reward in ipairs(Campaign.earned) do checkIdol('earned'..reward[1]) end
for i=1,4 do checkIdol('rescue'..i) end
local function click(id)
  local hit=a[id..'Hit']
  _G[hit.onClick](nil,'-1',hit.id)
end
local function selectOption(id,on)
  if checkToggle(id)~=on then click(id) end
  assert(checkToggle(id)==on,id)
end
click('staff1')
click('staff1')
assert(checkToggle('staff1') and not checkToggle('staff3'))
checkIdol('staff1')
checkIdol('staff3')
click('staff3')
click('time1')
assert(checkToggle('time1'))
checkIdol('time1')
click('time1')
assert(not checkToggle('time1') and checkToggle('staff3'))
assert(not a.twistedPaths and not a.promos_components and not a.twistedPaths_bonus)
assert(not a.campaignSites and a.campaignSites_components and not a.campaignSitesHit)
assert(EXPANSION_DECKS.campaignSites.sites1=='408800' and EXPANSION_DECKS.campaignSites.sites2=='10d945')
assert(not EXPANSION_DECKS.missingExpedition.sites1 and not EXPANSION_DECKS.missingExpedition.sites2)
for _,id in ipairs(switches) do
  local y=tonumber(a[id].offsetXY:match(' (%S+)$'))
  assert(-y+a[id].height<=a.optionsMenu.height-16-42,id)
end
assert(not a.expeditionLeaders_guardians and not a.missingExpedition_sites)
local function clearExpansions()
  for _,id in ipairs(switches) do selectOption(id,false) end
end
selectOption('leaders2',true)
assert(checkToggle('leaders2'))
clearExpansions()
click('leaders2')
assert(not checkToggle('leaders2') and checkToggle('leaders3'))
assert(a.leaders2Idol.color=='#0000000E')
assert(a.leaders2Label.color=='#AC9D88' and a.leaders3Label.color=='#382715')
checkIdol('leaders3')
getOptionsFromUI()
assert(options.leaders=='none' and not options.board and not options.researchTrack)
for id,value in pairs(options.components) do assert(not value,id) end
for id,value in pairs(options.expansions) do assert(not value,id) end
assert(not a.board3Hit.interactable and not a.board4Hit.interactable)
assert(not a.research4Hit.interactable and not a.research5Hit.interactable)
-- Either printed track can select its board from Random.
for i=1,2 do
  assert(a.research1Hit.interactable and a.research2Hit.interactable)
  click('research'..i)
  assert(checkToggle('board'..i))
  checkIdol('board'..i)
  assert(checkToggle('research'..i) and a['research'..i..'Hit'].interactable)
  assert(not a.research9Hit.interactable and a['research'..(3-i)..'Hit'].interactable)
  assert(a.research9Label.color=='#AC9D88' and a.research9Idol.color=='#0000000E')
  click('research9')
  checkIdol('research'..i)
  getOptionsFromUI()
  assert(options.board==i and options.researchTrack==i)
  selectOption('board5',true)
  assert(checkToggle('research9') and not checkToggle('research'..i))
  checkIdol('research9')
end
selectOption('missingExpedition',true)
selectOption('surpriseShipment',true)
selectOption('expeditionLeaders_components',true)
selectOption('research2',true)
assert(checkToggle('board2'))
selectOption('expeditionLeaders_components',false)
assert(checkToggle('research2') and not a.research9Hit.interactable)
-- Removing the last overlay restores the current board's printed track.
selectOption('board2',true)
assert(checkToggle('research2') and not a.research9Hit.interactable)
selectOption('expeditionLeaders_components',true)
assert(a.research9Hit.interactable)
selectOption('research3',true)
selectOption('expeditionLeaders_components',false)
assert(checkToggle('research2') and not a.research9Hit.interactable)
selectOption('board1',true)
assert(checkToggle('research1') and not a.research9Hit.interactable)
selectOption('board5',true)
assert(checkToggle('research9') and a.research9Hit.interactable)
selectOption('surpriseShipment',false)
selectOption('expeditionLeaders_components',true)
selectOption('missingExpedition',true)
getOptionsFromUI()
assert(options.components.expeditionLeaders and not options.expansions.expeditionLeaders)
assert(not options.components.missingExpedition and options.expansions.missingExpedition)

-- Each physical pile is either merged or removed. Do not drop the base deck
-- from the shuffle when every component is off.
local objects={}
getObjectFromGUID=function(id) return assert(objects[id],id) end
getCardBoardLocation=noop
SearchLib={atPosition=function() return {} end}
Vector=noop
for _,kind in ipairs({'sites1','sites2','guardians','idols','assistants'}) do
  local base={type='Deck',unlock=noop,shuffle=function() baseShuffles=baseShuffles+1 end,
    putObject=function(pile) assert(pile.kind==kind) pile.merged=true end}
  if kind=='idols' then objects[IDOL_DECK_GUID]=base
  elseif kind=='assistants' then objects[ASSISTANT_DECK_GUID]=base
  else objects[DECK_ZONE_GUIDS[kind]]={getObjects=function() return {base} end} end
end
local function verifyPiles()
  baseShuffles=0
  decks={}
  for set,piles in pairs(EXPANSION_DECKS) do
    for kind,guid in pairs(piles) do
      local p={kind=kind,shuffle=noop}
      p.destruct=function() p.removed=true end
      p.setPosition=function() p.rescued=true end
      objects[guid]=p
    end
  end
  getOptionsFromUI()
  assert(not setupDecks() and baseShuffles==5)
  if not options.campaign then
    local shuffled,removed=0,0
    for i=1,5 do
      local deck={type='Deck',shuffle=function() shuffled=shuffled+1 end,
        destruct=function() removed=removed+1 end}
      objects['bonus'..i]={getObjects=function() return {deck} end}
    end
    setupMiscThings()
    local include=checkToggle('campaignSites_components')
    assert(options.components.campaignSites==include and options.expansions.campaignSites==nil)
    assert(shuffled==(include and 5 or 0) and removed==5-shuffled)
  end
  for set,piles in pairs(EXPANSION_DECKS) do
    for kind,guid in pairs(piles) do
      local p=objects[guid]
      if options.campaign then
        if set=='campaignSites' then assert(p.removed and not p.merged)
        elseif set=='missingExpedition' and kind=='assistants' then assert(p.rescued)
        else assert(p.merged) end
      elseif checkToggle(set..'_components') then assert(p.merged and not p.removed)
      else assert(p.removed and not p.merged) end
    end
  end
end
verifyPiles()
clearExpansions()
verifyPiles()
assert(#regularLeaderPool()==0)
options.campaign=true
verifyPiles()
selectOption('campaignSites_components',true)
verifyPiles()
assert(#regularLeaderPool()==8)
options.campaign=false
-- Exercise all card/component mixes, including independent encounter sites.
for mask=0,2^#switches-1 do
  for i,id in ipairs(switches) do selectOption(id,math.floor(mask/2^(i-1))%2==1) checkIdol(id) end
  verifyPiles()
  for i=1,4 do
    assert(options.expansions[switches[i]]==checkToggle(switches[i]))
    local key=switches[i+4]:match('^(.-)_components$')
    assert(options.components[key]==checkToggle(switches[i+4]))
  end
  local leaders=(options.components.expeditionLeaders and 6 or 0)+(options.components.missingExpedition and 2 or 0)
  assert(#regularLeaderPool()==leaders)
  assert(checkToggle('board5') and a.research1Hit.interactable and a.research2Hit.interactable)
  assert(a.research1Label.color=='#382715' and a.research2Label.color=='#382715')
  local overlays=options.components.expeditionLeaders or options.components.missingExpedition
  for i=1,2 do
    selectOption('research'..i,true)
    getOptionsFromUI()
    assert(options.board==i and options.researchTrack==i)
    assert(a.research9Hit.interactable==overlays)
    local other=3-i
    assert(a['research'..other..'Hit'].interactable)
    click('research'..other)
    getOptionsFromUI()
    assert(options.board==other and options.researchTrack==other)
    checkIdol('board'..other)
    checkIdol('research'..other)
    selectOption('board5',true)
    assert(checkToggle('research9') and a.research9Hit.interactable)
  end
  assert(a.leaders2Hit.interactable==(leaders>0))
  assert(a.leaders2Label.color==a.leaders1Label.color and a.leaders2Label.color==a.leaders4Label.color)
end
assert(#regularLeaderPool()==8)
clearExpansions()
selectOption('missingExpedition_components',true)
getOptionsFromUI()
local pool=regularLeaderPool()
assert(#pool==2 and pool[1]==7 and pool[2]==8)
clearExpansions()

-- Draw the loose final idol when there is no reserve.
local remaining,last=16,{}
decks.idols={type='Deck',getQuantity=function() return remaining end,
  takeObject=function() remaining=remaining-1 end,
  remainder={setPosition=function(pos) last.pos=pos end,setRotation=function(rot) last.rot=rot end}}
for i=1,16 do placeSetupIdol(i,'down') end
assert(remaining==1 and last.pos==16 and last.rot=='down' and not decks.idols)

-- Exercise random board selection for standard multiplayer.
seatPlayersForSetup=function() return true end
TEST_VARS.defineSeated=true
TEST_VARS.seatedPlayers={'Red','Blue','Green','Yellow'}
PlayermatApi={getPlayermats=function() return {getStateId=function()return 11 end} end}
for i=1,100 do
  getOptionsFromUI()
  assert(detectSeatedPlayers())
  assert(options.board<=2 and options.researchTrack==options.board)
end

-- Even stale base selections must allow both board faces in a random game.
local random=math.random
for stale=1,2 do
  for face=1,2 do
    getOptionsFromUI()
    options.researchTrack=stale
    math.random=function(n) return n==2 and face or 1 end
    assert(detectSeatedPlayers())
    math.random=random
    assert(options.board==face and options.researchTrack==face)
  end
end
-- With expansion tracks available, random boards still obey the printed sides.
selectOption('expeditionLeaders_components',true)
for _,pair in ipairs({{5,1},{5,2},{5,3},{5,9},{1,9},{2,9}}) do
  local board,track=pair[1],pair[2]
  selectOption('board'..board,true)
  selectOption('research'..track,true)
  for i=1,20 do
    getOptionsFromUI()
    assert(detectSeatedPlayers())
    assert(options.researchTrack>2 or options.board==options.researchTrack)
    if track~=9 then assert(options.researchTrack==track) end
  end
end
selectOption('board5',true)
clearExpansions()

-- Solo has the two Twisted Paths rival cards available but should never use
-- them when their temples are off.
BAG_GUIDS={solo='solo'}
objects.solo={}
SOLO_BOARD_ACTIONS={[3]='Spider',[4]='Owl'}
findSoloActions=function()return {temple={Spider=true,Owl=true}} end
PLAYER_VARS={Green={allZoneGuid='empty'},Yellow={allZoneGuid='empty'}}
RESEARCH_TOKENS={}
objects.empty={getObjects=function()return {}end}
TEST_VARS.seatedPlayers={'Blue'}
for i=1,100 do
  getOptionsFromUI()
  assert(detectSeatedPlayers())
  assert(options.solo and options.board<=2 and options.researchTrack==options.board)
end

-- Enumerate every draw so duplicate entries and invalid board pairings fail deterministically.
do
  local function verifyRolls(expected,board)
    for index,track in ipairs(expected) do
      for face=1,2 do
        options.board,options.researchTrack=board,nil
        local draws=0
        math.random=function(n)
          draws=draws+1
          if draws==1 then assert(n==#expected) return index end
          assert(draws==2 and n==2)
          return face
        end
        assert(detectSeatedPlayers())
        math.random=random
        local overlay=track>=3 and track<=6
        local matchingBoard=({[1]=1,[2]=2,[7]=3,[8]=4})[track]
        assert(options.researchTrack==track and options.board==(board or matchingBoard or face))
        assert(draws==((not board and overlay) and 2 or 1))
      end
    end
  end
  options.components={expeditionLeaders=true,missingExpedition=true,twistedPaths=true}
  verifyRolls({1,2,3,4,5,6,7,8})
  local soloActions=findSoloActions
  findSoloActions=function() return {temple={Spider=true}} end
  verifyRolls({1,2,3,4,5,6,7})
  findSoloActions=soloActions
  TEST_VARS.seatedPlayers={'Red','Blue','Green','Yellow'}
  verifyRolls({1,2,3,4,5,6,7,8})
  verifyRolls({1,3,4,5,6},1)
  verifyRolls({2,3,4,5,6},2)
  for board=3,4 do
    options.board,options.researchTrack=board,3
    assert(detectSeatedPlayers() and options.board==board and options.researchTrack==board+4)
  end
  for track=1,6 do
    for face=1,2 do
      options.board,options.researchTrack=nil,track
      math.random=function(n) assert(n==2) return face end
      assert(detectSeatedPlayers())
      math.random=random
      assert(options.researchTrack==track and options.board==(track<=2 and track or face))
    end
  end
  options.components={twistedPaths=true}
  verifyRolls({1,2,7}) -- Four players need more idols for Owl.
  options.components={}
  verifyRolls({1,2})
  TEST_VARS.seatedPlayers={'Blue'}
  getOptionsFromUI()
end

-- Check all idol mixes against the number of spaces in each temple layout.
for count=2,4 do
  for mask=0,7 do
    local parts={expeditionLeaders=mask%2==1, missingExpedition=mask%4>=2, twistedPaths=mask>=4}
    local total=16+(parts.expeditionLeaders and 4 or 0)+(parts.missingExpedition and 8 or 0)
      +(parts.twistedPaths and 10 or 0)
    local required={16,16,16,16+count,16+2*count,16,16+count,22+count+(count==4 and 3 or 2)}
    for track,n in ipairs(required) do
      local removed=track==8 and parts.missingExpedition and 4 or 0
      local enabled=track<=2 or (track<=4 and parts.expeditionLeaders)
        or (track>=5 and track<=6 and parts.missingExpedition) or (track>=7 and parts.twistedPaths)
      assert(SetupParts.temple(track,parts,count)==(enabled and total-removed>=n))
    end
  end
end
print('Passed pile filters, campaign overrides, leader pools, idol counts and 200 randomized solo and multiplayer base games')
loadMenu()
closeSplashScreen()
selectOption('board3',true)
assert(not a.research1Hit.interactable and not a.research9Hit.interactable)
assert(a.research9Idol.color=='#FFFFFF3D')
selectOption('board5',true)
assert(a.research9Idol.color=='#FFFFFF' and a.research9Label.color=='#382715')
selectOption('research2',true)
selectOption('board1',true)
assert(checkToggle('research1') and a.research2Hit.interactable)
checkIdol('research1')
checkIdol('research2')
selectOption('time1',true)
selectOption('leaders4',true)
selectOption('promos',false)
getOptionsFromUI()
assert(options.board==1 and options.leaders=='draft' and options.timeTracking and not options.expansions.promos)
loadMenu()
closeSplashScreen()
getOptionsFromUI()
assert(not options.board and not options.researchTrack and options.leaders=='random' and not options.timeTracking and options.expansions.promos)
assert(checkToggle('staff3') and a.research2Hit.interactable)
manualSeats={Blue=true}
Campaign.styleHistory(false)
Campaign.setHistoryVisible(false)
assert(a.continueMenu.offsetXY=='0 0')
Campaign.setHistoryVisible(true)
assert(not a.continueMenu.active and a.historyPanel.active and a.historyPanel.offsetXY=='0 0')
a.storyMap.active=true
Campaign.setHistoryVisible(true)
assert(not a.historyContent.active and a.storyMap.offsetXY=='0 0')
campaignCodeDone()
assert(a.continueMenu.active and not a.historyPanel.active and not a.storyMap.active)
manualSeats=nil
round=1
soloSetupPending=true
loadMenu()
assert(not a.SplashScreen.active and not a.optionsMenu.active and a.soloMenu.active)
assert(not a.soloBack.active and a.soloStart.offsetXY=='0 16')
soloSetupPending=false
round=0
TEST_VARS.hideSplash=true
loadMenu()
assert(not a.SplashScreen.active and a.optionsMenu.active)
local launched
startLuaCoroutine=function(_,name) launched=name end
getObjectByTag=function() return {getStateId=function()return 1 end} end
-- Standard solo asks before any board or leader setup. The last slider moved wins.
TEST_VARS.defineSeated=false
Player={getPlayers=function()return {{color='Red'}} end}
menuStart(nil,'2')
assert(not launched and not setupInProgress and not a.optionsMenu.active and a.soloMenu.active)
assert(a.soloMenu.width==a.optionsMenu.width and a.soloMenu.height==a.optionsMenu.height)
assert(a.soloMenuTitle.text=='Choose Rival Strength' and a.soloStart.text=='Start Game')
assert(a.soloBack.onClick=='menuOptions' and a.soloStart.onClick=='menuStartSolo')
assert(tonumber(a.objectiveSlider.value)==3 and tonumber(a.objectiveSlider.maxValue)==4)
assert(images.arnakJewel:find('E6F33CD8BB661A571DCB183740B1510FB3BAF0D8'))
assert(images.arnakArrowhead:find('B29A083BA9F234815232969D3D56BA1E643BFD39'))
assert(images.arnakCoin:find('F80B3376B4F669D3006E52FE72E2FC8F66ED2086'))
local function checkTrack(id,art,y)
  local slider,token,fill=a[id],a[id..'Token'],a[id..'Fill']
  local selected=tonumber(slider.value)
  local step=108
  local rail=a[id..'Rail']
  assert(rail.width==step*tonumber(slider.maxValue) and slider.width==rail.width+20)
  assert(rail.offsetXY:match('^%S+')=='228' and slider.offsetXY:match('^%S+')=='218')
  assert(token.image==art and token.preserveAspect and not token.raycastTarget)
  local x,top=token.offsetXY:match('^(%S+) (%S+)$')
  local center=tonumber(x)+token.width/2-(id=='purpleSlider' and 7 or 0)
  assert(center==228+selected*step and tonumber(top)-token.height/2==-y)
  assert(fill.active==(selected>0) and tonumber(fill.width)==math.max(1,selected*step))
  for tick=0,tonumber(slider.maxValue) do
    local label=a[id..'Tick'..tick]
    assert(tonumber(label.offsetXY:match('^%S+'))+label.width/2==228+tick*step)
    assert(label.fontStyle==(tick==selected and 'Bold' or 'Normal'))
  end
end
local function checkTracks()
  checkTrack('redSlider','arnakJewel',102)
  checkTrack('purpleSlider','arnakArrowhead',188)
  checkTrack('objectiveSlider','arnakCoin',274)
end
checkTracks()
local function adjust(id,value)
  _G[a[id].onValueChanged](nil,tostring(value),id)
  local red,purple=tonumber(a.redSlider.value),tonumber(a.purpleSlider.value)
  assert(red+purple<=5 and tonumber(a[id].value)==value)
  assert(a.greenText.text=='Green Actions: '..(5-red-purple))
  assert(a.rivalDifficulty.text=='Difficulty: '..(red+2*purple)..' / 10')
  checkTracks()
end
for i=0,5 do
  for j=0,5 do
    adjust('redSlider',i)
    adjust('purpleSlider',j)
    assert(tonumber(a.redSlider.value)==math.min(i,5-j))
    adjust('redSlider',i)
    assert(tonumber(a.purpleSlider.value)==math.min(j,5-i))
  end
end
adjust('redSlider',5)
adjust('purpleSlider',1)
assert(tonumber(a.redSlider.value)==4)
adjust('purpleSlider',5)
adjust('redSlider',1)
assert(tonumber(a.purpleSlider.value)==4)
adjust('purpleSlider',2)
assert(tonumber(a.redSlider.value)==1)
for i=0,4 do adjust('objectiveSlider',i) end
menuOptions()
menuStartSolo()
assert(not launched and a.optionsMenu.active and not a.soloMenu.active)
menuStart(nil,'2')
assert(a.soloMenu.active and tonumber(a.objectiveSlider.value)==4)
menuStartSolo()
assert(launched=='setupGame' and not a.soloMenu.active and not options.campaign)
-- Exercise the actual handoff after market setup. No second button press.
options.solo=true
options.board=1
SOLO_BOARD_ACTIONS={}
BAG_GUIDS.solo='solo'
solo={objectives='objectives'}
local taken,shuffled,dealt,acted=0,0,0,0
local bag={takeObject=function(p)assert(p.guid=='objectives') taken=taken+1 end}
getObjectFromGUID=function(id)
  if id=='solo' then return bag end
  assert(id=='objectives')
  return {shuffle=function()shuffled=shuffled+1 end}
end
findSoloActions=function()return {temple={}} end
prepareRivalDeck=function(b,_,counts)
  assert(b==bag and counts[1]==2 and counts[2]==1 and counts[3]==2)
end
seatedPlayerColors={'Blue','Red'}
dealStartingHand=function(c)assert(c=='Blue') dealt=dealt+1 end
rivalTurnCoroutine=function()acted=acted+1 end
broadcastToAll=noop
local function finishMarket()
""" + part('    soloSetupPending = true', '  else\n    local hotseatCovered') + """
end
finishMarket()
assert(launched=='menuStartSoloCoroutine' and not a.soloMenu.active and not soloSetupPending)
assert(options.objectives==4 and menuStartSoloCoroutine()==1)
assert(taken==1 and shuffled==1 and dealt==1 and acted==1)
-- Old saves at the previous prompt can still start without rebuilding the board.
round=1
soloSetupPending=true
setupInProgress=true
adjust('objectiveSlider',0)
menuStartSolo()
assert(options.objectives==0 and menuStartSoloCoroutine()==1)
assert(taken==1 and shuffled==1 and dealt==2 and acted==2)
round=0
-- Manual and draft show the rival page only once, before choosing leaders.
local function testDraft()
  local seats={'Blue'}
  getSeatedPlayers=function()return seats end
  seatPlayersForSetup=function()return true end
  getPlayerName=function(c)return Player[c].steam_name end
  Player.Blue={color='Blue',steam_name='Juice',steam_id='1'}
  Player.Red={color='Red',steam_name='Second',steam_id='2'}
  Turns.getTurnOrder=getSeatedPlayers
  Turns.turn_color='Blue'
  Time={time=0}
  local function art(prefix,n) return {CustomImage={ImageURL=prefix..n}} end
  local ref=art('page',1)
  ref.States={}
  for n=2,16 do ref.States[tostring(n)]=art('page',n) end
  BAG_GUIDS.leaderRef='refs'
  getObjectFromGUID=function(guid)
    assert(guid=='refs')
    return {getData=function()return {ContainedObjects={ref}} end}
  end
  PLAYERMAT_STATE_TO_LEADER=manualLeaderNames
  local boards={}
  for _,color in ipairs(COLOR_LIST) do
    local state=1
    local board={interactable=true}
    board.getStateId=function()return state end
    board.setState=function(n)state=n return board end
    board.getData=function()
      local d=art('mat',state)
      d.States={}
      for n=1,8 do if n~=state then d.States[n]=art('mat',n) end end
      return d
    end
    boards[color]=board
  end
  PlayermatApi.getPlayermats=function(c)return boards[c] end
  local function prepare()
    assert(launched=='prepareLeaderDraftCoroutine')
    local co=coroutine.create(prepareLeaderDraftCoroutine)
    local ok,v=coroutine.resume(co)
    assert(ok,v)
    if coroutine.status(co)=='suspended' then ok,v=coroutine.resume(co) end
    assert(ok and v==1,v)
    assert(a.leaderDraftBlue.active and not a.soloMenu.active and not a.optionsMenu.active)
    assert(a.leaderDraftBlueTitle.text=='Draw 2, Pick 1' and a.leaderDraftBluePrompt.text=='Juice, choose your leader.')
    assert(a.leaderDraftBlue.width==a.optionsMenu.width and a.leaderDraftBlue.height==a.optionsMenu.height)
    assert(not a.leaderDraftBlueAid.active and not boards.Blue.interactable)
    assert(a.leaderDraftBlue1Idol.color==a.leaderDraftBlue2Idol.color)
    assert(clicks.advanceLeaderDraft and clicks['viewDraftAid(0)'])
  end
  local function choose(color)
    local prefix='leaderDraft'..color
    local player=Player[color]
    for i,n in ipairs(leaderDraftOffers[color]) do
      local row=prefix..i
      assert(a[row..'Name'].text==manualLeaderNames[n])
      assert(images[a[row..'Mat'].image]=='mat'..n)
      assert(a[row..'Pick'].onClick=='pickDraftLeader('..i..')')
      assert(a[row..'View'].active and a[row..'View'].onClick=='viewDraftAid('..i..')')
      local old=boards[color].getStateId()
      local pick=leaderDraftPicks[color]
      viewDraftAid(player,tostring(i))
      assert(a[prefix..'Aid'].active)
      for j=1,2 do assert(images[a[prefix..'Sheet'..j].image]=='page'..(2*n-2+j)) end
      viewDraftAid(player,'0')
      assert(not a[prefix..'Aid'].active and a[prefix].active)
      assert(leaderDraftPicks[color]==pick and boards[color].getStateId()==old)
      pickDraftLeader(player,tostring(i))
      assert(boards[color].getStateId()==n and a[row..'Idol'].color=='#FFFFFF')
      assert(a[prefix..(3-i)..'Idol'].color=='#00000040')
    end
    advanceLeaderDraft(player)
    assert(not a[prefix].active)
  end
  prepare()
  choose('Blue')
  assert(launched=='setupGame' and boards.Blue.interactable and not a.soloMenu.active)
  setupInProgress=false
  seats={'Blue','Red'}
  Player.getPlayers=function()return {Player.Blue,Player.Red} end
  menuOptions()
  menuStart(nil,'2')
  prepare()
  assert(a.leaderDraftBlue.visibility=='Blue' and not a.leaderDraftRed.active)
  viewDraftAid(Player.Red,'1')
  pickDraftLeader(Player.Red,'1')
  assert(not a.leaderDraftBlueAid.active and not leaderDraftPicks.Blue)
  choose('Blue')
  assert(a.leaderDraftRed.active and a.leaderDraftRed.visibility=='Red')
  choose('Red')
  assert(launched=='setupGame' and boards.Blue.interactable and boards.Red.interactable)
  setupInProgress=false
  menuOptions()
  seats={'Blue'}
  print('Passed solo and multiplayer drafts, player mat previews and two-page leader aids')
end
for _,mode in ipairs({'leaders2','leaders4'}) do
  launched=nil
  menuOptions()
  selectOption(mode,true)
  menuStart(nil,'2')
  assert(not launched and a.soloMenu.active and a.soloStart.text=='Continue')
  menuStartSolo()
  assert(launched==(mode=='leaders2' and 'prepareLeaderSelectionCoroutine' or 'prepareLeaderDraftCoroutine'))
  if mode=='leaders4' then
    testDraft()
  else
    setupInProgress=false
    menuStart(nil,'4')
  end
  assert(launched=='setupGame' and not a.soloMenu.active)
  setupInProgress=false
end
menuOptions()
selectOption('leaders1',true)
Player.getPlayers=function()return {{color='Blue'},{color='Red'}} end
launched=nil
menuStart(nil,'2')
assert(launched=='setupGame' and not a.soloMenu.active)
setupInProgress=false
menuOptions()
menuStart(nil,'1')
assert(launched=='prepareLeaderSelectionCoroutine' and options.campaign and not a.optionsMenu.active)
print('Passed splash, defaults, 512 expansion mixes, centering, saved game, skip splash and both setup actions')
""")

# TTS announces its chosen color before onPlayerTurn can redirect it.
LuaRuntime().execute("""
local COLOR_LIST={'Blue','Red','Yellow','Green'}
local seatedPlayerColors={'Blue','Red','Yellow'}
local Player={
  Blue={color='Blue',steam_name='Juice',steam_id='1'},
  Red={color='Red',steam_name='Maggie',steam_id='1'},
  Yellow={color='Yellow',steam_name='Pat',steam_id='1'}
}
local tents={Blue={},Red={},Yellow={}}
local doneLoading,round,turn=true,1,'Blue'
local options,Time,Turns={},{time=0},{turn_color='Blue',enable=true,type=1}
local function hotseatColor() return Player.Blue.steam_id==Player.Red.steam_id and Turns.turn_color end
local function getTent(c) return tents[c] end
local function getSeatedPlayers() return seatedPlayerColors end
local function isSeated(c) return tents[c]~=nil end
local function getPlayerName(c) return Player[c].steam_name end
local function broadcastToColor() end
local covers,locks,clocks,refills={},{},{},0
local starts,confirm,pending=0,nil,nil
local Campaign={lastRound=function() return 5 end,finish=function() end}
local function updateRoundButton() end
local function getRivalDrawStack() return nil end
local function broadcastToAll() end
local function findRivalButton() return nil end
for _,p in pairs(Player) do
  p.getHandObjects=function() return {} end
  p.showConfirmDialog=function(_,callback) confirm=callback end
end
local UI={setAttribute=function(id,key,value)
  if id=='openingHotseatTitle' then table.insert(covers,value) end
end}
local Hotseat={refresh=function() table.insert(locks,turn) end}
local function editClockQueue(c,paused) if not paused then table.insert(clocks,c) end end
local function startLuaCoroutine(_,name)
  if name=='nextRoundCoroutine' then starts=starts+1 return end
  assert(name=='refillRowCoroutine')
  refills=refills+1
end
local Wait={time=function(f) f() end,condition=function(f,ready)
  if ready() then f() else pending=f end
end}
Turns.getTurnOrder=function()
  return Turns.type==2 and Turns.order or seatedPlayerColors
end
Turns.getNextTurnColor=function()
  local order=Turns.getTurnOrder()
  for i,c in ipairs(order) do
    if c==Turns.turn_color then return order[i%#order+1] end
  end
  error('Active seat missing from turn order')
end
""" + part('local hotseatCoverSteamId', 'local function waitForOpeningHotseat') + part(
    'local roundReady = false', '-- Keep the scoring button') + part(
    'refreshRoundControls = function()', '-- MARK: ROUNDS') + part(
    'function nextRoundButton(', '-- MARK: SCORING') + part(
    'local lastTurnEnd =', 'function onObjectEnterContainer(') + """
local announced={}
local function endTurn()
  Time.time=Time.time+10
  local previous,current=Turns.turn_color,Turns.getNextTurnColor()
  for step=1,3 do
    table.insert(announced,current)
    Turns.turn_color=current
    onPlayerTurn(Player[current],Player[previous])
    if Turns.turn_color==current then return end
    previous,current=current,Turns.turn_color
  end
  error('Turn cycle did not stop')
end
tents.Blue.is_face_down=true
endTurn()
endTurn()
endTurn()
assert(table.concat(covers,',')=="Maggie's Turn,Pat's Turn,Maggie's Turn",table.concat(covers,','))
assert(table.concat(announced,',')=='Red,Yellow,Red',table.concat(announced,','))
assert(turn=='Red' and Turns.turn_color=='Red')
assert(table.concat(locks,',')=='Red,Yellow,Red')
assert(table.concat(clocks,',')=='Red,Yellow,Red' and refills==3)
-- Only Maggie remains. She still gets a refill without another handoff.
tents.Yellow.is_face_down=true
Hotseat.syncTurnOrder()
assert(Turns.getNextTurnColor()=='Red')
endTurn()
assert(turn=='Red' and Turns.turn_color=='Red' and #covers==3 and refills==4)
assert(#locks==4 and #clocks==4)
tents.Red.is_face_down=true
assert(starts==0 and not roundReady)
-- End Turn can beat the normal 0.4-second round readiness check.
endTurn()
assert(#covers==3 and #locks==4 and refills==4)
assert(starts==1 and setupInProgress and not roundReady)
endTurn()
assert(starts==1)
setupInProgress=false
-- Once tents are reset Juice can take turns again.
round=2
Hotseat.restoreTurnOrder()
assert(Turns.type==1 and not Hotseat.fullOrder)
for _,tent in pairs(tents) do tent.is_face_down=false end
Turns.turn_color='Yellow'
endTurn()
assert(turn=='Blue' and covers[4]=="Juice's Turn" and refills==5)
-- Maggie passes on her own turn. Her name must not appear on the next lap.
announced={}
endTurn()
tents.Red.is_face_down=true
Hotseat.syncTurnOrder()
assert(Turns.turn_color=='Red' and Turns.getNextTurnColor()=='Yellow')
endTurn()
endTurn()
endTurn()
assert(table.concat(announced,',')=='Red,Yellow,Blue,Yellow')
tents.Red.is_face_down=false
Hotseat.syncTurnOrder()
assert(Turns.type==1)
-- A custom sequence survives a pass and subsequent tent correction.
Turns.type,Turns.order=2,{'Yellow','Red','Blue'}
tents.Red.is_face_down=true
Hotseat.syncTurnOrder()
assert(table.concat(Turns.order,',')=='Yellow,Blue')
local filtered=Turns.order
Hotseat.syncTurnOrder()
assert(Turns.order==filtered)
tents.Red.is_face_down=false
Hotseat.syncTurnOrder()
assert(Turns.type==2 and table.concat(Turns.order,',')=='Yellow,Red,Blue')
-- A regular online table keeps its own native turn order.
Player.Red.steam_id='2'
Player.Yellow.steam_id='3'
tents.Red.is_face_down=true
Hotseat.syncTurnOrder()
assert(not Hotseat.fullOrder and table.concat(Turns.order,',')=='Yellow,Red,Blue')
print('Passed hotseat announcements, handoffs, consecutive passes, undo and turn order reset')
-- Tents alone and the opening turn event never advance a multiplayer round.
for _,tent in pairs(tents) do tent.is_face_down=true end
refreshRoundControls()
onPlayerTurn(Player.Blue,nil)
assert(roundReady and starts==1)
-- A busy market delays setup. Recheck the tents when it settles.
movingRow=true
endTurn()
assert(pending and starts==1)
tents.Blue.is_face_down=false
movingRow=false
pending()
assert(starts==1)
tents.Blue.is_face_down=true
movingRow=true
endTurn()
movingRow=false
pending()
assert(starts==2 and setupInProgress)
setupInProgress=false
-- The existing unplayed card confirmation still applies.
round=3
Player.Blue.getHandObjects=function() return {{type='Card'}} end
endTurn()
assert(confirm and starts==2)
confirm()
assert(starts==3 and setupInProgress)
setupInProgress=false
Player.Blue.getHandObjects=function() return {} end
-- Final scoring, standard solo and campaign review remain manual.
round=5
endTurn()
refreshRoundControls()
assert(starts==3 and roundReady)
round=4
options.solo=true
endTurn()
assert(starts==3 and roundReady)
options.campaign=true
endTurn()
assert(starts==3 and roundReady)
options.campaign=false
nextRoundButton(nil,'Blue')
assert(starts==4)
print('Passed last End Turn setup, market delay, hand warning, scoring and solo review')
""")

# Campaign Hotseat must move TTS's hand and the tabletop End Turn together.
LuaRuntime().execute("""
local function noop()end
local doneLoading,round,turn=true,1,'Green'
local setupInProgress,rivalBusy,roundReady=false,false,false
local options={campaign=true,solo=true}
local seatedPlayerColors={'Blue','Green','Red'}
local Player={Blue={color='Blue',steam_id='1'},Green={color='Green',steam_id='1'}}
local Hotseat={refresh=noop}
local function isSeated(c)return Player[c]~=nil or c=='Red' end
local function getPlayerName(c)return c end
local function getTent(c)return Player[c] end
local function isStandardSolo()return false end
""" + part('local pendingTentResets', 'local function roundComplete()') + """
local function setupButtonsMisc()end
local function componentUiToggleLabel()return 'Hide UI' end
local announced={}
local function broadcastToAll(msg,color)table.insert(announced,color) end
local function broadcastToColor()end
local Wait={time=noop}
local Time={time=0}
local Turns={enable=false,skip_empty_hands=true,type=1,order={}}
local active='Blue'
-- Fire the native event even when the script sets the seat.
setmetatable(Turns,{
 __index=function(_,k)if k=='turn_color' then return active end end,
 __newindex=function(t,k,v)
  if k~='turn_color' then rawset(t,k,v) return end
  assert(t.enable and Player[v])
  local prev=active
  active=v
  -- TTS announces a handoff before Lua can redirect it.
  if prev~=v then table.insert(announced,v) end
  onPlayerTurn(Player[v],Player[prev])
 end
})
local function nativeEndTurn()
 for i,c in ipairs(Turns.order) do
  if c==active then
   Turns.turn_color=Turns.order[i%#Turns.order+1]
   return
  end
 end
 error('Missing active campaign seat')
end
local PLAYER_VARS,zones={},{}
local BUTTON_BLOCK_GUID='block'
zones.block={createButton=noop}
local buttonLabelsRival={ready='End Turn',busy='Rival Turn'}
for _,c in ipairs(seatedPlayerColors) do
 PLAYER_VARS[c]={playAreaZoneGuid=c}
 local button
 zones[c]={
  getGUID=function()return c end,
  getScale=function()return {42,2,10} end,
  getPosition=function()return {x=50} end,
  getButtons=function()return {button} end,
  createButton=function(b) assert(not button) b.index=0 button=b end,
  removeButton=function()button=nil end,
  editButton=function(b)button.label=b.label end
 }
end
local function getObjectFromGUID(id)return zones[id] end
local starts,refills,rivals=0,0,0
local delayBot=false
local botHasCards=true
local function getRivalDrawStack()return botHasCards end
local function refreshRoundControls()end
local function refillRowCoroutine()refills=refills+1 end
local function startLuaCoroutine(_,name)
 assert(name=='campaignEndTurnCoroutine')
 starts=starts+1
end
"""+part('function Hotseat.isCoop()', 'local function waitForOpeningHotseat')+part(
 'function setupButtons()', 'function getRightMostEmptyDarkTabletSpot(')+part(
 'local function getRivalButtonZone(', 'refreshRoundControls = function()')+part(
 'local lastTurnEnd =', 'function onObjectEnterContainer(')+part(
 'function beginCampaignTurn(', 'function rivalTurnCoroutine()')+part(
 'function rivalTurnButton(', '-- MARK: UTIL')+part(
 'function rivalTurnCoroutine()', '  if isStandardSolo() then editClockQueue')+"""
 rivals=rivals+1
 if delayBot then return 1 end
 finishRivalTurn()
 return 1
end
local function check(color,total)
 assert(turn==color and active==color and not rivalBusy)
 assert(starts==total and refills==total)
 for _,seat in ipairs(seatedPlayerColors) do
  local b=zones[seat].getButtons()[1]
  if seat==color then assert(b and b.label=='End Turn') else assert(not b) end
 end
end
-- Online co-op and solo stay scripted.
Player.Green.steam_id='2'
setupButtons()
assert(not Turns.enable and not Hotseat.campaignTurns)
seatedPlayerColors={'Blue','Red'}
turn='Blue'
setupButtons()
assert(not Turns.enable and not Hotseat.campaignTurns)
seatedPlayerColors={'Blue','Green','Red'}
Player.Green.steam_id='1'
turn='Green'
setupButtons()
assert(Turns.enable and not Turns.skip_empty_hands and table.concat(Turns.order,',')=='Green')
check('Green',0)
announced={}
beginCampaignTurn('Blue')
check('Blue',0)
rivalTurnButton(zones.Blue,'Blue')
rivalTurnButton(zones.Blue,'Blue')
assert(starts==1 and rivalBusy)
campaignEndTurnCoroutine()
check('Green',1)
-- Green ends via the on-screen button. Inspect the hand AND the announcement
-- before the coroutine starts, during the bot action, and after completion.
delayBot=true
nativeEndTurn()
assert(starts==2 and rivalBusy)
assert(active=='Green' and table.concat(announced,',')=='Blue,Green','Early handoff before rival')
campaignEndTurnCoroutine()
assert(rivals==1 and rivalBusy and active=='Green')
assert(zones.Red.getButtons()[1].label=='Rival Turn' and not zones.Blue.getButtons()[1])
nativeEndTurn()
rivalTurnButton(zones.Green,'Green')
assert(starts==2 and active=='Green' and table.concat(announced,',')=='Blue,Green')
delayBot=false
finishRivalTurn()
check('Blue',2)
assert(rivals==1 and table.concat(announced,',')=='Blue,Green,Blue')
-- Joseph passes. Keep him until End Turn, then exclude him before TTS announces anyone.
Player.Blue.is_face_down=true
Hotseat.syncTurnOrder()
assert(#Turns.order==2)
nativeEndTurn()
campaignEndTurnCoroutine()
check('Green',3)
assert(table.concat(Turns.order,',')=='Green')
announced={}
nativeEndTurn()
assert(starts==4 and rivalBusy)
campaignEndTurnCoroutine()
check('Green',4)
rivalTurnButton(zones.Green,'Green')
campaignEndTurnCoroutine()
check('Green',5)
assert(rivals==3 and table.concat(announced,',')=='Green,Green')
-- Reopening a save with one remaining player must preserve the pass.
setupButtons()
assert(table.concat(Turns.order,',')=='Green')
Player.Blue.is_face_down=false
Hotseat.syncTurnOrder()
-- Blue is back, but the bot still goes first.
assert(table.concat(Turns.order,',')=='Green')
-- Check the opposite seat passing with the table button.
Player.Green.is_face_down=true
rivalTurnButton(zones.Green,'Green')
campaignEndTurnCoroutine()
check('Blue',6)
assert(table.concat(Turns.order,',')=='Blue')
announced={}
nativeEndTurn()
campaignEndTurnCoroutine()
check('Blue',7)
assert(rivals==5 and table.concat(announced,',')=='Blue')
roundReady=true
nativeEndTurn()
check('Blue',7)
Hotseat.restoreTurnOrder()
assert(table.concat(Turns.order,',')=='Blue,Green')
roundReady=false
Player.Green.is_face_down=false
-- A bot opening a new round also holds the seat through its last card.
delayBot=true
rivalTurnCoroutine()
botHasCards=false
announced={}
nativeEndTurn()
assert(starts==7 and active=='Blue' and #announced==0)
finishRivalTurn()
check('Blue',7)
-- With the bot out of cards, both human handoffs proceed normally.
delayBot=false
announced={}
nativeEndTurn()
campaignEndTurnCoroutine()
check('Green',8)
nativeEndTurn()
campaignEndTurnCoroutine()
check('Blue',9)
assert(rivals==6 and table.concat(announced,',')=='Green,Blue')
print('Co-op Hotseat opening, table and native turns, rival, passes and round review passed')
""")

# Exercise the real + callbacks, including payment before rewards and campaign encounters.
mat_source=(Path(__file__).resolve().parents[1]/'src/playermat/PlayermatApi.ttslua').read_text(encoding='utf8')
LuaRuntime().execute("""
local vec={}
function Vector(x,y,z) return setmetatable({x=x,y=y,z=z},vec) end
vec.__add=function(a,b)return Vector(a.x+b.x,a.y+b.y,a.z+b.z)end
vec.__sub=function(a,b)return Vector(a.x-b.x,a.y-b.y,a.z-b.z)end
vec.__index={setAt=function(v,k,n)v[k]=n return v end}
local function noop()end
local function same(v)return v end
local messages, objects, deck, blocked, noPawn, failAt
local balance, trashed, moves, encounters, draws, fears, jewels
local function log(m)messages[#messages+1]=m end
local function saw(s)return table.concat(messages," "):find(s,1,true)~=nil end
local printToAll,broadcastToAll,broadcastToColor=log,log,function(m,c)assert(c=='Blue') log(m)end
local Hotseat={actor=function()return 'Blue' end,log=noop}
local getPlayerName=same
local PLAYER_VARS={Blue={resourceBags={s='s',c='c'}}}
local function getObjectFromGUID(k)
 return {getQuantity=function()return balance[k] end,takeObject=function()
  if balance[k]==failAt then return end
  assert(balance[k]>0)
  balance[k]=balance[k]-1
  return k
 end,putObject=function(token)assert(token==k) balance[k]=balance[k]+1 end}
end
local function getObjectsWithAllTags(tags)
 assert(tags[1]=='Trash' and tags[2]=='Blue')
 return {{putObject=function(k)trashed=trashed+1 end}}
end
local Campaign={claimEncounter=function(c)assert(c=='Blue') encounters=encounters+1 end}
local doneLoading=true
local function isSeated(c)return c=='Blue' end
local function getAvailableArcheologist()
 if not noPawn then return {setPositionSmooth=function()moves=moves+1 end} end
end
local SearchLib={inArea=function()return objects end,atPosition=function(_,kind)
 if kind=='isPawnOrBlocked' then return blocked and {{hasTag=function()return true end}} or {} end
 assert(kind=='isCardOrDeck')
 return {deck}
end}
local PlayermatApi={getZonePosition=function(c,z) assert(c=='Blue' and z=='Deck')return {} end}
local function getFearCard(c)assert(c=='Blue') fears=fears+1 end
local function hasMinersHelmetActive()return false end
local function gainResource(k,c)assert(c=='Blue' and k=='j') jewels=jewels+1 end
local RESOURCE_LABELS={j='jewel'}
local function listToText(l)return table.concat(l,', ')end
local BoardSpaces={moves={},sites={},buttons={}}
function BoardSpaces.hide(n)BoardSpaces.buttons[n].hidden=true end
local board={createButton=function(b) BoardSpaces.buttons[b.click_function]=b end}
local convertGlobalPosToBoard=same
local boardButtonIndex=0
local pawnY=2
local options={campaign=true,chapter=1}
"""+mat_source[mat_source.index('  function PlayermatApi.drawCard('):mat_source.index('  function PlayermatApi.getZonePosition(')]+part(
 'MAIN_BOARD_DATA ', 'solo                        = {')+part('function BoardSpaces.availablePawn(', 'function getSitePawns(')+part(
 'function getBoardFuncName()', 'function convertGlobalPosToBoard(')+part('TEXT_REWARDS = {','local function getRivalButtonZone(')+"""
local function reset(s,c,map)
 balance={s=s,c=c}
 messages,objects,deck={}, {}, nil
 blocked,noPawn,failAt=false,false,nil
 trashed,moves,encounters,draws,fears,jewels=0,0,0,0,0,0,0
 local data=MAIN_BOARD_DATA[map or 'base']
 local isSpiderTemple=map=='spider'
"""+part('  -- camp site buttons','  -- buy buttons')+"""
end
local function click(key,alt)
 local name=BoardSpaces.sites[key].moveName
 _G[name](board,'Green',alt)
end
for _,map in ipairs({'base','spider','owl'}) do
 reset(9,4,map)
 click('1:1')
 click('1:1')
 assert(balance.s==6 and moves==1 and saw('3 compasses') and saw('travel cost'))
 click('2:1')
 assert(balance.s==0 and balance.c==4 and trashed==9 and encounters==2 and saw('6 compasses'))
end
reset(3,1,'owl')
click('1:5')
assert(moves==0 and trashed==0 and balance.s==3 and balance.c==1 and saw('2 coins'))
balance.c=2
click('1:5')
assert(moves==1 and balance.s==0 and balance.c==0 and trashed==5)
reset(2,0)
objects={{hasTag=function(t)return t=='idol' end,getGMNotes=function()error('reward before payment')end}}
click('1:1')
assert(moves==0 and encounters==0 and balance.s==2 and saw('Right-click'))
objects={}
click('1:1',true)
assert(moves==1 and encounters==1 and trashed==0 and saw('manually') and saw('travel cost'))
reset(6,0)
noPawn=true
click('2:1')
noPawn,blocked=false,true
click('2:1')
blocked,failAt=false,4
click('2:1')
assert(balance.s==6 and moves==0 and trashed==0 and encounters==0 and saw('payment failed'))
-- A manually placed site is a revisit even before the board scan runs.
reset(6,0)
objects={{hasTag=function(t)return t=='site1'end,getGMNotes=function()return 'fdj'end}}
deck={deal=function(n,c)assert(n==1 and c=='Blue')draws=draws+1 return true end}
click('1:1')
assert(balance.s==6 and moves==1 and trashed==0 and draws==1 and fears==1 and jewels==1)
assert(saw('draws 1 card') and saw('Fear card') and saw('1 jewel') and not saw('manually'))
messages,deck={},nil
deliverRewards('Blue',nil,'d')
assert(saw('No card drawn') and not saw('draws 1 card'))
messages,deck={},{deal=function()return false end}
deliverRewards('Blue',nil,'d')
assert(saw('draw 1 card manually') and not saw('draws 1 card'))
print('Discovery costs, travel reminders, manual payments, revisits and reward draws passed')
""")


# Run the actual Chapter 2 transition with four cards still in hand.
LuaRuntime().execute("""
local function noop() end
local function empty() return {} end
local function zone(objects) return {getObjects=function()return objects end} end
local played={}
local zones={play=zone(played),all=zone({}),discard=zone({}),rival=zone({})}
function getObjectFromGUID(id) return zones[id] end
options={solo=true,campaign=true,chapter=2,staff=1,objectives=0,playerBoards={Blue=5}}
seatedPlayerColors={'Blue','Red'}
PLAYER_VARS={Blue={pawns={},playAreaZoneGuid='play',allZoneGuid='all'},Red={}}
solo={pawns={},deckPositions={{}},zones={discard='discard',deck='rival'}}
TOKEN_GUIDS={food={}}
Hotseat={restoreTurnOrder=noop,refresh=noop}
Campaign={refreshPigeons=noop}
wait,refillRowCoroutine,resolveFearFromGuardians=noop,noop,noop
getObjectsWithTag,getStaff,isStandardSolo=empty,noop,noop
drawCard,drawCardFromPosition,getMarketPos,exile=noop,noop,noop,noop
facedown={}
local groups,shuffles,placed,draws,started,warnings,failGroup
local pile={type='Deck',isDestroyed=function()return false end,shuffle=function()shuffles=shuffles+1 end}
function group(cards)
 groups=groups+1
 if failGroup or #cards<2 then return {} end
 return {pile}
end
PlayermatApi={getZonePosition=function(c,z)assert(c=='Blue' and z=='Deck') return 'draw' end}
DeckLib={placeOrMergeIntoDeck=function(obj,pos,rot,below,shuffle)
 assert(not placed and pos=='draw' and rot==facedown and below and not shuffle)
 placed=obj
end}
Player={Blue={getHandObjects=function()return {1,2,3,4} end}}
SearchLib={atPosition=function()
 return {{type='Deck',getQuantity=function()return 6 end,deal=function(n,c)
  assert(c=='Blue') draws=draws+n
 end}}
end}
function getPlayerName(c)return c end
function broadcastToAll(msg)
 if msg:find('manually') then warnings=warnings+1 end
end
function beginCampaignTurn(c)assert(c=='Blue') started=true end
local tent={isDestroyed=function()return false end,setAngularVelocity=noop}
function getTent(c) if c=='Blue' then return tent end end
""" + part('local pendingTentResets', 'local function roundComplete()') + part(
 'local NOT_IN_DECK_TAGS', 'function nextRoundButton(') + part(
 'local function nextCampaignSeat(', 'function Hotseat.restoreTurnOrder(') + part(
 'local function finishRivalTurn()', 'function rivalHandleSpiderTempleAction()') + """
for _,count in ipairs({0,1,3,2}) do
 round,startPlayerIndex,soloStatus=3,2,{}
 groups,shuffles,placed,draws,started,warnings,failGroup=0,0,nil,0,false,0,count==2
 played={}
 zones.play=zone(played)
 for i=1,count do
  played[i]={type='Card',getTags=empty,getGMNotes=function()return 'item' end,
    setRotation=function(r)assert(r==facedown)end}
 end
 assert(nextRoundCoroutine()==1 and round==4 and started and not setupInProgress)
 assert(draws==1 and groups==(count>1 and 1 or 0))
 assert(shuffles==(count==3 and 1 or 0) and warnings==(failGroup and 1 or 0))
 if count==1 then assert(placed==played[1])
 elseif count==3 then assert(placed==pile)
 else assert(not placed) end
end
print('Passed Chapter 2 Round 4 cleanup with zero, one, multiple and ungroupable played cards')
-- The Baroness may keep Special Delivery when ending a round with cards in hand.
options.playerBoards.Blue=3
gainResource=noop
SPECIAL_DELIVERY_GUID='49e35e'
for _,kept in ipairs({true,false}) do
 round,startPlayerIndex,soloStatus=1,2,{}
 groups,shuffles,placed,draws,started,warnings,failGroup=0,0,nil,0,false,0,false
 local hand={}
 Player.Blue.getHandObjects=function()return hand end
 local function card(id)
  return {type='Card',getGUID=function()return id end,getTags=empty,
   getGMNotes=function()return 'item' end,setRotation=noop}
 end
 local delivery=card(SPECIAL_DELIVERY_GUID)
 zones[SPECIAL_DELIVERY_GUID]=delivery
 delivery.getTags=function()return {'SpecialDelivery'} end
 local returns=0
 delivery.deal=function(n,color)
  assert(n==1 and color=='Blue')
  returns=returns+1
  if not kept then table.insert(hand,delivery) end
 end
 hand={card('a'),card('b'),kept and delivery or card('c')}
 local ordinary=card('d')
 zones.play=zone({ordinary,kept and card('e') or delivery})
 assert(nextRoundCoroutine()==1 and round==2 and started and not setupInProgress)
 assert(#hand+draws==5,'Baroness ended with '..(#hand+draws)..' cards')
 assert(returns==(kept and 0 or 1) and draws==(kept and 2 or 1))
 assert(placed==(kept and pile or ordinary) and warnings==0)
end
print('Passed Baroness five-card refill with Special Delivery kept or played')
-- Chapter 2, round 4: Red opens after Blue passed in round 3.
faceup,tileY={},1
solo.deckPositions[2]={0,0,0}
setupButtonRivalTurn,refreshRoundControls=noop,noop
getObjectsWithTag=function(tag) return tag=='tent' and {tent} or {} end
getRivalDrawStack=function()return {} end
readRivalStack=function()return {{guid='a'},{guid='b',arrow='left'}} end
drawCard=function(zone,rotation)
 if zone=='rival' and rotation==faceup then
  return {getGUID=function()return 'a' end,getDescription=function()return 'item' end,
   getGMNotes=function()return 'green' end}
 end
end
zones.play=zone({})
for _,failures in ipairs({0,1,2}) do
 round,startPlayerIndex,soloStatus=3,1,{}
 started,draws,tent.is_face_down=false,0,true
 local attempts,actions,warned=0,0,false
 tent.setRotation=function(rot)
  assert(rot==faceup)
  attempts=attempts+1
  tent.is_face_down=attempts<=failures
 end
 broadcastToAll=function(msg) if msg:find('turn your tent face up') then warned=true end end
 rivalBuy=function()
  actions=actions+1
  assert(actions==1,'Rival took a second turn before Blue')
 end
 assert(nextRoundCoroutine()==1 and round==4 and started and actions==1)
 assert(attempts==math.min(failures+1,2) and warned==(failures==2))
 assert(not allPlayersPassed())
 tent.is_face_down=false
 checkTentResets(false)
 tent.is_face_down=true
 assert(allPlayersPassed() and nextCampaignSeat('Red')=='Red')
end
print('Passed round 4 rival opening with successful, delayed and stuck tent resets')
""")

# Exercise the board button callbacks and live piece scan on each board layout.
LuaRuntime().execute("""
local vec={}
function Vector(x,y,z)
  return setmetatable({x=x,y=y,z=z},vec)
end
vec.__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end
vec.__sub=function(a,b) return Vector(a.x-b.x,a.y-b.y,a.z-b.z) end
local function noop() end
local function same(p) return p end
local componentUiObjects,registerComponentUi={},noop
local getDarkTabletBucketPos=function() return Vector(0,0,0) end
local getMarketPos=function(i) return Vector(i,0,0) end
local convertGlobalPosToBoard=same
local pieces,buttons,edits={},{}
local board={
  getStateId=function()return options.board end,
  clearButtons=function() buttons={} edits=0 end,
  createButton=function(b) b.index=#buttons buttons[#buttons+1]=b end,
  getButtons=function()
    local result={}
    for i,b in ipairs(buttons) do
      local copy={}
      for k,v in pairs(b) do copy[k]=v end
      result[i]=copy
    end
    return result
  end,
  editButton=function(b)
    edits=edits+1
    local actual=buttons[b.index+1]
    actual.label,actual.width,actual.height=b.label,b.width,b.height
  end,
  isDestroyed=function()return false end
}
local function getObjectsWithTag(tag) return pieces[tag] or {} end
local function piece(pos,kind)
  local obj={type=kind or 'Generic',pos=pos,resting=true}
  obj.getPosition=function() return obj.pos end
  obj.getDescription=function() return obj.color or 'Blue' end
  obj.isDestroyed=function()return false end
  obj.isSmoothMoving=function()return obj.moving end
  obj.getLock=function()return obj.locked end
  return obj
end
local function hidden(i)
  local b=buttons[i]
  return b.width==0 and b.height==0 and b.label==''
end
local function click(i) _G[buttons[i].click_function](board,'Blue') end
local moves,placed,guardians=0,0,0
local function attemptMove(_,pos)
  moves=moves+1
  local pawn=piece(pos)
  pawn.moving=true
  pieces.pawn={pawn}
  return pawn
end
local Hotseat={actor=same}
local function isSeated()return true end
local pawnY=2.3
local function broadcastToColor()end
local function broadcastToAll()end
local function deliverRewards()return false end
local SearchLib={atPosition=function()return {} end}
function SearchLib.inArea(spot,_,size,filter)
  assert(filter=='isPawn' and spot.y==pawnY)
  local pawns={}
  for _,pawn in ipairs(pieces.pawn or {}) do
    if math.abs(pawn.pos.x-spot.x)<size.x/2 and math.abs(pawn.pos.z-spot.z)<size.z/2 then
      table.insert(pawns,pawn)
    end
  end
  return pawns
end
local DECK_ZONE_GUIDS={sites1='one',sites2='two',guardians='guardian'}
local empty
local function placeCardFromZone(zone)
  if empty then return nil end
  if zone=='guardian' then guardians=guardians+1 else placed=placed+1 end
  return {setLock=noop}
end
vec.__index={setAt=function(v,k,n) v[k]=n return v end,copy=function(v)return Vector(v.x,v.y,v.z)end}
""" + part('MAIN_BOARD_DATA ', 'solo                        = {') + part(
    'function getBoardData(', '-- Only cards placed by campaign setup') + part(
    'function BoardSpaces.availablePawn(', 'function attemptMove(') + part(
    'function getSitePawns(', 'function placeCardFromZone(') + part(
    'function getBoardFuncName()', 'function convertGlobalPosToBoard(') + """
for state=1,4 do
  pieces,options={},{board=state}
  moves,placed,guardians=0,0,0
  setupInProgress=true
  createBoardButtons(board)
  for i=11,44,3 do assert(not hidden(i) and hidden(i+1) and hidden(i+2)) end
  setupInProgress=false
  edits=0
  local data=getBoardData(board)
  assert(buttons[1].label=='+' and buttons[47].label=='Take / Buy')
  local left=data.camp[1].pos+SITE_OFFSETS.spotLeft
  local right=data.camp[1].pos+SITE_OFFSETS.spotRight
  local pawn=piece(left+Vector(0.45,0.7,0.25))
  pieces.pawn={pawn}
  BoardSpaces.refresh()
  assert(hidden(1) and not hidden(2) and edits==1)
  BoardSpaces.refresh()
  assert(edits==1)
  pawn.pos=right
  BoardSpaces.refresh()
  assert(buttons[1].label=='+' and buttons[1].width==520 and buttons[1].height==520 and hidden(2))
  pawn.held_by_color='Blue'
  pieces.blocked={piece(left)}
  BoardSpaces.refresh()
  assert(hidden(1) and not hidden(2))
  click(2)
  click(2)
  assert(moves==1 and hidden(2))
  BoardSpaces.refresh()
  assert(hidden(2))
  pieces.pawn[1].moving=false
  pieces.pawn[1].pos=data.lvl1[1].pos+SITE_OFFSETS.spotLvl1
  BoardSpaces.refresh()
  assert(not hidden(2) and hidden(11) and not hidden(12) and not hidden(13))
  local worker=pieces.pawn[1]
  worker.held_by_color='Blue'
  BoardSpaces.refresh()
  assert(not hidden(11) and hidden(12) and hidden(13))
  worker.held_by_color=nil
  worker.color='Green'
  BoardSpaces.refresh()
  click(13)
  assert(placed==0 and guardians==0 and not hidden(12) and not hidden(13))
  worker.color='Blue'
  empty=true
  click(13)
  assert(guardians==0 and not hidden(12) and not hidden(13))
  empty=false
  click(13)
  click(12)
  assert(placed==1 and guardians==1 and hidden(12) and hidden(13))
  pieces.blocked={piece(data.lvl1[2].pos+SITE_OFFSETS.spotLvl1)}
  BoardSpaces.refresh()
  assert(hidden(14) and hidden(15) and hidden(16))
  pieces.blocked={}
  BoardSpaces.refresh()
  click(14)
  BoardSpaces.refresh()
  assert(hidden(14) and hidden(15) and hidden(16))
  pieces.pawn[1].moving=false
  BoardSpaces.refresh()
  assert(not hidden(15) and not hidden(16))
  click(15)
  assert(placed==2 and guardians==1 and hidden(15) and hidden(16))
  local tile=piece(data.lvl2[1].pos,'Card')
  tile.held_by_color='Blue'
  pieces.site2={tile}
  pieces.pawn={piece(data.lvl2[1].pos+SITE_OFFSETS.spotLvl2)}
  BoardSpaces.refresh()
  assert(not hidden(11) and hidden(12) and not hidden(36) and not hidden(37))
  tile.held_by_color=nil
  tile.resting=false
  BoardSpaces.refresh()
  assert(not hidden(36))
  tile.locked=true
  BoardSpaces.refresh()
  assert(hidden(36) and hidden(37) and hidden(35))
  pieces={site1={piece(data.lvl1[3].pos,'Card')},pawn={
    piece(data.lvl1[1].pos+SITE_OFFSETS.spotLvl1),
    piece(data.lvl1[3].pos+SITE_OFFSETS.spotLvl1),
    piece(data.lvl2[1].pos+SITE_OFFSETS.spotLvl2),
    piece(data.lvl2[2].pos+SITE_OFFSETS.spotLvl2)}}

  createBoardButtons(board)
  assert(not hidden(1) and hidden(12) and hidden(16) and hidden(18) and hidden(19) and hidden(36))
  assert(not hidden(39) and not hidden(40) and buttons[47].label=='Take / Buy')
  click(39)
  assert(placed==3 and guardians==1 and hidden(39) and hidden(40))
end
print('Passed worker movement, blocked spaces, discovery buttons and board reload on all four boards')
local spot=Vector(42.77,1.6,15.33)
local snap=Vector(1.567,0.05,0.699)
local plus,worker,hints=nil,nil,0
local mat={
  getSnapPoints=function() return {{tags={'idol'}},{},{tags={'pawn'},position=snap}} end,
  getScale=function() return Vector(5.25,1,5.25) end,
  positionToWorld=function(p) assert(p==snap) return spot end,
  getButtons=function() return {{label='existing'}} end,
  createButton=function(b) plus=b end,
  editButton=function(b)
    assert(b.index==1)
    plus.width,plus.height,plus.label=b.width,b.height,b.label
  end
}
PlayermatApi={getPlayermats=function(c) assert(c=='Blue') return mat end}
function getAvailableArcheologist(c) assert(c=='Blue') return worker end
Hotseat.log=noop
broadcastToAll=function(msg)
  assert(msg:find('silver effect of an assistant available on the supply board'))
  hints=hints+1
end
doneLoading,componentUiLowered=true,false
pieces={pawn={piece(spot)}}
BoardSpaces.addSpecialist('Blue')
assert(plus.width==0 and plus.position.z==snap.z)
-- Button and snap X are mirrored on the Captain mat.
local buttonX=plus.position.x*mat.getScale().x
local pawnX=-snap.x*mat.getScale().x
assert(math.abs(buttonX-pawnX-2.65)<0.001 and buttonX<0)
local call=_G[plus.click_function]
pieces.pawn={}
BoardSpaces.refresh()
assert(plus.label=='+' and plus.width==520)
call(mat,'Blue')
assert(hints==0 and plus.width==520)
worker=piece(Vector(31,2,19))
worker.setPositionSmooth=function(p)
  assert(p.x==spot.x and p.z==spot.z and p.y==pawnY)
  worker.pos,worker.moving=p,true
end
pieces.pawn={worker}
call(mat,'Green')
assert(hints==0 and not worker.moving)
componentUiLowered=true
BoardSpaces.refresh()
call(mat,'Blue')
assert(plus.width==0 and hints==0)
componentUiLowered=false
BoardSpaces.refresh()
Hotseat.actor=function()return 'Blue' end
call(mat,'Green')
call(mat,'Green')
BoardSpaces.refresh()
assert(plus.width==0 and hints==1 and worker.moving)
worker.moving=false
BoardSpaces.refresh()
assert(plus.width==0)
pieces.pawn={}
BoardSpaces.refresh()
assert(plus.label=='+' and hints==1)
print('Captain specialist placement, owner, hint and manual occupancy passed')

-- A single assistant on a mat has a clickable center on both faces. Keep other controls intact.
local slot=Vector(44,1.5,18)
mat.getSnapPoints=function()return {{tags={'idol'}},{tags={'assistant'},position=snap}} end
mat.positionToWorld=function(p)assert(p==snap) return slot end
BoardSpaces.addAssistantSlots('Blue')
local card=piece(Vector(44,1.6,18),'Card')
local hits={{click_function='other',index=0}}
card.getButtons=function()return hits end
card.createButton=function(b)b.index=#hits hits[#hits+1]=b end
card.removeButton=function(i)table.remove(hits,i+1) end
card.hasTag=function(tag)return tag=='assistant' end
local rot=Vector(0,180,0)
card.getRotation=function()return rot:copy()end
card.setRotationSmooth=function(r)rot=r end
pieces.assistant={card,piece(slot,'Deck'),piece(slot,'Scripting')}
BoardSpaces.refresh()
BoardSpaces.refresh()
assert(#hits==3 and hits[2].position[2]>0 and hits[3].position[2]<0)
local toggle=_G[hits[2].click_function]
Hotseat.actor=same
toggle(card,'Green')
toggle(card,'Blue',true)
assert(rot.y==180)
for _,side in ipairs({0,180}) do
  rot.z=side
  toggle(card,'Blue')
  assert(rot.y==270 and rot.z==side)
  toggle(card,'Blue')
  assert(rot.y==180 and rot.z==side)
end
Hotseat.actor=function()return 'Blue' end
rot.y=269.8
toggle(card,'Green')
assert(rot.y==180)
card.held_by_color='Blue'
toggle(card,'Blue')
card.held_by_color=nil
card.pos=Vector(9,1.6,-30)
toggle(card,'Blue')
BoardSpaces.refresh()
assert(rot.y==180 and #hits==1 and hits[1].click_function=='other')
card.pos=slot
BoardSpaces.refresh()
assert(#hits==3)
print('Passed assistant click, upgrade, manual rotation, ownership, supply and drag checks')

""")

# Exercise the shared toggle and a reload with Hide UI already active.
LuaRuntime().execute(part('local componentUiLowered =', '-- MARK: GENERAL CODE') +
    part('function setupButtonsMisc()', 'function onClick_resourceBag(') + """
function Color(...) return {...} end
doneLoading=true
function isSeated() return true end
seatedPlayerColors={}
BUTTON_BLOCK_GUID='controls'
BAG_GUIDS={resources={c='coin',s='compass',a='arrow',t='tablet',j='jewel'}}
local function controls()
  local buttons={}
  return {
    createButton=function(b)
      buttons[#buttons+1]={index=#buttons, label=b.label, click_function=b.click_function,
        width=b.width,height=b.height,position=b.position or {0,0,0},color={1,1,1,1},font_color={0,0,0,1}}
    end,
    getButtons=function() return buttons end,
    getScale=function() return {y=1.5} end,
    isDestroyed=function() return false end,
    editButton=function(b)
      local copy={}
      for k,v in pairs(buttons[b.index+1]) do copy[k]=v end
      for k,v in pairs(b) do copy[k]=v end
      buttons[b.index+1]=copy
    end
  }
end
local objects
function getObjectFromGUID(guid) return objects[guid] end
for _,lowered in ipairs({false,true}) do
  componentUiObjects,componentUiLowered={},lowered
  local block,board=controls(),controls()
  objects={controls=block}
  for _,guid in pairs(BAG_GUIDS.resources) do objects[guid]=controls() end
  block.createButton({click_function='toggleComponentUiButton',label=componentUiToggleLabel()})
  block.createButton({click_function='nextRoundButton'})
  board.createButton({click_function='gainDarkTablet'})
  board.createButton({click_function='returnDarkTablet'})
  registerComponentUi(board)
  setupButtonsMisc()
  for i=1,3 do
    local function check(b)
      assert(b.position[2]==(lowered and -0.02 or 0))
      assert(b.color[4]==(lowered and 0.28 or 1) and b.font_color[4]==(lowered and 0.4 or 1))
    end
    assert(block.getButtons()[1].label==(lowered and 'Show UI' or 'Hide UI'))
    assert(block.getButtons()[2].color[4]==1)
    local function checkTake(b)
      assert(b.width==(lowered and 0 or 800) and b.height==(lowered and 0 or 380))
      assert(b.label==(lowered and '' or 'Take'))
    end
    checkTake(block.getButtons()[3])
    for _,guid in pairs(BAG_GUIDS.resources) do
      registerComponentUi(objects[guid])
      checkTake(objects[guid].getButtons()[1])
    end
    for _,button in ipairs(board.getButtons()) do check(button) end
    toggleComponentUiButton(block,'Blue')
    lowered=not lowered
  end
end
print('Passed Take controls, Show UI, and reloading with UI hidden')
""")

# Run the actual rival movement against bonus tiles from the setup coordinates.
track_data=(Path(__file__).resolve().parents[1]/'src/ResearchTrackData.ttslua').read_text(encoding='utf8')
LuaRuntime().execute("""
function Vector(x,y,z) return type(x)=='table' and x or {x,y,z} end
local RESEARCH_TRACK_DATA=(function()
"""+track_data+"""
end)()
local currentDecisionArrow
local function noop() end
local wait,broadcastToAll=noop,noop
local options={researchTrack=6}
local solo={acquiredStuffPositions={researchBonus={-40,2,10}}}
local soloStatus,tiles,removed,landing,silver
local faceup,facedown='up','down'
local function getResearchToken()
  return {setRotationSmooth=noop,setPositionSmooth=function(pos) landing=pos end}
end
local function reset(arrow,row)
  currentDecisionArrow=arrow
  soloStatus={magnifying={row=row,path=1},journal={row=0,path=1},fulfilledObjectives={}}
  tiles,removed,landing={},{},nil
end
local function add(pos,desc,down,height)
  local tile={type='Tile',pos=pos,is_face_down=down,getDescription=function()return desc or '' end,
    getPosition=function()return {y=height or 1.8} end}
  tile.setRotation=function(rot)assert(rot==facedown)end
  tile.setPositionSmooth=function(dest)
    assert(dest==solo.acquiredStuffPositions.researchBonus and not tile.gone)
    tile.gone=true
    table.insert(removed,tile)
  end
  table.insert(tiles,tile)
  return tile
end
local SearchLib={}
function SearchLib.atPosition(pos,filter)
  local hits={}
  if filter=='isTempleTile' then
    return {{setRotation=noop,setPositionSmooth=function() silver=pos end}}
  end
  if filter=='isResearchTile' then
    for _,tile in ipairs(tiles) do
      if not tile.gone and math.abs(pos[1]-tile.pos[1])<0.5 and math.abs(pos[3]-tile.pos[3])<0.5 then
        table.insert(hits,tile)
      end
    end
  end
  return hits
end
"""+part('function getDecisionArrow()', 'local function showFinalDecisionArrow(')+part(
    'local function usesResearchBonuses()', 'function setupResearchTrack()')+part(
    'local function rivalTakeSilverTile(', 'function rivalTurnButton(')+"""
local waterfall=RESEARCH_TRACK_DATA[6]
local slots=waterfall.bonusPositions[1]
for _,arrow in ipairs({'left','right'}) do
  local shift=arrow=='left' and 0 or 1
  reset(arrow,0)
  local bonuses={}
  for i,pos in ipairs(slots) do bonuses[i]=add(pos) end
  local stack=waterfall.bonusPositions[4][1]
  local bottom=add(stack,'',true,1.8)
  local top=add(stack,'',true,2.1)
  local function step(row,n)
    assert(rivalResearch('magnifying',true))
    assert(soloStatus.magnifying.row==row and #removed==n)
    assert(landing[3]>=waterfall.rows[row].z and (row==1 or landing[3]<waterfall.rows[row-1].z))
  end
  step(9,0)
  step(8,0)
  step(7,1)
  assert(removed[1]==bonuses[5+shift] and landing[1]==slots[5+shift][1])
  step(6,1)
  step(4,2)
  assert(removed[2]==bonuses[3+shift] and landing[1]==slots[3+shift][1])
  step(3,2)
  step(2,3)
  assert(removed[3]==bonuses[1+shift])
  silver=nil
  step(1,4)
  assert(removed[4]==top and not bottom.gone and not silver)
  step(1,4)
  assert(silver==waterfall.templeTileData[2].positions[1+shift] and not bottom.gone)

  -- A shared row lets the rival choose the remaining tile, even behind another token.
  reset(arrow,8)
  add(slots[5+shift],'Blue')
  add(slots[5+shift],'',true)
  local last=add(slots[6-shift])
  step(7,1)
  assert(removed[1]==last)
  reset(arrow,8)
  step(7,0)

  -- At a fork, the arrow picks a path even if only the other path still has a bonus.
  reset(arrow,3)
  add(slots[2-shift])
  step(2,0)
  assert(landing[1]==slots[1+shift][1])
end
reset('left',6)
soloStatus.journal.row=7
assert(rivalResearch('journal',true) and landing[1]>15)
assert(rivalResearch('journal',true) and landing[1]>15)
assert(not rivalResearch('journal',true))
-- Snake and Spider also use a single space with several bonus slots.
for _,track in ipairs({2,7}) do
  options.researchTrack=track
  for _,arrow in ipairs({'left','right'}) do
    reset(arrow,3)
    local setup=RESEARCH_TRACK_DATA[track].bonusPositions[1]
    local left,right=add(setup[#setup-1]),add(setup[#setup])
    assert(rivalResearch('magnifying',true))
    assert(#removed==1 and removed[1]==(arrow=='left' and left or right))
  end
end
-- Chapter 2 (Survivors, p. 14) reserves the Snake Temple rescue pile for humans.
options.researchTrack,options.chapter=2,2
local snake=RESEARCH_TRACK_DATA[2]
local rescues=0
function drawCardFromPosition(pos)
  assert(pos==snake.assistantPos)
  rescues=rescues+1
  return {}
end
for _,players in ipairs({{'Blue','Red'},{'Blue','Green','Red'}}) do
  seatedPlayerColors=players
  options.campaign=true
  reset('right',6)
  assert(rivalResearch('magnifying',true))
  assert(soloStatus.magnifying.row==5 and landing[1]==snake.rows[5].paths[1].pos[1])
  assert(rescues==0,'Chapter 2 rival took a rescue assistant')
end
options.campaign=false
reset('left',6)
assert(rivalResearch('magnifying',true) and rescues==1)
print('Passed Chapter 2 solo and co-op rescue protection and standard Snake Temple rescue')
-- Chapters without bonuses must advance normally without searching or announcing a removal.
local search=SearchLib.atPosition
local announcements=0
broadcastToAll=function(msg)
  if msg=='Rival removes a research bonus tile.' then announcements=announcements+1 end
end
options.campaign=true
for chapter,track in ipairs({1,2,1,2,6,5}) do
  options.chapter,options.researchTrack=chapter,track
  local skip=chapter==1 or chapter==4 or chapter==6
  assert(usesResearchBonuses()~=skip)
  if skip then
    SearchLib.atPosition=function() error('Unexpected search in chapter '..chapter) end
    reset('right',0)
    assert(rivalResearch('magnifying',true))
    assert(landing and soloStatus.magnifying.row==#RESEARCH_TRACK_DATA[track].rows)
    assert(#removed==0 and announcements==0)
  end
end
SearchLib.atPosition=search
options.chapter,options.researchTrack=5,6
reset('left',8)
local marker=add(slots[5])
marker.type='Generic'
marker.setRotation=nil
assert(rivalResearch('magnifying',true) and landing and announcements==0)
reset('left',8)
local invalid=add(slots[5])
invalid.setRotation=nil
assert(rivalResearch('magnifying',true) and landing and announcements==0)
reset('left',8)
local missing=add(slots[5])
wait=function(seconds)
  if seconds==1.2 then missing.gone=true missing.setRotation=nil end
end
assert(rivalResearch('magnifying',true) and landing and missing.gone)
assert(soloStatus.magnifying.row==7 and #removed==0 and announcements==0)
wait=noop
reset('left',8)
add(slots[5])
assert(rivalResearch('magnifying',true) and #removed==1 and announcements==1)
print('Passed campaign research with absent, removed and available bonus tiles')
print('Passed Waterfall research, shared bonuses, forks, notebook, temple stack and silver timing')
""")
