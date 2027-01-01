### Hephaestus interface text in English, the source the other languages translate.
###
### A key the page scripts ask for, such as pd.endA, is the id pd__endA (each dot written as two
### underscores). Variables such as { $name } are filled in by the page. Keep every variable a
### message has, and keep HTML tags and entities (&ndash;) as they are. Chemical formulas, element
### symbols, units and file names are never translated. Numbers arrive already written (decimal
### point, no digit grouping); do not pass them through NUMBER().
### A count picks its wording with { $n -> [one] ... *[other] ... }, by the language's plural
### categories (CLDR).
### After editing any .ftl file, run python scripts/build_i18n.py; the page loads the .ftl.js
### it writes.

meta__name = English
meta__tag = en

## Interface

page__title = hephaestus-mqmqa: Gibbs energy minimizer for slags, molten salts and alloys
hero__tag = A free calculator for slags, salts and alloys. Load a database, then ask what is present at your composition and temperature, or click a phase diagram and read the phases and how much of each. No code to write and nothing to install. Everything runs in your browser and nothing is uploaded. Reads ChemSage .dat, Thermo-Calc .tdb, .utdb and .xtdb files.
hdr__guide = Guide for first-time users
hdr__tunit = Toggle temperature unit
hdr__tunit__title = Temperature unit
hdr__gasr = Gas constant R
hdr__chiw = Mixed-liquid weight
hdr__dbmenu = Database menu
hdr__lang = Interface language
hdr__getapp = Get the app
hdr__theme = Toggle light and dark background
hdr__theme__title = Toggle light / dark
load__h2 = 1 · Load a thermodynamic database
load__choose = Choose a .dat, .tdb, .utdb, or .xtdb file
ship__example = Load the open slag database
ship__example-salt = Load the open salt database
ship__example-alloy = Load the open alloy TDB
ship__example-fec = Load the open steel TDB (Fe-C)
ship__example-unified = Al recycling demo (alloy + salt flux, .utdb)
ship__example-alzn-licl = Al-Zn + LiCl-KCl demo (alloy + salt, .utdb)
ship__example-steel = Steelmaking demo (steel + slag, .utdb)
ship__example-cas = Load CaO-Al2O3-SiO2
ship__example-feo-al2o3 = Load FeO-Al2O3 (iron saturated)
ship__example-mgo-al2o3 = Load MgO-Al2O3
ship__example-cao-feo = Load CaO-FeO (iron saturated)
ship__example-fe-o = Load Fe-O (with ferric iron)
ship__example-cao-mgo = Load CaO-MgO
ship__example-cao-feo-mgo-sio2 = Load CaO-FeO-MgO-SiO2
ship__example-slag5 = Load CaO-FeO-MgO-Al2O3-SiO2 (iron saturated)
ship__example-nacl-kcl = Load NaCl-KCl
ship__example-kcl-mgcl2 = Load KCl-MgCl2
ship__example-nacl-mgcl2 = Load NaCl-MgCl2
ship__example-nacl-kcl-mgcl2 = Load NaCl-KCl-MgCl2
load__more = More…
load__more__tip = Open the database library: what ships, what is being assessed, and what is on the list
load__none = No database loaded yet.
rnote__summary = Gas constant used for this file (advanced: open to check or change)
load__saveas = Save this database as
load__saveasMsg = Written in your browser. Converting a database does not change its license; convert only data you have the rights to use.
load__dialects = Two dialects, one engine. <b>ChemSage .dat</b> <span class="cite" data-ref="eriksson1990"></span> (the FactSage, ChemApp and Thermochimica <span class="cite" data-ref="piro2013"></span> family) is the only format that carries the MQMQA melt model, so slags and salts live there. <b>Thermo-Calc .tdb</b> (the Thermo-Calc, OpenCalphad and pycalphad family <span class="cite" data-ref="andersson2002,sundman2015,otis2017"></span>) covers alloy solid solution systems. The <b>.utdb</b> unified dialect, a documented open extension of TDB (<a href="https://github.com/odinzen/hephaestus-mqmqa-public/blob/main/docs/UNIFIED_TDB_SPEC.md">open specification</a>), holds both, so one file can carry an alloy, a slag and a salt together (see the recycling and steelmaking demos). The open XML <b>.xtdb</b> format <span class="cite" data-ref="sundman2025"></span> loads here too and opens in the third-generation card below. The sources, modeling judgments and known limits of every shipped system are in its PROVENANCE file in the <a href="https://github.com/odinzen/hephaestus-mqmqa-public/tree/main/data">open data directory</a>, and the code and databases are in the <a href="https://github.com/odinzen/hephaestus-mqmqa-public">GitHub repository</a>. Every file you upload stays as a reload button, colored by dialect (.dat purple, .tdb teal, .utdb blue).
load__tempNote = Uploaded databases are temporary. Up to three at once live in this tab, and they vanish when you refresh.
load__shareNote = To keep one, contribute it to the open collection (free, shared) by emailing <a href="mailto:info@odinzen.io">info@odinzen.io</a>. Private saved databases are coming with a free account.
sys__h2 = System
sys__elements = Elements
sys__solution = Solution phase
sys__cations = Cations
sys__anions = Anions
sys__solids = Solid compounds
pairs__h2 = Pair energies vs temperature
w__temperature = Temperature
pairs__pair = Pair
pairs__g = Gibbs energy (J/mol)
pairs__note = The pair (end member) Gibbs energies of the loaded database, as the engine evaluates them.
melt__h2 = What is in my melt?
melt__intro = The components are the oxide or salt end members of the database. The answer is what is present at equilibrium: which phases, how much of each, and whether the melt is fully liquid.
melt__enterAs = Enter amounts as
w__moleFraction = mole fraction
melt__solve = Solve equilibrium
melt__exactRun = Compute this exact composition (several minutes)
w__stop = Stop
melt__liquidH3 = The liquid itself
melt__liquidNote = The Gibbs energy and short range order of a liquid of this overall composition, from the MQMQA model. Where solids are present above, this describes the liquid alone, not the equilibrium mixture.
melt__gm = Molar Gibbs energy
melt__cerr = Composition error
melt__quad = Quadruplet
melt__frac = Fraction
pd__h2 = Phase diagram
pd__intro = A binary join between two end members of the loaded database. The engine calculates the liquid Gibbs energy across the join and takes the lower convex hull with the database's stoichiometric compounds, which solves the liquidus and the melting invariants point by point in your browser.
pd__twoChem = This file holds two chemistries. View:
pd__melt = Melt (MQMQA)
pd__alloy = Alloy (CEF)
pd__endA = End member A
pd__endB = End member B
pd__shared = Shared ion
w__to = to
pd__xwin = Composition window (mol% B)
pd__generate = Generate diagram
pd__meas__tip = A MOLTSA .exp file, or a CSV with one column per end member (mole fractions, headed by its formula), T or T_K or T_C, and optional type (liquidus, solidus, invariant) and reference columns. Read in this browser only.
pd__meas = Overlay measured points (MOLTSA <span class="cite" data-ref="wilson2026"></span> .exp or .csv)
pd__measClear = Clear measured points
pd__tap = Tap the diagram to read a composition and pin it.
scheil__intro = <b>Scheil solidification.</b> Rudimentary solidification kinetics on this join. The melt cools from the liquidus, each solid increment keeps its composition (no back diffusion in the solid, complete mixing in the liquid), and the residual liquid freezes at the invariant. The equilibrium (lever rule) path is drawn alongside.
scheil__comp = Composition (mol% of the right end member)
scheil__run = Run Scheil
tern__h2 = Ternary phase diagram &middot; FeO&ndash;MgO&ndash;SiO<sub>2</sub><span class="tern-badge">assessed</span>
tern__note = Liquidus projection of the open FeO&ndash;MgO&ndash;SiO<sub>2</sub> slag database, with the primary crystallizing phase of each field and the liquidus isotherms. It is calculated on the refined equilibrium hull of the 3D view, checked with pycalphad <span class="cite" data-ref="otis2017"></span>, and reproduces the topology of Bowen and Schairer (1935) <span class="cite" data-ref="bowen1935"></span>. The map is calculated in advance for this built-in database only. Other and uploaded systems are solved by the live ternary diagram below.
tern__proj = Liquidus projection
tern__iso = Isothermal section
tern__live = <b>Live melt calculator.</b> A click solves the equilibrium in your browser at that composition and the section temperature. It gives the phases present and the amount of each, then the liquid's Gibbs energy and its dominant melt species. Each click is numbered on the diagram and listed below, so points can be compared.
cryst__h2 = Steel-slag crystallization &middot; CaO&ndash;MgO&ndash;SiO<sub>2</sub> at FeO 5 mol%<span class="tern-badge">assessed</span>
cryst__note = Which silicate crystallizes first from the calibrated CaO&ndash;FeO&ndash;MgO&ndash;SiO<sub>2</sub> slag melt, and at what temperature. The liquid, the olivine, orthopyroxene and clinopyroxene solid solutions and the oxide solids share one calibrated scale. In the model, diopside melts at <span data-k="1673">1673&nbsp;K</span> and forsterite at <span data-k="2080">2080&nbsp;K</span>, <span data-dk="83">83&nbsp;K</span> below the measured value. Mafic melts crystallize olivine, and calcium rich melts crystallize clinopyroxene. The map is calculated in advance with the engine's general equilibrium solver, and each edge of the triangle (one oxide absent) shows the neighboring interior composition. Like the projection above, it covers the built-in slag database only.
live__h2 = Live ternary phase diagram<span class="tern-badge">live engine</span>
live__note = The full phase assemblage, solved live in your browser at the temperature you choose rather than looked up. The engine calculates the equilibrium liquid across the whole composition field with the MQMQA solver, pools it with the system's solid solutions and stoichiometric compounds, and takes the lower convex hull to find which phases coexist. A three-cation database loaded above appears here and replaces the built-in demos. The built-in FeO&ndash;MgO&ndash;SiO<sub>2</sub> slag reproduces the assessed section above (checked with pycalphad <span class="cite" data-ref="otis2017"></span>), and the CaO&ndash;Al<sub>2</sub>O<sub>3</sub>&ndash;SiO<sub>2</sub> demo is anchored to 45 published silica activities (Knudsen effusion <span class="cite" data-ref="zaitsev1997"></span> and gas equilibrium <span class="cite" data-ref="kay1960"></span>).
w__system = System
live__go = Calculate at this temperature
live__press = Press Calculate to solve the diagram at the chosen temperature.
live__reading = <b>Reading this diagram.</b> The liquid comes from the MQMQA solver and the solids from their compound energy models. Boundary positions depend on the composition step of the sampling, so a live section is slightly coarser at the field boundaries than the one calculated in advance above. For other systems, or if a result looks off, email <a href="mailto:info@odinzen.io">info@odinzen.io</a>.
v3__h2 = 3D phase space<span class="tern-badge">live engine</span>
v3__note = The liquidus surface over the composition triangle, with temperature as height. Each colored field is where one solid crystallizes first, and the dark lines between fields are the eutectic valleys. The green plane marks one temperature, and the exact isothermal section at that temperature is drawn in it once the engine has solved it, which takes 5-30 s for a new temperature. A click reads what is in front: on the plane, the phases at that composition and the plane's temperature; on the surface, the liquidus there and the first solid to crystallize. Tick <b>Cut the surface at the plane</b> to reach the plane under the surface. Hovering only reads the drawn mesh. A new section is calculated before any clicks still waiting, and <b>clear</b> on the list of points cancels those clicks. A legend entry hides or shows its field. Everything is calculated in the background in your browser, so the page stays responsive.
v3__relate = <b>How this relates to the 2D diagrams.</b> Seen from straight above, the surface is the liquidus projection: each field is the primary phase field of one solid, and its height is the liquidus temperature. The plane at one temperature is the isothermal section at that temperature, the diagram the live ternary draws. Where the plane cuts the surface is the liquidus isotherm, which is both the edge of the liquid field in the section and one of the isotherm lines of the projection. A click on the plane gives the same answer as <b>What is in my melt?</b> at that composition and temperature.
v3__clip = Cut the surface at the plane
v3__go = Start the 3D view
v3__status = Press Start. What is running, its time left and the queue show here.
bld__h2 = Phase diagram builder &middot; build &amp; tune your own<span class="tern-badge">your data</span>
bld__note = From each component's melting point and heat of fusion, plus one liquid interaction energy W, the engine calculates the eutectic live from multicomponent regular solution thermodynamics, for up to <b>four components</b>. Start from a preset or enter a new system. The sliders are the quickest way to see how each value moves the diagram and the eutectic.
bld__components = Components
bld__preset = Preset
bld__p__saltA = Molten salt · NaCl-KCl-MgCl2
bld__p__saltB = Molten salt · +CaCl2 (4-component)
bld__p__ternary = Generic three-component
bld__p__quaternary = Generic four-component
bld__p__eutectic = Simple binary eutectic
bld__p__ideal = Ideal binary (W = 0)
bld__p__oxide = Oxide-like binary (deep eutectic)
bld__wa = Liquid interaction W (kJ/mol)
bld__wb = W temperature term (J/mol·K)
bld__hint = One symmetric W applies to every pair, a first approximation. With W < 0 the components attract and the eutectic deepens (the deep eutectic solvent regime), and a strongly negative W leads to compound formation. With W > 0 they repel, and the eutectic becomes shallower and rises toward liquid immiscibility as W grows.
bld__save = Save this eutectic
bld__caution = <b>If you build with your own data, read this.</b> A regular solution model with one symmetric interaction is an approximation, and its diagram is only as good as the melting points, heats of fusion and W you enter. Treat the result as a starting hypothesis to test with your own data and judgment, not as a thermodynamic assessment. For three or more components the eutectic is a numerical estimate over the composition simplex, and one symmetric W cannot reproduce a strongly ordered real system (that needs per-pair interactions and compounds, as in the assessed databases). An unexpected diagram usually comes from the input data or a typo, not the engine. If you are stuck or think something is off, email <a href="mailto:info@odinzen.io">info@odinzen.io</a> and we will help.
gas__h2 = Gas equilibrium &middot; NASA polynomials<span class="tern-badge">gas engine</span>
gas__note = The ideal gas equilibrium of C, H, O and N species at a chosen temperature and pressure, solved in your browser from an open NASA polynomial database (the format of the combustion community, used by NASA CEA <span class="cite" data-ref="mcbride2002"></span> and GRI-Mech <span class="cite" data-ref="smith1999"></span>). From the moles of each element you start with, the engine obtains the equilibrium gas, in agreement with Cantera <span class="cite" data-ref="goodwin2025"></span> to one part in a million. With <b>couple to condensate</b> ticked, the same calculation holds the gas and a steelmaking condensate (graphite, wustite FeO, iron) at one shared oxygen potential. A reducing gas then reduces FeO to iron and an oxidizing one keeps it as FeO, in agreement with Cantera's own multiphase equilibrium.
w__calculate = Calculate
gas__real = real gas (Peng-Robinson <span class="cite" data-ref="peng1976"></span>)
gas__couple = couple to condensate (Fe/FeO/C)
gas__presets = Presets:
gas__steel = steel: Fe + reducing gas (coupled)
sg__title__oxide = Slag &harr; furnace gas &middot; iron-saturated<span class="tern-badge">coupled</span>
sg__note__oxide = The furnace atmosphere and the melt settle at one oxygen potential. For the assessed FeO-SiO<sub>2</sub> slag held at iron saturation, the engine gives the FeO activity, and the gas engine converts it into the CO&#8322;/CO ratio of the gas above the melt. Adding silica lowers the FeO activity, so a more reducing gas is needed to keep iron from oxidizing, as in slag-gas equilibration measurements. The pure FeO limit is the iron-wustite buffer, within 1% of Cantera <span class="cite" data-ref="goodwin2025"></span>.
sg__slabel__oxide = SiO₂ content x(SiO₂)
xtdb__h2 = Third-generation diagram &middot; XTDB<span class="tern-badge">3rd-gen</span>
xtdb__note = A separate reader for the open XML <b>XTDB</b> format <span class="cite" data-ref="sundman2025"></span>, which the CALPHAD community is standardizing on. It assembles <b>third-generation</b> Gibbs energies valid down to absolute zero, with an Einstein heat capacity term in place of the old polynomial and a two-state description of the liquid, so one function spans cryogenic to superheated temperatures. It is a distinct engine from the .dat and .tdb calculator above, and calculates the binary phase diagram of an XTDB file live in your browser by common tangent construction.
xtdb__choose = Choose an .xtdb file
ship__xtdb-alc = Al–C example (3rd-gen, .xtdb)
ship__xtdb-pbsn = Pb–Sn example (classic, .xtdb)
xtdb__msg = Al&ndash;C is the third-generation assessment of He et&nbsp;al. (2021) <span class="cite" data-ref="he2021"></span>. Pb&ndash;Sn is a classic assessment <span class="cite" data-ref="ngai1981"></span> written in the XTDB format.
xtdb__saveas = Save this XTDB database as
lit__h2 = Request a database for your system<span class="tern-badge">concierge</span>
lit__p1 = Have a stack of published papers on a system the open database does not cover yet, your own work or literature you have gathered (phase diagram studies, calorimetry, activity measurements)? An assessed database is built from exactly that, as the open slag database above was. Measured values are extracted with their sources, an excess model is fitted with this same engine, and the result is a valid database file. That file is ChemSage .dat when the system needs the MQMQA melt (slags, salts), or Thermo-Calc .tdb for alloy solid solution systems, and this page reads and calculates both.
lit__p2 = <b>Published data, opened.</b> No coding is involved at any point. You send papers, and what comes back is a working button on this page or a quoted proposal. If a system is a bounded, natural addition to the open database, we may assess it free, add it here as another open database, and send you a starter file in the dialect you work in. Sources are cited to their original authors, and the contribution is credited to whoever brought it. Open additions are taken a few at a time as capacity allows, so this is not a blanket free service. A large or long-running assessment, or heavy ongoing upkeep, is paid work, because sustaining open science needs a work product on our side once the scope grows past a small system.
lit__p3 = <b>Proprietary or confidential data</b> is assessed privately as a paid service, and the file stays yours. Either way, point this card at your paper folder to list the papers, then email the list to <a href="mailto:info@odinzen.io">info@odinzen.io</a>. <b>Your files are listed in your browser and never uploaded.</b> There is no server behind this page.
lit__dir = Select your PDF folder
lit__pdfs = or choose individual PDFs
lit__none = No papers selected yet.
refs__h2 = References
foot__p1 = Engine AGPL-3.0, databases CC BY-SA 4.0. An open Modified Quasichemical Model for slags and salts, running fully in your browser. Equilibria, binary and ternary phase diagrams and the 3D liquidus are all calculated on your own computer.
foot__p2 = Questions, errors, or help with your own data? Email <a href="mailto:info@odinzen.io">info@odinzen.io</a>.
lib__title = Database library
lib__h1 = Database library
lib__sub = What the calculator ships today, what is being assessed from the published literature, and what is on the list. <span id="asof"></span>
lib__filter = Filter the library
lib__search__ph = Search a system, e.g. NaCl or silicate
lib__search = Search
lib__loading = Loading the catalogue…
lib__note = Progress is read from the assessment records each time this catalogue is rebuilt. Counts are published papers and measured values extracted with their source table and page. A database moves to the first shelf when it ships in the calculator.
r__assessed = As assessed
r__assessed__tip = Each database uses the value its data was built with, read from the file when it is stated: 8.3145 for slag, salt and alloy databases (.dat, .tdb, .utdb), 8.31451 for third-generation XTDB data, and 8.314462618 for the NASA gas data. Recommended.
r__calphad = 8.3145 (CALPHAD)
r__calphad__tip = The convention of Thermo-Calc, pycalphad and OpenCalphad. Forces this value everywhere, including the gas phase.
r__sgte = 8.31451 (SGTE)
r__sgte__tip = The value of the SGTE unary data { $cite } and XTDB. Forces this value everywhere.
r__si = 8.314462618 (exact SI)
r__si__tip = The exact SI value (CODATA 2018 { $cite }), used by NASA and Cantera gas data. Forces this value everywhere.
chi__head = Only matters for a liquid where cations and anions both mix (a reciprocal liquid). Sets how much the mixed groups of neighboring ions count in interaction terms that change with composition. Hover a choice for details.
chi__pub = Published (0.5)
chi__pub__tip = Counts each mixed group at half weight, as the model's authors published it (Lambotte and Chartrand 2011 { $cite }, the form FactSage uses). Recommended. It changes results only for a liquid where both cations and anions mix and an interaction term depends on composition. Every database shipped here gives the same numbers either way.
chi__pyc = pycalphad (1.0)
chi__pyc__tip = Counts each mixed group at full weight, as pycalphad does, and as this calculator did up to release v0.8.1. Choose it to compare results with pycalphad line by line. It changes the same liquids as the published choice, and nothing else.
rdecl__0 = Use what this file gives: the value inferred from its constants, or the convention for its format.
rdecl__1 = The convention of Thermo-Calc, pycalphad and OpenCalphad. Declares that this database was assessed with 8.3145; saving it records the value.
rdecl__2 = The value of the SGTE unary data { $cite } and XTDB. Declares that this database was assessed with 8.31451; saving it records the value.
rdecl__3 = The exact SI value (CODATA 2018 { $cite }), used by NASA and Cantera gas data. Declares that this database was assessed with 8.314462618; saving it records the value.
rdecl__lab = Declare the R it was assessed with:
pd__trange = Temperature range ({ $unit })
load__uploaded__tip = { $fmt } - reload this uploaded database (this session only)
fmt__utdb = unified .utdb
msg__engineLoading = Engine still loading, please try again in a moment.
load__isXtdb = { $file } is an XTDB file, opened in the third-generation card below.
load__loadingOpen = Loading the open database…
load__notFound = Database not found next to this page.
load__loadingFile = Loading { $file }…
orchid__notOnShelf = { $file } is not on the ORCHID shelf.
orchid__badSha = { $file } does not match its recorded fingerprint, so it was not loaded.
orchid__from = From the SGTE binary collection (Hallstedt 2025, CC BY 4.0) via ORCHID
orchid__assessment = ; assessment: { $cit }
orchid__checkBefore = Check before use: { $list }.
orchid__noSha = Its fingerprint could not be checked on this connection.
orchid__fail = Could not load { $file } from the ORCHID shelf.
save__not = Not converted: { $why }
save__done = Saved { $file }. Converting a database does not change its license; the license of the source data applies.
load__tooLarge = This file is too large to be a thermodynamic database ({ $mb } MB). Please choose a ChemSage .dat or Thermo-Calc .tdb file.
load__cannotRead = Could not read this file: { $why }
load__loaded = { $name } loaded.
msg__notCalculated = Not calculated: { $why }.
sys__active = ({ $kind }, active)
sys__alloyNoIons = — (alloy: no ionic sublattices)
melt__total = Total { $v }
melt__wtNeedsAw = wt% needs the atomic weight of every element here; use mole fractions.
melt__basisJoin = of { $a } and { $b } units
melt__basisCations = of the cations
melt__basisSample = of the whole sample
melt__ph__notCalc = Phases present: not calculated for this selection.
melt__ph__failed = The phase calculation failed ({ $err }).
melt__ph__oneAnion = Phase amounts are calculated for a melt with one anion. For other selections use the phase diagram cards below.
melt__amountsNote = Amounts in { $unit } { $basis }, by the lever rule on the same lower convex hull the phase diagrams use.
melt__at = At { $T }:
melt__fullyLiquid = fully liquid.
melt__fullySolid = fully solid, { $list }.
melt__split = The liquid has split into { $n } liquids.
melt__splitDefect = No measurement supports this split; it is a known defect of this database in part of the basic region, so treat the result here with caution.
melt__ph__lookup = Phases present: looking up the precomputed table…
melt__ph__preFailed = Phases present: the precomputed solve failed at the nearest grid point.
melt__nearest = Nearest precomputed point ({ $comp }, { $T }).
melt__approx = The solver could not refine these amounts exactly, so treat them as approximate.
melt__preNote__exact = Amounts in mol% of atoms, from the general equilibrium solver run ahead of time on a grid of { $step } in each oxide fraction and every 100 K, so this is your entry exactly.
melt__preNote__nearest = Amounts in mol% of atoms, from the general equilibrium solver run ahead of time on a grid of { $step } in each oxide fraction and every 100 K, so this is the nearest grid point, not your exact entry.
melt__ph__noPre = Phases present: no precomputed answer for this entry.
w__fromTo = { $a } to { $b }
melt__preCovers = The table covers { $ranges } (mole fractions), from { $from } to { $to }, with the default gas constant and mixing settings. This entry falls outside it.
melt__preOnlyFor = Precomputed answers ship only for the open five-oxide and CaO-FeO-MgO-SiO2 slag files.
melt__exactInfo = The exact solve takes several minutes for four or more components and runs in the background, one at a time; the page stays usable meanwhile.
melt__exactRunning = Exact solve running for { $comp } at { $T }: { $time } elapsed. With five oxides this can take several minutes. Only one exact solve runs at a time.
melt__exactStopped = Exact solve stopped.
melt__exactFailed = The exact solve failed: { $why }
msg__workerError = worker error
melt__exactDone = Exact solve for { $comp } ({ $time }).
melt__molAtoms = Amounts in mol% of atoms.
msg__loadFirst = Load a database first.
melt__nonzero = Enter a nonzero amount for at least one component.
melt__aboveZero = Enter a temperature above absolute zero.
msg__solving = Solving…
melt__noConverge = The solver did not converge at { $T }. Try another temperature or composition.
melt__below298 = Below { $T } the databases are extrapolated, so treat this result with caution.
phase__liquid = Liquid
phase__solid = solid
phase__liquidAdj = liquid
ph__only = { $ph } only
ph__amountAt = { $ph } { $pct }% (at { $x } mol% { $b })
pd__noJoin = This system has no two-component join to plot.
pd__pickElems = Pick two different elements.
pd__tRange = Temperature max must exceed min.
pd__noPhase = No solution phase spans this join in the loaded file.
msg__calculating = Calculating { $pct }%
scheil__genFirst = Generate the phase diagram first.
scheil__solidifying = Solidifying…
scheil__ev__freeze = residual liquid ({ $pct }%) freezes at { $T } as { $ph }
scheil__ev__first = first solid { $ph } at { $T }
scheil__ax__fs = fraction solid (%)
scheil__firstAppears = first solid appears ({ $T })
scheil__lastFreezes = last liquid freezes ({ $T })
scheil__plateau = eutectic plateau: the remaining { $pct }% freezes here
scheil__ax__T = temperature ({ $unit })
scheil__read = Scheil: { $events }   (solid line: Scheil; dashed: equilibrium lever rule)
scheil__none = No solidification within the diagram temperature range.
scheil__failed = Scheil failed: { $why }
pd__pickEnds = Pick two different end members.
pd__r__liq = liquid
pd__r__two = liquid + solid
pd__r__sub = subsolidus
pd__liquidusAt = liquidus { $T }
pd__liquidusBelow = liquidus below range
pd__ax__x = Composition (mol% { $b })
w__axisT = Temperature ({ $unit })
pd__title = { $a } - { $b } phase diagram
pd__lg__liquidus = liquidus
pd__lg__melt = melting invariant
meas__noTcol = no T, T_K or T_C column
meas__kind__liquidus = liquidus
meas__kind__solidus = solidus
meas__kind__invariant = invariant
meas__notOnJoin = not on this join ({ $list })
meas__points =
    { $n ->
        [one] { $n } point
       *[other] { $n } points
    }
