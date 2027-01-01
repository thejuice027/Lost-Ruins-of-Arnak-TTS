"""Offline startup and component selection checks with a small TTS UI stub."""
import json
from pathlib import Path
from lupa.lua52 import LuaRuntime
root = Path(__file__).resolve().parents[1]
# The save's initial registry loads before createGlobalXml can filter stale entries.
initial = json.loads((root / 'modsettings/CustomUIAssets.json').read_text(encoding='utf8'))
startup_art = {asset['Name']: asset['URL'] for asset in initial}
assert set(startup_art) == {'arnak-solo-splash', 'arnakExile', 'arnakSetupIdol', 'arnakFonts'}
assert len(initial) == len(set(startup_art.values())) == 4
assert next(asset for asset in initial if asset['Name'] == 'arnakFonts')['Type'] == 1
assert startup_art['arnakFonts'].startswith('https://')
s = (root / 'src/Global.ttslua').read_text(encoding='utf8')
def part(a,b):
    i = s.index(a)
    return s[i:s.index(b,i)]
lua=LuaRuntime()
lua.globals().startupArt = lua.table_from(startup_art)
setup = ''.join([
    part('STARTER_DECK_DATA ', 'RESOURCE_LABELS '),
    part('DECK_ZONE_GUIDS ', 'BUTTON_BLOCK_GUID '),
    part('local SETUP_LABEL_COLOR','-- MARK: SETUP\n'),
    part('local function readCardExpansions()', 'function optionOverride()'),
    part('local function regularLeaderPool()', '-- Deck setup uses'),
    part('local function addBasicLeaderStates(', '-- Campaign codes. Keep the order'),
    part('function SetupParts.prepareManualBoards()', 'function menuStart(player,'),
    part('function menuStart(player,','function drawPlayAreas()'),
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
Player={getPlayers=function()return {{color='Blue'}}end}
TEST_VARS={hideSplash=false}
Time={time=0}
options={expansions={}}
round=0
local function run(f) f() end
local function noop() end
Wait={frames=run,condition=run,time=run}
Hotseat={refresh=noop}
Campaign.installFog=noop
drawPlayAreas,setupButtons,createBoardButtons,addAssistantCycleMenu=noop,noop,noop,noop
getObjects=function()return{}end
local a,clicks,xml
local backActions={}
local function back(page,player)
  assert(a[page].active,page)
  _G[assert(backActions[page],page)](player)
end
-- The sheet needs one rectangular crop. Opaque panels painted after the
-- face must hide all four scan tips without covering the straight edges.
local function checkCardCorners(slot)
  assert(slot.tag=='Mask' and slot.children[1].tag=='Image')
  local function covered(corner,x,y)
    for i=2,#slot.children do
      local node=slot.children[i]
      local a=node.attributes
      assert(node.tag=='Panel' and not a.rotation and a.raycastTarget==false)
      if a.color=='#382715' then
        assert(a.offsetXY=='0 0')
        if a.rectAlignment==corner and a.width>x and a.height>y then return true end
      end
    end
    return false
  end
  for _,corner in ipairs({'UpperLeft','UpperRight','LowerLeft','LowerRight'}) do
    assert(covered(corner,8.5,8.5) and not covered(corner,11.5,11.5))
    assert(covered(corner,0.5,24.5) and not covered(corner,0.5,32.5))
    assert(covered(corner,24.5,0.5) and not covered(corner,32.5,0.5))
  end
end
-- TTS may round the position and height independently. At 1440p this
-- used to leave one-pixel holes through the gold and black splash frames.
local function checkWindowCorners(fill,color,r,step)
  assert(fill.attributes.color=='clear')
  local w,h=fill.attributes.width,fill.attributes.height
  local body=fill.children[1].attributes
  assert(body.width==w and body.height==h-2*r and body.color==color)
  local topShades,levels={},{}
  for _,align in ipairs({'UpperCenter','LowerCenter'}) do
    local bottom,lastWidth=0,0
    for _,node in ipairs(fill.children) do
      local a=node.attributes
      assert(node.tag=='Panel' and not a.rotation and not a.raycastTarget)
      if a.rectAlignment==align and a.color==color then
        local y=tonumber(a.offsetXY:match('^0 (.*)$'))
        local top=align=='UpperCenter' and -y or y
        assert(a.width>lastWidth and (lastWidth>0 or (top==0 and a.width<w-r)))
        if lastWidth>0 then assert(top<bottom) end
        bottom,lastWidth=top+a.height,a.width
      elseif a.rectAlignment==align then
        local offset=tonumber(a.offsetXY:match('^0 (.*)$'))
        local y=align=='UpperCenter' and -offset or offset
        local alpha=tonumber(a.color:sub(8),16)
        assert(a.color:sub(1,7)==color:sub(1,7) and alpha>0 and alpha<255)
        levels[alpha]=true
        assert(y>=0 and y<r and a.height==(step or 0.75) and a.width>=w-2*r and a.width<=w)
        local key=y..','..a.width..','..a.color
        if align=='UpperCenter' then topShades[key]=true
        else assert(topShades[key]) topShades[key]=nil end
      end
    end
    assert(lastWidth==w and bottom>r)
  end
  local n=0
  for _ in pairs(levels) do n=n+1 end
  assert(n>=4,'Missing blended edge')
  assert(not next(topShades),'Mismatched top and bottom edges')
end
local function checkSoftCurve(node,color,step)
  local channels,limit=color:sub(1,7),tonumber(color:sub(8),16) or 255
  local corners,shades={},{}
  for _,part in ipairs(node.children) do
    local a=part.attributes
    if part.tag=='Panel' then
      assert(not a.raycastTarget and a.color:sub(1,7)==channels)
      local opacity=tonumber(a.color:sub(8),16) or 255
      assert(opacity>0 and opacity<=limit)
      if opacity<limit then
        assert(a.width==(step or 0.75) and a.height==a.width)
        shades[opacity]=true
        corners[a.rectAlignment]=(corners[a.rectAlignment] or 0)+1
      end
    end
  end
  local n=0
  for _ in pairs(shades) do n=n+1 end
  assert(n>=4)
  assert(corners.UpperLeft and corners.UpperLeft==corners.UpperRight)
  assert(corners.LowerLeft==corners.UpperLeft and corners.LowerRight==corners.UpperLeft)
end
local function checkTranslucent(fill,color,x,y)
  local w,h=fill.attributes.width,fill.attributes.height
  local body,left,right=fill.children[1].attributes,fill.children[2].attributes,fill.children[3].attributes
  assert(body.color==color and body.height==h)
  assert(left.width==15 and right.width==15 and body.width+left.width+right.width==w)
  assert(left.height==h-30 and right.height==left.height)
  -- Fractional center and side dimensions left a one-pixel seam at 1440p.
  for _,height in ipairs({720,1080,1440,2160}) do
    for _,v in ipairs({tonumber(x),tonumber(y),w/2,h/2,body.width/2,left.width,left.height/2}) do
      assert(v*height%1080==0,'Fractional translucent edge at '..height..'p')
    end
  end
  checkSoftCurve(fill,color)
  -- Each quarter-circle is painted once, including the transition pixels.
  local seen={}
  for i=4,#fill.children do
    local a=fill.children[i].attributes
    local x,y=a.offsetXY:match('^(%S+) (%S+)$')
    local left,top=math.abs(tonumber(x)),math.abs(tonumber(y))
    assert(left+a.width<=15 and top+a.height<=15)
    for u=left,left+a.width-0.75,0.75 do
      for v=top,top+a.height-0.75,0.75 do
        local key=a.rectAlignment..u..','..v
        assert(not seen[key],'Overlapping translucent corners')
        seen[key]=true
      end
    end
  end
end
local function checkSplash(panel)
  if not panel.attributes.active and #panel.children==0 then return end
  local parts=panel.children
  checkWindowCorners(parts[1],'#000000FF',20)
  checkWindowCorners(parts[2],'#F3B94EFF',17)
  checkSoftCurve(parts[3],'#F3B94EFF')
  assert(parts[3].children[1].attributes.image=='arnak-solo-splash')
  local box=parts[4]
  local hit=parts[5].attributes
  assert(parts[5].tag=='Button' and hit.id=='splashHit' and hit.onClick=='closeSplashScreen')
  assert(hit.rectAlignment=='MiddleCenter' and hit.width=='100%' and hit.height=='100%')
  assert(hit.color=='#FFFFFF00' and hit.colors=='#FFFFFF00|#FFFFFF00|#FFFFFF00|#FFFFFF00')
  assert(parts[6].attributes.id=='closeSplashFrame' and parts[6].attributes.offsetXY=='415 335')
  local fill,label=box.children[1],box.children[2].attributes
  local w,h=fill.attributes.width,fill.attributes.height
  assert(box.attributes.color=='clear' and fill.attributes.color=='clear')
  assert(box.attributes.width==w and box.attributes.height==h)
  assert(label.id=='SplashCredits' and label.width==438 and label.height==170 and label.fontSize==17)
  assert(label.fontStyle=='Bold')
  local x,y=box.attributes.offsetXY:match('^(%S+) (%S+)$')
  local dx,dy=(label.offsetXY or '0 0'):match('^(%S+) (%S+)$')
  assert(tonumber(x)+tonumber(dx)==200 and tonumber(y)+tonumber(dy)==-259)
  assert(fill.children[1].attributes.width>=label.width)
  checkTranslucent(fill,'#FFFFFF55',x,y)
end
-- Every outline must trace the same cutout one screen pixel away at
-- 1440p. The ink cannot intercept clicks or darken the paper inside it.
local function checkIconEdges(layers,face)
  assert(layers[5].attributes==face and face.offsetXY=='0 0')
  local offsets={['-1 0']=true,['1 0']=true,['0 -1']=true,['0 1']=true}
  for i=1,4 do
    local layer=layers[i]
    local a=layer.attributes
    assert(layer.tag=='Mask' and a.image==face.image and a.type==face.type)
    assert(a.width==face.width and a.height==face.height and a.rectAlignment==face.rectAlignment)
    assert(not a.raycastTarget and not a.showMaskGraphic and not a.preserveAspect)
    local x,y=a.offsetXY:match('^(%S+) (%S+)$')
    local key=(tonumber(x)*4/3)..' '..(tonumber(y)*4/3)
    assert(offsets[key],key)
    offsets[key]=nil
    local ink=layer.children[1].attributes
    assert(ink.color=='#000000' and not ink.raycastTarget and ink.width>=a.width and ink.height>=a.height)
  end
  assert(not next(offsets))
end
local framed={optionsMenu=true,continueMenu=true,historyPaper=true,soloMenu=true,scoreboard=true}
for _,color in ipairs(COLOR_LIST) do
  framed['leaderDraft'..color]=true
  framed['guide'..color..'Frame']=true
end
local function register(nodes,parent)
  if not nodes then return end
  if nodes.tag then nodes={nodes} end
  for _,node in ipairs(nodes) do
    local at=node.attributes or {}
    if at.id=='optionsMenu' or at.id=='continueMenu' or at.id=='historyPaper' then
      for _,child in ipairs(node.children) do assert(child.attributes.image~='icon-idols') end
    end
    if node.tag=='Mask' and at.id and (at.image=='arnakSetupIdol' or
        (at.image=='arnakExile' and at.id:match('Crop$'))) then
      checkIconEdges(nodes,at)
    end
    if at.id=='closeSplashCrop' or at.id=='closeGameSetupCrop' then
      assert(node.tag=='Mask' and node.children[1].attributes.id==at.id:gsub('Crop$', 'Icon'))
    end
    if framed[at.id] then
      checkWindowCorners(node.children[1],'#382715',16)
      checkWindowCorners(node.children[2],'#F6E7CB',13)
    elseif at.id=='historyContent' then
      checkWindowCorners(node.children[1],'#382715',15)
      checkWindowCorners(node.children[2],'#F6E7CB',12)
    elseif at.id=='storyMap' or at.id=='leaderZoom' then
      checkWindowCorners(node.children[1],'#382715',18)
    elseif at.id=='starterPreview' then
      assert(at.color=='clear')
      checkWindowCorners(node.children[1],'#382715',26,0.85)
    elseif at.id=='SplashScreen' then
      checkSplash(node)
    elseif at.id=='openingHotseatCover' then
      checkTranslucent(node.children[2],'#091723DC',0,0)
    elseif at.id and at.id:match('^starterSlot%d$') then
      checkCardCorners(node)
      checkSoftCurve(node,'#382715',0.85)
    end
    if at.id then a[at.id]=at end
    if at.text=='Back' then backActions[parent]=at.onClick end
    if at.onClick then clicks[at.onClick]=true end
    assert(node.tag~='Toggle' and node.tag~='ToggleGroup' and node.tag~='ToggleButton')
    register(node.children,at.id)
  end
end
local images,assetBatches,xmlReads,xmlWrites={},0,0,0
local function replaceAssets(assets)
  assetBatches=assetBatches+1
  images={}
  for _,asset in ipairs(assets) do
    assert(not images[asset.name],asset.name)
    images[asset.name]=asset.url
  end
end
UI={getCustomAssets=function()
    local assets={}
    for name,url in pairs(images) do assets[#assets+1]={name=name,url=url} end
    return assets
  end,
  setCustomAssets=replaceAssets,
  getXmlTable=function() xmlReads=xmlReads+1 return xml end,
  setXmlTable=function(roots,assets)
    xmlWrites=xmlWrites+1
    assert(not assets, 'Bind images before constructing the menu')
    if #roots>1 then
      assert(images.arnakSetupIdol==startupArt.arnakSetupIdol and images.arnakExile==startupArt.arnakExile)
      if roots[1].attributes.id=='scoreboard' then assert(images['icon-temple_tiles'] and images['icon-sum']) end
    end
    xml=roots a,clicks,backActions={},{},{} register(roots)
  end,
  setAttribute=function(id,k,v)
    assert(a[id],id)
    a[id][k]=v
  end,
  getAttribute=function(id,k) return assert(a[id],id)[k] end}
""" + setup + """
local previewBoards,previewGuid,previewName
local previewReads,sheetReads,missing=0,0,{}
local function loadMenu(mode)
  previewReads,sheetReads=0,0
  local guid,name,api,bags=getObjectFromGUID,getObjectByName,PlayermatApi,BAG_GUIDS
  local function art(prefix,n) return {CustomImage={ImageURL=prefix..n}} end
  local ref=art('page',1)
  ref.States={}
  for n=2,16 do ref.States[tostring(n)]=art('page',n) end
  BAG_GUIDS={leaderRef='refs'}
  local cards={}
  local function addStarter(id)
    local single=id=='1019'
    local sheet=single and 81 or (id=='0108' and 273 or 276)
    local key=single and '81' or sheet
    local index=single and 0 or tonumber(id)%70
    cards[#cards+1]={GMNotes='{"id": "'..id..'"}',CardID=sheet*100+index,CustomDeck={
      [key]={FaceURL=single and 'sheet81' or 'sheet276',NumWidth=single and 1 or 10,NumHeight=single and 1 or 7}}}
  end
  for _,ids in pairs(STARTER_DECK_DATA) do for _,id in ipairs(ids) do addStarter(id) end end
  for _,leader in pairs(BASIC_LEADERS) do for _,id in ipairs(leader.items) do addStarter(id) end end
  getObjectByName=function(name)
    previewReads=previewReads+1
    return {getData=function() return art(name,'') end}
  end
  getObjectFromGUID=function(guid)
    assert(round==0,'No preview lookups when resuming a game')
    previewReads=previewReads+1
    if missing[guid] or mode=='late' then return nil end
    if guid=='4bfea4' then sheetReads=sheetReads+1 return {getData=function()return {ContainedObjects=cards} end} end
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
      previewReads=previewReads+1
      local d=art('mat',state)
      d.States={}
      for n=1,8 do if n~=state then d.States[n]=art('mat',n) end end
      d.States[(color=='Red' or color=='Yellow') and 11 or 9]=art('base',color)
      return d
    end
    boards[color]=board
  end
  PlayermatApi={getPlayermats=function(c)return c and boards[c] or boards end}
  previewBoards,previewGuid,previewName=boards,getObjectFromGUID,getObjectByName
  local prior,writes=assetBatches,xmlWrites
  local twoStages=round==0 and not TEST_VARS.hideSplash
  if mode~='cached' then images={unrelated='keep'} end
  if mode=='stale' then
    images['arnak-setup-splash']='retired'
    images.arnakLeaderAid1,images.arnakBaseAid2='page1','Reference - Effects'
    images.arnakLeaderMatBlue8,images.arnakBaseMatBlue,images.arnakStarterSheet81='mat8','baseBlue','sheet81'
  end
  local wait,pending=Wait.condition
  local fromSave=mode=='slow' or mode=='early'
  if fromSave then
    for key,url in pairs(startupArt) do images[key]=url end
    doneLoading=false
    UI.loading=true
    Wait.condition=function(fn,ready)
      assert(not ready() and not pending)
      pending=fn
    end
  end
""" + part('  createGlobalXml(function()', '  -- This one formatter') + """
  if mode=='slow' or mode=='early' then
    assert(not doneLoading and pending and previewReads==0)
    assert(#xml==1 and a.SplashScreen.active and not a.optionsMenu and not a.scoreboard)
    assert(a.SplashCredits.font=='arnakFonts/Expedition Effect' and a.SplashCredits.resizeTextForBestFit)
    assert(a.SplashCredits.fontStyle=='Bold')
    assert(not Turns.enable and assetBatches==prior)
    for key,url in pairs(startupArt) do assert(images[key]==url,key) end
    for key in pairs(images) do
      assert(key=='unrelated' or startupArt[key],key)
    end
    if mode=='early' then
      _G[a.splashHit.onClick]()
      _G[a.closeSplash.onClick]()
      assert(not a.optionsMenu)
    end
    UI.loading=false
    Wait.condition=wait
    pending()
    assert(doneLoading)
  end
  getObjectFromGUID,getObjectByName,PlayermatApi,BAG_GUIDS=guid,name,api,bags
  assert(xmlWrites==writes+(twoStages and 2 or 1))
  assert(assetBatches==prior+((mode=='cached' or fromSave) and 0 or 1))
  assert(not images['arnak-setup-splash'] and not images.arnakStorySheet and not images.arnakHandoff1 and not images.arnakHandoff2)
  if round>0 then
    assert(images['icon-temple_tiles'] and images['icon-sum'])
    if not options.campaign then assert(images.arnakJewel) end
    assert(a.scoreboard and a.openingHotseatCover and not a.optionsMenu and not a.continueMenu)
  else
    assert(not images['icon-sum'] and not images.arnakJewel)
    if images.arnakFonts then
      assert(a.optionsMenuTitle.font=='arnakFonts/Expedition Title' and a.optionsMenuTitle.fontStyle=='Normal')
      assert(a.continueMenuTitle.font==a.optionsMenuTitle.font and a.soloMenuTitle.font==a.optionsMenuTitle.font)
      assert(a.board1Label.font=='arnakFonts/Expedition Effect' and a.manualBlueBoard.font==a.board1Label.font)
      assert(a.chapterMode.font==a.board1Label.font and a.chapterLabel.font==a.optionsMenuTitle.font)
      assert(not a.manualNameBlue.font and not a.chapterCode.font and not a.leaderDraftBluePrompt.font)
    else
      assert(not a.optionsMenuTitle.font and a.optionsMenuTitle.fontStyle=='Bold' and not a.board1Label.font)
      if a.SplashCredits then assert(not a.SplashCredits.font) end
    end
    assert(not a.historyPanel and not a.scoreboard and not a.guideBlue and not a.motorcycleChoice)
  end
  if mode=='early' then assert(not a.SplashScreen.active and a.optionsMenu.active) end
  assert(images.arnakSetupIdol and images.unrelated=='keep')
  assert(previewReads==0 and sheetReads==0,'Startup must not scan preview objects')
  for _,url in pairs(images) do
    assert(not (url:match('^page') or url:match('^sheet') or url:match('^mat') or
      url:match('^base') or url:match('^Reference')),url)
  end
end
loadMenu('slow')
-- Attach the optional editor once to inspect the custom settings controls below.
SetupParts.withHistory(function() assert(a.historyPanel and not a.historyPanel.active) end)
assert(a.historyPaperTitle.font==a.optionsMenuTitle.font and a.rescueLabel.font==a.optionsMenuTitle.font)
assert(a.openStoryMap.font==a.board1Label.font and not a.plotSeat.font and not a.sheetPlayer1.font)
assert(not next(leaderDraftOffers) and not next(leaderDraftPicks))
assert(a.SplashScreen.active and not a.optionsMenu.active and not Turns.enable)
assert(a.optionsMenu.width==820 and a.optionsMenu.height==480)
assert(a.continueMenu.width==820 and a.continueMenu.height==390)
assert(not a.leaderBoardImage and not a.leaderAid1Image and not a.leaderAid2Image)
assert(a.leaderZoom.width==1600 and not a.leaderZoom.active)
assert(not a.previewLoading and a.previewBackdrop.color=='#00000080')
assert(a.optionsMenu.color==a.continueMenu.color and a.optionsMenuTitle.fontSize==a.continueMenuTitle.fontSize)
for _,page in ipairs({'optionsMenu','continueMenu','historyPaper','soloMenu','leaderDraftBlue'}) do
  local title=a[page..'Title']
  assert(title.rectAlignment=='UpperCenter' and title.offsetXY=='0 -10' and title.alignment=='MiddleCenter',page)
end
assert((a.historyPaper.width-a.historyPaperTitle.width)/2 >= a.scenarioNumber.width+62)
assert(a.manualContinueBlue.width==384 and a.manualContinueBlue.color=='#623820')
assert(a.optionsMenuTitle.color==SETUP_LABEL_COLOR and a.continueMenuTitle.color==SETUP_LABEL_COLOR)
assert(a.chapterChoiceFrame.color=='#FFFAEF' and a.chapterChoice.arrowColor=='#623820')
assert(a.manualBlueBoard.color=='#E2BD85' and a.manualBlueAid.color=='#E2BD85')
assert(a.leaders4.offsetXY=='444 -88' and a.leaders1.offsetXY=='444 -181')
assert(a.chapterCodeFrame.width==578 and a.chapterCodeFrame.height==40)
assert(clicks.closeSplashScreen and clicks['menuStart(1)'] and clicks['menuStart(2)'] and not clicks.resetSetupOptions and not clicks.baseGameOnly)
menuOptions()
assert(not a.optionsMenu.active)
_G[a.splashHit.onClick]()
assert(not a.SplashScreen.active and a.optionsMenu.active and a.optionsMenu.rectAlignment=='MiddleCenter')
uiOff()
_G[a.closeSplash.onClick]()
assert(not a.optionsMenu.active)
menuOptions()
local switches={'expeditionLeaders','missingExpedition','surpriseShipment','promos',
  'expeditionLeaders_components','missingExpedition_components','twistedPaths_components','surpriseShipment_components','campaignSites_components'}
for _,id in ipairs(switches) do assert(checkToggle(id),id) end
assert(images.arnakSetupIdol:find('2EB5C4C210DE7B65E9797AAB2C52DFFB7ABDC13D'))
local function checkIdol(id)
  local icon,hit,label=a[id..'Idol'],a[id..'Hit'],a[id..'Label']
  local frame,inset=a[id..'IdolFrame'],a[id..'IdolInset']
  assert(icon.rectAlignment=='MiddleCenter' and frame.width==icon.width and frame.height==icon.height)
  assert(inset.image==icon.image and not inset.showMaskGraphic and not inset.raycastTarget)
  assert(inset.rectAlignment=='MiddleCenter' and not inset.preserveAspect)
  assert(icon.width==inset.width+3 and icon.height==inset.height+2)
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
    assert(frame.rectAlignment=='MiddleLeft' and label.offsetXY==(icon.width+6)..' 0' and not label.raycastTarget)
  else
    assert(frame.rectAlignment=='MiddleCenter' and a[id].width==26)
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
-- The button describes the next click, including a player joining before taking a seat.
do
  local button=a.standardGame
  assert(button.onClick=='menuStart(2)' and button.text=='Set Up Standard Game')
  local solo=Player.getPlayers
  Player.getPlayers=function()return {{color='Blue'},{color='Grey'}}end
  onPlayerConnect()
  assert(button.text=='Start Standard Game')
  selectOption('leaders2',true)
  assert(button.text=='Set Up Standard Game')
  selectOption('leaders3',true)
  assert(button.text=='Start Standard Game')
  selectOption('leaders4',true)
  assert(button.text=='Set Up Standard Game')
  selectOption('leaders1',true)
  assert(button.text=='Start Standard Game')
  selectOption('board1',true)
  selectOption('staff1',true)
  assert(button.text=='Start Standard Game')
  selectOption('board5',true)
  selectOption('staff3',true)
  Player.getPlayers=solo
  onPlayerDisconnect()
  assert(button.text=='Set Up Standard Game')
end
click('staff1')
click('staff1')
assert(checkToggle('staff1') and not checkToggle('staff3'))
checkIdol('staff1')
do
  local buttons={{index=0,click_function='other'}}
  local block={
    getButtons=function() return buttons end,
    createButton=function(b) b.index=#buttons table.insert(buttons,b) end,
    removeButton=function(index) table.remove(buttons,index+1) end
  }
  local previous=getObjectFromGUID
  local close=a.closeGameSetup
  assert(images.arnakExile:find('5894B3F35E7C067A9BE359F87512C2F9953B2B64'))
  assert(close.onClick=='hideGameSetup' and a.closeSplash.onClick=='closeSplashScreen')
  local closeButtons={'closeGameSetup','closeSplash','soloMenuClose','continueMenuClose',
    'historyPaperClose'}
  for _,color in ipairs(COLOR_LIST) do
    table.insert(closeButtons,'leaderDraft'..color..'Close')
    assert(not a['leaderDraft'..color..'AidClose'])
  end
  for _,id in ipairs(closeButtons) do
    local icon,hit,crop=a[id..'Icon'],a[id],a[id..'Crop']
    local size=id=='closeSplash' and 52 or 38
    assert(crop.rectAlignment=='MiddleCenter' and not crop.showMaskGraphic and not crop.raycastTarget)
    assert(icon.rectAlignment=='MiddleCenter' and icon.width==size*2 and icon.height==size*2)
    assert(crop.image=='arnakExile' and not crop.preserveAspect and crop.type=='Simple')
    local dx,dy=icon.offsetXY:match('^(%S+) (%S+)$')
    local scale=242/icon.width
    local left=121-(crop.width/2+tonumber(dx))*scale
    local right=121+(crop.width/2-tonumber(dx))*scale
    local top=121-(crop.height/2-tonumber(dy))*scale
    local bottom=121+(crop.height/2+tonumber(dy))*scale
    assert(left>=87 and left<88 and right>153 and right<=154,id)
    -- Leave room for filtering before the scan fades to paper on row 172.
    assert(top>=75 and top<76 and bottom>=169 and bottom<=170,id)
    assert(hit.tooltip=='Close' and (id=='closeSplash' or id=='scoreboardClose' or hit.onClick=='hideGameSetup'))
    assert(icon.image=='arnakExile' and icon.preserveAspect and not icon.raycastTarget)
    assert(not hit.text and hit.width=='100%' and hit.height=='100%')
  end
  getObjectFromGUID=function() return nil end
  _G[close.onClick]()
  assert(a.optionsMenu.active)
  getObjectFromGUID=function(id) assert(id==BUTTON_BLOCK_GUID) return block end
  for i=1,2 do
    _G[close.onClick]()
    _G[close.onClick]()
    assert(not a.optionsMenu.active and #buttons==2 and buttons[2].label=='Game Setup')
    _G[buttons[2].click_function](block,'Blue',false)
    assert(a.optionsMenu.active and checkToggle('staff1') and #buttons==1)
  end
  -- The table button should reopen the exact page or subpage, once.
  uiOff()
  local function reopen(page,button,nested)
    a[page].active=true
    if nested then a[nested].active=true end
    _G[a[button].onClick]()
    assert(not a[page].active and not a.optionsMenu.active and #buttons==2)
    _G[buttons[2].click_function]()
    assert(a[page].active and not a.optionsMenu.active and #buttons==1)
    if nested then assert(a[nested].active) a[nested].active=false end
    a[page].active=false
  end
  reopen('soloMenu','soloMenuClose')
  reopen('continueMenu','continueMenuClose')
  assert(not a.leaderZoomClose and clicks.closeLeaderPreview)
  reopen('historyPanel','historyPaperClose','historyContent')
  assert(not a.storyMapClose and not a.storyMapCloseFrame)
  assert(a.storyMapBack.text=='Back' and a.storyMapBack.onClick=='toggleStoryMap')
  leaderDraftOrder,leaderDraftIndex={'Red','Blue'},2
  reopen('leaderDraftBlue','leaderDraftBlueClose')
  assert(leaderDraftIndex==2)
  menuOptions()
  hideGameSetup()
  uiOff()
  reopenGameSetup()
  assert(not a.optionsMenu.active and #buttons==1 and buttons[1].click_function=='other')
  menuOptions()
  getObjectFromGUID=previous
  print('Passed setup close, repeat clicks, reopen, retained choices and table button cleanup')
end
checkIdol('staff3')
click('staff3')
click('time1')
assert(checkToggle('time1'))
checkIdol('time1')
click('time1')
assert(not checkToggle('time1') and checkToggle('staff3'))
assert(not a.twistedPaths and not a.promos_components and not a.twistedPaths_bonus)
assert(not a.campaignSites and a.campaignSites_components and not a.campaignSitesHit)
do
  local leaders,sites='expeditionLeaders_components','campaignSites_components'
  assert(a[leaders].offsetXY=='732 -249' and a[sites].offsetXY=='732 -276')
  assert(a.missingExpedition.offsetXY=='647 -303' and a.missingExpedition_components.offsetXY=='732 -303')
  local function expect(l,s)
    assert(checkToggle(leaders)==l and checkToggle(sites)==s)
    checkIdol(leaders)
    checkIdol(sites)
    assert(checkToggle('missingExpedition_components') and checkToggle('missingExpedition'))
  end
  click('expeditionLeaders')
  expect(true,true)
  click(leaders)
  expect(false,false)
  click(leaders)
  expect(true,false)
  click(leaders)
  click(sites)
  expect(true,true)
  assert(not checkToggle('expeditionLeaders'))
  click(sites)
  expect(true,false)
  click(sites)
  click('expeditionLeaders')
end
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
Player.getPlayers=function()return {{color='Blue'},{color='Red'}} end
selectOption('leaders2',true)
assert(checkToggle('leaders2') and a.standardGame.text=='Set Up Standard Game')
clearExpansions()
assert(a.standardGame.text=='Start Standard Game')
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
-- Exercise every sequence of card/component requests, including linked sites.
for mask=0,2^#switches-1 do
  for i,id in ipairs(switches) do selectOption(id,math.floor(mask/2^(i-1))%2==1) checkIdol(id) end
  verifyPiles()
  assert(not options.components.campaignSites or options.components.expeditionLeaders)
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
-- A fresh campaign opens straight from setup, without reading or rebuilding the UI.
do
  local previous,old=Player,options
  Player={Blue={seated=true,steam_name='Blue'},Green={},Yellow={},Red={}}
  options={campaign=true,chapter=1,chapterMode='Normal',expansions={}}
  for _,coop in ipairs({false,true}) do
    Player.Green.seated=coop
    loadMenu('early')
    local reads,writes,batches=xmlReads,xmlWrites,assetBatches
    local count,set=0,UI.setAttribute
    UI.setAttribute=function(...) count=count+1 set(...) end
    showManualChoices()
    UI.setAttribute=set
    assert(a.continueMenu.active and a.manualChoiceBlue.value==11 and a.randomHint.active)
    assert(not a.historyPanel and not a.scoreboard and not a.guideBlue and not a.motorcycleChoice)
    assert(xmlReads==reads and xmlWrites==writes and assetBatches==batches and count<60)
    assert(a.board1Idol.image=='arnakSetupIdol' and a.board1IdolInset.image==a.board1Idol.image)
    assert(a.promosIdol.image==a.board1Idol.image and images.arnakSetupIdol==startupArt.arnakSetupIdol)
    if not coop then
      campaignSetting(nil,'Chapter 3','chapterChoice')
      assert(not a.historyPanel and a.historyButton.active)
      assert(Campaign.readHistory(3) and not next(options.rescued) and not next(options.unlocked))
      pickManualLeader({color='Blue'},'Explorer','manualChoiceBlue')
      local function settings(firstVisit)
        local clickSettings=_G[a.historyButton.onClick]
        local frames,pending=Wait.frames
        Wait.frames=function(fn) assert(not pending) pending=fn end
        local function step()
          local callback=pending
          pending=nil
          callback()
        end
        local function loading()
          assert(a.historyButton.text=='Loading...' and a.previewBackdrop.active and not a.previewLoading)
          assert(a.manualBlueBoard.text=='Board' and a.manualBlueAid.text=='Leader aid')
          assert(a.manualBlueStarters.text=='Starter cards' and a.manualContinueBlue.text=='Start')
          assert(a.continueMenu.active and not (a.historyPanel and a.historyPanel.active))
        end
        clickSettings()
        clickSettings()
        loading()
        if firstVisit then assert(not a.historyPanel and xmlWrites==writes) end
        step()
        if firstVisit then
          loading()
          clickSettings()
          step()
        end
        Wait.frames=frames
        assert(not pending and a.historyButton.text=='Custom Chapter Settings' and not a.previewBackdrop.active)
        assert(tonumber(a.manualChoiceBlue.value)==4 and a.chapterChoice.value=='2')
        assert(a.historyPanel.active and not a.continueMenu.active and a.rescue1.active)
        assert(xmlWrites==writes+1)
        -- Leave settings visible during the sheet download, then reuse the image on the next visit.
        local open=_G[a.openStoryMap.onClick]
        local oldName=getPlayerName
        getPlayerName=function(color) return color end
        Wait.frames=function(fn) assert(not pending) pending=fn end
        local function pathsLoading()
          assert(a.openStoryMap.text=='Loading...' and a.historyBackdrop.active)
          assert(a.historyContent.active and not a.storyMap.active and not a.previewBackdrop.active)
          assert(a.loadCode.text=='Load Code' and a.closeCode.text=='Done')
        end
        if firstVisit then
          local condition,broadcast,timeout=Wait.condition,broadcastToAll
          UI.loading=true
          broadcastToAll=noop
          Wait.condition=function(_,ready,_,fail) assert(not ready()) timeout=fail end
          open()
          step()
          pathsLoading()
          timeout()
          assert(a.openStoryMap.text=='Story Paths' and not a.historyBackdrop.active)
          assert(a.historyContent.active and not a.storyMap.active and not SetupParts.pendingPreview)
          UI.loading,Wait.condition,broadcastToAll=false,condition,broadcast
        end
        open()
        pathsLoading()
        open()
        step()
        if firstVisit then
          pathsLoading()
          assert(images.arnakStorySheet and not a.storySheetArt.active)
          step()
        end
        getPlayerName,Wait.frames=oldName,frames
        assert(not pending and a.storyMap.active and a.storySheetArt.active and not a.sheetCover.active)
        assert(not a.historyBackdrop.active and a.openStoryMap.text=='Story Paths')
        _G[a.storyMapBack.onClick]()
        assert(a.historyContent.active and not a.storyMap.active)
        campaignCodeDone()
      end
      settings(true)
      settings(false)
    end
    uiOff()
  end
  Player,options=previous,old
end
loadMenu('early')
-- A click after submitting the full UI but before TTS installs it must
-- still close the splash exactly once, preserving the selected page.
do
  local write,condition=UI.setXmlTable,Wait.condition
  local finish
  UI.setXmlTable=function(nodes,assets)
    write(nodes,assets)
    if #nodes>1 then UI.loading=true end
  end
  Wait.condition=function(fn,ready)
    if ready() then fn() else finish=fn end
  end
  local ready=0
  createGlobalXml(function() ready=ready+1 end)
  assert(UI.loading and finish and ready==0)
  closeSplashScreen()
  assert(not a.optionsMenu.active)
  UI.loading=false
  UI.setXmlTable,Wait.condition=write,condition
  finish()
  assert(ready==1 and a.optionsMenu.active and not a.SplashScreen.active)
end
loadMenu('stale')
loadMenu('cached')
_G[a.closeSplash.onClick]()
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
loadMenu('late')
closeSplashScreen()
getOptionsFromUI()
assert(not options.board and not options.researchTrack and options.leaders=='random' and not options.timeTracking and options.expansions.promos)
assert(checkToggle('staff3') and a.research2Hit.interactable)
SetupParts.withHistory(function() assert(a.historyPanel) end)
manualSeats={Blue=true}
Campaign.styleHistory(false)
Campaign.setHistoryVisible(false)
assert(a.continueMenu.offsetXY=='0 0')
Campaign.setHistoryVisible(true)
assert(not a.continueMenu.active and a.historyPanel.active and a.historyPanel.offsetXY=='0 0')
a.storyMap.active=true
Campaign.setHistoryVisible(true)
assert(not a.historyContent.active and a.storyMap.offsetXY=='0 0')
assert(images.arnakStorySheet and not a.sheetCover.active and a.storySheetArt.active)
assert(a.storySheetArt.image=='arnakStorySheet' and not images.arnakHandoff1)
local beforeMap=assetBatches
Campaign.setHistoryVisible(true,true)
assert(assetBatches==beforeMap)
campaignCodeDone()
assert(a.continueMenu.active and not a.historyPanel.active and not a.storyMap.active)
manualSeats=nil
round=1
soloSetupPending=true
loadMenu()
assert(not a.SplashScreen and not a.optionsMenu and a.soloMenu.active)
  assert(a.scoreboardClose.onClick=='closeScoreboard' and a.scoreboardCloseFrame.rectAlignment=='UpperRight')
  assert(a['scoreLabel-research'].text=='Research' and a.scoreboard.rectAlignment=='MiddleCenter')
  assert(a.scorePaths.text=='Campaign Paths' and a.scoreCode.text=='Campaign Code')
  assert(a.scoreRecalculate.onClick=='recalculateFromScores' and not a.scoreRecalculate.active)
assert(not a.soloBack.active and a.soloStart.offsetXY=='0 16')
-- Hotseat can change players while a first-use image is downloading.
do
  local pending={}
  local condition,assets=Wait.condition,UI.setCustomAssets
  UI.setCustomAssets=function(list) assets(list) UI.loading=true end
  Wait.condition=function(f,ready)
    if ready() then f() else table.insert(pending,f) end
  end
  SetupParts.showArtwork('openingHotseatArt','arnakHandoff1')
  assert(not a.openingHotseatArt.active and images.arnakHandoff1 and not images.arnakHandoff2)
  SetupParts.showArtwork('openingHotseatArt','arnakHandoff2')
  assert(#pending==2)
  Wait.condition,UI.setCustomAssets,UI.loading=condition,assets,false
  pending[1]()
  assert(not a.openingHotseatArt.active)
  pending[2]()
  assert(a.openingHotseatArt.active and a.openingHotseatArt.image=='arnakHandoff2')
  assert(images.arnakHandoff1 and images.arnakHandoff2 and not images.arnakStorySheet)
end
soloSetupPending=false
round=0
TEST_VARS.hideSplash=true
loadMenu()
assert(not a.SplashScreen.active and a.optionsMenu.active)
local launched
local launches=0
startLuaCoroutine=function(_,name) launched=name launches=launches+1 end
getObjectByTag=function() return {getStateId=function()return 1 end} end
-- Standard solo asks before any board or leader setup. The last slider moved wins.
TEST_VARS.defineSeated=false
Player={getPlayers=function()return {{color='Red'}} end}
assert(a.standardGame.text=='Set Up Standard Game')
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
    local hit=a[label.id..'Hit']
    local hx,hy=hit.offsetXY:match('^(%S+) (%S+)$')
    assert(tonumber(hx)+hit.width/2==228+tick*step)
    assert(-tonumber(hy)>=y+slider.height/2 and -tonumber(hy)<=y+32 and -tonumber(hy)+hit.height>y+32)
    assert(hit.interactable~=false and hit.raycastTarget~=false)
  end
end
local function checkTracks()
  checkTrack('redSlider','arnakJewel',102)
  checkTrack('purpleSlider','arnakArrowhead',188)
  checkTrack('objectiveSlider','arnakCoin',274)
end
checkTracks()
local function adjust(id,value,clickNumber)
  if clickNumber then
    local hit=a[id..'Tick'..value..'Hit']
    _G[hit.onClick](nil,'-1',hit.id)
  else
    _G[a[id].onValueChanged](nil,tostring(value),id)
  end
  local red,purple=tonumber(a.redSlider.value),tonumber(a.purpleSlider.value)
  assert(red+purple<=5 and tonumber(a[id].value)==value)
  assert(a.greenText.text=='Green Actions: '..(5-red-purple))
  assert(a.rivalDifficulty.text=='Difficulty: '..(red+2*purple)..' / 10')
  checkTracks()
end
for _,clickNumber in ipairs({false,true}) do
  for i=0,5 do
    for j=0,5 do
      adjust('redSlider',i,clickNumber)
      adjust('purpleSlider',j,clickNumber)
      assert(tonumber(a.redSlider.value)==math.min(i,5-j))
      adjust('redSlider',i,clickNumber)
      assert(tonumber(a.purpleSlider.value)==math.min(j,5-i))
    end
  end
  for i=0,4 do adjust('objectiveSlider',i,clickNumber) end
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
back('soloMenu')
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
-- In research test mode even the first move is under the tester's control.
local handedOff=false
setupButtonRivalTurn=function(busy) assert(not busy) handedOff=true end
TEST_VARS.researchButtons=true
assert(menuStartSoloCoroutine()==1 and handedOff and acted==2 and dealt==3)
TEST_VARS.researchButtons=false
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
  local boards=previewBoards
  PlayermatApi.getPlayermats=function(c)return c and boards[c] or boards end
  local guid,name=getObjectFromGUID,getObjectByName
  getObjectFromGUID,getObjectByName,BAG_GUIDS.leaderRef=previewGuid,previewName,'refs'
  local function closed()
    assert(not a.leaderZoom.active and not a.starterPreview.active and not a.previewBackdrop.active)
  end
  local function unchanged(fn)
    local scans,batches=previewReads,assetBatches
    fn()
    assert(scans==previewReads and batches==assetBatches,'Automatic preview request')
    closed()
  end
  local function button(which,kind)
    local row=tonumber(which) and ('leaderDraft'..leaderDraftOrder[leaderDraftIndex]..which) or ('manual'..which)
    local handler=kind=='Starters' and 'viewStarterCards' or 'viewLeader'..kind
    local id=row..kind
    assert(a[id].onClick==handler..'('..which..')',id)
    return _G[handler],id
  end
  -- Each button requests its own URLs only. Registration replaces the entire
  -- custom asset list, so also verify previous previews and unrelated art survive.
  local function request(player,which,kind,urls)
    local wanted={}
    for _,url in ipairs(urls) do wanted[url]=true end
    local before,reads,writes,batches=images,xmlReads,xmlWrites,assetBatches
    for _,url in pairs(before) do wanted[url]=nil end
    local expected=next(wanted) and 1 or 0
    local handler,id=button(which,kind)
    local label,frames,scans=a[id].text,Wait.frames,previewReads
    local firstFrame
    Wait.frames=function(fn) assert(not firstFrame) firstFrame=fn end
    handler(player,which)
    Wait.frames=frames
    assert(firstFrame and scans==previewReads and batches==assetBatches)
    assert(a[id].text=='Loading...' and a.previewBackdrop.active,id)
    for key,attrs in pairs(a) do
      assert(key==id or attrs.text~='Loading...',key)
    end
    firstFrame()
    assert(a[id].text==label,id)
    assert(assetBatches==batches+expected,'Unexpected asset refresh for '..kind)
    assert(reads==xmlReads and writes==xmlWrites,'Previews must not rebuild the UI')
    for key,url in pairs(before) do assert(images[key]==url,key) end
    for key,url in pairs(images) do
      if not before[key] then
        assert(wanted[url],'Unexpected/duplicate preview URL '..url)
        wanted[url]=nil
      end
    end
    assert(not next(wanted))
    assert(a.previewBackdrop.active and a.previewBackdrop.raycastTarget)
    local back=kind=='Starters' and a.starterPreviewBack or a.leaderZoomBack
    assert(back.onClick=='closeLeaderPreview')
    assert(back.text==(options.campaign and 'Back to Campaign Setup' or 'Back to Leaders'))
    assert(a[tonumber(which) and 'leaderDraft'..leaderDraftOrder[leaderDraftIndex] or 'continueMenu'].active)
  end
  local function close()
    assert(clicks.closeLeaderPreview)
    closeLeaderPreview()
    closed()
    assert(a[leaderDraftIndex and 'leaderDraft'..leaderDraftOrder[leaderDraftIndex] or 'continueMenu'].active)
  end
  local function checkBoard(player,which,color,state)
    local url=state>=1 and state<=8 and 'mat'..state or 'base'..color
    request(player,which,'Board',{url})
    assert(a.leaderZoom.active and not a.starterPreview.active)
    local img=a.leaderBoardLarge
    assert(img.active and img.preserveAspect and images[img.image]==url)
    assert(not a.leaderAid1Large.active and not a.leaderAid2Large.active)
    assert(a.leaderZoomSurface.height==a.leaderZoom.height and a.leaderZoomSurfaceBody.height==a.leaderZoom.height-36)
    -- The matte has extra transparent padding on the side facing away from the table.
    local printed=(state<1 or state>8) and 766 or (state<=5 and 979 or 1270)
    local blank=(1270-printed)*img.width/1270
    local sign=(color=='Red' or color=='Yellow') and -1 or 1
    assert(math.abs(tonumber(img.offsetXY:match('^%S+'))-sign*blank/2)<=1)
    assert(math.abs(img.width-1270*img.height/328)<=3)
    assert(img.width-blank<=a.leaderZoom.width and img.height<a.leaderZoom.height)
    close()
  end
  local function checkAid(player,which,state)
    local urls=state>=1 and state<=8 and {'page'..(2*state-1),'page'..(2*state)} or
      {'Reference - Turn','Reference - Effects'}
    request(player,which,'Aid',urls)
    assert(a.leaderZoom.active and not a.starterPreview.active and not a.leaderBoardLarge.active)
    assert(a.leaderZoomSurface.height==a.leaderZoom.height and a.leaderZoomSurfaceBody.height==a.leaderZoom.height-36)
    for i,url in ipairs(urls) do
      local img=a['leaderAid'..i..'Large']
      assert(img.active and img.preserveAspect and images[img.image]==url)
    end
    close()
  end
  local function checkStarters(player,which,ids)
    local urls={'sheet276'}
    for _,id in ipairs(ids) do if id=='1019' then urls[2]='sheet81' end end
    request(player,which,'Starters',urls)
    assert(a.starterPreview.active and not a.leaderZoom.active)
    assert(not a.starterPreviewClose and #ids==4)
    for i,id in ipairs(ids) do
      local slot=a['starterSlot'..i]
      assert(slot.width==370 and slot.height==520 and not slot.raycastTarget and not slot.showMaskGraphic)
      local image=a['starterFace'..i]
      local cell=tonumber(id)%70
      if id=='1019' then
        assert(images[image.image]=='sheet81' and image.width==376 and image.height==526)
        assert(image.offsetXY=='-3 3' and a.starterNote.text:find('Special Delivery'))
      else
        assert(images[image.image]=='sheet276' and image.width==3760 and image.height==3682)
        assert(image.offsetXY==(-376*(cell%10)-3)..' '..(526*math.floor(cell/10)+3))
      end
    end
    close()
  end
  local function prepare(resuming)
    assert(launched=='prepareLeaderDraftCoroutine')
    unchanged(function()
      local co=coroutine.create(prepareLeaderDraftCoroutine)
      local ok,v=coroutine.resume(co)
      assert(ok and v==1 and coroutine.status(co)=='dead',v)
    end)
    assert(not a.leaderDraftBlue1Mat and not a.leaderDraftBlue2Mat)
    assert(a.leaderDraftBlue.active and not a.soloMenu.active and not a.optionsMenu.active)
    assert(a.leaderDraftBlueTitle.text=='Draw 2, Pick 1' and a.leaderDraftBluePrompt.text=='Juice, choose your leader.')
    assert(a.leaderDraftBlue.width==820 and a.leaderDraftBlue.height==334)
    assert(not a.leaderDraftBlueAid and boards.Blue.interactable)
    if resuming then
      assert(a.leaderDraftBlue1Idol.color=='#FFFFFF' and a.leaderDraftBlue2Idol.color=='#00000040')
    else
      assert(a.leaderDraftBlue1Idol.color==a.leaderDraftBlue2Idol.color)
    end
    assert(clicks.advanceLeaderDraft and a.leaderDraftBlueNext.text==(#seats==1 and 'Start' or 'Continue'))
  end
  local function choose(color)
    local prefix='leaderDraft'..color
    local player=Player[color]
    for i,n in ipairs(leaderDraftOffers[color]) do
      local row=prefix..i
      assert(a[row..'Name'].text==manualLeaderNames[n])
      assert(a[row..'Pick'].onClick=='pickDraftLeader('..i..')')
      local old=boards[color].getStateId()
      local pick=leaderDraftPicks[color]
      checkBoard(player,tostring(i),color,n)
      checkStarters(player,tostring(i),STARTER_DECK_DATA[manualLeaderNames[n]])
      checkAid(player,tostring(i),n)
      assert(leaderDraftPicks[color]==pick and boards[color].getStateId()==old)
      unchanged(function() pickDraftLeader(player,tostring(i)) end)
      assert(boards[color].getStateId()==old and leaderDraftPicks[color]==n and a[row..'Idol'].color=='#FFFFFF')
      assert(a[prefix..(3-i)..'Idol'].color=='#00000040')
    end
    advanceLeaderDraft(player)
    assert(not a[prefix].active)
  end
  prepare()
  local pair=leaderDraftOffers.Blue
  assert(previewReads==0)
  -- A missing deck must fail locally, leave the draft usable and permit retry.
  do
    local prior,batches,message=broadcastToAll,assetBatches
    broadcastToAll=function(msg) message=msg end
    missing['4bfea4']=true
    viewStarterCards(Player.Blue,'1')
    closed()
    assert(message and assetBatches==batches and a.leaderDraftBlue.active)
    assert(a.leaderDraftBlue1Starters.text=='Starter cards')
    missing['4bfea4']=nil
    broadcastToAll=prior
  end
  checkStarters(Player.Blue,'1',STARTER_DECK_DATA[manualLeaderNames[pair[1]]])
  checkStarters(Player.Blue,'1',STARTER_DECK_DATA[manualLeaderNames[pair[1]]])
  assert(sheetReads==1,'Read the starter deck only once')
  -- A late download must not reopen a preview that was dismissed.
  do
    local pending={}
    local frames,condition=Wait.frames,Wait.condition
    UI.setCustomAssets=function(assets) replaceAssets(assets) UI.loading=true end
    Wait.frames=function(fn)
      if UI.loading then pending[#pending+1]=fn else fn() end
    end
    Wait.condition=function(fn,ready)
      if ready() then fn() else pending[#pending+1]=fn end
    end
    viewLeaderBoard(Player.Blue,'1')
    assert(a.previewBackdrop.active and not a.leaderZoom.active and not a.starterPreview.active and #pending>0)
    assert(a.leaderDraftBlue1Board.text=='Loading...')
    closeLeaderPreview()
    assert(a.leaderDraftBlue1Board.text=='Board')
    UI.loading,UI.setCustomAssets=false,replaceAssets
    Wait.frames,Wait.condition=frames,condition
    for _,fn in ipairs(pending) do fn() end
    closed()
    assert(a.leaderDraftBlue.active and not leaderDraftPicks.Blue)
  end
  checkBoard(Player.Blue,'1','Blue',pair[1])
  unchanged(function() pickDraftLeader(Player.Blue,'1') end)
  back('leaderDraftBlue',Player.Blue)
  assert(a.soloMenu.active and not a.optionsMenu.active and not a.leaderDraftBlue.active)
  assert(boards.Blue.interactable and a.soloStart.text=='Continue')
  adjust('objectiveSlider',2)
  menuStartSolo()
  prepare(true)
  assert(leaderDraftOffers.Blue==pair and leaderDraftPicks.Blue==pair[1])
  -- A repeated click can land on Start with an existing pick.
  local count=launches
  advanceLeaderDraft(Player.Blue)
  assert(a.leaderDraftBlue.active and launches==count)
  Time.time=Time.time+0.5
  choose('Blue')
  assert(launched=='setupGame' and boards.Blue.interactable and not a.soloMenu.active)
  setupInProgress=false
  seats={'Blue','Red'}
  Player.getPlayers=function()return {Player.Blue,Player.Red} end
  menuOptions()
  -- The same player can navigate both hotseat prompts without a TTS handoff.
  Player.Red.steam_id=Player.Blue.steam_id
  Turns.turn_color='Blue'
  local priorOrder=Turns.order
  menuStart(nil,'2')
  prepare()
  assert(not Turns.enable and not leaderDraftTurnSettings)
  pickDraftLeader(Player.Blue,'1')
  advanceLeaderDraft(Player.Blue)
  assert(a.leaderDraftRed.active and Turns.turn_color=='Blue' and not Turns.enable)
  assert(a.leaderDraftRedNext.text=='Start')
  checkStarters(Player.Blue,'2',STARTER_DECK_DATA[manualLeaderNames[leaderDraftOffers.Red[2]]])
  pickDraftLeader(Player.Blue,'2')
  back('leaderDraftRed',Player.Blue)
  assert(a.leaderDraftBlue.active and Turns.turn_color=='Blue' and not Turns.enable)
  assert(a.leaderDraftBlueNext.text=='Continue')
  advanceLeaderDraft(Player.Blue)
  assert(leaderDraftPicks.Red==leaderDraftOffers.Red[2])
  advanceLeaderDraft(Player.Blue)
  assert(launched=='setupGame' and not Turns.enable and Turns.turn_color=='Blue' and Turns.order==priorOrder)
  setupInProgress=false
  Player.Red.steam_id='2'
  menuOptions()
  menuStart(nil,'2')
  prepare()
  assert(Turns.enable and leaderDraftTurnSettings)
  assert(not a.leaderDraftBlue.visibility and not a.leaderDraftRed.active)
  back('leaderDraftBlue',Player.Red)
  assert(a.leaderDraftBlue.active and not a.optionsMenu.active)
  back('leaderDraftBlue',Player.Blue)
  assert(a.optionsMenu.active and not a.soloMenu.active and not a.leaderDraftBlue.active)
  assert(boards.Blue.interactable and boards.Red.interactable and not Turns.enable)
  menuStart(nil,'2')
  prepare()
  unchanged(function()
    viewLeaderBoard(Player.Red,'1')
    viewLeaderAid(Player.Red,'1')
    viewStarterCards(Player.Red,'1')
    pickDraftLeader(Player.Red,'1')
  end)
  assert(not leaderDraftPicks.Blue)
  choose('Blue')
  assert(a.leaderDraftRed.active and not a.leaderDraftRed.visibility)
  assert(a.leaderDraftRedNext.text=='Start')
  local blue,red=leaderDraftOffers.Blue,leaderDraftOffers.Red
  pickDraftLeader(Player.Red,'1')
  back('leaderDraftRed',Player.Blue)
  assert(a.leaderDraftRed.active and Turns.turn_color=='Red')
  back('leaderDraftRed',Player.Red)
  assert(a.leaderDraftBlue.active and not a.leaderDraftRed.active and Turns.turn_color=='Blue')
  assert(leaderDraftPicks.Blue==blue[2] and leaderDraftPicks.Red==red[1])
  pickDraftLeader(Player.Blue,'1')
  advanceLeaderDraft(Player.Blue)
  assert(a.leaderDraftRed.active and not a.leaderDraftBlue.active and Turns.turn_color=='Red')
  assert(leaderDraftOffers.Blue==blue and leaderDraftOffers.Red==red and leaderDraftPicks.Blue==blue[1])
  choose('Red')
  assert(launched=='setupGame' and boards.Blue.interactable and boards.Red.interactable)
  setupInProgress=false
  menuOptions()
  seats={'Blue'}
  print('Passed solo and multiplayer drafts, player mat previews and two-page leader aids')

  -- The manual picker reads the art from the existing states, without swapping boards.
  Player.Blue.seated=true
  Player.Green,Player.Yellow={seated=false},{seated=false}
  local function manual()
    assert(launched=='prepareLeaderSelectionCoroutine')
    unchanged(function()
      local co=coroutine.create(prepareLeaderSelectionCoroutine)
      local ok,v=coroutine.resume(co)
      assert(ok and v==1 and coroutine.status(co)=='dead',v)
    end)
    assert(a.continueMenu.active and not a.soloMenu.active and a.manualRowBlue.active)
    assert(a.manualContinueBlue.text=='Start')
  end
  selectOption('leaders2',true)
  Player.getPlayers=function()return {Player.Blue} end
  menuStart(nil,'2')
  menuStartSolo()
  manual()
  local before=launches
  menuStartSolo()
  menuStart(nil,'4')
  assert(launches==before and a.continueMenu.active)
  Time.time=Time.time+0.5
  local reads=xmlReads
  -- The board can be right while the native dropdown still shows Base.
  do
    unchanged(function() pickManualLeader(Player.Blue,'Base','manualChoiceBlue') end)
    local base=a.manualChoiceBlue.value
    unchanged(function() pickManualLeader(Player.Blue,'Baroness','manualChoiceBlue') end)
    assert(tonumber(base)==10)
    local setAssets,batches=UI.setCustomAssets,assetBatches
    for key,url in pairs(images) do if url=='mat3' then images[key]=nil end end
    UI.setCustomAssets=function(assets)
      setAssets(assets)
      a.manualChoiceBlue.value=base -- simulate TTS restoring the old dropdown during an art refresh
      pickManualLeader(Player.Blue,'Base','manualChoiceBlue')
    end
    checkBoard(Player.Blue,'Blue','Blue',3)
    UI.setCustomAssets=setAssets
    assert(assetBatches==batches+1)
    assert(manualLeaders.Blue==3 and tonumber(a.manualChoiceBlue.value)==2,'Board preview lost Baroness')
    checkBoard(Player.Blue,'Blue','Blue',3)
    assert(assetBatches==batches+1 and tonumber(a.manualChoiceBlue.value)==2,'Cached preview lost Baroness')
  end
  for n,name in ipairs(manualLeaderNames) do
    unchanged(function() pickManualLeader(Player.Blue,name,'manualChoiceBlue') end)
    assert(boards.Blue.getStateId()==1 and manualLeaders.Blue==n)
    assert(tonumber(a.manualChoiceBlue.value)==n-1,'Dropdown did not follow '..name)
    local ids=STARTER_DECK_DATA[name] or ({
      Prospector={'0010','0011','0130','0136'},Traveler={'0009','0012','0111','0108'},Base=STARTER_DECK_DATA.Blue})[name]
    checkStarters(Player.Blue,'Blue',ids)
    checkBoard(Player.Blue,'Blue','Blue',n)
    checkAid(Player.Blue,'Blue',n)
    assert(manualLeaders.Blue==n and boards.Blue.getStateId()==1)
    assert(tonumber(a.manualChoiceBlue.value)==n-1,'Preview lost '..name)
  end
  assert(xmlReads==reads,'Solo leader picks should not read the whole UI')
  do
    local components=options.components
    options.components={expeditionLeaders=false}
    SetupParts.updateManualDropdowns()
    pickManualLeader(Player.Blue,'Mechanic','manualChoiceBlue')
    checkBoard(Player.Blue,'Blue','Blue',8)
    assert(tonumber(a.manualChoiceBlue.value)==1,'Filtered solo list lost Mechanic')
    unchanged(function() pickManualLeader(Player.Blue,'Random','manualChoiceBlue') end)
    assert(manualLeaders.Blue==0 and tonumber(a.manualChoiceBlue.value)==5)
    assert(a.manualBlueRandom.active and not a.manualBlueAid.active and boards.Blue.getStateId()==1)
    unchanged(function() pickManualLeader(Player.Blue,'Base','manualChoiceBlue') end)
    assert(manualLeaders.Blue==11 and a.manualBlueAid.active and not a.manualBlueRandom.active)
    options.components=components
    SetupParts.updateManualDropdowns()
  end
  assert(sheetReads==1 and images.arnakSetupIdol and images.unrelated=='keep')
  unchanged(function() pickManualLeader(Player.Blue,'Mechanic','manualChoiceBlue') end)
  back('continueMenu')
  menuStartSolo()
  manual()
  assert(manualLeaders.Blue==8)
  checkBoard(Player.Blue,'Blue','Blue',8)
  Time.time=Time.time+0.5
  menuStart(nil,'4')
  assert(launched=='setupGame' and SetupParts.applyManualLeaders(seats) and boards.Blue.getStateId()==8)
  setupInProgress=false
  menuOptions()
  menuStart(nil,'1')
  manual()
  assert(options.campaign and manualLeaders.Blue==0 and a.continueMenuTitle.text=='Campaign Setup')
  assert(a.randomHint.active and not a.manualBlueStarters.interactable and a.manualBlueAid.text=='Turn guide')
  unchanged(function() viewStarterCards(Player.Blue,'Blue') end)
  assert(a.manualBlueStarters.text=='Starter cards')
  -- A timeout before any artwork is read must restore the current leader-specific label.
  do
    local condition,broadcast=Wait.condition,broadcastToAll
    local timeout
    UI.loading=true
    Wait.condition=function(_,ready,_,fail) assert(not ready()) timeout=fail end
    broadcastToAll=noop
    viewLeaderAid(Player.Blue,'Blue')
    SetupParts.previewButtons()
    assert(a.manualBlueAid.text=='Loading...' and a.manualBlueBoard.text=='Base board')
    timeout()
    assert(a.manualBlueAid.text=='Turn guide')
    closed()
    UI.loading,Wait.condition,broadcastToAll=false,condition,broadcast
  end
  checkBoard(Player.Blue,'Blue','Blue',0)
  checkAid(Player.Blue,'Blue',0)
  local code='PartlyTyped'
  a.chapterCode.text=code
  unchanged(function() pickManualLeader(Player.Blue,'Explorer','manualChoiceBlue') end)
  assert(not a.randomHint.active and a.manualBlueStarters.interactable and a.manualBlueAid.text=='Leader aid')
  assert(a.manualBlueStarters.color==a.manualBlueBoard.color and a.manualBlueStarters.textColor==SETUP_LABEL_COLOR)
  checkBoard(Player.Blue,'Blue','Blue',5)
  checkAid(Player.Blue,'Blue',5)
  checkStarters(Player.Blue,'Blue',STARTER_DECK_DATA.Explorer)
  assert(tonumber(a.manualChoiceBlue.value)==4 and manualLeaders.Blue==5)
  assert(a.chapterCode.text==code and manualLeaders.Blue==5 and boards.Blue.getStateId()==8)
  a.chapterCode.text=''
  -- Exercise compact layouts with every seat count and both mat orientations.
  -- Existing saves store the base mat in either state 9 or state 11.
  do
    local originalSeats,originalLeaders=manualSeats,manualLeaders
    for _,campaign in ipairs({false,true}) do
      options.campaign=campaign
      manualSeats,manualLeaders={},{}
      local lastHeight=0
      for count,seat in ipairs(COLOR_LIST) do
        manualSeats[seat]=true
        manualLeaders[seat]=1
        unchanged(Campaign.layout)
        local height=a.continueMenu.height
        assert(height>lastHeight and height<684 and a.continueMenu.width==820)
        assert(a.continueMenuBorder.height==height and a.continueMenuPaper.height==height-6)
        lastHeight=height
        local prev=0
        for i=1,count do
          local row=a['manualRow'..COLOR_LIST[i]]
          local y=-tonumber(row.offsetXY:match(' (%S+)$'))
          assert(y>=prev and y+row.height<=height-58)
          prev=y+row.height
        end
        for _,state in ipairs({1,5,6,8,9,11}) do
          manualLeaders[seat]=state
          checkBoard(Player.Blue,seat,seat,state)
        end
      end
    end
    manualSeats,manualLeaders,options.campaign=originalSeats,originalLeaders,true
    Campaign.layout()
  end
  back('continueMenu')
  assert(a.optionsMenu.active and not a.continueMenu.active)
  seats={'Blue','Red'}
  Player.Red.seated=true
  Player.getPlayers=function()return {Player.Blue,Player.Red} end
  menuStart(nil,'2')
  manual()
  assert(a.manualRowBlue.active and a.manualRowRed.active)
  unchanged(function() pickManualLeader(Player.Red,'Explorer','manualChoiceRed') end)
  checkBoard(Player.Red,'Blue','Blue',8)
  unchanged(function() pickManualLeader(Player.Red,'Professor','manualChoiceBlue') end)
  assert(manualLeaders.Blue==8 and manualLeaders.Red==5)
  checkBoard(Player.Blue,'Red','Red',5)
  checkStarters(Player.Blue,'Red',STARTER_DECK_DATA.Explorer)
  -- Red has taken Explorer, so Blue's Mechanic is one slot earlier.
  assert(tonumber(a.manualChoiceBlue.value)==6 and tonumber(a.manualChoiceRed.value)==4)
  assert(boards.Red.getStateId()==1)
  menuStart(nil,'4')
  assert(launched=='setupGame' and SetupParts.applyManualLeaders(seats) and boards.Red.getStateId()==5)
  assert(sheetReads==1)
  getObjectFromGUID,getObjectByName=guid,name
  print('Passed on-demand, missing and delayed previews, caching, compact layouts and shared leader selection')
end
local function openPicker()
  assert(launched=='prepareLeaderSelectionCoroutine')
  setupInProgress=false
  manualSeats={Blue=true}
  Campaign.layout()
  UI.setAttribute('continueMenu','active',true)
end
for _,mode in ipairs({'leaders2','leaders4'}) do
  launched=nil
  menuOptions()
  selectOption(mode,true)
  menuStart(nil,'2')
  assert(not launched and a.soloMenu.active and a.soloStart.text=='Continue')
  local before=launches
  menuStartSolo()
  menuStartSolo()
  assert(launches==before+1 and not a.soloMenu.active)
  assert(launched==(mode=='leaders2' and 'prepareLeaderSelectionCoroutine' or 'prepareLeaderDraftCoroutine'))
  if mode=='leaders4' then
    testDraft()
  else
    openPicker()
    back('continueMenu')
    assert(not a.continueMenu.active and a.soloMenu.active and not a.optionsMenu.active)
    assert(tonumber(a.purpleSlider.value)==2 and a.soloStart.text=='Continue')
    back('soloMenu')
    assert(a.optionsMenu.active and not a.soloMenu.active and checkToggle(mode))
    menuStart(nil,'2')
    assert(a.soloMenu.active)
    menuStartSolo()
    openPicker()
    back('continueMenu')
    menuStartSolo()
    openPicker()
    Time.time=Time.time+0.5
    menuStart(nil,'4')
  end
  assert(launched=='setupGame' and not a.soloMenu.active)
  setupInProgress=false
end
menuOptions()
selectOption('leaders1',true)
Player.getPlayers=function()return {{color='Blue'},{color='Red'}} end
onPlayerChangeColor()
assert(a.standardGame.text=='Start Standard Game')
launched=nil
menuStart(nil,'2')
assert(launched=='setupGame' and not a.soloMenu.active)
setupInProgress=false
menuOptions()
selectOption('leaders2',true)
assert(a.standardGame.text=='Set Up Standard Game')
menuStart(nil,'2')
openPicker()
back('continueMenu')
assert(a.optionsMenu.active and not a.soloMenu.active and not a.continueMenu.active)
menuStart(nil,'1')
assert(launched=='prepareLeaderSelectionCoroutine' and options.campaign and not a.optionsMenu.active)
openPicker()
back('continueMenu')
assert(a.optionsMenu.active and not a.soloMenu.active and not a.continueMenu.active)
-- Only play needs the scoreboard, private handoff and current chapter dialogs.
do
  local art,condition=UI.setCustomAssets,Wait.condition
  local batch,finish
  UI.setCustomAssets=function(list) batch=list UI.loading=true end
  Wait.condition=function(fn,ready)
    if ready() then fn() else assert(not finish) finish=fn end
  end
  seatedPlayerColors={'Blue','Green','Red'}
  function isSeated(c) return c~='Yellow' end
  for chapter=1,6 do
    options={chapter=chapter,campaign=true,chapterMode='Normal',expansions={}}
    local ready=false
    SetupParts.enterPlay(function() ready=true end)
    if chapter==1 then
      assert(batch and finish and not ready and not a.scoreboard)
      art(batch)
      UI.setCustomAssets,Wait.condition,UI.loading=art,condition,false
      finish()
    end
    assert(ready and a.scoreboard and a.guideBlue and a.storyMap and a.openingHotseatCover)
    assert(not a.optionsMenu and not a.continueMenu and not a.soloMenu and not a.starterPreview)
    assert((a.motorcycleChoice~=nil)==(chapter==6) and (a.weaponChoice~=nil)==(chapter==3))
    round=1
    Campaign.startGuide(true)
    assert(a.guideBlueFrame.active and a.guideGreenFrame.active)
    openCampaignInfo(nil,'Blue')
    Campaign.historyLayout(math.min(6,chapter+1))
    assert(a.journalBorder.active and not a.historyPaper.active)

    -- Resuming a chapter skips the splash and setup menus entirely.
    images.arnakFonts='bundle'
    SetupParts.menuFonts=nil
    ready=false
    createGlobalXml(function() ready=true end)
    assert(ready and not a.openingHotseatTitle.font)
    Campaign.startGuide(true)
    assert(a.guideBlueTitle.font=='arnakFonts/Expedition Title' and a.guideBlueTitle.fontStyle=='Normal')
    assert(a.guideGreenRow1Label.font==a.guideBlueTitle.font)
    for tab=1,4 do
      showChapterRules({color='Blue'},tab)
      local button=a['guideBlueTab'..tab]
      assert(button.text~='' and button.font=='arnakFonts/Expedition Effect')
      assert(a.guideBlueRow1Body.font==button.font and a.guideBlueRow1Label.font==a.guideBlueTitle.font)
    end
    images.arnakFonts=nil
    createGlobalXml(function() end)
    assert(not a.guideBlueTitle.font and a.guideBlueTitle.fontStyle=='Bold' and not a.guideBlueTab1.font)
    round=0
  end
end
print('Passed delayed game icons and six campaign interfaces')
print('Passed one-page Back navigation for rival strength, manual leaders, shared drafts and campaign setup')
print('Passed splash, defaults, 512 expansion selections, centering, saved game, skip splash and both setup actions')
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
local MessageQueue={flushPending=function()end}
local Hotseat={refresh=function() table.insert(locks,turn) end}
local SetupParts={showArtwork=function(id,name)
  assert(id=='openingHotseatArt' and (name=='arnakHandoff1' or name=='arnakHandoff2'))
end}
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
local MessageQueue={flushPending=noop}
local Campaign={checkAchievements=noop}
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
  editButton=function(b)for k,v in pairs(b) do button[k]=v end end
 }
end
local function getObjectFromGUID(id)return zones[id] end
local starts,refills,rivals=0,0,0
local delayBot=false
local botHasCards=true
local function getRivalDrawStack()return botHasCards end
local refreshRoundControls
local function roundComplete()return false end
local function refillRowCoroutine()refills=refills+1 end
local function startLuaCoroutine(_,name)
 assert(name=='campaignEndTurnCoroutine')
 starts=starts+1
end
"""+part('function Hotseat.isCoop()', 'local function waitForOpeningHotseat')+part(
 'function setupButtons()', 'function getRightMostEmptyDarkTabletSpot(')+part(
 'local function getRivalButtonZone(', '-- MARK: ROUNDS')+part(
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
local function hint(color,phrase)
 assert(zones[color].getButtons()[1].tooltip==phrase)
end
-- Online co-op and solo stay scripted.
Player.Green.steam_id='2'
setupButtons()
assert(not Turns.enable and not Hotseat.campaignTurns)
seatedPlayerColors={'Blue','Red'}
turn='Blue'
setupButtons()
assert(not Turns.enable and not Hotseat.campaignTurns)
hint('Blue',"Starts rival's turn")
options.campaign=false
setupButtonRivalTurn()
hint('Blue',"Starts rival's turn")
options.campaign=true
seatedPlayerColors={'Blue','Green','Red'}
Player.Green.steam_id='1'
turn='Green'
setupButtons()
assert(Turns.enable and not Turns.skip_empty_hands and table.concat(Turns.order,',')=='Green')
check('Green',0)
announced={}
beginCampaignTurn('Blue')
check('Blue',0)
hint('Blue','Partner goes next')
Player.Green.is_face_down=true
refreshRoundControls()
hint('Blue',"Starts rival's turn")
Player.Green.is_face_down=false
refreshRoundControls()
hint('Blue','Partner goes next')
rivalTurnButton(zones.Blue,'Blue')
rivalTurnButton(zones.Blue,'Blue')
assert(starts==1 and rivalBusy)
campaignEndTurnCoroutine()
check('Green',1)
hint('Green',"Starts rival's turn")
-- Green ends via the on-screen button. Inspect the hand AND the announcement
-- before the coroutine starts, during the bot action, and after completion.
delayBot=true
nativeEndTurn()
assert(starts==2 and rivalBusy)
assert(active=='Green' and table.concat(announced,',')=='Blue,Green','Early handoff before rival')
campaignEndTurnCoroutine()
assert(rivals==1 and rivalBusy and active=='Green')
hint('Red',"Rival's turn")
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
hint('Green','Partner goes next')
Player.Blue.is_face_down=true
refreshRoundControls()
hint('Green','Rival out of actions')
Player.Blue.is_face_down=false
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
local Physics={cast=function()return {} end}
local function getAvailableArcheologist()
 if not noPawn then return {
   setAngularVelocity=noop,setVelocity=noop,setRotationSmooth=noop,
   getBoundsNormalized=function()return {size={y=2.088},offset={y=0}} end,
   setPositionSmooth=function(p,collide)
     assert(p.y>2.57 and p.y<2.70 and collide==false)
     moves=moves+1
   end} end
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
 'function BoardSpaces.campsFlooded()', 'function BoardSpaces.refresh()')+part(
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
-- A reward must reach the top of this player's deck before its site draw.
local pending
Wait={condition=function(fn,ready)
 assert(not ready())
 pending=function()assert(ready()) fn() end
end}
Campaign.incoming={Blue=1,Green=1}
deliverRewards('Blue',nil,'d')
assert(draws==1 and pending)
Campaign.incoming.Blue=0
pending()
assert(draws==2)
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
local BoardSpaces={}
local zones={play=zone(played),all=zone({}),discard=zone({}),rival=zone({})}
function getObjectFromGUID(id) return zones[id] end
options={solo=true,campaign=true,chapter=2,staff=1,objectives=0,playerBoards={Blue=5}}
seatedPlayerColors={'Blue','Red'}
PLAYER_VARS={Blue={pawns={},playAreaZoneGuid='play',allZoneGuid='all'},Red={}}
solo={pawns={},deckPositions={{}},zones={discard='discard',deck='rival'}}
TOKEN_GUIDS={food={}}
Hotseat={restoreTurnOrder=noop,refresh=noop}
Campaign={refreshPigeons=noop,checkAchievements=noop}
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
""" + part('local function rivalPawns()', 'function setupStartingResources()') + part('local pendingTentResets', 'local function roundComplete()') + part(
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
-- Chapter 4 floods only after Round II has finished and the players have returned home.
do
 local oldBroadcast=broadcastToAll
 local events={}
 function broadcastToAll(msg)
  if msg:find('Starting Round') then events[#events+1]=msg end
  if msg:find('hidden text 43') then
   assert(msg=='Crashed Plane and White Tree now count as both campsites and level I sites. Read hidden text 43.')
   events[#events+1]='flood '..round
  end
 end
 function Campaign.raiseTide() events[#events+1]='tide '..round return true end
 function Campaign.waveZ(row) assert(row==1 or row==2) return row==1 and -23.36 or -19.26 end
 local vec={}
 function Vector(x,y,z) return setmetatable({x=x,y=y,z=z},vec) end
 vec.__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end
 vec.__sub=function(a,b) return Vector(a.x-b.x,a.y-b.y,a.z-b.z) end
 local function piece(x,y,z)
  local obj={pos=Vector(x,y,z)}
  obj.getPosition=function()return obj.pos end
  obj.setPositionSmooth=function(p,collide,fast)
   assert(collide==false and fast)
   obj.pos=p
  end
  return obj
 end
 local board=piece(0,1.481,-34)
 local checks=0
 board.isSmoothMoving=function()checks=checks+1 return checks<=3 end
 local flips,returned=0,0
 board.getData=function()return {CustomImage={ImageSecondaryURL='water'}}end
 board.setLock=function(lock)assert(lock)end
 board.setRotation=function(rot)assert(rot==facedown) flips=flips+1 end
 board.getSnapPoints=function()return {{tags={'research'}},{tags={'assistant'},position=Vector(-1.144,0.1,-0.409)}}end
 board.setSnapPoints=function(snaps)
  assert(#snaps==1 and snaps[1].position.x==1.144 and snaps[1].position.y==-0.1)
 end
 zones['0759b1'],zones['3d25c6']=board,piece(13,1.66,-19.26)
 BAG_GUIDS={resources={t='tablet',a='arrow',j='jewel'},blocking='waves'}
 zones.tablet,zones.arrow,zones.jewel=piece(-16,1.6,-30),piece(-8,1.6,-30),piece(0,1.6,-30)
 local waves={piece(7,2,-23.36),piece(7,2,-19.26),piece(7,2,-10.84)}
 for _,wave in ipairs(waves) do wave.getName=function()return 'Wave'end end
 function getObjects()return waves end
 zones.waves={putObject=function(obj) assert(obj~=waves[3]) returned=returned+1 end}
 ASSISTANT_ZONES={'one','two','three'}
 local stack,single=piece(9,1.7,-30.73),piece(14,1.7,-30.73)
 stack.type,single.type='Deck','Card'
 zones.one,zones.two,zones.three=piece(9,3,-30.73),piece(14,3,-30.73),piece(18,3,-30.73)
 for _,id in ipairs(ASSISTANT_ZONES) do
  local z=zones[id]
  z.setPositionSmooth=nil
  z.setPosition=function(p)
   assert(checks>3 and stack.pos.z==single.pos.z and single.pos.z==p.z)
   z.pos=p
  end
 end
 zones.one.getObjects,zones.two.getObjects,zones.three.getObjects=zone({stack}).getObjects,zone({single}).getObjects,empty
 local BoardSpaces={refresh=noop}
 faceup={}
 SITE_OFFSETS={guardian=Vector(0,0.05,0.7)}
 local sites={[6]={pos=Vector(-10.62,1.6,-0.38)},[7]={pos=Vector(-3.87,1.6,-1.82)}}
 function getBoardData() return {lvl1=sites} end
 local function card(tag,p)
  local c=piece(p.x,p.y,p.z)
  c.rot,c.turns=facedown,0
  c.hasTag=function(t)return t==tag end
  c.setLock=function(v)c.locked=v end
  c.setRotationSmooth=function(rot,collide,fast)assert(collide==false and fast) c.rot=rot c.turns=c.turns+1 end
  return c
 end
 local pairsAt,original={},SearchLib.atPosition
 for i,slot in pairs(sites) do
  local p=slot.pos
  local tile=card('site1',p+Vector(0,0.4,0))
  local guardian=card('guardian',p)
  slot.tile,slot.guardian=tile,guardian
  pairsAt[p]=i==6 and {tile,guardian} or {guardian,tile}
 end
 local other=card('idol',sites[6].pos)
 table.insert(pairsAt[sites[6].pos],other)
 function SearchLib.atPosition(pos,filter)
  if filter~='isCard' then return original(pos,filter) end
  assert(round==3 and pairsAt[pos])
  return pairsAt[pos]
 end
""" + part('function BoardSpaces.campsFlooded()', 'function BoardSpaces.refresh()') + part(
 'Campaign.highGroundSites =', 'function Campaign.sites(enc)') + part(
 'function Campaign.returnWaveAt(', 'function Campaign.drawLossFear(') + part(
 'function Campaign.floodCoast()', '-- helper function to detect if a player has a faceup miners helmet') + """
 options.chapter=4
 zones.play=zone({})
 for r=1,3 do
  round,startPlayerIndex,soloStatus=r,2,{}
  assert(nextRoundCoroutine()==1 and round==r+1)
  Campaign.floodCoast() -- A repeat call must not flip, move or announce twice.
  if r==1 then assert(flips==0 and board.pos.z==-34 and returned==0) end
  for _,slot in pairs(sites) do
   local tile,guardian=slot.tile,slot.guardian
   if r==1 then
    assert(tile.rot==facedown and guardian.rot==facedown and tile.pos.y>guardian.pos.y)
   else
    assert(tile.rot==faceup and guardian.rot==faceup and tile.turns==1 and guardian.turns==1)
    assert(tile.locked and not guardian.locked and tile.pos==slot.pos)
    assert(guardian.pos.x==tile.pos.x and guardian.pos.y>tile.pos.y)
    assert(math.abs(guardian.pos.z-tile.pos.z-0.7)<0.001)
   end
  end
  assert(other.turns==0)
 end
 assert(table.concat(events,',')=='tide 1,Starting Round 2,tide 2,Starting Round 3,flood 3,tide 3,Starting Round 4')
 assert(flips==1 and returned==2 and math.abs(board.pos.z+26.16)<0.001)
 assert(zones['3d25c6'].pos.y>board.pos.y and zones.tablet.pos.z==-30 and zones.tablet.pos.y>board.pos.y)
 assert(math.abs(stack.pos.z+22.89)<0.001 and stack.pos.z==zones.one.pos.z)
 assert(single.pos.z==zones.two.pos.z and stack.pos.z==zones.three.pos.z)
 -- Never pull a held guardian away or draw a replacement if a tile is missing.
 round=3
 sites[6].guardian.held_by_color='Blue'
 pairsAt[sites[7].pos]={sites[7].guardian}
 assert(not Campaign.revealHighGround())
 assert(sites[6].guardian.turns==1 and sites[7].tile.turns==1)
 assert(sites[6].tile.turns==2 and sites[7].guardian.turns==2)
 round,SearchLib.atPosition=4,original
 options.chapter,broadcastToAll=2,oldBroadcast
end
print('Passed Chapter 4 flood timing, water board, assistants, site and guardian reveals and chat')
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
 delivery.isDestroyed=function()return false end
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

# Standard setup can replace the entire board. Simulate the new tile arriving
# before its custom image and physics are ready, even after the button delay.
LuaRuntime().execute("""
local vec={}
function Vector(x,y,z) return setmetatable({x=x,y=y,z=z},vec) end
vec.__add=function(a,b) return Vector(a.x+b.x,a.y+b.y,a.z+b.z) end
""" + part('MAIN_BOARD_DATA ', 'solo                        = {') + part(
    'function getBoardData(', 'local BoardSpaces =') + part(
    'function checkDoneSpawning()', 'local function readCardExpansions()') + part(
    'local function placeSetupIdol(', 'function setupMoonstaff()') + """
faceup,facedown='up','down'
Wait={frames=function(fn) fn() end}
function printToAll() end
BAG_GUIDS={}
function getObjectFromGUID() return {getData=function()return {ContainedObjects={}} end} end
for state=1,4 do
  options={board=state,researchTrack=state<=2 and state or state+4}
  boards={}
  local board={getStateId=function()return state end,spawning=true,loading_custom=false}
  local initial={getStateId=function()return 1 end,
    setState=function(id) assert(id==state and id~=1) return board end}
  function getObjectByTag() return state==1 and board or initial end
  function createBoardButtons(obj) assert(obj==board) end
  local up,down=0,0
  decks={idols={type='Deck',getQuantity=function()return 30 end,getObjects=function()return {} end,
    takeObject=function(args)
      assert(not board.spawning and not board.loading_custom,'Idol dealt before the board loaded')
      assert(args.position.y>1.58 and args.smooth==false)
      if args.rotation==faceup then up=up+1 else down=down+1 end
    end}}
  local run=coroutine.wrap(setupBoard)
  for i=1,3 do run() end
  board.spawning,board.loading_custom=false,true
  for i=1,25 do run() end
  assert(up==0 and down==0)
  board.loading_custom=false
  run()
  assert(up==12 and down==(state==4 and 8 or 4))
end
print('Passed slow standard board loads and idol counts on all four boards')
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
local Hotseat={actor=same,lastDraw=noop}
local function isSeated()return true end
local pawnY=2.3
local function broadcastToColor()end
local function broadcastToAll()end
local faceup,facedown='up','down'
local RESOURCE_LABELS={j='jewel'}
local getPlayerName,gainResource,listToText=same,noop,table.concat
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
local empty,loose,rewards,siteDraw,guardianDraw
local arrive
local Wait={condition=function(done,ready)
  assert(not ready() and not arrive)
  arrive=function()
    siteDraw.moving=false
    assert(ready())
    arrive=nil
    done()
  end
end}
local function getObjectFromGUID(zone)
  if empty then return {getObjects=function()return {}end} end
  local card={type='Card',getGMNotes=function()return rewards end}
  function card.setLock(value)card.locked=value end
  local function draw(p,r,smooth)
    card.pos,card.rot,card.smooth=p,r,smooth
    if zone=='guardian' then
      assert(siteDraw.locked and siteDraw.smooth and not siteDraw.moving and siteDraw.rot==faceup)
      assert(p.y>siteDraw.pos.y+0.3 and p.x==siteDraw.pos.x)
      assert(math.abs(p.z-siteDraw.pos.z-SITE_OFFSETS.guardian.z)<0.001)
      guardians,guardianDraw=guardians+1,card
    else
      placed,siteDraw=placed+1,card
    end
    return card
  end
  function card.setRotation(r)card.rot=r end
  function card.isDestroyed()return false end
  function card.isSmoothMoving()return card.moving end
  function card.setPositionSmooth(p,collide)
    assert(collide==false)
    card.moving=true
    draw(p,card.rot,true)
  end
  local deck={type='Deck',getBounds=function()return {center=Vector(0,2,0),size=Vector(4,1,5)} end,
    takeObject=function(args)
      assert(args.smooth==false and args.position.y>2.5 and args.position.x==0)
      card.rot=args.rotation
      args.callback_function(card)
      return card
    end}
  return {getObjects=function()return {loose and card or deck}end}
end
vec.__index={setAt=function(v,k,n) v[k]=n return v end,copy=function(v)return Vector(v.x,v.y,v.z)end}
""" + part('MAIN_BOARD_DATA ', 'solo                        = {') + part(
    'function getBoardData(', '-- Only cards placed by campaign setup') + part(
    'function BoardSpaces.availablePawn(', 'function attemptMove(') + part(
    'TEXT_REWARDS = {', 'local function getRivalButtonZone(') + part(
    'function getSitePawns(', 'function convertGlobalPosToBoard(') + """
for state=1,4 do
  pieces,options={},{board=state}
  loose,rewards=false,'j'
  moves,placed,guardians=0,0,0
  setupInProgress=true
  createBoardButtons(board)
  for i=11,44,3 do assert(not hidden(i) and hidden(i+1) and hidden(i+2)) end
  setupInProgress=false
  edits=0
  local data=getBoardData(board)
  assert(buttons[1].label=='+' and buttons[47].label=='Take / Buy')
  assert(not buttons[1].tooltip)
  for i=11,44,3 do
    assert(buttons[i].tooltip=='Left-click to auto-pay for a new site.\\nRight-click to pay manually.')
  end
  for i=47,52 do
    assert(buttons[i].tooltip=='Left-click to take without paying.\\nRight-click to buy at the listed price.\\nRight-click empty slot to refill')
  end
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
  assert(placed==1 and guardians==0 and hidden(12) and hidden(13))
  arrive()
  assert(guardians==1)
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
  assert(placed==3 and guardians==1 and hidden(39) and hidden(40) and siteDraw.smooth)
  -- Level II: gold assistant is a pending choice. A jewel alone resolves automatically.
  for i=3,4 do
    loose=(state%2==0)
    rewards=i==4 and 'jz' or 'j'
    pieces.pawn={piece(data.lvl2[i].pos+SITE_OFFSETS.spotLvl2)}
    BoardSpaces.refresh()
    local both=37+3*(i-1)
    assert(not hidden(both))
    click(both)
    click(both)
    assert(guardians==i-2)
    arrive()
    assert(placed==i+1 and guardians==i-1 and hidden(both))
    assert(not guardianDraw.locked and guardianDraw.rot==(i==4 and facedown or faceup))
  end
end
-- Stale clicks, normal refresh, and recreating the UI all respect the flooded camps.
do
  local priorMoves=moves
  Campaign={}
""" + part('Campaign.highGroundSites =', 'function Campaign.revealHighGround()') + """
  pieces,options,round={},{board=2,campaign=true,chapter=4},1
  local data=getBoardData(board)
  pieces.site1={piece(data.lvl1[6].pos,'Card'),piece(data.lvl1[7].pos,'Card')}
  for r=1,2 do
    round,setupInProgress=r,r==1
    createBoardButtons(board)
    assert(hidden(26) and hidden(29))
    setupInProgress=false
    BoardSpaces.refresh()
    for i=1,10 do assert(not hidden(i)) end
    for i=11,44,3 do assert(hidden(i)==(i==26 or i==29)) end
    for i=26,31 do assert(hidden(i)) click(i) end
    assert(moves==priorMoves)
  end
  round=3
  click(1)
  assert(moves==priorMoves)
  BoardSpaces.refresh()
  for pass=1,2 do
    for i=1,10 do assert(hidden(i)) click(i) end
    assert(moves==priorMoves and not hidden(26) and not hidden(29) and buttons[47].label=='Take / Buy')
    createBoardButtons(board)
  end
  pieces.pawn={piece(data.lvl1[6].pos+SITE_OFFSETS.spotLvl1)}
  BoardSpaces.refresh()
  assert(hidden(26) and not hidden(29) and hidden(27) and hidden(28))
  pieces.pawn={}
  BoardSpaces.refresh()
  assert(not hidden(26))
  -- A stale callback from an open site must still honor the current round.
  round=2
  click(26)
  click(29)
  assert(moves==priorMoves)
  options.chapter=3
  createBoardButtons(board)
  assert(not hidden(1) and not hidden(26) and not hidden(29))
end
print('Passed Chapter 4 High Ground controls, flooded camps and reload')
"""+part('TEST_VARS   ', 'COLOR_LIST  ')+part('function createResearchTestButtons(', '-- MARK: UTIL')+"""
assert(TEST_VARS.researchButtons==false)
for state=1,4 do
  options={board=state,solo=true}
  local count=state==3 and 54 or 52
  TEST_VARS.researchButtons=false
  createBoardButtons(board)
  assert(#buttons==count)
  TEST_VARS.researchButtons=true
  createBoardButtons(board)
  createBoardButtons(board)
  assert(#buttons==count+4)
  for i,label in ipairs({'Research Left','Research Right','Notebook Left','Notebook Right'}) do
    local b=buttons[count+i]
    assert(b.tooltip=='Move once and collect track rewards.\\nNo action tile is drawn.')
    assert(b.label==label and _G[b.click_function] and b.position.x==(state>=3 and 34 or 26))
  end
  options.solo=false
  createBoardButtons(board)
  assert(#buttons==count)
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
assert(plus.width==0 and plus.position.z==snap.z and plus.tooltip=="Use a supply assistant's silver effect.")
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
Physics={cast=function()return {{hit_object=mat,normal={y=1},point={y=1.581}}} end}
mat.hasTag=function(tag)return tag=='Playermat' end
worker.setVelocity,worker.setAngularVelocity,worker.setRotationSmooth=noop,noop,noop
worker.getBoundsNormalized=function()return {size={y=2.088},offset={y=0}} end
worker.setPositionSmooth=function(p)
  assert(p.x==spot.x and p.z==spot.z and p.y>2.625 and p.y<2.68 and spot.y==1.6)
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

-- Exercise the visible mat hit areas, including a flipped card beside a used silver one.
local top,bottom=Vector(-0.278,0.05,-0.44),Vector(-0.278,0.05,0.425)
mat.getSnapPoints=function()return {{tags={'idol'}},{tags={'assistant'},position=top},
  {tags={'assistant'},position=bottom}} end
mat.positionToWorld=function(p)return Vector(59-5.25*p.x,1.531+p.y,19-5.25*p.z)end
local hits={plus}
mat.getButtons=function()return hits end
mat.createButton=function(b)hits[#hits+1]=b end
mat.editButton=function(b)
  local hit=hits[b.index+1]
  hit.width,hit.height=b.width,b.height
end
BoardSpaces.addAssistantSlots('Blue')
local function assistant(snap,y)
  local card=piece(mat.positionToWorld(snap)+Vector(0,0.04,0),'Card')
  card.rot=Vector(0,y,0)
  card.getRotation=function()return card.rot:copy()end
  card.setRotationSmooth=function(r)card.rot=r end
  return card
end
local a,b=assistant(top,180),assistant(bottom,270)
local upper,lower=hits[2],hits[3]
local function clickSlot(hit,card,color,alt)
  assert(hit.width>0 and hit.width==hit.height and hit.color[4]==0)
  local p=hit.position
  assert(math.abs(59+5.25*p.x-card.pos.x)<0.01 and math.abs(19-5.25*p.z-card.pos.z)<0.01)
  assert(1.531+p.y>card.pos.y and hit.rotation==nil)
  _G[hit.click_function](mat,color,alt)
end
Hotseat.actor=same
pieces={assistant={a,b,piece(a.pos,'Deck'),piece(a.pos,'Scripting')}}
BoardSpaces.refresh()
BoardSpaces.refresh()
assert(#hits==3 and plus.width==520)
clickSlot(upper,a,'Green')
clickSlot(upper,a,'Blue',true)
assert(a.rot.y==180)
for _,side in ipairs({0,180,0}) do
  a.moving=true
  a.rot.z=side
  a.is_face_down=side==180
  BoardSpaces.refresh()
  clickSlot(upper,a,'Blue')
  assert(a.rot.y==180)
  a.moving=false
  BoardSpaces.refresh()
  clickSlot(upper,a,'Blue')
  assert(a.rot.y==270 and a.rot.z==side and b.rot.y==270)
  BoardSpaces.refresh()
  clickSlot(upper,a,'Blue')
  assert(a.rot.y==180 and a.rot.z==side)
end
Hotseat.actor=function()return 'Blue' end
b.rot.y=269.8
clickSlot(lower,b,'Green')
assert(b.rot.y==180)
a.held_by_color='Blue'
clickSlot(upper,a,'Blue')
BoardSpaces.refresh()
assert(upper.width==0 and lower.width>0)
a.held_by_color=nil
a.pos=Vector(9,1.6,-30)
BoardSpaces.refresh()
assert(upper.width==0 and a.rot.y==180)
a.pos=mat.positionToWorld(top)
BoardSpaces.refresh()
assert(upper.width>0 and #hits==3)
a.pos=Vector(9,1.6,-30)
_G[upper.click_function](mat,'Blue')
assert(a.rot.y==180 and b.rot.y==180)
print('Passed mat clicks before and after flips, adjacent assistants, ownership, supply and drag checks')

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

track_data=(Path(__file__).resolve().parents[1]/'src/ResearchTrackData.ttslua').read_text(encoding='utf8')

# Waterfall setup must use two distinct tiles even if TTS still returns the
# original bag contents immediately after the first draw.
waterfall_board=json.loads((Path(__file__).resolve().parents[1]/
    'objects/BirdTemple.b575a0/WaterfallTemple.8715ec.json').read_text(encoding='utf8'))
transform=waterfall_board['Transform']
snaps=[p['Position'] for p in waterfall_board['AttachedSnapPoints'] if 'waterfall' in p.get('Tags',[])]
assert len(snaps)==4 and transform['rotY']==180
# The four outline centers on the 2006 x 5594 board image, independent of the setup coordinates.
for u,v in [(622,2383),(1119,2385),(601,4630),(1099,4629)]:
    assert any(abs(1003-2797*p['x']-u)<3 and abs(2797+2797*p['z']-v)<3 for p in snaps)
for guid in ('fa97ae','dcf0e1'):
    tile=json.loads((Path(__file__).resolve().parents[1]/
        f'objects/MiscTokens.47fde4/Waterfall.{guid}.json').read_text(encoding='utf8'))
    assert tile['Snap'] and not tile['Locked'] and 'waterfall' in tile['Tags']
    assert tile['Transform']['scaleX']==tile['Transform']['scaleZ']==0.397

LuaRuntime().execute("""
local vec={}
vec.__index=vec
function Vector(x,y,z)
  if type(x)=='table' then return Vector(x[1],x[2],x[3]) end
  return setmetatable({x,y,z},vec)
end
vec.__add=function(a,b)return Vector(a[1]+b[1],a[2]+b[2],a[3]+b[3])end
function vec:setAt(_,y) return Vector(self[1],y,self[3]) end
local RESEARCH_TRACK_DATA=(function()
"""+track_data+"""
end)()
local function noop() end
local faceup,facedown,tileY='up','down',1.6
local BAG_GUIDS={researchBonus='bonus',miscTokens='misc',campaignItems='campaign'}
local EXPANSION_DECKS={missingExpedition={assistants='assistants'}}
local SetupParts={enabled=function()return true end}
local bags={assistants={getObjects=function()return {} end},campaign={}}
local options,seatedPlayerColors,boards,sites,warning
local decks={sites1={}}
local function moveSetupCardsToTrack(deck,n) sites=n return deck end
local function getObjectFromGUID(guid)return bags[guid] end
local function getObjectByTag()
  return {getStateId=function()return 1 end,setState=function(id)
    assert(id==6)
    return {loading_custom=true}
  end}
end
local function broadcastToAll(s) warning=s end
local spawnObjectData=noop
"""+part('function checkDoneSpawning()', 'local function readCardExpansions()')+part(
    'local function usesResearchBonuses()', 'function setupArtifactsItemsFear()')+"""
local function check(campaign,colors,missing)
  options={campaign=campaign,chapter=5,researchTrack=6,rescued={}}
  seatedPlayerColors,boards,sites,warning=colors,{},nil,nil
  local stock={{GUID='first',Nickname='Waterfall'},{GUID='other',Nickname='Time'}}
  if not missing then table.insert(stock,{GUID='second',Nickname='Waterfall'}) end
  local placed,up,down,lower={},0,0,0
  bags.misc={getData=function()return {ContainedObjects=stock} end,takeObject=function(args)
    assert(not boards.researchTrack.loading_custom and args.smooth==false and args.rotation==faceup)
    assert(args.guid and not placed[args.guid])
    placed[args.guid]=args.position
    return {}
  end}
  bags.bonus={shuffle=noop,takeObject=function(args)
    assert(not boards.researchTrack.loading_custom and args.smooth==false)
    if args.rotation==faceup then
      up=up+1
      if args.position[3]<-15 then lower=lower+1 end
    else
      assert(args.rotation==facedown)
      down=down+1
    end
  end}
  local run=coroutine.wrap(setupResearchTrack)
  assert(run()==0 and run()==0 and up==0 and not next(placed))
  boards.researchTrack.loading_custom=false
  local result=run()
  if missing then assert(result==false and warning:find('Waterfall')) return end
  assert(result~=false and not warning and sites==#colors)
  assert(up==2+2*#colors and lower==#colors and down==#colors)
  assert(placed.first[1]==11.235 and placed.first[3]==-2.216)
  assert(placed.second[1]==11.069 and placed.second[3]==-18.839 and not placed.other)
end
check(true,{'Blue','Red'})
check(true,{'Blue','Green','Red'})
check(false,{'Blue','Green','Yellow','Red'})
check(true,{'Blue','Red'},true)
print('Passed Waterfall setup for Chapter 5 solo, co-op, standard and missing tiles')
""")

# Run the actual rival movement against bonus tiles from the setup coordinates.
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
local waterfalls={}
local function waterfallTile(pos)
  local tile={pos=pos,moves=0,hasTag=function(tag)return tag=='waterfall' end}
  tile.isSmoothMoving=function()return tile.moving end
  tile.setPositionSmooth=function(dest)
    assert(not tile.held_by_color and not tile.moving)
    if tile.rejected then return false end
    tile.pos,tile.moves=dest,tile.moves+1
    return true
  end
  table.insert(waterfalls,tile)
  return tile
end
local SearchLib={}
function SearchLib.atPosition(pos,filter)
  local hits={}
  if type(filter)=='function' then
    assert(not filter({hasTag=function()return false end}))
    for _,tile in ipairs(waterfalls) do
      if filter(tile) and math.abs(pos[1]-tile.pos[1])<0.5 and math.abs(pos[3]-tile.pos[3])<0.5 then
        table.insert(hits,tile)
      end
    end
  end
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
  waterfalls={}
  local upper=waterfallTile(waterfall.rows[3].waterfall.left)
  local lower=waterfallTile(waterfall.rows[7].waterfall.right)
  step(9,0)
  step(8,0)
  assert(upper.moves==0 and lower.moves==0)
  step(7,1)
  assert(lower.moves==1 and lower.pos==waterfall.rows[7].waterfall.left and upper.moves==0)
  assert(removed[1]==bonuses[5+shift] and landing[1]==slots[5+shift][1])
  step(6,1)
  step(4,2)
  assert(removed[2]==bonuses[3+shift] and landing[1]==slots[3+shift][1])
  assert(upper.moves==0 and lower.moves==1)
  step(3,2)
  assert(upper.moves==1 and upper.pos==waterfall.rows[3].waterfall.right and lower.moves==1)
  step(2,3)
  assert(removed[3]==bonuses[1+shift])
  silver=nil
  step(1,4)
  assert(removed[4]==top and not bottom.gone and not silver)
  step(1,4)
  assert(silver==waterfall.templeTileData[2].positions[1+shift] and not bottom.gone)
  assert(upper.moves==1 and lower.moves==1)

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
-- A manual slide between the two rival markers changes which side the notebook finds.
options.campaign,options.chapter=true,5
for _,row in ipairs({7,3}) do
  local pair=waterfall.rows[row].waterfall
  waterfalls={}
  local tile=waterfallTile(pair.left)
  local notices,warnings=0,0
  broadcastToAll=function(message)
    if message=='The rival moved the waterfall tile.' then notices=notices+1 end
    if message:find('Check the waterfall') then warnings=warnings+1 end
  end
  reset('right',row+1)
  soloStatus.journal.row=row+1
  assert(not rivalResearch('journal',true) and tile.moves==0 and notices==0 and warnings==0)
  assert(rivalResearch('magnifying',true) and tile.moves==1 and tile.pos==pair.right and notices==1)
  tile.pos={pair.left[1]+0.05,pair.left[2],pair.left[3]}
  assert(rivalResearch('journal',true) and tile.moves==2 and tile.pos==pair.right and notices==2)
  reset('left',row+1)
  assert(rivalResearch('magnifying',true) and tile.moves==3 and tile.pos==pair.left)
  assert(notices==3 and warnings==0)
  for _,state in ipairs({'held_by_color','moving','rejected'}) do
    reset('left',row+1)
    tile[state]=true
    assert(rivalResearch('magnifying',true) and tile.moves==3)
    tile[state]=nil
  end
  waterfalls={}
  reset('left',row+1)
  assert(rivalResearch('magnifying',true) and soloStatus.magnifying.row==row)
  assert(notices==3 and warnings==4)
  broadcastToAll=noop
end
options.campaign,options.chapter=false,nil
print('Passed rival Waterfall slides, chat confirmations, manual moves and blocked notebook')
reset('left',6)
soloStatus.journal.row=7
local researchMessage
broadcastToAll=function(message) researchMessage=message end
assert(rivalResearch('journal',true) and landing[1]>15)
assert(researchMessage=='Rival researches with its notebook.')
broadcastToAll=noop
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

-- Use the real movement coroutine. Drawing a tile or passing the turn would
-- fail here because none of the rival's deck or turn handlers are installed.
"""+part('TEST_VARS   ', 'COLOR_LIST  ')+part('local function removeRivalNotebook()', 'local function prepareRivalDeck(')+part(
    'function createResearchTestButtons(', '-- MARK: UTIL')+"""
local previousToken,removedBook=getResearchToken,false
getResearchToken=function()return {destruct=function() removedBook=true end}end
TEST_VARS.researchButtons=true
removeRivalNotebook()
assert(not removedBook)
TEST_VARS.researchButtons=false
removeRivalNotebook()
assert(removedBook)
getResearchToken=previousToken
local actions={}
local board={createButton=function(b)actions[b.label]=_G[b.click_function]end}
function convertGlobalPosToBoard(pos)return pos end
function isSeated(color)return color=='Blue' end
options={solo=true,board=1,researchTrack=6}
TEST_VARS.researchButtons,doneLoading,round=true,true,1
local task
function startLuaCoroutine(_,name)
  task=coroutine.create(_G[name])
  assert(coroutine.resume(task))
  return true
end
wait=function()coroutine.yield(0)end
createResearchTestButtons(board)
local function click(label)
  actions[label](board,'Blue')
  local started=task
  assert(started and rivalBusy)
  actions['Research Right'](board,'Blue')
  assert(task==started)
  while coroutine.status(task)~='dead' do assert(coroutine.resume(task)) end
  assert(not rivalBusy and currentDecisionArrow=='right')
  task=nil
end
for _,side in ipairs({'Left','Right'}) do
  reset('right',0)
  click('Notebook '..side)
  assert(soloStatus.journal.row==0)
  click('Research '..side)
  click('Notebook '..side)
  local path=side=='Left' and 1 or 2
  for _,marker in ipairs({soloStatus.magnifying,soloStatus.journal}) do
    assert(marker.row==9 and marker.path==path)
  end
end
-- On Spider the glass and notebook may be level on different branches.
broadcastToAll=function(message) researchMessage=message end
local glassLimit="The rival's notebook can't move ahead of its magnifying glass."
local lanternLimit="The rival's notebook can't move ahead of its lantern."
options.board,options.researchTrack=3,7
reset('right',0)
local bonus=add(RESEARCH_TRACK_DATA[7].rows[10].bucketData.pos)
click('Research Left')
click('Research Left')
click('Notebook Right')
click('Notebook Right')
assert(soloStatus.magnifying.row==12 and soloStatus.journal.row==13)
landing=nil
click('Notebook Right')
assert(soloStatus.journal.row==13 and not landing and not bonus.gone,
  'Spider notebook passed the glass at the first fork or took the bonus early')
assert(researchMessage==glassLimit)
click('Research Left')
click('Notebook Right')
assert(soloStatus.magnifying.row==11 and soloStatus.journal.row==10 and bonus.gone)

-- Compare all pairs of spaces against the printed rows, from start to temple.
local levels={{0},{14},{12,13},{11,10},{9,8},{5,6,7},{4,3},{2},{1}}
local height={}
for row,spaces in ipairs(levels) do
  for _,space in ipairs(spaces) do height[space]=row end
end
local savedWait=wait
wait=noop
for glass,limit in pairs(height) do
  for book,row in pairs(height) do
    for _,arrow in ipairs({'left','right'}) do
      reset(arrow,glass)
      soloStatus.journal.row=book
      local moved=rivalResearch('journal',true)
      -- Space 2 is the last notebook space before the temple.
      assert(moved==(row<limit and book~=2),glass..' / '..book..' / '..arrow)
      if moved then assert(height[soloStatus.journal.row]==row+1)
      else assert(not landing and soloStatus.journal.row==book) end
    end
  end
end
print('Passed Spider notebook limits on all branches and bonus timing')

-- On Owl either the glass or the lantern can be the higher marker.
options.board,options.researchTrack=4,8
reset('left',6)
soloStatus.journal.row=6
assert(not rivalResearch('journal',true) and researchMessage==glassLimit)
for _,pair in ipairs({{6,7,glassLimit},{7,6,lanternLimit},{6,6,glassLimit}}) do
  reset('left',pair[1])
  soloStatus.hasLantern=true
  soloStatus.lantern={row=pair[2],path=1}
  soloStatus.journal.row=7
  assert(rivalResearch('journal',true) and soloStatus.journal.row==6)
  assert(not rivalResearch('journal',true) and soloStatus.journal.row==6)
  assert(researchMessage==pair[3])
end
wait=savedWait
print('Passed Owl notebook limit with either marker ahead')

actions['Research Left'](board,'Grey')
componentUiLowered=true
actions['Research Left'](board,'Blue')
componentUiLowered=false
TEST_VARS.researchButtons=false
actions['Research Left'](board,'Blue')
assert(not task)
print('Passed research controls, notebook retention, one move per click and arrow restoration')
""")

# Player and Professor counters share the same click directions.
LuaRuntime().execute(part('RESOURCE_LABELS ', 'seatedPlayerColors ') +
    part('function setupButtonsMisc()', 'function onClick_resourceBag(') + """
local function noop() end
local buttons={}
BUTTON_BLOCK_GUID='block'
BAG_GUIDS={resources={}}
PLAYER_VARS={Blue={resourceBagZones={},resourceBags={}}}
for _,r in ipairs({'t','a','j','c','s'}) do
  PLAYER_VARS.Blue.resourceBagZones[r]='zone'..r
  PLAYER_VARS.Blue.resourceBags[r]=r
end
options={solo=true,playerBoards={Blue=4}}
SUITCASE_RESOURCE_BAG_GUIDS={t='caseT',s='caseS'}
seatedPlayerColors={'Blue','Red'}
BoardSpaces={addAssistantSlots=noop}
PlayermatApi={getZonePosition=noop}
SearchLib={atPosition=function()return {} end}
registerComponentUi,Vector=noop,noop
function getObjectFromGUID(id)
  return {getQuantity=function()return 0 end,getScale=function()return {x=1,y=1,z=1} end,
    createButton=function(b)buttons[id]=b.tooltip end}
end
setupButtonsMisc()
for r,id in pairs(PLAYER_VARS.Blue.resourceBagZones) do
  assert(buttons[id]=='Left-click to gain 1 '..RESOURCE_LABELS[r]..'.\\nRight-click to spend 1.')
end
for r,id in pairs(SUITCASE_RESOURCE_BAG_GUIDS) do
  assert(buttons[id]=='Left-click to store 1 '..RESOURCE_LABELS[r]..'.\\nRight-click to spend 1 from the suitcase.')
end
""")

# The arrow rotates in both directions. Only the wheel's menu detaches teeth.
for module in ('MechanicBoard','GoldenToothAttacher','Wheel'):
    code=(Path(__file__).resolve().parents[1]/'src'/(module+'.ttslua')).read_text(encoding='utf8')
    LuaRuntime().execute("""
    local seen,menu={},{}
    local angle,removed=0,0
    Vector=function(_,y)return y end
    Wait={time=function(fn)fn()end}
    self={
      createButton=function(b)seen[b.click_function]=b.tooltip end,
      addContextMenuItem=function(label,fn)menu[label]=fn end,
      removeAttachments=function()removed=removed+1 end,
      getPosition=function()return 0 end,
      getData=function()return {} end,
      isSmoothMoving=function()return false end,
      call=function(name,args)
        assert(name=='turnWheel' and args.color=='Blue')
        angle=angle+args.step*90
      end
    }
    getObjectsWithTag=function(tag)assert(tag=='Wheel') return {self} end
    """+code+"""
    onLoad()
    if rotateWheel then
      local tip=seen.rotateWheel
      assert(tip:find('Left-click to turn 90',1,true) and tip:find('clockwise.\\nRight-click to turn 90',1,true))
      assert(tip:find('counterclockwise',1,true) and tip:find('Drop one gold widget',1,true))
      rotateWheel(self,'Blue',false)
      assert(angle==90)
      rotateWheel(self,'Blue',true)
      assert(angle==0 and removed==0)
    elseif attachToWheel then
      for _,d in ipairs({'North','East','South','West'}) do
        local hint=seen['attach'..d]
        assert(hint=='Attach a tooth on the '..d:lower()..' side.\\nRight-click the wheel rim > Unattach Teeth')
      end
    else
      menu['Unattach Teeth']('Blue')
      assert(removed==1)
    end
    """)
print('Player inventory, suitcase, wheel and golden tooth hints passed')
