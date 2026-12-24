#pragma once
#include <Arduino.h>

// Single-page control UI served from flash at "/" — works with no SD card.
// Talks to the JSON/text API in WebPortal.cpp and the /ws WebSocket.
//
// THIS FILE IS THE MASTER PAGE AND IS NOT COMPILED.
//
// A board runs one module type and should carry only that type's controls, so
// firmware/tools/gen_tables.py generates `web/ModuleUI.h` from this file for
// the type the env is building (see platformio.ini) — that generated header is
// what WebPortal.cpp includes. The hub (main_python) still reads THIS file and
// serves it whole for a module reached over USB, where the type is not known
// until the board answers.
//
// Everything that belongs to one module type is marked, each marker alone on
// its own line:
//
//     <!--#type lift-->  ...  <!--#end-->     in the HTML
//     //#type nong       ...  //#end          inside <script>
//
// Two spellings because a marker must be a comment in BOTH places: this file
// is also served as-is. Marker lines never reach the generated page.
//
// Rules for editing:
//   * a type's cards, its status rendering and its helper functions go inside
//     its own markers — anything outside them is carried by every board;
//   * shared code must never assume a type's element exists. `$('liftCard')`
//     is null on a nong board, so use showCard()/the null checks below;
//   * markers do not nest.
static const char WEB_UI_HTML[] PROGMEM = R"rawliteral(<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Module Control</title>
<!-- The ONE design system, shared/web/mice.css. The BOARD serves it from flash
     (gen_tables.py compiles that file into web/MiceCss.h); the hub serves the
     same URL when this page is reached over USB — one link, either transport. -->
<link rel="stylesheet" href="/mice.css">
<script src="/mice.js"></script>
<script src="/cast.js"></script>
<style>
/* Only what is the MODULE WEBSITE's own. Tokens, the reset, cards, buttons,
   inputs, badges, the quiet caption and the shared floor come from mice.css. */
body{padding:14px;max-width:1100px;margin:0 auto}
.grid{grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:14px}
/* The look comes from mice.css now. .mtab stays as a NAME — scripts and QC
   select on it — but it no longer describes a second kind of tab. */
#modTabs{margin:0 0 var(--sp-3)}
/* Capability cards start closed, including before the script at the end runs. */
.card[data-cap="0"]{display:none}
@media(max-width:720px){.tab{font-size:13px}}
/* the one big number on the page: what the module is doing right now */
.stage{font-size:52px;font-weight:700;text-align:center;line-height:1.1}
.stage small{display:block;font-size:13px;color:var(--mut);font-weight:400}
table{width:100%;border-collapse:collapse;font-size:14px}
label.pair{display:inline-flex;align-items:center;gap:var(--sp-2)}
td,th{padding:6px var(--sp-2);border-bottom:1px solid var(--line);text-align:left}
td a,td .linky{color:var(--acc);text-decoration:none;margin-right:var(--sp-2);cursor:pointer}
/* Deleting a file is an action, not a place, so it is a real button drawn to
   match the link beside it. As an <a> with no href it answered a click and
   could not be reached by Tab at all - the file list was mouse-only. */
td .linky{background:none;border:0;padding:0;font:inherit}
#log{background:var(--sunk);border:1px solid var(--line);border-radius:var(--r-sm);padding:var(--sp-2);height:130px;overflow-y:auto;font:12px/1.5 var(--mono);white-space:pre-wrap;word-break:break-all}
/* a link light: the word beside it says the same thing, so colour is never
   the only signal */
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:var(--mut);margin-right:6px}
.dot.on{background:var(--ok)}.dot.warn{background:var(--warn)}
.peer{display:inline-block;background:var(--btn);border:1px solid var(--line);border-radius:var(--r-pill);
  padding:6px 14px;margin:3px;color:var(--txt);text-decoration:none;font-size:14px}
a.peer:hover{border-color:var(--acc)}
.peer.self{border-color:var(--ok);cursor:default}
.peer small{color:var(--mut)}

/* responsive: this page is opened from a phone at the robot as often as from a
   desk, and over USB it is served by the hub to whatever device is at hand. */
@media (min-width:1500px){body{max-width:1400px;margin:0 auto}}
@media (max-width:720px){
  body{padding:var(--sp-3)}
  .card{padding:var(--sp-3)}
  .row{flex-wrap:wrap}
  .row label,.row .lbl{min-width:0}
  h2 button,h2 span{float:none!important}
  /* pin rows are name + a GPIO select; let them go full width rather than
     truncating the function name to nothing */
  .pinrow{flex-wrap:wrap}
  .pinrow select{flex:1 1 120px}
  pre,#console{font-size:11px}
}
@media (max-width:430px){body{padding:9px}}
.topbar{margin-bottom:var(--sp-4)}
.topbar .sub .badge{margin:2px 4px 0 0}
#modTabs{padding:var(--sp-2);background:var(--sunk);border:1px solid var(--line);border-radius:var(--r-lg)}
#modTabs .tab:not(.on){background:transparent;border-color:transparent}
</style>
</head>
<body>
<!-- THE SAME HEAD AS EVERY HUB PAGE (A41-5): the way back first, the name, what
     it is doing, its own button, the technical switch last; the badges on the
     line under. MICE-ui.js is not loaded (not in flash), so it is written out. -->
<header class="topbar">
  <!-- Hidden until it is known to be right - see showHubLink. -->
  <a id="hubBack" class="topbar-home" href="/" hidden>&#8592; Hub</a>
  <h1 id="hname">module</h1>
  <!-- What it is doing, and how you are reached to it. Both in words, because
       someone standing next to an arm needs to know whether it is about to move
       before they reach into it, and because unplugging a cable means something
       different from losing WiFi. -->
  <span id="hnow" class="statline" aria-live="polite">asking the board what it is…</span>
  <button id="setupBtn" onclick="setupToggle()">Setup / Login</button>
  <label class="topbar-adv mini"><input type="checkbox" id="advOn"
    onchange="MICEAdv.set(this.checked)"> Show technical details</label>
  <span class="sub">
  <span class="badge tech">ID <b id="hid">-</b></span>
  <span class="badge">type <b id="htype">-</b></span>
  <!-- Which installation this board belongs to. -->
  <span class="badge" id="hgroupwrap" hidden>group <b id="hgroup">-</b></span>
  <!-- The first question anyone asks about a board behaving oddly. -->
  <span class="badge tech">fw <b id="hfw">-</b></span>
  <!-- how you are reached stays on the surface in words in #hnow (A21-2) -->
  <span class="badge tech">wifi <b id="hwifi">-</b></span>
  <span class="badge">Storage <b id="hsd">-</b></span>
  <span class="badge"><span class="dot" id="wsdot"></span>live</span>
  </span>
</header>
<!-- THE NUMBERS ON THIS PAGE MAY BE OLD. The board pushes its status twice a
     second; when that stops, everything on screen keeps its last value and
     goes on looking live. For a page that shows where an arm IS, that is the
     dangerous state: somebody reads an angle, reaches in, and the arm is
     somewhere else. So after three seconds of silence - six missed pushes -
     the page says so, and keeps saying it until a message arrives. It does not
     blank the numbers: the last known pose is still the most useful thing on
     the screen, as long as nobody mistakes it for the current one. -->
<div id="staleWarn" class="banner warn" hidden role="status" aria-live="polite">
  <span>No answer from the board for <b id="staleAge">a moment</b>. These
        numbers are the last ones it sent, not what it is doing now.</span>
</div>

<!-- Tabs, not a longer page. Thirteen cards in one column meant scrolling
     past the lift controls to reach the SD card. Nothing MOVED to build this:
     each card carries data-tab and showTab() decides what is on screen, so
     every id, handler and login rule is exactly as it was. -->
<div id="modTabs" class="tabs equal">
  <button class="tab mtab on" data-mtab="control" onclick="showTab('control')">Move it</button>
  <button class="tab mtab" data-mtab="files" onclick="showTab('files')">Shows &amp; files</button>
  <button class="tab mtab" data-mtab="setup" onclick="showTab('setup')">Setup &amp; wiring</button>
</div>
<div class="grid">
  <div class="card" data-tab="setup" id="loginCard" style="grid-column:1/-1;display:none">
    <h2>Setup login &#128274;</h2>

    <div id="loginForm">
      <div class="statline">log in to change this module's <b>name, WiFi, wiring, accounts</b>
        and calibration. Moving it and playing shows needs no login.</div>
      <!-- The password used to be printed right here, on a page anyone on the
           WiFi can open. A board that has never had its password changed says
           so after logging in, and Setup stays locked until it is. -->
      <div class="row">
        <label class="pair"><span class="lbl">User</span><input id="liUser" autocomplete="username" style="width:150px"></label>
        <label class="pair"><span class="lbl">Password</span><input id="liPass" type="password" autocomplete="current-password" style="width:150px"></label>
        <button class="primary" onclick="doLogin()">Log in</button>
        <span class="statline" id="liStat"></span>
      </div>
    </div>
    <!-- Shown only when the board is still carrying its shipped password.
         Setup stays locked behind this: a board nobody has secured is the
         same as a board with no login at all. -->
    <div id="mustChangeBox" class="banner err" style="display:none">
      <div>
        <b>You are logged in. This account still has the default password.</b>
        Every board has the same one, so anyone who has seen another board can
        open this one. Setup is open; please choose a new password.
        <div class="row">
          <span class="lbl">New</span>
          <input id="mcPass" type="password" autocomplete="new-password" style="width:170px">
          <button class="primary" onclick="doFirstChange()">Set it</button>
          <span class="statline" id="mcStat"></span>
        </div>
      </div>
    </div>

    <div id="usersBox" style="display:none">
      <div class="row">
        <span class="statline">logged in as <b id="liWho">-</b> <span id="liRole" class="badge"></span> — the Setup cards below are now editable.</span>
        <button onclick="doLogout()">Log out</button>
      </div>
      <div class="row"><span class="lbl">Accounts</span><div id="userList" class="statline" style="display:flex;flex-wrap:wrap;gap:4px">-</div></div>
      <div class="row" id="addUserRow">
        <span class="lbl">Add user</span>
        <input id="nuUser" placeholder="username" style="width:120px">
        <input id="nuPass" type="password" placeholder="password" style="width:130px">
        <select id="nuRole" title="what the new person may do">
          <option value="user">user</option>
          <option value="super_admin">super_admin</option>
        </select>
        <button onclick="addUser()">Add</button>
      </div>
      <div class="row">
        <span class="lbl">My account</span>
        <input id="rnUser" placeholder="new username" style="width:120px">
        <button onclick="renameMyUser()">Rename</button>
        <input id="pwNew" type="password" placeholder="new password" style="width:130px">
        <button onclick="changeMyPass()">Change password</button>
        <span class="statline" id="userStat"></span>
      </div>
      <div class="mini tech" style="margin-top:4px">Accounts stored hashed (SHA-256 + salt) in NVS. The last super_admin cannot be removed or demoted.</div>
    </div>
  </div>

  <div class="card" data-tab="setup" style="grid-column:1/-1">
    <h2>Modules on network</h2>
    <div class="row">
      <div id="peerList" style="flex:1"><span class="statline">scanning...</span></div>
      <button onclick="loadPeers()">Rescan</button>
    </div>
  </div>

<!--#type lift-->
  <div class="card" data-tab="control" id="liftCard" data-cap="0">
    <h2>Lift</h2>
    <div id="liftFault" class="banner err" role="alert" hidden>
      The lift stopped because it found a problem. Check the mechanism and the switches, then clear the fault.
      <span id="liftFaultDetail" class="tech"></span>
      <button onclick="liftCmd('FAULT CLEAR')">Clear the fault</button>
    </div>
    <div class="stage"><span id="stg">-</span><small id="stgState">state: -</small></div>
    <div class="row" id="gotoBtns" style="justify-content:center"></div>
    <div class="row" style="justify-content:center">
      <button data-lift-motion onclick="liftCmd('UP')">&#9650; Up</button>
      <button data-lift-motion onclick="liftCmd('DOWN')">&#9660; Down</button>
      <button class="danger" onclick="liftCmd('STOP')">&#9632; Stop</button>
      <button data-lift-motion onclick="liftCmd('HOME')">&#8962; Home</button>
    </div>
    <div class="row" style="justify-content:center">
      <span class="lbl">Speed</span>
      <input type="number" id="spdVal" step="0.01" min="0" style="width:90px">
      <select id="spdUnit"><option value="pwm">PWM</option><option value="ms">m/s</option></select>
      <button onclick="setSpeed()">Set</button>
    </div>
    <div class="statline" style="text-align:center" id="spdInfo">speed: -</div>
    <div class="statline" style="text-align:center">
      <span id="limT">top:-</span> &nbsp; <span id="limD">bottom:-</span> &nbsp; <span id="homed">homed:-</span> &nbsp; <span id="encv">pos:-</span>
    </div>
  </div>

  <div class="card" data-tab="control" id="rgbCard" data-cap="0">
    <h2>Light panels</h2>
    <div class="row"><span class="lbl">Panel 1</span>
      <input type="color" id="rgbc" value="#0050ff" onchange="sendRgb(1)">
      <span class="lbl" style="min-width:auto;margin-left:8px">Panel 2</span>
      <input type="color" id="rgbc2" value="#0050ff" onchange="sendRgb(2)">
      <label style="display:inline-flex;align-items:center;gap:4px;margin-left:8px">
        <input type="checkbox" id="rgbsync" checked onchange="toggleRgbSync()"> Same color
      </label>
      <button onclick="sendRgb(1)">Set</button>
      <button onclick="cmd('RGB EFFECT off')">Off</button>
    </div>
    <div class="row"><span class="lbl">Bright</span>
      <input type="range" id="rgbb" min="0" max="255" value="128" onchange="cmd('RGB BRIGHT '+this.value)">
    </div>
    <div class="row"><span class="lbl">Effect</span>
      <select id="rgbe" onchange="cmd('RGB EFFECT '+this.value)">
        <option>solid</option><option>rainbow</option><option>chase</option><option>breathe</option><option>off</option>
      </select>
    </div>
  </div>

<!--#end-->