meas__stats = calculated minus measured liquidus { $mean } K mean, { $rms } K RMS
meas__inside = ({ $n } inside the temperature range)
meas__read =
    { $n ->
        [one] Read { $n } dataset
       *[other] Read { $n } datasets
    }
meas__skipped = { $n } skipped (not liquidus, solidus or invariant temperatures)
meas__cantRead = could not read { $list }
meas__local = Nothing leaves this browser.
scheil__hover = { $pct }% solid  ·  Scheil { $T }
scheil__hoverEq = equilibrium { $T }
scheil__start = start { $pct }%
pd__amountsNA = phase amounts unavailable ({ $why })
hdr__tunit__k = Temperature in Kelvin (click for °C)
hdr__tunit__c = Temperature in °C (click for Kelvin)
hdr__gasr__title = Gas constant: { $label }
hdr__chiw__title = Mixed-liquid weight: { $label }
guide__howTo = How to use this: { $title }
guide__off = These notes come from the ? switch at the top of the page, which hides them when turned off. Hover over a control to see what it does, or on a phone press and hold it.
guide__on__tip = Guide is on: step-by-step notes in each section, and help on the controls (hover, or press and hold on a phone). Click to turn it off.
guide__off__tip = Guide is off. Click to show step-by-step notes and help on the controls for first-time users.
dbm__library = Database library
dbm__library__tip = What ships today, what is being assessed from the literature, and what is on the list. Opens in its own window.
dbm__request = Request a database
dbm__request__tip = How to send the published papers for a system the library does not cover yet.
tern__isotherms = isotherms in { $unit }
tern__primary = primary: { $ph }
tern__isoLoading = Isothermal sections still loading…
tern__loadFail = Could not load ternary data.
cryst__loadFail = Could not load crystallization data.
ternlive__calc = calculating (the first click at a temperature takes a few seconds)…
ternlive__loadFail = engine load failed: { $why }
ternlive__noPhases = phases not calculated ({ $why })
ternlive__noConv = the engine did not converge at this composition.
ternlive__liqG = liquid G = { $g } J/mol-atom
ternlive__melt = melt: { $list }
hist__saved = Saved points
hist__clear = clear
live__pressLoaded = Press Calculate to solve the loaded database at the chosen temperature.
live__loadedOpt = Loaded: { $sys }
live__solving = Solving the diagram at { $T } (a few seconds)…
live__dbFail = Could not load the database: { $why }
live__fewSamples = too few solvable phase samples at this temperature
live__solved = Solved at { $T } in { $s } s. Click a composition to read the phases and how much of each, and pin it to the list (hover previews on desktop).
live__fail = Could not solve this system at { $T } ({ $why }). Try another temperature, or email info@odinzen.io.
live__outside = outside the sampled field
live__calcFirst = Press Calculate first, then tap to pin points.
bld__compName = Component { $n } name
bld__tm = Melting point
bld__dh = Heat of fusion (kJ/mol)
bld__ax__x = mole fraction { $b }
bld__eutBin = Eutectic:  { $b } mole fraction { $x },  { $T }   ·   melting points { $a } { $Ta }, { $b } { $Tb }
bld__noEutBin = No eutectic in range. The two liquidus branches do not meet (try a larger W or check the inputs).
bld__eutTern = Ternary eutectic:  { $T }  at  { $list }   ·   fields colored by the first solid to crystallize
bld__noEutTern = No eutectic found. Check the input data.
bld__q__none = No eutectic found
bld__q__check = Check the melting points and heats of fusion.
bld__q__h3 = Four-component eutectic
bld__q__sub = The lowest melting point over the whole four-component composition simplex.
bld__q__comp = Eutectic composition (mole fraction): { $list }
bld__lg__primary = { $c } primary
bld__lg__eut = eutectic
bld__finding = Finding the eutectic…
w__and = and
bld__noTm = This database does not give a melting point for { $names }, so the builder keeps its generic example. Enter your own values to build this system.
zoom__alt = zoomed figure
zoom__out = zoom out
zoom__in = zoom in
zoom__fit = fit
zoom__close = close
zoom__hint = pinch or scroll to zoom &middot; drag to pan &middot; double-tap to reset
zoom__btn = Zoom this figure
gas__c__graphite = graphite
gas__c__wustite = wustite FeO
gas__c__iron = iron
gas__notFound = Gas database not found next to this page.
gas__rnote = NASA gas data: { $note }.
gas__enterEl = Enter at least one element amount.
gas__tRange = Temperature must be between { $a } and { $b }.
gas__pPos = Pressure must be positive.
gas__coupledRange = Coupled mode covers { $a } to { $b } (the condensate range).
gas__coupledNoConv = Coupled solve did not converge for these conditions.
gas__coupledHead = Coupled gas + condensate at { $T }, { $P } atm
gas__coupledSub = the furnace gas and the solid metal/oxide share one oxygen potential
gas__gasHead = <u>gas</u> (mole fractions):
gas__condHead = <u>condensate</u> (moles):
gas__condNone = none (all in the gas)
gas__noConv = Gas solve did not converge for these conditions.
gas__eqHead = <b>Equilibrium gas at { $T }, { $P } atm</b> (mole fractions, species &gt; 1e-6):
sg__ax__p = vapor pressure (bar)
sg__total = total
sg__ox__slag = slag &asymp; { $feo } mol% FeO, { $sio2 } mol% SiO₂ &middot; { $T }
sg__ox__gas = equilibrium furnace gas: CO₂/CO = <b>{ $r }</b>
sg__ox__po2 = oxygen pressure: log₁₀ p(O₂) = <b>{ $v }</b> (bar)
sg__cl__flux = flux &asymp; 40 mol% NaCl, 40 mol% KCl, 20 mol% MgCl₂ &middot; { $T }
sg__cl__total = total fume: <b>{ $mbar } mbar</b> ({ $bar } bar)
sg__cl__mg = p(MgCl₂) = <b>{ $mbar }</b> mbar &middot; only <b>{ $pct }%</b> of the fume
sg__cl__note = Engine activities (a(NaCl) &asymp; 0.39, a(KCl) &asymp; 0.25, a(MgCl₂) &asymp; 0.01) times measured pure salt vapor pressures, so the fume is rich in alkali chlorides.
sg__title__cl = Flux &harr; furnace vapor &middot; chloride fume<span class="tern-badge">coupled</span>
sg__note__cl = A molten salt cover fumes because its own components evaporate, each at its activity times its pure vapor pressure. The engine gives the NaCl-KCl-MgCl₂ flux activities, and measured pure component vapor pressures (NaCl and KCl from NIST Antoine fits <span class="cite" data-ref="stull1947"></span>, MgCl₂ from NIST-JANAF <span class="cite" data-ref="chase1998"></span>, each reproducing its boiling point) convert them into the fume. MgCl₂ is a fifth of the flux but only a few % of the fume, because chlorocomplexing holds its activity far below its mole fraction. The total increases steeply with temperature, which sets the practical fuming and metal loss limit for salt fluxing.
lit__noPdf = No PDF files in that selection.
lit__selected =
    { $n ->
        [one] { $n } paper selected ({ $size }). Read locally; nothing was uploaded.
       *[other] { $n } papers selected ({ $size }). Read locally; nothing was uploaded.
    }
