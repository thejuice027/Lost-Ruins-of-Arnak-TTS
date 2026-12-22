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
    part('function menuStart(_,','function menuStartSolo()'),
    part('function setupDecks()', 'local hotseatCoverSteamId'),
    part('local function regularLeaderPool()', '-- Deck setup uses'),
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
  'expeditionLeaders_components','missingExpedition_components','twistedPaths_components','surpriseShipment_components'}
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
  for set,piles in pairs(EXPANSION_DECKS) do
    for kind,guid in pairs(piles) do
      local p=objects[guid]
      local group=(kind=='sites1' or kind=='sites2') and 'sites' or kind
      if options.campaign then
        if set=='missingExpedition' and group=='sites' then assert(p.removed)
        elseif set=='missingExpedition' and group=='assistants' then assert(p.rescued)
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
assert(#regularLeaderPool()==8)
options.campaign=false
-- Exercise all 256 card/component mixes, including cards alone and pieces alone.
for mask=0,255 do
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
  optionOverride()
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
    optionOverride()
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
    optionOverride()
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
  optionOverride()
  assert(options.solo and options.board<=2 and options.researchTrack==options.board)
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
round=0
TEST_VARS.hideSplash=true
loadMenu()
assert(not a.SplashScreen.active and a.optionsMenu.active)
local launched
startLuaCoroutine=function(_,name) launched=name end
getObjectByTag=function() return {getStateId=function()return 1 end} end
menuStart(nil,'2')
assert(launched=='setupGame' and not a.optionsMenu.active and not options.campaign)
setupInProgress=false
menuOptions()
menuStart(nil,'1')
assert(launched=='prepareLeaderSelectionCoroutine' and options.campaign and not a.optionsMenu.active)
print('Passed splash, defaults, 256 expansion mixes, centering, saved game, skip splash and both setup actions')
""")