<!--#type nong-->
  <div class="card" data-tab="control" id="nongCard" data-cap="0" style="grid-column:1/-1">
    <h2>Move the arms</h2>
    <div class="row">
      <span class="lbl">Mode</span>
      <select id="nmode" onchange="nongModeChanged()">
        <option value="slider">drag the sliders</option>
        <option value="seq">play a saved show</option>
        <option value="studio">follow Nong Studio</option>
      </select>
      <span class="statline">the sliders only move the arms in "drag the sliders" mode. <b>now</b> is where the arm really is</span>
    </div>
    <div class="row">
      <button onclick="cmd('HOME')">Go home</button>
      <button onclick="cmd('ATTACH')">Switch motors on</button>
      <button class="danger" onclick="cmd('RELAX')" title="cut servo power - the arms go limp">&#9211; Switch motors off</button>
      <span class="lbl">Speed &deg;/s</span>
      <input type="number" id="ndps" min="5" max="600" style="width:80px" onchange="cmd('SPEED '+this.value)">
      <span class="statline" id="nongStat"></span>
    </div>
    <div id="jointRows"></div>
    <div class="statline tech" id="jxyz" style="white-space:pre-wrap"></div>
    <div id="homeCard" style="border-top:1px solid var(--line);margin-top:12px;padding-top:10px">
      <h2>Start pose (robot home)</h2>
      <div class="statline">where the arm goes when it powers on and when you press
        <b>Go home</b>. Setting it does not move the arm.</div>
      <div class="row">
        <button class="primary" id="homeHereBtn" onclick="homeHere()">Keep where the arm is now as home</button>
        <button onclick="cmd('HOME')">Go home</button>
      </div>
      <div class="row" id="homeRows"></div>
      <div class="row">
        <button id="homeSaveBtn" onclick="homeSave()">Save these start angles</button>
        <span class="statline" id="homeStat">reading the start pose…</span>
      </div>
    </div>
    <div class="setupCard" style="display:none;border-top:1px solid var(--line);margin-top:12px;padding-top:10px">
      <h2>Two-board humanoid</h2>
      <div class="statline">only needed when the humanoid is split over two boards: the leader repeats every move to its partner so both halves move together.</div>
      <div class="row">
        <label><input type="checkbox" id="nlink"> this board is the leader</label>
        <span class="lbl" style="min-width:0">partner's ID</span>
        <input type="number" id="npeer" min="0" max="247" style="width:70px" title="ID of the other half (0 = every module on the bus)">
        <button onclick="savePair()">Save &amp; reboot</button>
      </div>
    </div>

    <div class="setupCard" style="display:none;border-top:1px solid var(--line);margin-top:12px;padding-top:10px">
      <h2>Zero position</h2>
      <div class="statline">for fixing a servo horn that sits crooked: jog the arm to
        where it <b>should</b> be for its start pose (Attach on), then press
        <b>Set zero</b>. The arm won't move, and the start angles above stay the same.</div>
      <div class="row">
        <button class="primary" onclick="zeroSet()">&#9678; Set zero here</button>
        <button onclick="cmd('ZERO')">&#8962; Move to zero</button>
        <span class="statline" id="zeroStat"></span>
      </div>
    </div>

    <div class="setupCard" style="display:none;border-top:1px solid var(--line);margin-top:12px;padding-top:10px">
      <h2>Servo type</h2>
      <div class="statline">which servo is fitted to which joint. <b>Travel</b> is how far
        the <b>servo</b> turns end to end (180&deg; normal, 270&deg; wide-angle) &mdash; not how far
        the joint may turn. Fitting a 270&deg; servo is just this one number: poses and
        saved sequences are in joint degrees and keep working.</div>
      <div class="row">
        <select id="svJoint" style="width:120px">
          <option value="ALL">all joints</option>
          <option value="1">1 L_SH_P</option><option value="2">2 L_SH_R</option>
          <option value="3">3 L_EL_P</option><option value="4">4 L_EL_R</option>
          <option value="5">5 R_SH_P</option><option value="6">6 R_SH_R</option>
          <option value="7">7 R_EL_P</option><option value="8">8 R_EL_R</option>
          <option value="9">9 WAIST</option><option value="10">10 SHRUG</option>
        </select>
        <select id="svType" style="flex:1">
          <option value="mg90s">MG90S (180&deg;, 500-2400us, 50Hz)</option>
          <option value="pdi1181mg">PDI-1181MG (270&deg;, 500-2500us, 50Hz)</option>
          <option value="tiankong35">TianKongRC 35kg (270&deg;, 500-2500us, 50Hz)</option>
          <option value="generic180">generic 180&deg; servo</option>
          <option value="generic270">generic 270&deg; servo</option>
        </select>
        <button class="primary" onclick="setServo()">Apply</button>
      </div>
      <div class="row">
        <span class="lbl">travel only</span>
        <input type="number" id="svRange" min="60" max="360" step="10" value="180" style="width:70px"
               title="servo travel in degrees — 180 normal, 270 wide-angle">
        <button onclick="setRange()">Set travel&deg;</button>
        <span class="lbl">rate</span>
        <input type="number" id="svRate" min="40" max="400" step="10" value="50" style="width:70px"
               title="servo frame rate (Hz) — 50 normal, 330 for the PDI-1181MG digital servo">
        <button onclick="setRate()">Set Hz</button>
      </div>
      <div class="statline" id="svNow"></div>
      <div class="statline"><b>Rate</b> defaults to 50&nbsp;Hz (works). The PDI-1181MG
        datasheet says 330&nbsp;Hz, but 330 made a marginal shoulder over-current on a
        move and cut out — only raise it if a servo needs it and the current stays safe.
        After changing travel, check the movement away from home and <b>Set zero</b> if needed.</div>
    </div>
  </div>
<!--#end-->

  <!-- Speaker: SHARED, not lift-only - nong wires one too since A7-9.
       showCard() hides it on boards whose caps have no audio. It sits
       BELOW the arm and lift controls on purpose: the first thing on
       Move it should be the robot, not the music (user, 2026-09-07). -->
  <div class="card" data-tab="control" id="audCard" data-cap="0">
    <h2>Speaker</h2>
    <div class="row">
      <select id="musicSel" style="flex:1"></select>
      <button class="primary" onclick="playSel()">&#9658;</button>
      <button onclick="cmd('PLAY STOP')">&#9632;</button>
    </div>
    <div class="row"><span class="lbl">Volume</span>
      <input type="range" id="vol" min="0" max="100" value="70"
             oninput="document.getElementById('volNum').value=this.value" onchange="cmd('VOL '+this.value)">
      <input type="number" id="volNum" min="0" max="100" value="70" style="width:70px"
             onchange="cmd('VOL '+this.value)">
    </div>
    <div class="statline" id="nowPlaying">stopped</div>

    <!-- Live sound to the robot (A24-32/A24-34). Gemini Pro put it here rather
         than on the hub home: the thing it needs is a robot, and this is the
         page you are on when you have one. Three sources, each with its own
         switch, mixed into one stream; through the hub it goes PC to hub to
         board, on the board's own address (a phone on the robot's WiFi) it
         goes straight to the board. -->
    <div class="row" style="margin-top:8px">
      <label><input type="checkbox" id="cast_song" onchange="castSource('song',this.checked)"> &#127925; song</label>
      <input type="file" id="castFile" accept="audio/*" style="flex:1;min-width:0"
             onchange="if(this.files[0]){$('cast_song').checked=true; if(castOn){castSource('song',false).then(()=>castSource('song',true));}}">
    </div>
    <div class="row">
      <label id="castPcRow"><input type="checkbox" id="cast_pc" onchange="castSource('pc',this.checked)"> &#128187; this PC sound</label>
      <label><input type="checkbox" id="cast_mic" onchange="castSource('mic',this.checked)"> &#127908; microphone</label>
    </div>
    <div class="row">
      <button class="primary" id="castBtn" onclick="castToggle()">&#127911; Send sound to the robot</button>
      <span class="lbl" id="castLevel" style="min-width:64px"></span>
    </div>
    <div class="row" id="castSecure" style="display:none">
      <button onclick="castSecurePage()">&#127908; Microphone page</button>
      <span class="lbl">opens the robot's secure page, where a phone allows the microphone</span>
    </div>
    <div class="statline" id="castStat" aria-live="polite">pick what the robot should play - a song, this PC sound, the microphone, or several at once</div>
  </div>