lit__more = and { $n } more
lit__mail__body =
    System (fill in, e.g. CaO-Al2O3):

    Papers (attach these PDFs to this email):{"\u000A"}
lit__mail__subject = Database request ({ $n } papers)
lit__next = <b>Next step.</b> Send this paper set to <a href="{ $href }">info@odinzen.io</a> (the link starts the email; attach the PDFs). If it is published and a bounded addition to the open database, it may join the open set here free, as capacity allows, with a starter file for the calculator above. Sources are cited to their authors, and the contribution is credited to you. Larger or long-running work, or a private assessment where the file stays yours, is paid (simple single-system requests start at approximately $3,500, quoted to scope). Prefer to build it yourself? The dbbuild module in the repository is open and builds systems of any number of components.
xtdb__cannotRead = Could not read this XTDB file: { $why }
xtdb__needBinary = { $file }: need a binary (2-element) system to draw a diagram.
xtdb__info__els = elements { $list }
xtdb__info__phases =
    { $n ->
        [one] { $n } phase: { $list }
       *[other] { $n } phases: { $list }
    }
xtdb__info__diagram = Diagram: mole fraction x({ $b }) vs temperature, { $from } to { $to }, calculated live from the third-generation Gibbs energies. Shaded areas are one phase and blank areas two. Vertical lines are compounds of fixed composition, and horizontal lines are invariant reactions such as a eutectic.
xtdb__ax__T = Temperature / { $unit }
xtdb__title = { $sys }  (XTDB, third generation)
xtdb__reloadTip = reload this uploaded XTDB file (this session only)
xtdb__loadFail = Could not load { $file } next to this page.
dk__g__db = Database
dk__db = Load a database
dk__g__calc = Calculate
dk__eq = Equilibrium
dk__pd = Binary diagram
dk__live = Live ternary
dk__v3 = 3D phase space
dk__gas = Gas equilibrium
dk__sg = Melt and gas
dk__g__maps = Assessed maps
dk__maps = Ternary maps
dk__g__yours = Your data
dk__bld = Diagram builder
dk__xtdb = XTDB diagrams
dk__req = Request a database
dk__refs = References
dk__about = About
dk__needsDb = This tool works on a loaded database.
dk__noNotes = No notes for this tool. Hover a control to see what it does.
app__help__ios = On iPhone and iPad: open this page in Safari, tap the Share button, then Add to Home Screen.
app__help = Open the browser menu and choose Install app (or Add to Home screen). If the browser offers neither, it does not support installing pages; the calculator still works here.
app__win = Desktop app for Windows
app__win__tip = A small installer for Windows 10 and 11. The same calculator in its own window: works offline, and opens .dat, .tdb, .utdb and .xtdb files with a double-click. Installs for your user only, no administrator rights needed. Until the installer is signed, Windows may say the publisher is unknown; choose More info, then Run anyway.
app__pwa = Install on this device
app__pwa__tip = Puts the calculator on your home screen or desktop with its own icon. After one visit it works without a connection; nothing you calculate leaves the device.
app__openFail = Could not open the file: { $why }
svg__save = Save SVG
svg__save__tip = Save this figure as a vector image (SVG) for papers and slides
svg__empty = Nothing drawn yet
v3__workerFail = worker failed
v3__noServer = could not reach the local web server for { $file }; is it still running?
v3__httpErr = { $file }: server answered { $status }
v3__noWebgl = This browser cannot draw WebGL, so the 3D view is off. The 2D diagrams above show the same results.
v3__zoomHint = Hold Ctrl and scroll to zoom (pinch on a trackpad)
v3__toggleField = Show or hide this field
v3__queuedShort = queued
v3__left = about { $time } left
v3__slow = longer than usual
v3__wSection = section at { $T }
v3__clicks =
    { $n ->
        [one] { $n } click
       *[other] { $n } clicks
    }