<!--#type dummy-->
  <div class="card" data-tab="control" id="dummyCard" data-cap="0" style="grid-column:1/-1">
    <h2>Dummy pose</h2>
    <div class="statline">bend the dummy by hand: each joint shows the angle it would send to the robot.
      Nong Studio reads these to pose the 3D model or the real robot.</div>
    <div id="dummyRows"></div>
    <div class="statline" id="dummyStat"></div>
  </div>
  <div class="card setupCard" data-tab="setup" id="dummyCal" data-cap="0" style="grid-column:1/-1;display:none">
    <h2>Dummy calibration</h2>
    <div class="statline">hold the dummy in the robot's start pose and press <b>Start pose here</b>
      (or one joint's <b>90&deg; here</b>). <b>Turn</b> flips a pot fitted the other way round;
      <b>Travel</b> is how many degrees the pot turns end to end; <b>Min</b>/<b>Max</b> keep
      the angle inside what the robot allows.</div>
    <div class="row">
      <button class="primary" onclick="dummyZeroAll()">&#9678; Start pose here (all joints)</button>
      <span class="lbl" style="min-width:0">at</span>
      <input type="number" id="dzAll" value="90" min="0" max="180" style="width:70px"> &deg;
      <button onclick="dummyCmd('DCAL CLEAR')">Back to defaults</button>
    </div>
    <div id="dummyCalRows"></div>
    <h2 style="margin-top:12px">Wiring</h2>
    <div class="statline">ten pots share one 16-channel analog switch (CD74HC4067): its signal pin
      and its four select pins. <b>Pot #</b> above is the switch channel. Without the switch,
      <b>Pot #</b> is the pot's own pin (32-39) and at most six joints fit.</div>
    <div class="row">
      <span class="lbl" style="min-width:0">signal</span><input type="number" id="dmSig" style="width:64px">
      <span class="lbl" style="min-width:0">select</span>
      <input type="number" id="dmS0" style="width:56px"><input type="number" id="dmS1" style="width:56px">
      <input type="number" id="dmS2" style="width:56px"><input type="number" id="dmS3" style="width:56px">
      <button onclick="dummyMuxSave()">Save wiring</button>
      <button onclick="dummyCmd('DMUX OFF')">No switch</button>
    </div>
    <div class="statline" id="dummyCalStat"></div>
  </div>
<!--#end-->

<!--#type gacha-->
  <div class="card" data-tab="control" id="gachaCard" data-cap="0" style="grid-column:1/-1">
    <h2>Prize dispenser</h2>
    <div class="statline" id="gaNow" aria-live="polite">waiting for the board</div>
    <div class="row">
      <button class="primary" onclick="gaCmd('GDISPENSE')">&#127873; Give one prize</button>
      <button class="danger" onclick="gaCmd('STOP')">&#9632; Stop</button>
    </div>
    <details class="row" style="display:block"><summary class="mini">Rarely needed: give a prize anyway, empty the machine</summary>
    <div class="row">
      <button onclick="gaCmd('GDISPENSE FORCE admin')" style="background:#fee2e2;border-color:#ef4444;color:#991b1b;font-weight:600" title="Force dispense immediately, works when closed/empty for testing">&#9889; Force Drop (Admin)</button>
      <button onclick="if(confirm('Give out every prize until the machine is empty?'))gaCmd('GDRAIN')" style="background:#fef9c3;border-color:#eab308;font-weight:600" title="Continuously dispense prizes until empty or STOP">&#127744; Drain Machine</button>
    </div></details>
    <div class="row">
      <span class="lbl">Turn</span>
      <button onclick="gaCmd('GSPIN 1')">1 pocket</button>
      <input type="number" id="gaN" value="2" min="1" max="64" style="width:64px">
      <button onclick="gaCmd('GSPIN '+($('gaN').value||1))">pockets</button>
      <button onclick="gaCmd('GSPIN -1')">1 back</button>
      <button onclick="gaCmd('GSPIN 1 MAG')" title="one magnet, for a holder with more magnets than pockets">1 magnet</button>
      <button onclick="gaCmd('GHOME')" title="turn until a magnet is over the sensor: a pocket is then at the loading place">Find the loading place</button>
      <button onclick="gaCmd('GCALIB')" title="Bounded Hall-band advance estimate; poll status for completion">&#9889; Estimate Hall Advance</button>
      <button onclick="gaCmd('GTEST 1')" title="Run self-test on machine">&#129514; Test Machine</button>
    </div>
    <div class="row"><span class="lbl">Magnets seen</span><b id="gaHits">-</b>
      <span class="lbl" style="min-width:0">pocket at the loading place</span><b id="gaPos">-</b>
      <span class="lbl" style="min-width:0">sensor</span><b id="gaHall">-</b>
      <span class="lbl" style="min-width:0">phase</span><b id="gaPhase">-</b></div>
    <div class="row"><span class="lbl">Last prize</span><span id="gaLast">-</span></div>
    <div class="statline" id="gaStat" aria-live="polite"></div>
  </div>
  <div class="card" data-tab="control" id="gachaEvent" data-cap="0" style="grid-column:1/-1">
    <h2>Event and balls</h2>
    <div class="row"><span class="lbl">Event name</span>
      <input id="gaEvent" maxlength="40" placeholder="e.g. Open House day 1" style="flex:1">
      <button onclick="gaCmd('GEVENT NAME '+$('gaEvent').value)">Save name</button></div>
    <div class="row"><span class="lbl">Event is</span><b id="gaOpen">-</b>
      <button onclick="gaCmd('GEVENT OPEN')">Start the event</button>
      <button onclick="gaCmd('GEVENT CLOSE')">Close the event</button>
      <button onclick="if(confirm('Start this event\'s counts from zero?'))gaCmd('GEVENT RESET')">New event (counts to zero)</button></div>
    <div class="row"><span class="lbl">Prize kind</span>
      <input id="gaItem" maxlength="40" placeholder="e.g. keychain" style="flex:1">
      <button onclick="gaCmd('GITEM '+$('gaItem').value)">Save kind</button></div>
    <div class="row"><span class="lbl">Balls left</span><b id="gaStock">-</b>
      <span class="lbl" style="min-width:0">given</span><b id="gaGiven">-</b>
      <span class="lbl" style="min-width:0">put in</span><b id="gaLoaded">-</b></div>
    <div class="row"><span class="lbl">Balls</span>
      <input type="number" id="gaStockN" value="10" min="0" max="9999" style="width:80px">
      <button onclick="gaCmd('GSTOCK '+($('gaStockN').value||0))">There are this many now</button>
      <button onclick="gaCmd('GSTOCK ADD '+($('gaStockN').value||0))">Add this many</button>
      <button onclick="gaCmd('GSTOCK OFF')">Do not count</button></div>
  </div>
  <div class="card setupCard" data-tab="setup" id="gachaCfg" data-cap="0" style="grid-column:1/-1;display:none">
    <h2>Prize dispenser settings</h2>
    <div class="statline">turn one pocket at a time and count how many pockets it takes for the ball to fall:
      that number is <b>Pockets until it falls</b>. Magnets must be a whole number per pocket.</div>
    <div id="gaCfgRows"></div>
    <div class="row"><button onclick="if(confirm('Back to the factory settings?'))gaCmd('GCFG CLEAR')">Back to defaults</button></div>
  </div>
<!--#end-->

<!--#type cam-->
  <div class="card" data-tab="control" id="camCard" data-cap="0" style="grid-column:1/-1">
    <h2>Camera</h2>
    <div class="row">
      <button class="primary" id="camShotBtn" onclick="camShot()">&#128247; Take a picture</button>
      <label><input type="checkbox" id="camLive" onchange="camLiveToggle()"> live view</label>
      <span class="lbl">Size</span>
      <select id="camSize" onchange="cmd('CAM SIZE '+this.value)">
        <option>qqvga</option><option>qvga</option><option>vga</option>
        <option selected>svga</option><option>xga</option><option>sxga</option><option>uxga</option>
      </select>
      <label><input type="checkbox" id="camFlash" onchange="cmd('CAM FLASH '+(this.checked?'ON':'OFF'))"> flash</label>
    </div>
    <div class="row">
      <span class="statline" id="camStat">idle</span>
    </div>
    <!-- EVERY SETTING THE SENSOR HAS, built from what the board answers to
         CAM LIST — never a list written here. Adding one is an entry in
         config/cam_controls.json, and it arrives with its group, its range,
         its default and whatever it depends on. The four that used to be
         hardcoded (size, quality, flip, mirror) are among them now. -->
    <details id="camSetBox" style="margin-top:var(--sp-3)">
      <summary><b>Settings</b> <span class="mini" id="camSetCount"></span></summary>
      <div class="row" style="margin-top:var(--sp-2)">
        <button onclick="camAuto()">↺ Everything back to default</button>
        <span class="mini" id="camSetStat" aria-live="polite"></span>
      </div>
      <div id="camGroups"></div>
    </details>
    <img id="camImg" alt="the camera's view" style="display:none;max-width:100%;
         border:1px solid var(--line);border-radius:var(--r-md);margin-top:8px">
    <div class="statline">a picture is one frame over HTTP. <b>Take a picture</b> shows it here;
      <code>SNAP &lt;name&gt;</code> saves it to /photos on the SD card. The live view is the
      same frame fetched again and again — it costs WiFi, so it is off by default.</div>
  </div>
<!--#end-->

  <div class="card" data-tab="files">
    <h2>Play a saved show</h2>
    <div class="statline tech">last.yaml is the last show that was run.</div>
    <div class="row">
      <select id="moveSel" style="flex:1"></select>
      <button class="primary" onclick="runSel()">Run</button>
      <button onclick="cmd('MOVE STOP')">Stop</button>
    </div>
    <div class="statline" id="moveRunStat" role="status"></div>
    <div class="statline" id="seqStat">idle</div>
  </div>

  <div class="card setupCard" data-tab="setup" style="display:none">
    <h2>Name, ID &amp; WiFi</h2>
    <div class="row"><span class="lbl">ID</span><input type="number" id="setId" min="1" max="247" style="width:90px"></div>
    <div class="row"><span class="lbl">Name</span><input id="setName" maxlength="31" style="flex:1"></div>
    <div class="row"><span class="lbl">Type</span><select id="setType" style="flex:1"></select></div>
    <div class="row"><span class="lbl">WiFi SSID</span><input id="setSsid"
      placeholder="the network name, spaces are fine"
      title="The exact network name. Spaces are fine — &quot;MSI 3058&quot; works."
      style="flex:1"></div>
    <div class="row"><span class="lbl">WiFi pass</span><input id="setPass" style="flex:1"></div>
    <div class="row"><span class="lbl">WiFi mode</span>
      <select id="setRadio" style="flex:1">
        <option value="">keep current</option>
        <option value="ON">ON &mdash; join the WiFi above (AP fallback)</option>
        <option value="AP">AP &mdash; host its own hotspot only</option>
        <option value="OFF">OFF &mdash; USB / RS485 only (fastest boot)</option>
      </select>
    </div>
    <div class="statline">now: <b id="wifiNow">-</b></div>
    <div class="row"><button class="primary" onclick="saveSettings()">Save &amp; Reboot</button></div>
  </div>

  <div class="card setupCard" data-tab="setup" style="grid-column:1/-1;display:none">
    <h2>Hardware pins <span class="statline">(stored on this board — reboot to apply)</span></h2>
    <div class="statline">choose which part of the module to wire, then pick the pin each
      function is connected to. Only change this if you rewired the board.</div>
    <div id="pinTabs" style="display:flex;gap:6px;flex-wrap:wrap;margin:6px 0"></div>
    <div id="pinGroups"></div>
    <div class="row">
      <button class="primary" onclick="savePins()">Save &amp; reboot</button>
      <button onclick="cmd('PIN CLEAR').then(loadPins)">Reset to defaults</button>
      <span class="statline" id="pinStat"></span>
    </div>
  </div>

  <div class="card" data-tab="files" style="grid-column:1/-1">
    <h2>Files on the memory card</h2>
    <div class="row">
      <!-- The folders a board really uses. /photos is where the camera saves
           what it takes (CamModule.cpp), and leaving it out meant no picture
           the robot took could be reached from this page at all. -->
      <select id="dirSel" onchange="loadFiles()">
        <option value="/music">Songs</option><option value="/moves">Saved shows</option><option value="/data">Data</option><option value="/photos">Photos</option>
      </select>
      <input type="file" id="upFile">
      <button onclick="upload()">Upload</button>
      <span class="statline" id="upStat"></span>
    </div>
    <table id="fileTbl"><tbody></tbody></table>
  </div>

  <div class="card tech" data-tab="files">
    <h2>Console (for experts)</h2>
    <div id="log"></div>
    <div class="row">
      <input id="cli" placeholder="e.g. PING / #3 PING (a board on the RS485 bus) / #* RGB 255 0 0" style="flex:1"
             onkeydown="if(event.key==='Enter'){cmd(this.value);this.value=''}">
    </div>
  </div>
</div>

<script>
const $=id=>document.getElementById(id);
let st={},gotoBuilt=-1,W=null;

function log(t){const l=$('log');l.textContent+=t+'\n';l.scrollTop=l.scrollHeight;}
// WHO refused, in plain words, or '' when nothing did. Two different gates can
// answer a command and they need different actions from the person: the BOARD
// wants the Setup login on this page, the HUB wants its own login on the hub
// page. Both used to be swallowed - the answer went to the technical log and
// the button looked broken (the Speaker triangle, 2026-09-07).
function refusal(t){
  if(!t) return 'the board did not answer. Check it is powered and on the network.';
  if(t.indexOf('need_login')>=0 || t.indexOf('log in before doing that')>=0)
    return 'the hub has not let you in yet — log in on the hub page (← Hub, '
         + 'top left), then come back. Or open this board on its own address and '
         + 'log in here.';
  if(t.indexOf('log in first')>=0)
    return 'this board is locked — open Setup & wiring ▸ Setup login and log in, '
         + 'then try again.';
  return t.indexOf('ERR')===0 ? t : '';
}
// Say it where the person is looking, not only in the log.
function sayRefusal(where,t){
  const why=refusal(t);
  if(where&&$(where)) $(where).textContent = why || $(where).textContent;
  return why;
}
async function cmd(c){
  if(!c)return'';
  try{const r=await fetch('/api/cmd?c='+encodeURIComponent(c));const t=await r.text();log('> '+c+'  ->  '+t);return t;}
  catch(e){log('! '+c+' failed');return'';}
}
function connectWs(){
  W=new WebSocket('ws://'+location.host+'/ws');
  W.onopen=()=>$('wsdot').className='dot on';
  W.onclose=()=>{$('wsdot').className='dot';setTimeout(connectWs,2000);};
  W.onmessage=e=>{try{st=JSON.parse(e.data);heard();render();}catch(_){log(e.data);}};
}

// When the board last said anything. Null until the first message: a page that
// has never heard from the board is LOADING, which is not the same as one whose
// numbers have gone old, and saying "these numbers are old" about numbers that
// were never there would be a lie in the other direction.
var lastHeard=null;
// Six missed pushes. The board sends status every 500ms, so three seconds is
// long enough that a busy board is not called dead, and short enough that
// nobody reads a stale angle for long. See WebPortal.cpp lastPush_.
var STALE_MS=3000;
function heard(){
  lastHeard=Date.now();
  var w=$('staleWarn'); if(w)w.hidden=true;
}
function staleTick(){
  var w=$('staleWarn'); if(!w)return;
  if(lastHeard===null){                    // still LOADING, never heard yet
    w.hidden=true;
    return;
  }
  var age=Date.now()-lastHeard;
  w.hidden = age < STALE_MS;
  if(age>=STALE_MS){
    var a=$('staleAge');
    // The SHARED list decides the words - shared/web/mice.js, compiled into
    // this board's flash, and the same list the hub page and Nong Studio use.
    // The fallback is not decoration: this page is served from flash and must
    // still work if the shared script is ever missing.
    var say = window.MICELink
      ? window.MICELink.read({cable:true, everHeard:true, ageMs:age}) : null;
    if(a)a.textContent = say ? say.says.replace(/^No answer for /, '')
                                      .replace(/\.$/, '')
                             : (age<60000 ? (Math.round(age/1000)+' seconds')
                                          : (Math.round(age/60000)+' minutes'));
  }
}
setInterval(staleTick,500);
function render(){
  $('hname').textContent=st.name||'module';
  document.title=(st.name||'module')+' control';
  $('hid').textContent=st.id;
  // group is optional: a board that is in no installation says nothing rather
  // than showing an empty label
  if(st.group){ $('hgroup').textContent=st.group; $('hgroupwrap').hidden=false; }
  else $('hgroupwrap').hidden=true;
  $('hfw').textContent=st.fw||'?';
  showHubLink(st);
  paintNow(st);
  $('htype').textContent=st.type;
  $('hsd').textContent=st.sd?'ok':'none';
  // CONTROL is locked to the board's real type (no login needed): a nong
  // board shows only nong controls, a lift board only lift controls. The
  // module-type TABS live in the Hardware pins card (after login) — that is
  // where you pick which type's pins to configure.
  // Cards follow what the board SAYS IT CAN DO, not what type it calls
  // itself — so a new module type shows the right controls without this page
  // being taught about it. Old firmware sends no caps: fall back to the type.
  const caps=st.caps||[];
  const has=c=>caps.length?caps.indexOf(c)>=0
    :(c==='joints'||c==='servos'||c==='calibration'?st.type==='nong':st.type==='lift');
  // Since the per-type BUILD, a card the board cannot use is not on the page
  // at all — so showCard() must survive a missing element. It still decides by
  // capability, because the hub serves this same page whole for a module on a
  // USB cable, where every card is present and only the board knows which
  // ones are real.
  showCard('liftCard',has('motion'));
  showCard('nongCard',has('joints'));
  showCard('rgbCard',has('rgb'));
  showCard('audCard',has('audio'));
  const camera=caps.length?has('camera'):st.type==='cam';
  showCard('camCard',camera);
  showCard('dummyCard',has('pots'));
  showCard('dummyCal',has('pots'));
  showCard('gachaCard',has('dispense'));
  showCard('gachaEvent',has('dispense'));
  showCard('gachaCfg',has('dispense'));
  applyTabs();          // one pass, after the capabilities are known
  if(st.wifi){
    $('hwifi').textContent=st.wifi.mode==='ap'?'AP '+st.wifi.ip:(st.wifi.mode==='sta'?st.wifi.ip+' ('+st.wifi.rssi+'dBm)':'off');
    const wm=(st.wifi.wmode||'on');
    const wn=$('wifiNow');if(wn)wn.textContent=st.wifi.mode==='sta'?('ON, joined '+st.wifi.ssid+' @ '+st.wifi.ip):(st.wifi.mode==='ap'?(wm==='ap'?('AP hotspot @ '+st.wifi.ip):('ON — AP fallback @ '+st.wifi.ip+' (no network joined yet)')):'OFF (USB/RS485 only)');
    // default is ON (join WiFi, AP fallback). Pre-select the configured mode.
    const sr=$('setRadio');
    if(sr&&document.activeElement!==sr&&!sr.dataset.touched){
      const wm=(st.wifi.wmode||'on').toUpperCase();
      sr.value=(wm==='OFF'||wm==='AP')?wm:'ON';
    }
    if(sr&&!sr.dataset.hooked){sr.dataset.hooked=1;sr.onchange=()=>sr.dataset.touched=1;}
  }
  const m=st.module||{};
  // Each module type renders its own status, in its own marked block below.
  // A build that does not carry the type does not carry the function either,
  // so ask before calling — this is the one place the page is allowed to be
  // unsure what is in it.
  if(typeof liftStatus==='function')liftStatus(m);
  if(typeof audioStatus==='function')audioStatus(m);
  if(typeof nongStatus==='function')nongStatus(m,has);
  if(camera&&typeof camStatus==='function')camStatus(m);
  if(typeof dummyStatus==='function')dummyStatus(m,has);
  if(typeof gachaStatus==='function')gachaStatus(m,has);
  if(st.seq)$('seqStat').textContent=st.seq.running?('running '+st.seq.file):'idle';
  if(st.types&&!$('setType').options.length)
    st.types.forEach(t=>{const o=document.createElement('option');o.textContent=t;$('setType').appendChild(o);});
}
// a card belonging to another module type is absent in a per-type build
// A card the board CAN use. It only records the fact - applyTabs() is the one
// place that decides what is on screen. It used to write display directly, and
// render() runs on every status push (twice a second), so every card the board
// supports came back on whichever tab you had open half a second after you
// switched: Setup and Shows both showed the arm controls (user, 2026-09-07).
function showCard(id,on){
  const e=$(id);
  if(!e)return;
  e.dataset.cap = on ? '1' : '0';
}
// ---- speaker: SHARED — lift and nong both wire one (A7-9) ------------------
function audioStatus(m){
  if(!m.audio)return;
  $('nowPlaying').textContent=(m.audio.playing?('playing '+m.audio.file):'stopped')+' | vol '+m.audio.vol;
  castHealth(m.audio);   // the board's own word on the live sound
  if(document.activeElement.id!=='vol')$('vol').value=m.audio.vol;
  if(document.activeElement.id!=='volNum')$('volNum').value=m.audio.vol;
}
// ---- live sound to the robot: the engine is shared/web/cast.js ------------
// (loaded in <head>, served from flash like mice.js, and by the secure talk
// page too). Only what belongs to THIS page lives here.
// The microphone on a phone needs a secure page. The board raises one on
// request (TALK ON: it costs memory, so it is not up all the time) and the
// phone goes there - it warns about the certificate once, because the board
// made it itself; that is expected.
async function castSecurePage(){
  const t=await cmd('TALK ON');
  if(!/^OK/.test(t)){ castSay1(refusal(t)||('the robot could not open it: '+t)); return; }
  // The first time, the board makes its certificate first (a second or two),
  // so wait for it to say "on" instead of opening a page that is not there yet.
  castSay1('opening the secure page...');
  for(let i=0;i<20;i++){
    const s=await cmd('TALK?');
    if(/ on https/.test(s)){ location.href='https://'+location.hostname+'/talk'; return; }
    if(/failed/.test(s)){ castSay1('the robot could not open it: '+s.replace(/^TALK /,'')); return; }
    await new Promise(r=>setTimeout(r,750));
  }
  castSay1('the secure page did not come up - try again');
}
// What the board itself says about the live sound, in words rather than
// counters: a designer needs to know it is arriving and whether it is breaking
// up, not how many datagrams landed.
function castHealth(a){
  if(!castOn||!a||!a.stream)return;
  const s=a.stream;
  if(!s.on)return;
  const bad=(s.underruns||0);
  if(bad>2) $('castStat').textContent=
    'the sound is breaking up - the WiFi is struggling (' + bad + ' gaps so far)';
}
async function playSel(){
  const v=$('musicSel').value;
  if(!v){$('nowPlaying').textContent='choose a track first — upload one in Shows & files if the list is empty';return;}
  sayRefusal('nowPlaying', await cmd('PLAY '+v));
}
//#type lift
// ---- lift: stages, travel speed, RGB strip, speaker ------------------------
function liftStatus(m){
  const fault = !!m.fault;
  $('liftFault').hidden = !fault;
  $('liftFaultDetail').textContent = m.fault || '';

  $('stg').textContent=(m.stage===undefined||m.stage<0)?'?':m.stage;
  $('stgState').textContent='state: '+(m.state||'-')+(m.target>=0?' -> '+m.target:'');
  $('limT').textContent='top:'+(m.limit_top?'HIT':'-');
  $('limD').textContent='bottom:'+(m.limit_down?'HIT':'-');
  $('homed').textContent='homed:'+(m.homed?'yes':'no');
  $('encv').textContent=m.homed?('pos:'+(m.pos_mm||0).toFixed(0)+'mm'):('enc:'+(m.encoder!==undefined?m.encoder:'-'));
  if(m.speed_pwm!==undefined){
    $('spdInfo').textContent='speed: pwm '+m.speed_pwm+' ~'+((m.est_mms||0)/1000).toFixed(2)+' m/s'
      +' | '+(m.stage_mm||0).toFixed(0)+' mm in ~'+(m.stage_s||0).toFixed(1)+' s'
      +(m.enc?' | measured '+((m.vel_mms||0)/1000).toFixed(2)+' m/s':' | no encoder');
  }
  const gk=(m.stages||0)+'_'+(m.enc?1:0);
  if(m.stages!==undefined&&gk!==gotoBuilt){
    gotoBuilt=gk;const g=$('gotoBtns');g.innerHTML='';
    for(let i=0;i<m.stages;i++){
      if(!m.enc&&i>0&&i<m.stages-1)continue; // no encoder: endpoints only
      const b=document.createElement('button');b.textContent=i;b.onclick=()=>liftCmd('GOTO '+i);g.appendChild(b);
    }
  }
  document.querySelectorAll('#liftCard [data-lift-motion], #gotoBtns button').forEach(b => { b.disabled = fault; });
  if(m.rgb){
    if(document.activeElement.id!=='rgbb')$('rgbb').value=m.rgb.bright;
    if(document.activeElement.id!=='rgbe')$('rgbe').value=m.rgb.effect;
    if(typeof m.rgb.sync==='boolean'&&document.activeElement.id!=='rgbsync')$('rgbsync').checked=m.rgb.sync;
  }
}
// The lift's own buttons, with the answer shown. They threw it away, so on a
// board that wants a login they did nothing and said nothing - the same fault
// the Speaker triangle had (A24-27), found again by the panel on this card.
async function liftCmd(c){
  const r = await cmd(c);
  const why = refusal(r);
  $('stgState').textContent = why || ('state: ' + r.replace(/^OK ?/, ''));
}
async function setSpeed(){
  const v=$('spdVal').value;
  // An empty box used to return in silence: a button that does nothing, with
  // nothing said (panel finding, verified 2026-09-08).
  if(!v){$('spdInfo').textContent='type a speed first, then press Set';return;}
  const r=await cmd($('spdUnit').value==='ms'?('SPEED '+v+' MS'):('SPEED '+v));
  const why=refusal(r);
  if(why)$('spdInfo').textContent=why;
}
function sendRgb(panel){
  const sync=$('rgbsync').checked;
  if(sync){
    const h=$('rgbc').value;
    $('rgbc2').value=h;
    cmd('RGB '+parseInt(h.substr(1,2),16)+' '+parseInt(h.substr(3,2),16)+' '+parseInt(h.substr(5,2),16));
    return;
  }
  const p=(panel===2)?2:1;
  const h=$(p===2?'rgbc2':'rgbc').value;
  cmd('RGB '+p+' '+parseInt(h.substr(1,2),16)+' '+parseInt(h.substr(3,2),16)+' '+parseInt(h.substr(5,2),16));
}
function toggleRgbSync(){
  const on=$('rgbsync').checked;
  if(on){$('rgbc2').value=$('rgbc').value;}
  cmd('RGB SYNC '+(on?'on':'off'));
}
//#end
// The nong's 10 joints, in joint order: 8 arm (2 per universal joint) + WAIST
// (body yaw) + SHRUG. Shared, because the robot (nong) and its hand-posed copy
// (dummy) name the same joints the same way. See NongModule.h.
const JN=['L Shoulder Pitch','L Shoulder Roll','L Elbow Pitch','L Elbow Roll',
          'R Shoulder Pitch','R Shoulder Roll','R Elbow Pitch','R Elbow Roll',
          'Waist (turn L/R)','Shrug (rock L up/R down)'];
//#type nong
// ---- nong: joints, kinematics readout, servo setup -------------------------
function nongStatus(m,has){
  // isNong was USED here and never defined — a ReferenceError that killed
  // the whole status handler at this line, so the joint sliders were never
  // built and everything below stopped too. It lost its definition when the
  // capability refactor replaced the type checks; ask the capabilities.
  const isNong = has('joints');
  if(isNong&&m.joints)renderNong(m);
  // servo travel + rate readout: only while the user is not typing in a box
  if(isNong&&m.servo_range&&!$('svNow').dataset.held){
    const j=$('svJoint').value, all=m.servo_range, hz=m.frame_hz||[];
    const one=v=>v.every(x=>x===v[0]);
    $('svNow').textContent='now: travel '+(one(all)?all[0]+'° (all)':all.join(',')+'°')+
      (hz.length?('  ·  rate '+(one(hz)?hz[0]+'Hz (all)':hz.join(',')+'Hz')):'');
    if(document.activeElement.id!=='svRange')
      $('svRange').value=(j==='ALL')?all[0]:all[+j-1];
    if(hz.length&&document.activeElement.id!=='svRate')
      $('svRate').value=(j==='ALL')?hz[0]:hz[+j-1];
  }
}
let lastNongM=null;
function nongModeChanged(){if(lastNongM)renderNong(lastNongM);}
// forward kinematics with the MEASURED geometry (A26-72): shoulder +-88/95,
// upper arm 128.7, forearm 167.6 mm, read off nong_assembly.STEP by A30-1.
// Same frame as Nong Studio: origin = torso center, Y up. The round numbers
// that were here before (105/115/105) drew an arm the robot does not have,
// so the mm this page reported were wrong by up to 60 mm at the wrist.
function fkArm(j,side){
  const d2r=Math.PI/180,dir=[-1,side>0?1:-1,-1,side>0?1:-1];
  const a=j.map((v,i)=>(v-90)*dir[i]*d2r);
  const rx=t=>[[1,0,0],[0,Math.cos(t),-Math.sin(t)],[0,Math.sin(t),Math.cos(t)]];
  const rz=t=>[[Math.cos(t),-Math.sin(t),0],[Math.sin(t),Math.cos(t),0],[0,0,1]];
  const mul=(A,B)=>{const C=[[0,0,0],[0,0,0],[0,0,0]];for(let i=0;i<3;i++)for(let k=0;k<3;k++)for(let l=0;l<3;l++)C[i][k]+=A[i][l]*B[l][k];return C;};
  const ap=(M,v)=>[M[0][0]*v[0]+M[0][1]*v[1]+M[0][2]*v[2],M[1][0]*v[0]+M[1][1]*v[1]+M[1][2]*v[2],M[2][0]*v[0]+M[2][1]*v[1]+M[2][2]*v[2]];
  const sh=[side*88,95,0];
  const Rs=mul(rx(a[0]),rz(a[1]));
  const el=ap(Rs,[0,-128.7,0]).map((v,i)=>v+sh[i]);
  const Re=mul(Rs,mul(rx(a[2]),rz(a[3])));
  const wr=ap(Re,[0,-167.6,0]).map((v,i)=>v+el[i]);
  return {el,wr};
}
const fmt3=p=>'('+p.map(v=>Math.round(v)).join(', ')+')';
function renderNong(m){
  lastNongM=m;
  const box=$('jointRows');
  const mode=$('nmode').value;
  if(!box.dataset.built){
    box.dataset.built=1;
    JN.forEach((n,i)=>{
      const r=document.createElement('div');r.className='row';
      const l=document.createElement('span');l.className='lbl';l.style.minWidth='130px';l.textContent=n;
      const s=document.createElement('input');s.type='range';s.min=0;s.max=180;s.id='j'+i;s.style.minWidth='150px'; /* phone: label+slider+box+now share a row; below 150px the slider shrank to a 38px stub (2026-11-23 screenshot review) */
      const v=document.createElement('input');v.type='number';v.min=0;v.max=180;v.id='jv'+i;v.style.width='70px';
      // sliders keep what YOU set - they are never overwritten while you work;
      // the "now" label shows the robot's real position
      s.value=v.value=Math.round(m.joints[i]);
      const now=document.createElement('span');now.className='statline';now.id='jnow'+i;now.style.minWidth='84px';
      s.oninput=()=>{v.value=s.value;};
      s.onchange=()=>{if($('nmode').value==='slider')cmd('JOINT '+(i+1)+' '+s.value);};
      v.onchange=()=>{s.value=v.value;if($('nmode').value==='slider')cmd('JOINT '+(i+1)+' '+v.value);};
      r.appendChild(l);r.appendChild(s);r.appendChild(v);r.appendChild(now);
      box.appendChild(r);
    });
    homeBuild(m); homeLoad();
  }
  m.joints.forEach((a,i)=>{
    const off=(m.pins&&m.pins[i]<0)||mode!=='slider';
    $('j'+i).disabled=off;$('jv'+i).disabled=off;
    // sliders respect each servo's real travel limits (universal joint)
    if(m.min&&m.max){$('j'+i).min=$('jv'+i).min=m.min[i];$('j'+i).max=$('jv'+i).max=m.max[i];}
    $('jnow'+i).textContent='now '+a.toFixed(1)+'°';
  });
  let L=fkArm(m.joints.slice(0,4),1),R=fkArm(m.joints.slice(4,8),-1);
  // WAIST yaws the whole body about the vertical (Y) axis, so the wrist/elbow
  // world positions turn with it; SHRUG rocks the shoulder bar about the
  // front-back axis (see-saw: +X shoulder up, -X down), not a symmetric lift.
  const waist=(m.joints[8]!==undefined)?m.joints[8]:90;
  const shrug=(m.joints[9]!==undefined)?m.joints[9]:90;
  const wy=(waist-90)*Math.PI/180, sr=(shrug-90)*Math.PI/180;
  const body=p=>{ const y=p[1]+p[0]*Math.sin(sr);           // roll: up on +X, down on -X
                  return [p[0]*Math.cos(wy)+p[2]*Math.sin(wy), y, -p[0]*Math.sin(wy)+p[2]*Math.cos(wy)]; };
  L={el:body(L.el),wr:body(L.wr)};R={el:body(R.el),wr:body(R.wr)};
  $('jxyz').textContent='XYZ mm (origin = torso center):  '
    +'L elbow '+fmt3(L.el)+'  L wrist '+fmt3(L.wr)
    +'   R elbow '+fmt3(R.el)+'  R wrist '+fmt3(R.wr)
    +'  | waist '+Math.round(waist)+'° shrug '+Math.round(shrug)+'°';
  $('nongStat').textContent=(m.moving?'moving':'idle')+(m.attached?'':' | POWER OFF (relaxed)')
    +(m.link?(' | leader -> '+(m.peer>0?('module '+m.peer):'broadcast')):'');
  if(document.activeElement.id!=='ndps')$('ndps').value=Math.round(m.speed_dps);
  if(document.activeElement.id!=='npeer'&&m.peer!==undefined&&!$('npeer').dataset.touched)
    {$('npeer').value=m.peer;$('nlink').checked=!!m.link;}
}
// ---- start pose (NEUTRAL): where the arm goes on power-on and on HOME ----
function homeBuild(m){
  const box=$('homeRows'); box.textContent='';
  JN.forEach((n,i)=>{
    const l=document.createElement('label');l.className='lbl';l.style.minWidth='0';
    l.textContent=n+' ';
    const v=document.createElement('input');v.type='number';v.id='hv'+i;v.style.width='64px';
    if(m.min&&m.max){v.min=m.min[i];v.max=m.max[i];}
    l.appendChild(v);box.appendChild(l);
  });
}
function homeFill(a){ a.forEach((d,i)=>{ if($('hv'+i)) $('hv'+i).value=Math.round(d); }); }
// LIMIT? not NEUTRAL?: it is JSON on the board and the hub's fake alike.
async function homeLoad(){
  const r=await cmd('LIMIT?'); let j=null;
  try{ j=JSON.parse(r); }catch(e){ j=null; }   // not JSON: an ERR, said below
  if(j&&j.neutral){ homeFill(j.neutral); $('homeStat').textContent=''; return; }
  $('homeStat').textContent=refusal(r)||'could not read the start pose from the board.';
}
async function homeHere(){
  const r=await cmd('NEUTRAL HERE');
  if(!r.startsWith('OK')){ $('homeStat').textContent=refusal(r)||'the board did not take it.'; return; }
  const nums=(r.split('=')[1]||'').match(/-?\d+(\.\d+)?/g)||[];
  if(nums.length>=10) homeFill(nums.slice(0,10).map(Number)); else await homeLoad();
  $('homeStat').textContent='saved — the arm starts here from now on.';
}
async function homeSave(){
  const vals=JN.map((n,i)=>$('hv'+i).value.trim());
  if(vals.some(v=>v===''||isNaN(+v))){ $('homeStat').textContent='fill in every start angle first.'; return; }
  const r=await cmd('NEUTRAL '+vals.join(' '));
  if(!r.startsWith('OK')){ $('homeStat').textContent=refusal(r)||'the board did not take it.'; return; }
  await homeLoad();   // the board clamps to each joint's limits: show what it kept
  $('homeStat').textContent='saved — press Go home to move there.';
}
async function zeroSet(){
  const r=await cmd('SETZERO');
  $('zeroStat').textContent=r.startsWith('OK')
    ? 'zero set — the arm did not move, and the start angles are unchanged.'
    : (refusal(r)||'the board did not take it.');
}
async function savePair(){
  $('npeer').dataset.touched=1;
  const r1=await cmd('CFG link '+($('nlink').checked?1:0));
  const r2=await cmd('CFG peer '+($('npeer').value||0));
  // An EMPTY reply means the request never got through — cmd() returns '' on a
  // fetch failure. Only 'ERR' was checked, so a WiFi hiccup while saving the
  // 2-ESP pairing rebooted the humanoid mid-session with the OLD leader/partner
  // setting and told the user it had saved.
  if(!r1||!r2||r1.startsWith('ERR')||r2.startsWith('ERR')){
    // What the board actually said, HERE. It used to send people to the console
    // "below", which lives on the Shows and files tab - a fix you cannot reach
    // from the card you are standing on (panel finding, verified 2026-09-08).
    const why = refusal(r1) || refusal(r2) || [r1, r2].filter(x=>x).join(' / ');
    alert('These settings were NOT saved, so the board has not been restarted.\n\n'
         + (why || 'the board did not answer') + '\n\nFix that, then press Save again.');
    return;
  }
  await cmd('REBOOT');
}
// ---- nong servo type / travel (which servo is on which joint) --------------
// SERVO applies a preset (pulse + speed + travel); RANGE changes only the
// travel, for a servo that is not in the list. Both are per joint or ALL.
function svReply(r){ // show the reply for a few seconds, then resume the readout
  const e=$('svNow');e.textContent=r;e.dataset.held=1;
  setTimeout(()=>{delete e.dataset.held;},6000);
}
async function setServo(){ svReply(await cmd('SERVO '+$('svJoint').value+' '+$('svType').value)); }
async function setRange(){ svReply(await cmd('RANGE '+$('svJoint').value+' '+($('svRange').value||180))); }
async function setRate(){ svReply(await cmd('RATE '+$('svJoint').value+' '+($('svRate').value||50))); }
//#end
//#type dummy
// ---- dummy: a hand-posed nong, one pot per joint ----------------------------
// Rows are built once, on the first status that carries readings; after that
// only the numbers change, and a box you are typing in is never overwritten.
async function dummyCmd(c){
  const r=await cmd(c);
  if($('dummyCalStat'))$('dummyCalStat').textContent=refusal(r)||r;
  return r;
}
function dummyZeroAll(){ dummyCmd('DZERO ALL '+($('dzAll').value||90)); }
function dummyMuxSave(){
  const v=['dmSig','dmS0','dmS1','dmS2','dmS3'].map(id=>$(id).value||-1);
  dummyCmd('DMUX '+v.join(' '));
}
// [status key, DCAL field, label, box width]
const DCAL_FIELDS=[['ch','CH','Pot #',56],['dir','DIR','Turn',0],['span','SPAN','Travel',64],
                   ['min','MIN','Min',56],['max','MAX','Max',56],['zero','ZERO','Zero',70]];
function buildDummy(){
  const rows=$('dummyRows');
  if(rows&&!rows.dataset.built){
    rows.dataset.built=1;
    JN.forEach((n,i)=>{
      const r=document.createElement('div');r.className='row';
      r.innerHTML='<span class="lbl" style="min-width:130px"></span>'+
        '<input type="range" min="0" max="180" disabled style="flex:1" id="dB'+i+'">'+
        '<b id="dA'+i+'" style="min-width:64px;text-align:right"></b>';
      r.firstChild.textContent=n; rows.appendChild(r);
    });
  }
  const cal=$('dummyCalRows');
  if(cal&&!cal.dataset.built){
    cal.dataset.built=1;
    JN.forEach((n,i)=>{
      const r=document.createElement('div');r.className='row';
      const l=document.createElement('span');l.className='lbl';l.style.minWidth='130px';
      l.textContent=n;r.appendChild(l);
      const raw=document.createElement('span');raw.className='statline';raw.id='dR'+i;
      raw.style.minWidth='48px';raw.title='the pot reading now, 0-4095';r.appendChild(raw);
      DCAL_FIELDS.forEach(([key,f,label,w])=>{
        const t=document.createElement('span');t.className='lbl';t.style.minWidth='0';
        t.textContent=label;r.appendChild(t);
        let e;
        if(key==='dir'){
          e=document.createElement('select');
          e.innerHTML='<option value="1">normal</option><option value="-1">reversed</option>';
        }else{e=document.createElement('input');e.type='number';e.style.width=w+'px';}
        e.id='dc_'+key+i;
        e.onchange=()=>dummyCmd('DCAL '+(i+1)+' '+f+' '+e.value);
        r.appendChild(e);
      });
      const b=document.createElement('button');b.textContent='90\u00b0 here';
      b.onclick=()=>dummyCmd('DZERO '+(i+1)+' 90');r.appendChild(b);
      cal.appendChild(r);
    });
  }
}
function dummyStatus(m,has){
  if(!has('pots')||!Array.isArray(m.raw))return;
  buildDummy();
  const js=m.joints||[], c=m.cal||{};
  let wired=0;
  m.raw.forEach((r,i)=>{
    const a=js[i], on=a!==null&&a!==undefined;
    if(on)wired++;
    if($('dA'+i))$('dA'+i).textContent=on?a.toFixed(1)+'\u00b0':'no pot';
    if($('dB'+i)&&on)$('dB'+i).value=a;
    if($('dR'+i))$('dR'+i).textContent=r<0?'\u2014':String(r);
    DCAL_FIELDS.forEach(([key])=>{
      const e=$('dc_'+key+i);
      if(e&&document.activeElement!==e&&Array.isArray(c[key]))e.value=c[key][i];
    });
  });
  if($('dummyStat'))$('dummyStat').textContent=wired+' of '+m.raw.length+' joints have a pot';
  const mux=c.mux||{};
  [['dmSig',mux.sig]].concat((mux.sel||[]).map((v,k)=>['dmS'+k,v])).forEach(([id,v])=>{
    const e=$(id); if(e&&document.activeElement!==e&&v!==undefined)e.value=v;
  });
}
//#end
//#type gacha
// ---- prize dispenser: one motor, one magnet sensor at the loading place ----
async function gaCmd(c){
  const r=await cmd(c);
  if($('gaStat'))$('gaStat').textContent=refusal(r)||r;
  return r;
}
// [setting, label, min, max, tip] - one row per GCFG key
const GA_CFG=[['slots','Pockets',1,64,'how many pockets the holder has'],
  ['magnets','Magnets',1,64,'magnets around the holder'],
  ['drop','Pockets per dispense',1,64,'number of pockets per dispense; verify actual delivery on this mechanism'],
  ['intake','Intake gravity dwell (ms)',0,5000,'pause at receive position before rotating so capsule falls in'],
  ['speed','Motor speed',50,1023,'50-1023'],
  ['first','Pockets for the first dispense',1,64,'the ball is not at the chute yet, so the first one turns further'],
  ['first_speed','First dispense speed',50,1023,'slow, so the empty pocket can take the ball'],
  ['accel','Speed up over (ms)',0,3000,'ramp from the creep speed to motor speed'],
  ['decel','Slow down over (ms)',0,3000,'ramp back to the creep speed before the last magnet'],
  ['brake_at','Start slowing at (% of the way)',0,100,'of the learned travel between two magnets'],
  ['seek','Search leg after passing (ms)',50,5000,'creep back this long, then the other way, doubling'],
  ['overshoot','Overshoot past drop lip (ms)',0,3000,'forward roll past chute to start capsule slide'],
  ['overshoot_speed','Overshoot speed',50,1023,'gentle forward speed (50-1023)'],
  ['return','Reverse rock agitation (ms)',0,3000,'reverse rock to shake stuck capsule loose'],
  ['return_speed','Reverse rock speed',50,1023,'gentle reverse speed (50-1023)'],
  ['center_speed','Centering speed',50,1023,'gentle crawl speed to Hall magnet (50-1023)'],
  ['advance','Advance after Hall (ms)',0,100,'estimated by GCALIB or set for this mechanism'],
  ['pause','Hold after Hall check (ms)',0,30000,'motor off after resting Hall verification'],
  ['fallback','Timed fallback (ms)',0,5000,'0 disables; timed travel does not confirm position'],
  ['dir','Turn direction',-1,1,'1 or -1'],
  ['timeout','Stuck after (ms)',200,60000,'no magnet for this long while turning = stuck, motor off'],
  ['settle','Keep turning after a magnet (ms)',0,2000,'then verify Hall at rest'],
  ['debounce','Sensor steady for (ms)',0,200,''],
  ['active_low','Sensor pulls low on a magnet',0,1,'1 for the usual hall sensors']];
const GA_STATE={idle:'ready',turning:'turning',homing:'finding the loading place',dispensing:'giving a prize'};
function gachaStatus(m,has){
  if(!has('dispense')||m.hits===undefined)return;
  const box=$('gaCfgRows');
  if(box&&!box.dataset.built){
    box.dataset.built=1;
    GA_CFG.forEach(([k,label,lo,hi,tip])=>{
      const r=document.createElement('div');r.className='row';
      const l=document.createElement('span');l.className='lbl';l.textContent=label;l.title=tip;r.appendChild(l);
      const e=document.createElement('input');e.type='number';e.min=lo;e.max=hi;e.style.width='90px';e.id='gaC_'+k;
      e.onchange=()=>gaCmd('GCFG '+k+' '+e.value);r.appendChild(e);
      box.appendChild(r);
    });
  }
  const c=m.cfg||{};
  GA_CFG.forEach(([k])=>{const e=$('gaC_'+k);if(e&&document.activeElement!==e&&c[k]!==undefined)e.value=c[k];});
  let now=GA_STATE[m.state]||m.state;
  if(m.state==='idle'&&m.motion_result&&m.motion_result!=='idle')now+=' — '+m.motion_result;
  if(m.testing)now+=' ('+(m.test_done||0)+'/'+m.test_total+' pockets checked)';
  if(m.want)now+=' ('+m.got+' of '+m.want+' magnets)';
  if(!m.motor)now+=' - no motor wired yet (Setup & wiring ▸ pins)';
  if(m.empty)now+=' - out of balls';
  if(!m.open)now+=' - event closed';
  $('gaNow').textContent=now;
  $('gaHits').textContent=m.hits;
  $('gaPos').textContent=m.pos_known?(m.pos+1)+' of '+(c.slots||'?'):'reference unknown';
  $('gaHall').textContent=m.at_hall?'Hall detected':'Hall clear';
  if($('gaPhase'))$('gaPhase').textContent=(m.phase||'-')+(m.phase_ms_left?' ('+m.phase_ms_left+' ms left)':'');
  const L=m.last||{};
  $('gaLast').textContent=L.seq?('#'+L.seq+' '+({done:'motion completed',timed:'timed travel — position unconfirmed',jam:'stuck - check the holder',stopped:'stopped',turning:'turning'}[L.result]||L.result)+
    (L.who?' for '+L.who:'')+(L.forced?' (admin)':'')+(L.ms?' in '+(L.ms/1000).toFixed(1)+' s':'')):'none yet';
  $('gaOpen').textContent=m.open?'open':'closed';
  $('gaStock').textContent=m.stock<0?'not counted':m.stock;
  $('gaGiven').textContent=m.given+(m.forced?' ('+m.forced+' by admin)':'');
  $('gaLoaded').textContent=m.loaded;
  [['gaEvent',m.event],['gaItem',m.item]].forEach(([id,v])=>{const e=$(id);if(e&&document.activeElement!==e)e.value=v||'';});
}
//#end
//#type cam
// ---- camera: one frame at a time -------------------------------------------
// Every picture is a fresh GET of /api/cam.jpg. There is no stream: an MJPEG
// stream holds a connection open for as long as it runs, and this board has
// four of them in total — one live view would leave the rest of the site
// unable to answer. A cache-busting number keeps the browser from showing the
// picture it already has.
// Until when the camera line is holding a message worth reading.
//
// The status poll runs every 500 ms and used to rewrite this line each time,
// so "no picture — <the real reason>", "picture taken", "live…" and "the live
// view stopped" were all wiped within half a second of appearing. The reason a
// camera is not working is the one thing the card exists to tell you, and it
// was on screen too briefly to read. (It was meant to be guarded by camTimer,
// which was declared and then never assigned, so the guard was always open.)
let camHold=0;
function camSay(text,holdMs){
  const el=$('camStat');
  if(!el)return;
  el.textContent=text;
  camHold=Date.now()+(holdMs===undefined?8000:holdMs);
}
// Ask through FETCH, not through <img src>.
//
// The hub serves this same page for a module it reaches over WiFi or a cable,
// and it does that by patching window.fetch to re-address /api/* at the right
// board. An <img src> never goes through fetch, so it asked the HUB for
// /api/cam.jpg, got a 404, and the card blamed the ribbon cable — on a camera
// that was working perfectly. Fetching keeps every transport honest, and it
// also lets the real reason be shown instead of a guess.
async function camShot(){
  const img=$('camImg');
  try{
    const r=await fetch('/api/cam.jpg?'+Date.now());
    if(!r.ok){
      const why=(await r.text()).slice(0,160);
      camSay('no picture — '+(why||('the module answered '+r.status)),15000);
      return;
    }
    const b=await r.blob();
    if(img.dataset.url)URL.revokeObjectURL(img.dataset.url);
    img.dataset.url=URL.createObjectURL(b);
    img.src=img.dataset.url;
    img.style.display='';
    camSay('picture taken '+new Date().toLocaleTimeString()+
      ' · '+(b.size/1024).toFixed(1)+' kB');
  }catch(e){
    camSay('no picture — cannot reach the module ('+(e.message||e)+')',15000);
  }
}
// Live view: ONE connection carrying many frames (MJPEG), which the browser
// renders natively from an <img>.
//
// Measured on the board: capturing a QVGA frame costs ~25 ms, but delivering
// it as a separate request cost ~120 ms, because this server closes the
// connection after every response. So a live view built from stills spent five
// times longer opening sockets than taking pictures — 1 fps on the original
// fixed timer, 7 fps when chained. Streaming pays that once: 18.7 fps.
//
// An <img> cannot go through the hub's fetch shim, so the URL is built here
// with the same ?dev= the page was opened with.
function camUrl(path){
  const dev=new URLSearchParams(location.search).get('dev');
  return dev ? ('/api/dev/'+path+'?dev='+encodeURIComponent(dev))
             : ('/api/'+path);
}
// ---- the settings panel, built from CAM LIST ------------------------------
// Nothing about which settings exist is written here. The board answers one
// line per control with its value, kind, range, default, group and what it
// depends on, so a control added to config/cam_controls.json appears with no
// change to this page.
const CAM_GROUPS=[['basic','Picture'],['exposure','Exposure'],
                  ['colour','Colour'],['advanced','Advanced']];
let camCtl={};                       // name -> the line the board sent
let camAsked=false;                  // the panel is read once, when it can be
let camLocked=false;                 // refused for want of a login
function camRetry(){ if(camLocked){ camLocked=false; camAsked=false; } }
document.addEventListener('mice-login',camRetry);   // logged in on this page
addEventListener('focus',camRetry);                  // ...or on the hub, in another tab

function camParse(text){
  const out={};
  (text||'').split('\n').forEach(function(ln){
    const m=ln.match(/^(\w+)=(-?\d+)\s+(\w+)\s+(-?\d+)\.\.(-?\d+)\s+def=(-?\d+)(.*)$/);
    if(!m) return;
    const rest=m[7]||'';
    const grab=function(k){ const g=rest.match(new RegExp(k+'=([^ ]+)')); return g?g[1]:''; };
    // `label` and `choices` run to the end of their own word list, so they are
    // taken from the raw tail rather than by the single-word grab above.
    const lab=rest.match(/ label=([^=]*?)(?: (?:missing|needs|choices)=|$)/);
    const cho=rest.match(/ choices=(.*)$/);
    out[m[1]]={name:m[1],value:+m[2],kind:m[3],lo:+m[4],hi:+m[5],def:+m[6],
               group:grab('group')||'advanced',
               label:(lab?lab[1]:m[1]).trim(),
               missing:/ missing=1/.test(rest),
               needs:grab('needs'),
               choices:cho?cho[1].trim().split(/\s+/):[]};
  });
  return out;
}

// Is a control's condition met right now? "aec=0" means it only applies while
// auto exposure is off — the slider is shown either way, disabled and saying
// why, because hiding it makes people hunt for a control that is right there.
function camNeedsMet(c){
  if(!c.needs) return true;
  const p=c.needs.split('='); const other=camCtl[p[0]];
  return !other || String(other.value)===p[1];
}

function camDraw(){
  const box=$('camGroups'); if(!box) return;
  box.innerHTML='';
  const names=Object.keys(camCtl);
  $('camSetCount').textContent=names.length?('· '+names.length+' settings'):'';
  CAM_GROUPS.forEach(function(g){
    const mine=names.filter(function(n){ return camCtl[n].group===g[0]; });
    if(!mine.length) return;
    const h=document.createElement('h3');
    h.textContent=g[1]; h.style.margin='var(--sp-3) 0 var(--sp-1)';
    box.appendChild(h);
    mine.forEach(function(n){ box.appendChild(camRow(camCtl[n])); });
  });
}

function camRow(c){
  const row=document.createElement('div');
  row.className='row';
  const lab=document.createElement('label');
  lab.className='lbl'; lab.style.minWidth='150px';
  lab.textContent=c.label; lab.htmlFor='camc_'+c.name;
  row.appendChild(lab);

  let input;
  if(c.kind==='toggle'){
    input=document.createElement('input');
    input.type='checkbox'; input.checked=!!c.value;
  }else if(c.kind==='choice'){
    input=document.createElement('select');
    c.choices.forEach(function(name,i){
      const o=document.createElement('option');
      o.value=String(c.lo+i); o.textContent=name;
      if(c.lo+i===c.value) o.selected=true;
      input.appendChild(o);
    });
  }else{
    input=document.createElement('input');
    input.type='range'; input.min=c.lo; input.max=c.hi; input.value=c.value;
    input.style.flex='1 1 120px';
  }
  input.id='camc_'+c.name;
  const out=document.createElement('span');
  out.className='mini'; out.style.minWidth='34px';
  out.textContent=c.kind==='range'?String(c.value):'';
  input.oninput=function(){ if(c.kind==='range') out.textContent=input.value; };
  input.onchange=function(){
    const v=c.kind==='toggle'?(input.checked?1:0):input.value;
    camSet(c.name,v);
  };
  row.appendChild(input);
  row.appendChild(out);

  // Why it cannot be touched — never a control that is simply dead.
  const why=document.createElement('span');
  why.className='mini';
  if(c.missing){
    input.disabled=true;
    why.textContent='this sensor does not have it';
  }else if(!camNeedsMet(c)){
    input.disabled=true;
    const p=c.needs.split('=');
    why.textContent='needs '+((camCtl[p[0]]||{}).label||p[0])
                   +' '+(p[1]==='0'?'off':'on');
  }
  row.appendChild(why);
  return row;
}

async function camLoad(){
  const box=$('camSetBox'); if(!box) return;
  try{
    const txt=await cmd('CAM LIST');
    // CAM also CHANGES settings, so reading them needs a login. Logged out the
    // panel stayed empty with no reason (audit 2026-10-14): say who to log in
    // to, and ask again after a login - not on every status push.
    const why=refusal(txt);
    if(why){ $('camSetStat').textContent=why; camLocked=true; return; }
    camCtl=camParse(txt);
    camDraw();
    $('camSetStat').textContent='';
  }catch(e){ $('camSetStat').textContent='could not read the settings'; }
}

async function camSet(name,v){
  $('camSetStat').textContent='';
  try{
    const r=await cmd('CAM SET '+name+' '+v);
    if(String(r).indexOf('ERR')===0){ $('camSetStat').textContent=r; return; }
    if(camCtl[name]) camCtl[name].value=+v;
    // A control others depend on has just changed, so the ones waiting on it
    // become usable (or stop being) — redraw rather than leaving them lying.
    camDraw();
  }catch(e){ $('camSetStat').textContent='the board did not answer'; }
}

async function camAuto(){
  $('camSetStat').textContent='putting everything back…';
  try{
    const r=await cmd('CAM AUTO');
    $('camSetStat').textContent=r||'';
    await camLoad();
  }catch(e){ $('camSetStat').textContent='the board did not answer'; }
}

function camLiveToggle(){
  const img=$('camImg');
  // The board has ONE frame buffer without PSRAM, and take() reclaims whatever
  // frame is out on loan. Pressing "Take a picture" while the live view is
  // running therefore pulls the frame out from under the stream mid-send, and
  // the picture arrives torn. One reader of the sensor at a time.
  const shot=$('camShotBtn');
  if(shot){
    shot.disabled=$('camLive').checked;
    shot.title=shot.disabled
      ? 'turn the live view off first — the camera can only be read by one thing at a time'
      : '';
  }
  if($('camLive').checked){
    camSay('live…',3000);
    img.style.display='';
    // Several people CAN watch now: the hub holds one connection to the board
    // and feeds every viewer from it (main_python/cam_relay.py). What is left
    // is the board being unreachable or the sensor being unplugged, so the
    // message says that instead of blaming another viewer.
    img.onerror=()=>camSay(
      'the live view stopped — the camera stopped answering. Check it is '
      +'powered and on the network, then turn the live view on again',15000);
    img.src=camUrl('cam.stream')+(camUrl('cam.stream').indexOf('?')<0?'?':'&')+'t='+Date.now();
  }else{
    // Dropping the src is what closes the connection, and the board only
    // allows one viewer — leaving it open would lock everyone else out.
    img.removeAttribute('src');
    camSay('live view off',3000);
  }
}
function camStatus(m){
  if(m.ready===false){
    // The camera failing to start outranks anything being held: it IS the
    // answer to "why is there no picture".
    camSay('camera not started: '+(m.error||'unknown')+
      ' — check the ribbon cable and the 5V supply',15000);
    return;
  }
  if(m.size&&document.activeElement.id!=='camSize')$('camSize').value=m.size;
  if(m.flash!==undefined)$('camFlash').checked=!!m.flash;
  // The settings are read ONCE, the first time the camera is working. They do
  // not arrive in the status push (two dozen values twice a second is a lot of
  // traffic to tell somebody nothing changed), and a control this page did not
  // change does not change by itself.
  if(!camAsked){ camAsked=true; camLoad(); }
  // The idle line is the LEAST important thing this element ever shows, so it
  // waits until whatever is being held has had its time on screen.
  if(Date.now()>camHold&&m.shots!==undefined)
    $('camStat').textContent=m.shots+' picture(s) since boot'+
      (m.psram?'':' · no PSRAM: small frames only')+(m.last?(' · last '+m.last):'');
}
//#end
// ---- which cards are on screen -------------------------------------
// TWO things decide it and they must agree: the tab you picked, and whether
// the setup cards are unlocked. Splitting that across two places is how a card
// ends up visible on the wrong tab, or hidden on the right one.
let modTab='control';
function applyTabs(){
  document.querySelectorAll('[data-tab]').forEach(el=>{
    const right = el.dataset.tab === modTab;
    const allowed = !el.classList.contains('setupCard') || !!auth;
    const canDo = el.dataset.cap !== '0';   // this board has no such hardware
    el.style.display = (right && allowed && canDo) ? '' : 'none';
  });
  // the login card itself lives on Setup and shows whether or not you are in
  const lc=$('loginCard'); if(lc && modTab==='setup') lc.style.display='';
  document.querySelectorAll('.mtab').forEach(b=>
    b.classList.toggle('on', b.dataset.mtab===modTab));
  // cards nested INSIDE a card (zero calibration, servo type) follow the login
  // only — their parent card already handles the tab
  document.querySelectorAll('.setupCard:not([data-tab])').forEach(e=>
    e.style.display = auth ? '' : 'none');
}
function showTab(name){ modTab=name; applyTabs(); }

// ---- Setup login (accounts stored on the board, see USER) ----
// The shipped password is deliberately not written here either: this file
// is served to anyone who opens the page, and view-source is not a lock.
let auth=null; // {user,pass} while logged in
// Set from the board's own answer: it is still carrying its shipped password.
let mustChange=false;

// Choose the first real password. Until this succeeds, Setup stays shut — a
// board nobody has secured is the same as a board with no login at all.
async function doFirstChange(){
  const np=$('mcPass').value;
  if(np.length < 8){ $('mcStat').textContent='at least 8 characters'; return; }
  const r=await cmd('USER PASS '+auth.user+' '+auth.pass+' '+np);
  if(!r.startsWith('OK')){ $('mcStat').textContent=r.replace(/^ERR ?/,'') || 'the board refused it'; return; }
  // The password just changed, so the old session and the stored one are both
  // stale: log in again with the new one rather than pretending nothing moved.
  auth.pass=np; mustChange=false;
  // The new password invalidated the old session, so this is what keeps the
  // page usable. Ignoring the result meant Setup opened on a DEAD session:
  // every card visible, every action behind it refused, and nothing saying so.
  try{
    const s=await fetch('/api/login',{method:'POST',
      headers:{'Content-Type':'application/x-www-form-urlencoded'},
      body:'user='+encodeURIComponent(auth.user)+'&pass='+encodeURIComponent(np)});
    if(!s.ok){
      $('mcStat').textContent='The password was changed, but signing back in '+
        'failed. Log in again with the new one.';
      return;
    }
  }catch(e){
    $('mcStat').textContent='The password was changed, but the board stopped '+
      'answering. Reload this page and log in with the new one.';
    return;
  }
  $('mcPass').value=''; $('mcStat').textContent='';
  $('mustChangeBox').style.display='none';
  $('usersBox').style.display='';
  applyTabs(); loadUsers(); loadPins();
  $('setupBtn').textContent='⚙ Setup (open)';
}
// What this board is doing, and how this page is reached to it — one honest
// line, in words. `dev` in the address means the HUB is serving this page over
// a cable or the bus; without it the board served the page itself over WiFi.
function paintNow(st){
  var doing;
  if(st.seq && st.seq.running)
    doing = 'playing ' + (st.seq.file || 'a sequence') + ' right now';
  else
    doing = 'not running anything';

  var dev = new URLSearchParams(location.search).get('dev') || '';
  var how;
  if(dev.indexOf('usb:')===0)       how = 'reached over a cable, through the hub';
  else if(dev.indexOf('rs485:')===0)how = 'reached over the RS485 bus, through the hub';
  else if(dev)                      how = 'reached through the hub';
  else if(st.wifi && st.wifi.mode==='ap')
    how = 'you are on this board\'s own hotspot';
  else if(st.wifi && st.wifi.ip)    how = 'reached over WiFi at ' + st.wifi.ip;
  else                              how = 'reached directly';

  $('hnow').textContent = doing + ' — ' + how + '.';
}

function setupToggle(){
  // the button is now a shortcut to the Setup tab; clicking it again goes back
  // to Control, so it still toggles the way it always did
  showTab(modTab==='setup' ? 'control' : 'setup');
}
// True when the HUB is serving this page over a cable or the bus: its shim
// rewrites /api/... into /api/dev/..., so there is no board HTTP session to
// get, and holding the cable is already physical access.
function viaHub(){ return !!new URLSearchParams(location.search).get('dev'); }

// THE WAY BACK. Opening a board's page is otherwise a one-way trip: typed into
// a phone there is no Back to press, and the hub is the only screen that shows
// the other modules.
//
// Two ways to know where the hub is, and neither is a guess. Through the hub,
// this page IS on the hub, so '/' is right by construction. Reached directly,
// the board offers the hub that last identified itself to it - see noteHub in
// WebPortal.cpp - and offers nothing when no hub has been in touch, because a
// link to the wrong PC is worse than no link.
function showHubLink(st){
  const a=$('hubBack');
  if(!a) return;
  if(viaHub()){ a.href='/'; a.textContent='← Hub'; a.hidden=false; return; }
  const hub=(st&&st.hub)||'';
  if(!hub){ a.hidden=true; return; }
  a.href='http://'+hub+'/';
  a.textContent='← the hub on '+hub;
  a.hidden=false;
}

async function doLogin(){
  const u=$('liUser').value.trim(),p=$('liPass').value;
  if(viaHub()){
    // Through the hub there is no board HTTP session - holding the cable IS
    // the access. AUTH checks the pair against the board's own accounts over
    // the wire, where the web gate does not apply.
    const r=await cmd('AUTH '+u+' '+p);
    if(!r.startsWith('OK')){
      // The HUB can refuse before the board ever sees the password, and saying
      // "wrong user or password" for that sent people to change a password
      // that was right (2026-09-07). Name the gate that actually said no.
      $('liStat').textContent = refusal(r) || 'wrong user or password';
      return;
    }
    const rParts = r.trim().split(/\s+/);
    const rRole = rParts[2] || (u === 'super_admin' ? 'super_admin' : 'user');
    auth={user:u,pass:p,role:rRole};
    $('loginForm').style.display='none';$('usersBox').style.display='';
    $('liWho').textContent=u;$('liPass').value='';
    const lr=$('liRole'); if(lr) lr.textContent=auth.role==='super_admin'?'super_admin':'user';
    applyTabs();$('setupBtn').textContent='⚙ Setup (open)';
    loadUsers();loadPins();document.dispatchEvent(new Event('mice-login'));
    return;
  }
  // Direct: ONE call to the board's own gate. The old flow first ran the AUTH
  // command over /api/cmd, which needed AUTH open to strangers before any
  // login - an unlimited guessing hole (A22-1, 2026-08-25). /api/login
  // verifies the same accounts server-side and answers a wrong name exactly
  // like a wrong password.
  let s;
  let loginData = {};
  try{
    s=await fetch('/api/login',{method:'POST',
      headers:{'Content-Type':'application/x-www-form-urlencoded'},
      body:'user='+encodeURIComponent(u)+'&pass='+encodeURIComponent(p)});
    // If the answer cannot be read, ASK for a password rather than not.
    // Swallowing this left mustChange false, so a board still carrying the
    // shipped password quietly stopped asking anyone to change it - being
    // asked once too often is recoverable; not being asked is not.
    try{
      loginData = await s.json();
      mustChange = loginData.mustChange === true; // mustChange = (await s.json()).mustChange === true
    }
    catch(e){ mustChange = true; }
  }catch(e){ $('liStat').textContent='could not reach the board to log in'; return; }
  if(!s.ok){ $('liStat').textContent='wrong user or password'; return; }
  auth={user:u,pass:p,role:loginData.role||(u==='super_admin'?'super_admin':'user')};
  $('liWho').textContent=u;$('liPass').value='';
  const lr2=$('liRole'); if(lr2) lr2.textContent=auth.role==='super_admin'?'super_admin':'user';
  // Still on the default password: open Setup AND ask, never lock (user
  // 2026-09-17: the defaults are for every board, "please change" is a note).
  // Say the login worked - a red box alone read as a refusal (2026-09-07).
  $('mustChangeBox').style.display = mustChange ? '' : 'none';
  $('liStat').textContent = mustChange ? 'logged in as '+u+' — this is the '
    +'default password; please change it below when you can.' : '';
  $('loginForm').style.display='none';$('usersBox').style.display='';
  applyTabs();
  $('setupBtn').textContent='⚙ Setup (open)';
  loadUsers();
  loadPins(); // build the pin pickers now that the card is visible
  document.dispatchEvent(new Event('mice-login'));   // a card waiting on a login asks again
}
function doLogout(){
  // End the session on the BOARD too, not just in this tab. A logout that
  // only forgets locally leaves the cookie working for whoever sits down next.
  // Told to the BOARD, and the answer is waited for. A logout that only
  // forgets locally leaves the cookie working for whoever sits down next -
  // which is the very thing the line above promises not to do, and the empty
  // catch used to break that promise silently.
  if(!viaHub()){
    fetch('/api/logout',{method:'POST'})
      .then(r=>{ if(!r.ok) throw new Error('refused'); })
      .catch(()=>{ $('liStat').textContent='Logged out here, but the board did '+
        'not confirm it. Close this browser to be sure.'; });
  }
  auth=null;
  $('loginForm').style.display='';$('usersBox').style.display='none';
  applyTabs();
  $('setupBtn').textContent='⚙ Setup / Login';
}
async function loadUsers(){
  if(!auth)return;
  const r=await cmd('USER LIST '+auth.user+' '+auth.pass);
  const box=$('userList');box.innerHTML='';
  let list;try{list=JSON.parse(r.trim());}catch(e){box.textContent=r;return;}
  const boss = auth.role === 'super_admin';
  const addRow = $('addUserRow'); if(addRow) addRow.style.display = boss ? '' : 'none';
  const lr=$('liRole'); if(lr) lr.textContent=boss?'super_admin':'user';
  list.forEach(x=>{
    const u = (typeof x === 'object' && x.name) ? x.name : x;
    const role = (typeof x === 'object') ? x.role : (u === 'super_admin' ? 'super_admin' : 'user');
    const isMust = (typeof x === 'object') ? !!x.mustChange : false;

    const chip=document.createElement('span');chip.className='peer';chip.style.margin='2px';
    chip.textContent=u + (role === 'super_admin' ? ' · super_admin' : '') +
                        (isMust ? ' · default password' : '') +
                        (u === auth.user ? ' (you)' : '');

    if (boss && u !== auth.user) {
      const rn = document.createElement('button');
      rn.className = 'icon'; rn.textContent = '✏'; rn.title = 'rename ' + u;
      rn.style.marginLeft = '4px';
      rn.onclick = async ()=>{
        const nu = prompt('New username for ' + u);
        if (nu && nu.trim()) {
          const res = await cmd('USER RENAME ' + auth.user + ' ' + auth.pass + ' ' + nu.trim() + ' ' + u);
          $('userStat').textContent = res;
          loadUsers();
        }
      };
      chip.appendChild(rn);

      const pw = document.createElement('button');
      pw.className = 'icon'; pw.textContent = '🔑'; pw.title = 'set password for ' + u;
      pw.style.marginLeft = '4px';
      pw.onclick = async ()=>{
        const np = prompt('New password for ' + u + ' (8-32 chars, no spaces)');
        if (np && np.length >= 8) {
          const res = await cmd('USER PASS ' + auth.user + ' ' + auth.pass + ' ' + np + ' ' + u);
          $('userStat').textContent = res;
          loadUsers();
        }
      };
      chip.appendChild(pw);
    }

    if (boss && list.length > 1 && !(role === 'super_admin' && list.filter(a => (a.role||'user')==='super_admin').length <= 1)) {
      const x=document.createElement('a');x.textContent=' ✕';x.style.cursor='pointer';x.style.color='var(--err)';x.style.marginLeft='4px';
      x.title='delete ' + u;
      x.onclick=()=>delUser(u);
      chip.appendChild(x);
    }
    box.appendChild(chip);
  });
}
async function addUser(){
  if(!auth)return;
  const u=$('nuUser').value.trim(),p=$('nuPass').value,role=($('nuRole')?$('nuRole').value:'user');
  if(!u||!p){$('userStat').textContent='enter a username and password';return;}
  if(p.length < 8){$('userStat').textContent='at least 8 characters';return;}
  const r=await cmd('USER ADD '+auth.user+' '+auth.pass+' '+u+' '+p+' '+role);
  $('userStat').textContent=r;$('nuUser').value='';$('nuPass').value='';loadUsers();
}
async function renameMyUser(){
  if(!auth)return;
  const nu=$('rnUser').value.trim();
  if(!nu){$('userStat').textContent='enter a new username';return;}
  const r=await cmd('USER RENAME '+auth.user+' '+auth.pass+' '+nu);
  if(r.startsWith('OK')){
    auth.user = nu;
    $('liWho').textContent = nu;
    $('rnUser').value = '';
    $('userStat').textContent = 'username changed to ' + nu;
    loadUsers();
  } else {
    $('userStat').textContent = refusal(r) || r;
  }
}
async function changeMyPass(){
  if(!auth)return;
  const np=$('pwNew').value;
  if(np.length<8){$('userStat').textContent='at least 8 characters';return;}
  const r=await cmd('USER PASS '+auth.user+' '+auth.pass+' '+np);
  if(!r.startsWith('OK')){
    $('userStat').textContent=refusal(r)||r.replace(/^ERR ?/,'')||'the board refused it';
    return;
  }
  auth.pass=np; $('pwNew').value='';
  // THE PASSWORD JUST ENDED THIS SESSION. doFirstChange has logged in again
  // since the day that bit it; this one did not, so Setup stayed open on a
  // dead session and every action behind it was refused with nothing saying
  // why (panel finding, verified 2026-09-08).
  if(viaHub()){ $('userStat').textContent='password changed'; return; }
  try{
    const s2=await fetch('/api/login',{method:'POST',
      headers:{'Content-Type':'application/x-www-form-urlencoded'},
      body:'user='+encodeURIComponent(auth.user)+'&pass='+encodeURIComponent(np)});
    $('userStat').textContent = s2.ok
      ? 'password changed, and you are still logged in'
      : 'The password was changed, but signing back in failed. Log in again with the new one.';
  }catch(e){
    $('userStat').textContent='The password was changed, but this page could not '
      +'sign back in. Log in again with the new one.';
  }
}
async function delUser(u){
  if(!auth||!confirm('Delete user '+u+'?'))return;
  $('userStat').textContent=await cmd('USER DEL '+auth.user+' '+auth.pass+' '+u);
  loadUsers();
}
async function loadList(dir,sel){
  const s=$(sel);
  if(!s)return;   // /music only exists on a board that has a speaker
  // An empty dropdown means "this card has nothing on it". A dropdown that
  // could not be READ has to say so instead, or a failed request looks like
  // an empty SD card and someone goes looking for files that are there.
  try{const r=await fetch('/api/files?dir='+dir);const fs=await r.json();
    s.innerHTML='';
    fs.forEach(f=>{const o=document.createElement('option');o.value=dir+'/'+f.n;o.textContent=f.n;s.appendChild(o);});
    if(fs.some(f=>f.n=='last.yaml'))s.value=dir+'/last.yaml';
    if(!fs.length){const o=document.createElement('option');o.disabled=true;
      o.textContent='nothing in '+dir;s.appendChild(o);}
  }catch(e){
    s.innerHTML='';
    const o=document.createElement('option');o.disabled=true;
    o.textContent='could not read '+dir+' - is the SD card in?';
    s.appendChild(o);
  }
}
async function runSel(){
  const v=$('moveSel').value;if(!v)return;
  $('moveRunStat').textContent='starting…';
  const reply=await cmd('MOVE '+v);
  if(!sayRefusal('moveRunStat',reply)) $('moveRunStat').textContent='start requested';
}
async function loadFiles(){
  const dir=$('dirSel').value;
  try{
    const r=await fetch('/api/files?dir='+dir);const fs=await r.json();
    const tb=$('fileTbl').tBodies[0];tb.innerHTML='';
    if(!fs.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=3;td.className='statline';td.textContent='Nothing here yet. Choose a file above and press Upload.';tr.appendChild(td);tb.appendChild(tr);}
    fs.forEach(f=>{
      const tr=document.createElement('tr');
      const p=dir+'/'+f.n;
      const td1=document.createElement('td');td1.textContent=f.n;
      const td2=document.createElement('td');td2.textContent=(f.s/1024).toFixed(1)+' kB';
      const td3=document.createElement('td');
      const g=document.createElement('a');g.href='/api/download?path='+encodeURIComponent(p);g.textContent='Download';
      const d=document.createElement('button');d.textContent='Delete';d.className='linky';
      d.title='delete '+f.n+' from the SD card';
      d.onclick=async()=>{
        // Name the exact file. "Delete?" on its own tells the reader nothing,
        // and this cannot be undone — the card may be the only copy.
        if(!confirm('Delete "'+p+'" from this module\'s SD card?\n\n'
                   +'This cannot be undone. If this is the only copy of that '
                   +'sequence, it is gone.'))return;
        // A network error here must still SAY something, or a click that did
        // nothing looks like a deleted file.
        try{
          log(await (await fetch('/api/delete?path='+encodeURIComponent(p))).text());
        }catch(e){ log('could not reach the board to delete '+p+' - it may still be there'); }
        refreshLists();
      };
      td3.appendChild(g);td3.appendChild(d);
      tr.appendChild(td1);tr.appendChild(td2);tr.appendChild(td3);
      tb.appendChild(tr);
    });
    if(!fs.length)tb.innerHTML='<tr><td colspan="3" class="statline">'
      +'This folder on the card is empty. Upload a file, or press refresh.'
      +'</td></tr>';
  }catch(e){
    // An empty catch made 'could not ask' look identical to 'nothing there'.
    // The element is fileTbl's tbody — the same one the success path fills at
    // the top of this function. An earlier version of this handler looked up
    // 'fileRows', which does not exist, so the guard swallowed it and the
    // message never appeared: an error state that was itself broken.
    const t=$('fileTbl');
    if(t&&t.tBodies[0])t.tBodies[0].innerHTML=
      '<tr><td colspan="3" class="statline">Could not read the card. The board '
      +'may be busy, or it has no SD card fitted. Press refresh to try again.'
      +'</td></tr>';
  }
}
async function upload(){
  const f=$('upFile').files[0];
  if(!f){alert('Pick a file first — use the Choose file button next to Upload.');return;}
  const fd=new FormData();fd.append('file',f,f.name);
  $('upStat').textContent='uploading...';
  try{
    const r=await fetch('/api/upload?dir='+$('dirSel').value,{method:'POST',body:fd});
    const said=await r.text();
    // A24-33: this used to print the raw answer - failed ({ok:false,error:HTTP
    // Error 401: Unauthorized}) - which names no fix and is not a sentence
    // anyone should have to read on a screen made for designers.
    $('upStat').textContent = r.ok ? ('added ' + f.name + ' to ' + $('dirSel').value)
                                   : (refusal(said) || ('could not put the file on the card: ' + said));
    refreshLists();
  }catch(e){$('upStat').textContent='the file did not reach the board — check it is still connected, then try again.';}
}
function refreshLists(){loadFiles();loadList('/music','musicSel');loadList('/moves','moveSel');}
async function loadPeers(){
  // Looked up OUTSIDE the try: the catch below says what went wrong, and a
  // lookup inside would make the catch itself throw on its own name.
  const g=$('peerList');
  try{
    const r=await fetch('/api/peers');const ps=await r.json();
    g.innerHTML='';
    ps.forEach(p=>{
      const el=document.createElement(p.self?'span':'a');
      el.className='peer'+(p.self?' self':'');
      el.textContent=p.name+' #'+p.id+' ';
      const s=document.createElement('small');
      s.textContent=p.type+(p.self?' (this one)':' · '+p.ip);
      el.appendChild(s);
      if(!p.self)el.href='http://'+p.ip+'/';
      g.appendChild(el);
    });
    // An empty state says what would fill it, not just that it is empty.
    if(!ps.length)g.innerHTML='<span class="statline">No other modules have '
      +'joined this one yet. Modules appear here once they are on the same '
      +'group and within radio range.</span>';
  }catch(e){
    if(g)g.innerHTML='<span class="statline">Could not check for other modules '
      +'just now. This list will try again in a few seconds.</span>';
  }
}
setInterval(loadPeers,15000);
async function saveSettings(){
  const id=$('setId').value,name=$('setName').value,type=$('setType').value;
  const ssid=$('setSsid').value,pass=$('setPass').value;
  const reps=[];
  if(id)reps.push(await cmd('SET ID '+id));
  if(name)reps.push(await cmd('SET NAME '+name));
  if(type)reps.push(await cmd('SET TYPE '+type));
  // QUOTE the network name. wifiargs::parse treats an unquoted first argument
  // as "the ssid up to the first space", so "MSI 3058" was stored as ssid
  // "MSI" with password "3058 <the real password>" and the board simply never
  // joined — with every read-back showing exactly what you typed. Network names
  // contain spaces constantly (phone hotspots especially). The parser has
  // always handled quotes; this page just never sent them, and the field's
  // "no spaces" placeholder was covering for it.
  // The password is quoted too: parse() unquotes it, so a password with a
  // trailing space survives instead of being trimmed away.
  // A PASSWORD ON ITS OWN IS A REAL CHANGE. This used to send nothing unless
  // the NAME box was filled, so somebody retyping only the password saved
  // nothing and was told everything was saved (panel finding, verified
  // 2026-09-08). The board needs both in one command, so the name it is
  // already on is used when the box is left empty.
  const netNow = (st.wifi && st.wifi.ssid) || '';
  const netUse = ssid || (pass ? netNow : '');
  if(!ssid && pass && !netNow){
    reps.push('ERR this board has no network yet - type the network name too');
  }else if(netUse){
    reps.push(await cmd('SET WIFI "'+netUse.replace(/"/g,'')+'" "'+
                        pass.replace(/"/g,'')+'"'));
  }
  const sr=$('setRadio');
  if(sr.dataset.touched&&sr.value)reps.push(await cmd('SET WIFI '+sr.value));  // ON | AP | OFF
  if(reps.some(r=>r.startsWith('ERR')||r==='')){
    const bad = reps.map(refusal).filter(x=>x)[0]
             || reps.filter(r=>r.startsWith('ERR')).join(' / ');
    alert('Some settings were NOT saved, so the board has not been restarted.\n\n'
         + (bad || 'the board did not answer') + '\n\nFix that, then press Save again.');
    return;
  }
  await cmd('REBOOT');
  alert('Saved. Module reboots now - reconnect if the name/network changed.');
}
// ---- hardware pin map ----
// Only the groups this build carries: the board's own PIN? answer lists no
// other type's pins either, so a tab for them would be empty.
const PIN_GROUPS={bus:'RS485 bus',sd:'microSD card',audio:'Speaker',
//#type lift
  lift:'Lift (motor / encoder / limits)',
//#end
//#type nong
  nong:'Nong servos',
//#end
//#type gacha
  gacha:'Prize dispenser (motor / magnet sensor)',
//#end
};
// which module type each pin group belongs to ("core" = shown for every type).
// SD + RS485 (bus) are on every module; the speaker (audio) is wired on lift
// AND nong (A7-9) — a group may be an ARRAY of types. cam/blank have neither.
const GROUP_TYPE={bus:'core',sd:'core',audio:['lift','nong'],rgb:'lift',
//#type lift
  lift:'lift',
//#end
//#type nong
  nong:'nong',
//#end
//#type gacha
  gacha:'gacha',
//#end
};
function pinGroupTypes(g){const v=GROUP_TYPE[g];
  if(!v||v==='core')return null;             // core shows under every tab
  return Array.isArray(v)?v:[v];}
const GROUP_LABEL={
  rgb:'Light strip',
//#type lift
  lift:'Lift module',
//#end
//#type nong
  nong:'Nong module',
//#end
//#type gacha
  gacha:'Prize dispenser',
//#end
};
let pinValid=[],pinCur={},pinBy={},pinTab=null;
// ---- the amplifier (A24-16) ------------------------------------------------
// Which amp is wired decides HOW the chip drives it and WHICH audio pins even
// exist: an analog amp (TPA3118/TPA3110/PAM8403) takes one wire, an I2S amp
// takes three. Fed the wrong kind a speaker plays noise, so this is picked by
// name here rather than compiled in.
let ampList=[],ampCur=null,ampPick=null;
function ampById(id){return ampList.filter(a=>a.id===id)[0]||null;}
// pin keys this amp really wires; null when the board has no amp list at all
function ampPinKeys(){const a=ampById(ampPick);
  if(!a)return null;
  return a.pins?a.pins.split(','):[];}
// where one audio wire goes (amps.json "to"): with a DAC and an amp in hand,
// this is what says which of the two boards the wire belongs on
function ampWireTo(k){const a=ampById(ampPick);return (a&&a.to&&a.to[k])||'';}
async function loadAmp(){
  try{
    const [vt,ct]=await Promise.all([cmd('AMP VALID'),cmd('AMP?')]);
    ampList=JSON.parse((vt||'').trim());
    ampCur=JSON.parse((ct||'').trim());
    ampPick=ampCur.id;
  }catch(e){ampList=[];ampCur=null;ampPick=null;}  // a board with no speaker
}
function renderAmpPicker(box){
  if(!ampList.length)return;
  const wrap=document.createElement('div');wrap.className='row';
  const cell=document.createElement('label');
  cell.style.cssText='display:flex;flex-direction:column;font-size:11px;color:var(--mut);gap:1px';
  cell.appendChild(document.createTextNode('Amplifier'));
  const sel=document.createElement('select');sel.id='ampSel';sel.style.minWidth='240px';
  ampList.forEach(a=>{const o=document.createElement('option');
    o.value=a.id;o.textContent=a.label;sel.appendChild(o);});
  sel.value=ampPick||'none';
  sel.onchange=()=>{ampPick=sel.value;renderPinGroups();};
  cell.appendChild(sel);wrap.appendChild(cell);
  if(ampCur&&ampPick!==ampCur.id){
    const w=document.createElement('span');w.className='statline';
    w.style.cssText='color:var(--warn);align-self:flex-end';
    w.textContent='not saved yet — press Save & reboot';
    wrap.appendChild(w);
  }
  box.appendChild(wrap);
  const help=document.createElement('div');help.className='statline';
  help.textContent=(ampById(ampPick)||{}).wiring||'';
  box.appendChild(help);
}
function pinClass(g){return {ok:'',strap:'color:var(--warn)',in:'color:var(--mut)',
  uart0:'color:var(--err)',flash:'color:var(--err)',rgb:'color:var(--err)'}[g]||'';}
function buildPinTabs(){
  // one tab per module type present in the pin map (dynamic — future types
  // appear automatically). The tab picks which module's pins you configure;
  // the shared buses (RS485/SD/I2S) always show under any tab.
  const modTypes=[...new Set(Object.values(pinCur).flatMap(v=>pinGroupTypes(v.group)||[]))];
  if(!modTypes.length)return;
  if(!pinTab||!modTypes.includes(pinTab))
    pinTab=(st.type&&modTypes.includes(st.type))?st.type:modTypes[0];
  const bar=$('pinTabs');bar.innerHTML='';
  modTypes.forEach(t=>{
    const b=document.createElement('button');
    b.textContent=(GROUP_LABEL[t]||t)+(t===st.type?' ●':'');
    b.title=t===st.type?'this board runs as '+t:'configure '+t+' pins';
    b.className=(t===pinTab)?'primary':'';
    b.onclick=()=>{pinTab=t;renderPinGroups();};
    bar.appendChild(b);
  });
}
async function loadPins(){
  let vt,ct;
  try{[vt,ct]=await Promise.all([cmd('PIN VALID'),cmd('PIN?')]);}
  catch(e){$('pinStat').textContent='cannot reach the board';return;}
  // did PIN? (an OBJECT) come back but PIN VALID (an ARRAY) not? then the board
  // IS answering — something on the PC side is DROPPING the array reply (an old
  // MICE hub / MiceHub.exe that skips serial lines starting with "["). That is
  // NOT a firmware problem, so don't send the user re-flashing.
  // The failure IS handled here - okCur carries it to the message below -
  // but it says so out loud, so that an empty catch anywhere on this page
  // stays a fault rather than a thing to argue about case by case.
  let okCur=false;
  try{pinCur=JSON.parse((ct||'').trim());okCur=true;}catch(e){okCur=false;}
  try{
    pinValid=JSON.parse((vt||'').trim());
    if(!Array.isArray(pinValid)) throw new Error('not an array');
    pinBy={};pinValid.forEach(p=>pinBy[p.g]=p);
  }catch(e){
    $('pinTabs').innerHTML='';
    const msg=okCur
      ? 'the board answered <b>PIN?</b> but its <b>PIN VALID</b> list didn\'t get '+
        'through — your MICE hub is out of date and drops JSON-array replies over '+
        'USB. <b>Restart the MICE hub / rebuild MiceHub.exe</b> (run <code>python '+
        'main.py</code>). This is NOT a firmware problem — re-flashing won\'t help.'
      : 'this board\'s firmware doesn\'t support pin config yet — re-flash the latest '+
        '(pio run -e mice_nong -t upload, or mice_lift for a lift).';
    $('pinGroups').innerHTML='<div class="statline" style="color:var(--warn)">'+
      msg+'<br>reply: '+((''+vt+' / '+ct).slice(0,90))+'</div>';
    return;
  }
  await loadAmp();   // after the pins: a board without a speaker just has none
  buildPinTabs();
  renderPinGroups();
}
function renderPinGroups(){
  buildPinTabs();
  const box=$('pinGroups');box.innerHTML='';
  // legend
  const leg=document.createElement('div');leg.className='statline';
  leg.innerHTML='pin classes: <b>ok</b> free · '+
    '<span style="color:var(--warn)">strap</span> boot pin (care) · '+
    '<span style="color:var(--mut)">in</span> 34-39 input-only · '+
    '<span style="color:var(--err)">uart0</span> USB serial (1/3) · '+
    '<span style="color:var(--err)">flash/rgb</span> unavailable. '+
    'Each option lists its caps: <b>pwm</b> (servo/motor) · <b>adc</b> · <b>dac</b>.';
  box.appendChild(leg);
  Object.entries(PIN_GROUPS).forEach(([grp,title])=>{
    // show the selected tab's module pins + the shared/core buses.
    // (pinTab guard: if no tab yet, show everything rather than hide all)
    const ts=pinGroupTypes(grp);
    if(pinTab&&ts&&!ts.includes(pinTab))return;
    let items=Object.entries(pinCur).filter(([k,v])=>v.group===grp);
    // Show only the audio pins the chosen amp uses — nobody should wire BCLK
    // for an amp that ignores it, and the built-in DAC's pins are fixed.
    const keep=(grp==='audio')?ampPinKeys():null;
    if(keep)items=items.filter(([k])=>keep.indexOf(k)>=0);
    const ampHere=(grp==='audio'&&ampList.length);
    if(!items.length&&!ampHere)return;
    const h=document.createElement('div');h.className='lbl';h.style.margin='8px 0 2px';h.textContent=title;
    box.appendChild(h);
    if(ampHere)renderAmpPicker(box);
    if(!items.length)return;
    const wrap=document.createElement('div');wrap.className='row';
    items.forEach(([k,v])=>{
      const cell=document.createElement('label');cell.style.cssText='display:flex;flex-direction:column;font-size:11px;color:var(--mut);gap:1px';
      cell.appendChild(document.createTextNode(v.label));
      const sel=document.createElement('select');sel.id='pin_'+k;sel.style.width='170px';
      const optOff=document.createElement('option');optOff.value=-1;optOff.textContent='- none (-1)';sel.appendChild(optOff);
      pinValid.forEach(p=>{
        if(v.out&&p.c==='in')return;        // input-only can't drive an output
        if(p.c==='flash'||p.c==='uart0')return; // never assignable
        const o=document.createElement('option');o.value=p.g;
        o.textContent='GPIO'+p.g+(p.c!=='ok'?(' '+p.c):'')+(p.n?(' · '+p.n):'');
        o.style.cssText=pinClass(p.c);
        sel.appendChild(o);
      });
      sel.value=v.gpio;
      sel.onchange=paintPinDupes;
      cell.appendChild(sel);
      const to=(grp==='audio')?ampWireTo(k):'';
      if(to){const w=document.createElement('span');w.className='wireto';
        w.style.maxWidth='170px';w.textContent='goes to '+to;cell.appendChild(w);}
      wrap.appendChild(cell);
    });
    box.appendChild(wrap);
  });
  paintPinDupes();
}
function paintPinDupes(){
  const used={};
  document.querySelectorAll('[id^=pin_]').forEach(s=>{const v=+s.value;if(v>=0)used[v]=(used[v]||0)+1;});
  document.querySelectorAll('[id^=pin_]').forEach(s=>{
    const v=+s.value;s.style.borderColor=(v>=0&&used[v]>1)?'var(--err)':'';
  });
}
async function savePins(){
  const sels=document.querySelectorAll('[id^=pin_]');
  const used={};let dupe=false;
  sels.forEach(s=>{const v=+s.value;if(v>=0){if(used[v])dupe=true;used[v]=1;}});
  if(dupe&&!confirm('Two functions share a GPIO — save anyway?'))return;
  $('pinStat').textContent='Saving the pins…';
  // Every reply is READ. This loop used to ignore them all and then reboot
  // saying "Pins saved", so a rejected pin (bad GPIO, or a select that fell
  // back to empty and sent "PIN <name> ") left the board restarting with a
  // half-applied pin map and nothing on screen to say so.
  const bad=[];
  for(const s of sels){
    const k=s.id.slice(4);
    if(+s.value===pinCur[k].gpio)continue;          // unchanged
    const r=await cmd('PIN '+k+' '+s.value);
    if(!r||r.startsWith('ERR'))bad.push(k+': '+(r||'no reply'));
  }
  // the amp rides the same button: it is stored beside the pins and, like
  // them, only takes effect at the reboot below.
  if(ampCur&&ampPick&&ampPick!==ampCur.id){
    const r=await cmd('AMP '+ampPick);
    if(!r||r.startsWith('ERR'))bad.push('amplifier: '+(r||'no reply'));
  }
  if(bad.length){
    $('pinStat').textContent='Not saved — '+bad.length+' pin(s) were refused.';
    alert('These pins were NOT accepted, so the board has not been restarted:\n\n  '
         +bad.join('\n  ')+'\n\nFix them and save again.');
    return;
  }
  $('pinStat').textContent='Pins saved. Restarting the board…';
  await cmd('REBOOT');
  alert('Pins saved. The board restarts now to apply them.');
}
applyTabs();   // start on Control with setup locked
connectWs();
refreshLists();
loadPeers();
fetch('/api/status').then(r=>r.json()).then(s=>{
  st=s;heard();render();
  $('setId').value=s.id;$('setName').value=s.name;
  setTimeout(()=>{if(s.types)$('setType').value=s.type;},0);
});
</script>
</body>
</html>)rawliteral";