v3__queued = queued: { $list }
v3__then = then
v3__stopped = Stopped: { $why }
v3__precomputed = precomputed
v3__saved = saved
v3__section = Section at { $T }
v3__sectionReady = Section at { $T } ready ({ $how })
v3__reading = Reading point { $n }
v3__liqFirst = liquidus { $T }, first to crystallize: { $ph }
v3__at = at { $T }
v3__point = Point { $n }
v3__pointRead = Point read
v3__coarse = coarse
v3__refined = refined
v3__surfReady = Surface ready, { $step } ({ $how })
v3__next = { $step } next (about { $time })
v3__surfStep = Surface step { $i } of { $n }
v3__loading = Loading the database…
v3__hoverPlane = plane at { $T } (click for the phases there)
v3__hoverSurf = surface { $T } (from the mesh; click for the engine)
v3__pinQueued = Point { $n } queued for the engine: { $comp }
lib__kind__slag = Slags
lib__kind__salt = Salts
lib__kind__alloy = Alloys
lib__kind__oxide = Oxides
lib__kind__reference = Reference data
lib__kind__all = All
lib__shelf__available = On the shelf
lib__shelf__available__what = Ships with the calculator. Open one to start calculating.
lib__shelf__in_progress = Being assessed
lib__shelf__in_progress__what = Measured data is being extracted and fitted into a database.
lib__shelf__reference = Reference data
lib__shelf__reference__what = Pure-compound data sets that the assessed databases are built from.
lib__shelf__planned = On the list
lib__shelf__planned__what = Accepted for the open collection; assessment starts after the current work.
lib__shelf__orchid = From the SGTE collection
lib__shelf__orchid__what = Binary datasets compiled by B. Hallstedt <span class="cite" data-ref="hallstedt2025"></span> and distributed by ORCHID <span class="cite" data-ref="arroyave2026"></span>, CC BY 4.0, every one the calculator reads. "Checked" means every phase agrees with pycalphad <span class="cite" data-ref="otis2017"></span> and the assessment and every parameter trace to a verified publication or a stated rule; the rest are marked "Check before use" with what could not be traced. Checked datasets come first.
lib__checked = Checked
lib__traced =
    { $n ->
        [one] { $n } binary parameter traced
       *[other] { $n } binary parameters traced
    }
lib__byRule = { $n } by a stated rule
lib__otherPapers =
    { $n ->
        [one] { $n } other paper
       *[other] { $n } other papers
    }
lib__checkFirst = Check before use
lib__matchesPyc = matches pycalphad within { $d } J/mol up to { $T } K
lib__open = Open in calculator
lib__stage__0 = Sources gathered
lib__stage__1 = Data extracted
lib__stage__2 = Model drafted
lib__stage__3 = Endmember data built
lib__stageOf = Stage { $i } of { $n }: { $label }
lib__byAuthor = reported by the author
lib__byAuthor__tip = Assessed outside the records this catalogue reads, so its stage is entered by hand.
lib__papers =
    { $n ->
        [one] { $n } paper
       *[other] { $n } papers
    }
lib__measured =
    { $n ->
        [one] { $n } measured value
       *[other] { $n } measured values
    }
lib__pdPoints =
    { $n ->
        [one] { $n } phase-diagram point
       *[other] { $n } phase-diagram points
    }
lib__req__call = Not here yet?
lib__req__h3 = Request a database
lib__req__p = Send the published papers for your system and it can be assessed and added.
lib__req__how = How requests work
lib__showing = Showing { $a } of { $b }. Search two elements, for example "Fe Ni", to find a system.
lib__noMatch = Nothing on this shelf matches the filter.
lib__asOf = Catalogue as of { $date }.
lib__loadFail = The catalogue could not be loaded next to this page.
guide__loadcard = Start here. Every calculator below works on the database you load.
guide__loadcard__1 = Press one of the green buttons to load an open database (slag, salt, alloy or steel), or choose a file of your own.
guide__loadcard__2 = Wait for the line beside the buttons to say what loaded. The sections below then fill in.
guide__loadcard__3 = Optional: save the loaded database in another format with the buttons that appear.
guide__syscard = What the loaded database contains.
guide__syscard__1 = Nothing to set here. Read the elements, the liquid (solution) phase, its cations and anions, and the solid compounds.
guide__pairscard = The building blocks of the melt model.
guide__pairscard__1 = Drag the temperature slider.
guide__pairscard__2 = Read the Gibbs energy of each cation-anion pair at that temperature. The melt is a mixture of these pairs.
guide__meltcard = Ask what is present at one composition and temperature.
guide__meltcard__1 = Tick the components (end members) you want in the melt.
guide__meltcard__2 = Choose mole fraction or wt%, then type the amount of each.
guide__meltcard__3 = Set the temperature.
guide__meltcard__4 = Press Solve equilibrium. The answer lists the phases present, how much of each, and the liquid's own details.
guide__pdcard = Draw a two-component phase diagram.
guide__pdcard__1 = Pick end member A and end member B (and the shared ion, when asked).
guide__pdcard__2 = Set the temperature range and the composition window.
guide__pdcard__3 = Press Generate diagram.
guide__pdcard__4 = Move over the diagram to read it, and tap to pin a point. Optional: overlay measured points, or run a Scheil solidification at one composition.
guide__terncard = A map of the built-in FeO-MgO-SiO2 slag, calculated in advance.
guide__terncard__1 = Choose Liquidus projection or Isothermal section (the slider sets the section temperature).
guide__terncard__2 = Move over the triangle to read a composition and its phase.
guide__terncard__3 = Click a point to solve the equilibrium there. Each click is numbered and listed below.
guide__crystcard = Which silicate crystallizes first from a steel slag, calculated in advance.
guide__crystcard__1 = Move over the triangle to read a composition, its first crystallizing phase and its liquidus.
guide__crystcard__2 = Tap to keep a point in the numbered list below.
guide__livecard = A three-component phase diagram solved live for the loaded database.
guide__livecard__1 = Pick a system, or load a three-cation database above and it appears here.
guide__livecard__2 = Set the temperature with the slider.
guide__livecard__3 = Press Calculate at this temperature.
guide__livecard__4 = Move over the diagram to read the stable phases, and tap to pin a point to the list.
guide__vis3dcard = The liquidus as a 3D surface, temperature as height.
guide__vis3dcard__1 = Pick a system and press Start the 3D view. The status line shows what is running and the time left.
guide__vis3dcard__2 = Drag to turn the view. Hold Ctrl and scroll, or pinch on a trackpad, to zoom; a plain scroll moves the page.
guide__vis3dcard__3 = Move the temperature slider and release it. The old section fades, and the new one appears in the green plane when the status line says it is ready.
guide__vis3dcard__4 = Click the plane for the phases at that composition and temperature, or the surface for the liquidus there. Clicks are numbered and listed.
guide__buildercard = Build a simple eutectic diagram from your own numbers.
guide__buildercard__1 = Choose the number of components and a preset to start from.
guide__buildercard__2 = Change each component's melting point and heat of fusion, and the interaction W, with the sliders.
guide__buildercard__3 = Watch the diagram and the eutectic move, and press Save this eutectic to keep a result.
guide__gascard = Equilibrium of a hot gas of C, H, O and N species.
guide__gascard__1 = Type the moles of each element, or press a preset.
guide__gascard__2 = Set the temperature and the pressure.
guide__gascard__3 = Press Calculate. Optional: tick real gas, or couple the gas to iron, wustite and graphite.
guide__slaggascard = The gas a molten FeO-SiO2 slag sits under at iron saturation.
guide__slaggascard__1 = Drag the silica slider.
guide__slaggascard__2 = Pick a temperature.
guide__slaggascard__3 = Read the FeO activity and the CO2/CO ratio of the gas in balance with it.
guide__xtdbcard = Binary diagrams from third-generation XTDB files.
guide__xtdbcard__1 = Press an example, or choose an .xtdb file.
guide__xtdbcard__2 = The diagram draws by itself. Read the notes above it.
guide__xtdbcard__3 = Optional: save the file in another format.
guide__litcard = Ask for a database built for your system.
guide__litcard__1 = Select a folder of PDFs (or individual PDFs). They are listed in your browser only and never uploaded.
guide__litcard__2 = Email the list it gives you to info@odinzen.io.
tip__file = Choose a database file from your computer: .dat (ChemSage), .tdb or .utdb (Thermo-Calc family), or .xtdb. It is read in this browser and never uploaded.
tip__example = Load the open iron-magnesium silicate slag database that ships with this page.
tip__temp = The temperature at which the pair energies below are evaluated.
tip__compbasis = Choose whether the amounts below are mole fractions or weight percent.
tip__eqT = The temperature of the equilibrium calculation.
tip__solve = Find the phases present at this composition and temperature, and how much of each.
tip__pdA = The left end of the diagram (0% B).
tip__pdB = The right end of the diagram (100% B).
tip__pdCommon = The ion both end members share, which fixes the join drawn.
tip__pdTmin = Lowest temperature of the diagram.
tip__pdTmax = Highest temperature of the diagram.
tip__pdXmin = Draw only part of the composition axis, from this percentage of B.
tip__pdXmax = ... to this percentage of B.
tip__pdgen = Calculate and draw the diagram in your browser. Wider ranges take longer.
tip__scheil-x = The starting composition for the solidification path.
tip__scheil-go = Follow the melt as it cools, with no diffusion in the solid (Scheil), next to the equilibrium path.
tip__mode-proj = The first solid to crystallize at each composition, with liquidus temperatures.
tip__mode-iso = Which phases are stable at one temperature, chosen with the slider.
tip__live-sys = The three-component system to solve.
tip__live-t = The temperature of the section.
tip__live-go = Solve the whole diagram at this temperature. It takes a few seconds.
tip__v3-sys = The three-component system to show.
tip__v3-t = The temperature of the green plane. Release the slider to calculate the section there.
tip__v3-clip = Hide the part of the surface above the plane, so the section shows from above.
tip__v3-go = Start the background calculation of the 3D surface.
tip__bld-nseg = How many components the diagram has (2, 3 or 4).
tip__bld-preset = Start from a ready-made set of values.
tip__bW-a = How strongly the components attract (negative) or repel (positive) in the liquid.
tip__bW-b = How W changes with temperature.
tip__bld-save = Keep this eutectic in the list below, to compare with later changes.
tip__gas-T = Gas temperature.
tip__gas-P = Total pressure, in atmospheres.
tip__gas-go = Solve the gas equilibrium.
tip__gas-real = Correct for non-ideal gas behavior at high pressure (Peng-Robinson).
tip__gas-couple = Let the gas react with iron, wustite (FeO) and graphite at one shared oxygen potential.
tip__sg-x = The silica content of the slag.
tip__sg-temp = The temperature of the slag and the gas.
tip__xtdb-file = Choose an XTDB file from your computer. It is read in this browser only.
tip__lit-dir = Pick a folder of papers. The files are listed here and never uploaded.

## Engine messages (written by scripts/build_engine_msgs.py from src/*.c; change the C source, not this group)

eng__0adcc3f334 = mixes species that the file assigns to different chemical groups in a phase with more than one cation; mixed chemical groups are not supported there except in a G term without an additional constituent
eng__85de3c9e6c = mixes species that the file assigns to different chemical groups in a phase with more than one anion; mixed chemical groups are not supported there except in a G term without an additional constituent
eng__702345a9e0 = an excess term carries a second integer before its coefficients; it is read as an additional anion only in files Hephaestus wrote, and its meaning in other files is not documented
eng__4adfe9d1c7 = phase { $text1 } carries chemical-group override strings, which change the mixed chemical-group excess interpolation; mixed chemical groups are not supported, so its energy is not computed
eng__dbc1df2016 = phase { $text1 } mixes on more than one sublattice or more than two constituents; the XTDB engine evaluates one binary mixing sublattice, so .tdb or .dat holds it
eng__ceeabb5583 = phase { $text1 } is SUBM, which is not read: how a ChemSage file records its excess terms is not documented in any source the engine was written from
eng__6801a67572 = is a reciprocal (R) term of a form other than a constant or a power of one pure quadruplet's fraction, which is not supported
eng__41e266171b = SUBI term between two neutrals in a phase whose cation is not a single one of charge 1: how the file scales it is not known
eng__e8f8257403 = SUBI term among three neutrals in a phase whose cation is not a single one of charge 1: how the file scales it is not known
eng__576fe04900 = phase { $text1 } uses the Inden magnetic model (TC, BMAGN), which the ChemSage reader here does not evaluate; .tdb or .utdb holds it
eng__5a9fcd7eaa = cannot write { $text1 }: the source carries { $text2 }, which the reader skipped without modeling, so a converted file would silently drop it
eng__2d9dbb76e2 = has an additional-constituent exponent r other than 1, which is supported only for r >= 1 in a phase with a single anion
eng__fd8dfd079a = a reciprocal excess term of { $text1 } lists its ions in decreasing order, which FactSage skips and the writer cannot reorder
eng__a31ce5f9f1 = phase { $text1 } uses the Inden magnetic model (TC, BMAGN), which the XTDB engine does not evaluate; .tdb or .utdb holds it
eng__d60c05114d = phase { $text1 } uses the third-generation two-state liquid (LIQ2STATE), which TDB and ChemSage .dat cannot hold; .xtdb can
eng__382ddc8ad2 = vis3d: CEF phase { $text1 } mixes more than one cation pair or more than two constituents; only line solutions are sampled
eng__2bf5b06cf9 = vis3d: the liquidus needs 0 < t_lo < t_hi, n_temps >= 3, positive t_tol and x_tol, and lattice_n in 1..2000
eng__e0d52108cd = { $text1 } carries a ChemSage pressure term (index { $int2 }); Hephaestus evaluates it as zero and only .dat keeps it verbatim
eng__278e11f9c8 = { $text1 } has a ln(T) term (ChemSage exponent 99), which the TDB reader does not accept; .dat or .xtdb can hold it
eng__4bce327a1c = endmember { $text1 } of { $text2 } counts { $num3 } atoms in TDB but { $num4 } here: a molecular species, which this engine counts as one atom
eng__f868408cc0 = additional anion mixing constituent is not an anion of the phase (anions are numbered after the cations)
eng__f9e7470746 = { $text1 } is a third-generation Einstein heat capacity (LNTH), which TDB and ChemSage .dat cannot hold; .xtdb can
eng__f9cdfa1374 = constituent { $text1 } of { $text2 } counts { $num3 } atoms; a ChemSage SUBL constituent counts one, so only .tdb or .utdb keeps it
eng__3c941b5dd4 = constituent { $text1 } of { $text2 } counts { $num3 } atoms; the XTDB engine counts one per constituent, so .tdb or .utdb keeps it
eng__81f01b5f63 = the TDB reader rejects the converted text ({ $text1 }): the XTDB expressions use syntax outside the TDB subset
eng__14e2b92b1f = phase { $text1 } is an MQMQA (quadruplet) liquid, which the XTDB engine does not read; .utdb or .dat holds it
eng__2759c45470 = { $text1 } names an additional anion or a reciprocal pure quadruplet, which has no uTDB slot; .dat holds it
eng__aeb132b4fd = phase { $text1 }: ion charges { $num2 }, { $num3 } are not whole numbers, so the pair { $text4 } does not fix the ions' compositions
eng__64839cf597 = { $text1 } needs an expression longer than the { $int2 } characters the XTDB engine reads; .tdb or .dat holds it
eng__ad5827d853 = { $text1 }: only one binary mixing sublattice, or two mixing the same pair, can be sampled along a line
eng__c3989e6d3d = phase { $text1 } has ternary or quaternary mixing on a sublattice, which the writers do not carry yet
eng__8a5f7c4678 = vis3d: phase boundaries at { $num1 } K did not converge to { $num2 } in { $int3 } refinement passes (tie-line shift { $num4 })
eng__f3e8ca9a09 = { $text1 } is a two-state liquid parameter (GD), which TDB and ChemSage .dat cannot hold; .xtdb can
eng__169c8f5097 = phase { $text1 } is an MQMQA (quadruplet) liquid, which plain TDB cannot hold; .utdb or .dat can
eng__5d57f4afe6 = SUBI reciprocal term of two cations with Va and a neutral with more than one parameter
eng__c48454af6c = line { $int1 }: SUBI record { $text2 } ({ $text3 } with { $text4 }) does not hold the element amounts the other records give
eng__cbf18f31b9 = { $text1 } has { $int2 } temperature ranges; the XTDB engine reads 8 per function; .tdb or .dat holds it
eng__9acf90e80d = gem: no equilibrium found, a state lies { $num1 } J/mol below the best result after { $int2 } resumes
eng__02bc54d18b = cannot write XTDB: the source carries { $text1 }, so a converted file would silently drop it
eng__142c034494 = phase { $text1 } is an MQMQA SUBG liquid; the uTDB :Q phase is SUBQ, so only .dat holds it
eng__d3ebf2a37e = phase { $text1 }: pair { $text2 } does not match the compositions its ions take from the other pairs
eng__f2e6959bbf = the composition of species { $text1 } is longer than the { $int2 } characters the TDB reader keeps
eng__3329a79e52 = phase { $text1 }: the composition of ion { $text2 } is not known from its name or the pair records
eng__488063d6fb = { $text1 } carries nonzero ChemSage MQMX metadata, which has no uTDB slot; .dat keeps it
eng__7c6dee3801 = RKMP ternary with other than 1 or 3 parameters, or quaternary with more than 1
eng__ebce073ca1 = cannot write { $text1 }: the source carries { $text2 }, so a converted file would silently drop it
eng__3370dc2474 = line { $int1 }: SUBI neutral { $text2 } has a different energy under cation { $text3 } ({ $num4 } against { $num5 } J at { $num6 } K)
eng__7817b58b4e = { $text1 } has a fourth (anion ternary) exponent, which has no uTDB slot; .dat holds it
eng__7ad38e7724 = mixes two cations and two anions at once (reciprocal), which is not supported
eng__ede1b3ddf7 = has an additional constituent on an anion-mixing term, which is not supported
eng__23a16e17a8 = phase type { $text1 } is not supported (only SUBQ/SUBG/SUBL(M)/IDMX/RKMP(M)/QKTO/SUBI)
eng__0fc8c0e5ea = cannot write { $text1 }: phase { $text2 } is a SUBI ionic liquid, which the writers do not hold
eng__eac5b97e47 = phase { $text1 } has ternary or quaternary mixing, which the writers do not carry yet
eng__278597a53d = interaction parameter with a non-polynomial term is outside the v1 subset
eng__5e159e6473 = vis3d: temperature levels { $num1 } K apart; at most { $num2 } K is allowed (raise n_temps)
eng__df1e1bf093 = ternary with other than 1 or 3 parameters, or quaternary with more than 1
eng__f74cd91862 = SUBI term of three cations with a neutral, which the model does not allow
eng__15472ee55d = the composition of species { $text1 } is longer than the XTDB engine's { $int2 } characters
eng__e759bcb498 = a PARAMETER type that changes the Gibbs energy is outside the v1 subset
eng__ec2b685f65 = SUBI term of two cations with a neutral, which the model does not allow
eng__66fb0b8836 = an excess term names both an additional cation and an additional anion
eng__92ac37fdd2 = phase { $text1 }: the { $char2 } excess term between { $text3 } and { $text4 } { $text5 }, so its energy is not computed
eng__bad2d23cbe = a compound annotated with a value other than 1 (= COMPOUND PHASE = x)
eng__e2d34c354b = a reciprocal (R) term names a cation without an anion, or the reverse
eng__20688084d9 = vis3d: the liquid could not be equilibrated at x2 = { $num1 }, x3 = { $num2 }, T = { $num3 } K
eng__7b1e61b7bf = parameter { $text1 }({ $text2 },{ $text3 }) is longer than the { $int4 } characters a TDB descriptor holds
eng__16cf9291e7 = magnetic interaction of more than two constituents on a sublattice
eng__80abb1bee1 = R = { $num1 }, the gas-constant setting, overriding this database's own { $num2 } ({ $text3 })
eng__a5185f317d = constituent { $text1 } of { $text2 } counts { $num3 } atoms in the source but { $num4 } as a TDB species
eng__1733c6bae3 = the file states R = { $num1 }; a stated value cannot be declared otherwise
eng__58644ec5c9 = vis3d: { $text1 } has no finite Gibbs energy at the end of its line, T = { $num2 } K
eng__f2d64364d0 = stoichiometric phase { $text1 } has { $int2 } elements; the XTDB engine reads 1 to 8
eng__0e86bcd93c = TPfun { $text1 } uses { $text2 }, which TDB and ChemSage .dat cannot hold; .xtdb can
eng__8f31f099ab = uses an excess code other than Q, G or R, which is not supported
eng__578d74c0a0 = phase { $text1 } is a ChemSage { $text2 } phase, which the writers do not carry yet
eng__5bfe1fd769 = QKTO species in more than one group (the Toop form is not read)
eng__b3b84eafde = SUBI records give a constituent a negative amount of an element
eng__f93e5e75a8 = interaction on two sublattices at once is outside the v1 subset
eng__9780306885 = vis3d: phase { $int1 } is not a three-cation, single-anion MQMQA liquid
eng__cddd975641 = vis3d: compound { $text1 } has no cation or no finite Gibbs energy at { $num2 } K
eng__eed55f8686 = product of two non-constant functions is outside the v1 subset
eng__903482c4dc = interaction { $text1 } of { $text2 } is longer than the XTDB engine's { $int3 } characters
eng__7b2fc5438d = { $text1 } { $text2 } is longer than the { $int3 } characters a ChemSage name field holds
eng__cfd6af5ef0 = endmember { $text1 } of { $text2 } is longer than the XTDB engine's { $int3 } characters
eng__871a014a4e = { $text1 } uses { $text2 }, which TDB and ChemSage .dat cannot hold; .xtdb can
eng__a58b6bb689 = vis3d: liquid { $text1 } names an element the database does not list
eng__caf2ac2722 = phase { $text1 }: constituent { $text2 } is not an element or declared species
eng__376218f9d8 = SUBI second-sublattice constituent with a positive charge
eng__44363e8a2c = ion { $text1 } of { $text2 } with its charge added is longer than { $int3 } characters
eng__4846fa8a25 = power of a non-constant function is outside the v1 subset
eng__9f518d8dd7 = ionic two-sublattice liquid (:Y) is outside the v1 subset
eng__dae54c2add = LN of anything but T or a number is outside the v1 subset
eng__0125bd9aa4 = magnetic phase with no constant term in the excess basis
eng__1418a6834d = vis3d: the liquidus at x2 = { $num1 }, x3 = { $num2 } lies below t_lo = { $num3 } K
eng__164959a9bb = vis3d: the liquidus at x2 = { $num1 }, x3 = { $num2 } lies above t_hi = { $num3 } K
eng__1ceac0377e = the { $text1 } model of phase { $text2 }, which the engine does not evaluate
eng__244539719f = QKTO species with other than one equivalent per particle
eng__42e87d17ae = vis3d: CEF phase { $text1 } holds no cation at one end of its line
eng__50f961b43e = phase { $text1 }: the pair records give ion { $text2 } a negative amount of { $text3 }
eng__5ff371e4e0 = every sublattice must appear once in an excess parameter
eng__9ab526efeb = SUBI phase without Va whose cation is not a one-atom ion
eng__a56c6e62a0 = magnetic phase with an excess basis wider than six terms
eng__b3a3658578 = vis3d: phase boundaries at { $num1 } K stalled at tie-line shift { $num2 }
eng__c72290114c = piecewise interaction parameter is outside the v1 subset
eng__c2f07e88ff = gem: no phase combination reaches this bulk composition
eng__3d09d736b6 = non-zero pre-type floats on species line not supported
eng__b357c146d5 = SUBI excess term with no cation, or with cations alone
eng__d2544335fd = three-constituent interaction is outside the v1 subset
eng__113495b16e = SUBI phase with an implausible number of constituents
eng__468fb43180 = :Q phase must have two sublattices (cations : anions)
eng__5fe7977191 = element { $text1 } is not a one- or two-letter TDB element name
eng__7d03493d35 = reciprocal term with more than a pair on a sublattice
eng__f50b5ba1f2 = the { $text1 } attribute of a { $text2 }, { $text3 }..., is longer than { $int4 } characters
eng__207b948274 = vis3d: { $text1 } holds an element outside the liquid's system
eng__278cd8e327 = vis3d: lattice_n out of range or relative not 0 or 1
eng__8ee2cc8212 = RKMPM magnetic interaction of other than two species
eng__96d5042303 = :Q cation without a declared charge (SPECIES .../+n)
eng__aa7da4b220 = more than four constituents mixing on one sublattice
eng__be6c2b1fc2 = SUBI reciprocal term of two cations and two neutrals
eng__2c925d875f = vis3d: liquid { $text1 } needs three distinct cation elements
eng__2d93f151a6 = Not stated in the file; using { $num1 }, the convention for { $text2 }
eng__2fd5bae9be = more than { $int1 } parameters, the XTDB engine's table size
eng__3168477d4b = constituent { $text1 } of { $text2 } is named with charge { $num3 } but carries { $num4 }
eng__460d769d7d = power of a function is not finite (a zero divisor?)
eng__5c3eb98949 = the { $text1 } parameter { $text2 }, which the engine does not evaluate
eng__62bd10a72c = product of three functions is outside the v1 subset
eng__6bf74087e9 = :Q anion without a declared charge (SPECIES .../-n)
eng__a34fc3a193 = SUBI ternary term with other than 1 or 3 parameters
eng__a4243329df = order-disorder phase model is outside the v1 subset
eng__bb71fb82e9 = phase { $int1 } cannot be restricted to the elements present
eng__db2a30bceb = magnetic phase with a zero antiferromagnetic factor
eng__f7f801bcfb = vis3d: assemblage label { $text1 } is longer than { $int2 } characters
eng__0a309c2568 = a magnetic parameter of { $text1 } on an endmember with no G
eng__1ce046fa10 = only Gibbs-energy data options (1-6) are supported
eng__375207aa8f = vis3d: { $text1 } has no finite Gibbs energy at y = { $num2 }, T = { $num3 } K
eng__3edde884d9 = more than { $int1 } functions, the XTDB engine's table size
eng__b9db9e18e4 = cannot resolve the composition of constituent { $text1 } of { $text2 }
eng__c458cafcbe = SUBI excess term of other than 3 or 4 constituents
eng__daed736266 = a constituent array of { $text1 } is longer than { $int2 } characters
eng__184fe0ba59 = { $text1 }: its two mixing sublattices hold different pairs
eng__9cb76c8af8 = vis3d: no three-cation, single-anion MQMQA liquid
eng__c8b4c9aaca = SUBI excess term names a constituent out of range
eng__cecf13d341 = additional cation mixing constituent out of range
eng__0526057087 = RKMP interaction of other than 2, 3 or 4 species
eng__e02e5555c9 = phase { $text1 } has { $int2 } sublattices; the XTDB engine reads 8
eng__ea8337d5b6 = vis3d: liquid { $text1 } needs three cations and one anion
eng__ef3c1349b2 = magnetic parameters of the stoichiometric phase { $text1 }
eng__1c891edd75 = PARAMETER type { $text1 }, which Hephaestus does not read
eng__2fedce66f3 = more elements or phases than the XTDB engine's { $int1 }
eng__34d353e6a4 = endmember { $text1 } of { $text2 } reads back as { $num3 } instead of { $num4 } at { $num5 } K
eng__5d8e28e4bc = excess term mixing on more than two sublattices
eng__5ec9dd6799 = function times T-power is outside the v1 subset
eng__e49e57205c = more than 15 distinct magnetic type definitions
eng__eb6046af57 = constant molar-volume options are not supported
eng__f3567c1705 = parameter array does not match sublattice count
eng__4fbf1c1cf9 = species { $text1 } would need two different compositions
eng__b96e0d61e7 = gem: { $num1 } of the bulk left unassigned to any phase
eng__da051eb7c1 = QKTO term with a negative or implausible power
eng__864ef351f1 = the ChemSage magnetic record (Tc, moment) of { $text1 }
eng__d1712595d3 = RKMP interaction names a species out of range
eng__fee16c5874 = { $text1 } has excess code { $char2 }, which uTDB does not define
eng__00260a9b78 = reciprocal term with more than one parameter
eng__20f59f58be = vis3d: the liquidus needs at least one solid
eng__2ee8a9d94b = function { $text1 } is used but cannot be evaluated ({ $text2 })
eng__40d6c362af = SUBI record names a constituent out of range
eng__5b73f61b90 = more than 8 constituents on a sublattice of { $text1 }
eng__b26191c8cc = unsupported excess mixing type in SUBL phase
eng__da2730f5bf = MQ pair names a constituent not in the phase
eng__e8d002b92e = driving force: phase { $int1 } could not be evaluated
eng__0cf90e9d5c = TDB: function { $text1 } referenced but never defined
eng__62c6790d2b = line { $int1 }: SUBI phase { $text2 } has no record for { $text3 } with { $text4 }
eng__65c8cabdf2 = cannot resolve the composition of pair { $text1 } in { $text2 }
eng__b75217a10f = the third-generation Einstein function GEIN
eng__d31c85b550 = species with no atoms in an IDMX/RKMP phase
eng__f8588e9742 = names its own anion as the additional anion
eng__04ebc7b08d = excess parameter with no mixing sublattice
eng__34be5aae66 = SUBI excess term names a constituent twice
eng__415c155e8f = P-T molar-volume options are not supported
eng__cb609722a8 = division by a sum is outside the v1 subset
eng__d92f6c3cbd = SUBI phase with other than two sublattices
eng__edfca78b1d = { $text1 } (suspend the phase to compute without it)
eng__8ccfec5528 = vis3d: no hull facet covers a probe at { $num1 } K
eng__1449bd6ca8 = species { $text1 } is listed with two compositions
eng__1cfa2e9bd6 = constituent { $text1 } of { $text2 } is not a valid TDB name
eng__3f59a89d44 = vis3d: no hull facet covers x2 = { $num1 }, x3 = { $num2 }
eng__5020d7f352 = MQ pair statement needs cation and anion
eng__7815269b54 = SUBI phase with two records for one pair
eng__84c15f6db1 = temperature ranges inside the parameter { $text1 }
eng__8ba3f811e2 = vis3d: { $text1 } has no finite Gibbs energy at { $num2 } K
eng__8f247e2dbb = SUBI cation whose charge is not positive
eng__99299b7cb8 = MQZ names a constituent not in the phase
eng__9dfd16afeb = MQ parameter without a constituent array
eng__acb9ac3aa4 = MQX names a constituent not in the phase
eng__fd5c222eb2 = more than 8 temperature ranges in TPfun { $text1 }
eng__1670324a4f = power of a sum is outside the v1 subset
eng__27189f4132 = RKMPM magnetic interaction out of range
eng__2e3bbfc457 = vis3d: more than one MQMQA liquid named
eng__901a28fdc6 = the chemical-group override strings of { $text1 }
eng__9d92469af9 = expected a number, T, a function or '('
eng__b435f233ee = vis3d: composition outside the triangle
eng__0a4d16d6eb = QKTO term of other than 2 or 3 species
eng__19461c2b55 = { $text1 }R# in its expressions is the built-in { $num2 }
eng__4e6f0a1cdc = phase { $text1 } is missing from the TDB reading
eng__657125cf09 = cannot resolve the composition of { $text1 } in { $text2 }
eng__7fe4690cf7 = cannot read the expression of TPfun { $text1 }: { $text2 }
eng__aaa475c815 = :Q phase pair without an MQG parameter
eng__bf858bc4ed = SUBI phase with no records or too many
eng__c9d3c6ca5a = phase name { $text1 } cannot be an XTDB phase Id
eng__f2a96307dd = QKTO term names a species out of range
eng__0430ae35f8 = gem: chemical potential polish failed
eng__1d7909161d = fractional power of a negative number
eng__40d7ee249a = constituent is not a declared species
eng__5a03566c04 = PARAMETER without a constituent array
eng__86406989bc = element "{ $text1 }" cannot be a ChemSage token
eng__a0beecc1ef = excess constituent index out of range
eng__6c11666f39 = species uses an element not declared
eng__867869bb31 = inferred from constants in this file
eng__af75f27b99 = a { $text1 } attribute longer than { $int2 } characters
eng__0d2492b86d = MQX ternary cation not in the phase
eng__1fa784772d = { $text1 }(...) term is outside the v1 subset
eng__2c84ffcfa7 = SUBI excess term with no parameters
eng__48cc560ed5 = MQZ needs four coordination numbers
eng__514937974e = CONSTITUENT for an undeclared phase
eng__86f32a5f8b = RKMP interaction with no parameters
eng__8f3961d7b5 = empty sublattice in parameter array
eng__af4f0e4975 = phase name { $text1 } is not a valid TDB name
eng__b98c4dc569 = LN of a number that is not positive
eng__d58459b066 = vis3d: lower hull failed ({ $int1 } samples)
eng__f75ea8fdd5 = solution phase with no G parameters
eng__325594822d = gem: negative or non-finite amount
eng__421186ba6a = stoichiometric phase { $text1 } has no atoms
eng__8edd9bd837 = its TPfun R is not a single number
eng__9e52b9529a = too many intervals after expansion
eng__211290da10 = species with more than 8 elements
eng__6ffc930f51 = :Q phase with an empty sublattice
eng__b1c75ceac2 = constituent array in parameter Id
eng__cf1732b51c = declared by you for this database
eng__2a9319a0b1 = MQX needs four constituent names
eng__856ad464db = MQZ needs four constituent names
eng__bb5bb66643 = its FUNCTION R is not a constant
eng__ddbb0789b7 = cannot read the expression of { $text1 }: { $text2 }
eng__fb20358695 = not an XTDB file (<XTDB missing)
eng__fb5ee0bc15 = implausible solution-phase count
eng__42dee2f38a = missing lower temperature limit
eng__7869bc4a78 = sublattice with no constituents
eng__7dc05be602 = magnetic record in a SUBI phase
eng__d183747d74 = reciprocal magnetic interaction
eng__d306410983 = QKTO term names a species twice
eng__eb8b9750e1 = vis3d: { $text1 } is a second MQMQA phase
eng__ebba6a6752 = engine handles 3-cation systems
eng__3ee8d2b3e2 = SUBL phase with no sublattices
eng__5c9c01e83c = { $text1 } "{ $text2 }" cannot be a ChemSage token
eng__5da21b2ad1 = PHASE without sublattice count
eng__6210522dee = too many temperature intervals
eng__6b36aa000e = phase with an empty sublattice
eng__b81a0e3e11 = negative additional-term count
eng__c128fcfd5c = too many terms after expansion
eng__db25aca2fe = species with too many elements
eng__e16dcf4d14 = reference to an empty function
eng__0c7c894809 = too many interval breakpoints
eng__3e5850f06b = vis3d: lattice_n out of range
eng__6c6ebc3570 = { $text1 } at the end of the expression
eng__7be1879aab = unexpected text in expression
eng__822ebff008 = SUBI phase with two vacancies
eng__b33b1e8e56 = too many terms in one segment
eng__ca38c0391b = gem: linear program failed ({ $int1 })
eng__f4c5dee33b = exponent that is not a number
eng__2dca8b7a26 = unknown gas-constant choice { $int1 }
eng__3b8764e186 = the { $text1 } configuration of phase { $text2 }
eng__4dadbd2be7 = unsupported sublattice count
eng__638876184a = a parameter is defined twice
eng__70fc98744d = expression nested too deeply
eng__87b5de5468 = phase { $text1 }: too many sublattices
eng__0aa927fb3a = bad lower temperature limit
eng__42eee8cff9 = endmember with no intervals
eng__56bf54076d = unresolved nested reference
eng__6c50e95710 = gem: empty bulk composition
eng__744e2b863c = more than 8 sublattices in { $text1 }
eng__8f88bcf3d7 = bad upper temperature limit
eng__a5ba4e5961 = CONSTITUENT without a phase
eng__c405df33f2 = phase { $text1 } changed shape in TDB
eng__c462fe0c48 = circular function reference
eng__8246e09139 = PHASE without a model code
eng__998138bff3 = more than { $int1 } TPfun functions
eng__9be878e7cd = gem: more than 64 elements
eng__022fd0436e = bad species stoichiometry
eng__21a8c63e9f = implausible element count
eng__5e3f841a37 = bad pair/quadruplet count
eng__63835c68fc = its constants disagree ({ $text1 })
eng__6635ae0db6 = vis3d: more than { $int1 } samples
eng__c345e035e1 = vis3d: { $int1 } phases, room for { $int2 }
eng__c53b33d568 = an unparsed parameter Id { $text1 }
eng__d8c5fd14c6 = pressure must be positive
eng__dcfeb1fa0b = no cations in composition
eng__579511f39d = vis3d: invalid arguments
eng__f2b137e8ae = its constants disagree (
eng__7705b7c6f1 = FUNCTION without a name
eng__d515940b3a = negative RK order count
eng__07c28c62bc = not stated in the file
eng__6af60917e2 = unexpected end of file
eng__73d369db40 = ELEMENT without a name
eng__b9fc4dc91d = vis3d: no phase named { $text1 }
eng__d69c29b19f = too many MQ parameters
eng__177ac2188f = too many constituents
eng__26a2e622f1 = more than { $int1 } references
eng__513c33f710 = no NASA species found
eng__5153801bbb = vis3d: no output mesh
eng__727ec3a2a8 = no MQMQA liquid phase
eng__7fe877f0c3 = equilibrium failed ({ $int1 })
eng__8a8207ac03 = more than 512 species
eng__93c1148626 = bad excess-term count
eng__9f5771f695 = more than { $int1 } parameters
eng__fa8b636eef = phase in parameter Id
eng__486bdf1c6a = vis3d: out of memory
eng__aa5fd2db85 = PHASE without a name
eng__ae457355a5 = bad Gibbs-term count
eng__eec11b8a5b = MQ constants missing
eng__f53c764214 = too many sublattices
eng__14ff66169e = more than { $int1 } elements
eng__29c66083e9 = expected an integer
eng__324d9fae78 = power is not finite
eng__62be15bdc4 = bad sublattice size
eng__65fe22005b = too many parameters
eng__e76f5194ac = read from this file
eng__29fa238df1 = missing site ratio
eng__326ece6da3 = too many functions
eng__45465c540d = more than { $int1 } species
eng__6c0c7bbb2c = gem: bad arguments
eng__530d00397e = more than { $int1 } phases
eng__5ddfa0ce56 = expected a number
eng__bc957a8afa = too many elements
eng__3658877899 = division by zero
eng__75d30c9468 = too many species
eng__9cd9093381 = too many phases
eng__1ec9a0f4e7 = vis3d: no hull
eng__7fc5441f4d = name or number
eng__1105c0cc10 = function name
eng__613bb09ea4 = NASA gas data
eng__6bf5c220c0 = out of memory
eng__ff4d251a6d = null database
eng__1fed653b0e = species name
eng__9c70b91f17 = cannot open { $text1 }
eng__6e8c98cfcc = TDB line { $int1 }: { $text2 }
eng__7dc4b38c72 = .xtdb files
eng__873f6d3646 = .utdb files
eng__a75901e329 = seek failed
eng__dc45d00dd8 = tell failed
eng__4be904e104 = bad number
eng__8382ffd258 = .tdb files
eng__96899f2f35 = .dat files
eng__fdaac1877b = null input
eng__7d9ed55c56 = line { $int1 }: { $text2 }
eng__118fc46c3d = R = { $num1 }, { $text2 }

## Library catalogue (written by scripts/build_catalog_msgs.py from the catalogue files; change those, not this group)

cat__5af762ef65 = CaO-FeO-MgO-Al2O3-SiO2 at iron saturation: the blast-furnace and steelmaking slag family, with spinel, melilite and the aluminosilicates. Its liquid still splits in parts of the basic region.
cat__8ac4d04ecc = Fe-C, the basic steel system: liquid, ferrite, austenite, cementite and graphite, with magnetic ordering in ferrite and austenite.
cat__42de44ffd1 = The MgCl2-KCl-NaCl heat-transfer salt for concentrated solar power and molten-salt reactors, assembled from its three binaries.
cat__56f624c017 = Dry CaO-Al2O3-SiO2 melt with its calcium silicates, aluminates and aluminosilicates, the base of blast-furnace and ladle slags.
cat__b810edd267 = CaO-FeO-MgO-SiO2: the iron-bearing basic slag with olivine, pyroxenes, magnesiowustite and the calcium silicates.
cat__73f0970545 = NaCl-KCl: a minimum-type liquidus over the continuous (Na,K)Cl solid solution, with its low-temperature solvus.
cat__bca8affc1b = Gallium-based liquid metal for cooling and flexible electronics, and the base of the Ga-In-Sn-Sb assessment.
cat__216d9da606 = Ga-In-Sn liquid metal with antimony, for growing (Ga,In)Sb semiconductor crystals from low-melting melts.
cat__2448c94f45 = FeO-MgO-SiO2 melt with its solid phases, assessed from open literature with the MQMQA liquid.
cat__03d218f2a1 = Pure-compound data for metal chlorides, the building blocks of salt fluxes and electrolytes.
cat__0e02ff936a = NaCl-MgCl2 molten salt with its solids, a leg of the MgCl2-KCl-NaCl heat-transfer ternary.
cat__0d214ce463 = Iron-saturated FeO-Al2O3: oxide liquid, wustite, hercynite spinel, corundum and iron.
cat__18f63112ce = CaO-MgO: oxide liquid and the lime-periclase solid solution with its miscibility gap.
cat__19d8d8f11d = Nitrate salt used for heat transfer and thermal storage in concentrating solar power.
cat__56f0368393 = Fe-O: wustite, magnetite, hematite, the Fe2+/Fe3+ oxide liquid, iron and oxygen gas.
cat__b6e3e6a436 = LiCl-KCl molten salt, the electrolyte used in pyroprocessing and thermal batteries.
cat__cf31f2a19c = Al-Zn alloy under a NaCl-KCl-MgCl2 salt flux, alloy and salt in one unified .utdb.
cat__79dded5d7f = Sodium silicate melt, the base of soda-lime glass and a flux component in slags.
cat__327d1f3403 = Iron-saturated CaO-FeO: oxide liquid, the lime-wustite solid solution and iron.
cat__0d97751dd6 = KCl-MgCl2, the concentrated-solar storage binary, with the KMgCl3 double salt.
cat__13849563d2 = Pure-compound data for the high-melting oxides that line furnaces and ladles.
cat__5aea8173a9 = Pure-compound data for the silicates that crystallize from slags and magmas.
cat__96f7f99900 = Reference data for Na2O, K2O and Li2O, the fluxing oxides in glass and slag.
cat__c666b72249 = MgO-Al2O3: oxide liquid, periclase and spinel solid solutions, corundum.
cat__05d4e561c3 = Fluoride salt used as coolant and fuel carrier in molten-salt reactors.
cat__eaf05c0905 = { $num1 } of { $num2 } binary parameters with a source tag the file does not define
cat__2d24efdbc9 = Pure-compound data for metal sulfides, the building blocks of mattes.
cat__7ce78052fb = { $num1 } of { $num2 } binary parameters from papers that could not be checked
cat__ec281594f2 = Al-C with third-generation Einstein-model unaries, in .xtdb form.
cat__27f7293cd4 = Standard element reference data that every database is built on.
cat__0aa7b1c272 = Gas-phase reference data for vapor and atmosphere calculations.
cat__56fe78cfca = Al-Zn alloy with the LiCl-KCl molten salt in one unified .utdb.
cat__d0e89c5dc4 = Molten carbonate electrolyte for fuel cells and carbon capture.
cat__772173616c = Copper-oxygen, relevant to copper refining and oxide scales.
cat__2246fc4984 = Fe-C steel with an FeO-MgO-SiO2 slag in one unified .utdb.
cat__8a9f340809 = the assessment paper has no DOI record to check it against
cat__45df4ca628 = the assessment's DOI record disagrees with the citation
cat__5cce7d04fb = pycalphad cannot read this file, so it was not compared
cat__fa94bff0a9 = pycalphad reads this file differently (up to { $num1 } J/mol)
cat__1209bf70fa = { $num1 } of { $num2 } binary parameters from compiled databases
cat__0102306918 = { $num1 } of { $num2 } binary parameters from an unknown source
cat__4eeefd579a = { $num1 } of { $num2 } binary parameters from later adjustments
cat__054ab8ae95 = { $num1 } of { $num2 } binary parameters from unpublished work
cat__841239b563 = The Pb-Sn solder system in classic .xtdb form.
cat__47062998e2 = Al-Zn alloy phases in Thermo-Calc .tdb form.
cat__37c9b69a7c = the assessment is not a journal paper
cat__416cb7dbd5 = the assessment is unpublished work
cat__2070a25aa9 = Five-oxide iron-saturated slag
cat__94d16514fd = NaCl-KCl-MgCl2 salt database
cat__b0f0f06ee1 = CaO-Al2O3-SiO2 slag database
cat__6a5d75ca9c = Aluminium recycling demo
cat__6069beac66 = Al-C (third generation)
cat__85af23762d = NaNO3-KNO3 (solar salt)
cat__46367c66b5 = CaO-FeO-MgO-SiO2 slag
cat__b79cdb54e3 = Fe-O with ferric iron
cat__4acc67ee9b = no assessment named
cat__4c0640f1d8 = FeO-Al2O3 slag edge
cat__52f8161515 = Open steel database
cat__b716068b51 = MgO-Al2O3 slag edge
cat__cc9b76363f = Alloy and salt demo
cat__e475786a54 = Open alloy database
cat__9addcacb52 = Open slag database
cat__f9a0716c69 = Open salt database
cat__5bda4c0ee1 = Refractory oxides
cat__6f51d21b52 = CaO-MgO slag edge
cat__91d37e1692 = Silicate minerals
cat__a73fef8889 = CaO-FeO slag edge
cat__176c64c028 = Steelmaking demo
cat__2f1263686f = NaCl-MgCl2 salt
cat__bad0a9e98a = Pb-Sn (classic)
cat__07dd8e984c = Elements (SER)
cat__237de2ec98 = KCl-MgCl2 salt
cat__3f1ce27de0 = NaCl-KCl salt
cat__a46d011b3b = Alkali oxides
cat__dcd7b8ec75 = Gas species
cat__86876fcb92 = Chlorides
cat__f41fbe7b13 = Sulfides
