# 0.6: vehicle expansion, part 1

Matt's plan of Dec 29, sorted into the order it gets built. **F** = already on the friend's Claude's list (tasks 5, 12), everything else is Matt's Claude.
Every stage ends playable: green Windows build, scripts compiled on AngelScript 2.35.1, old saves load. Into `main` only on Matt's word.

## Decided
- Everything that is wanted stands here, there is no second document
- Engine codes are per make: Solide has its own (62PS), Morizaki writes 224P = 2.2 l, 4 cylinders, petrol
- Target: two days from Dec 29, 7 pm Central. A stage that isn't ready doesn't hold up the ones behind it
- The car is the **Morizaki Kumo** (the name is settled): sedan, coupe, wagon, ute, and two better equipped versions. The body belongs to the car like a VIN: no body swaps, you have to find the one you want
- About 50 parts come off, plus steering rack and two tie rod ends. Whatever comes off or can be changed on the Kumo works on the U1500 too
- Everything modelled by us, clean low poly, no gaps. No real makes. Matt (a Lexus tech) corrects the repair steps before they are built
- Nobody behind a parts counter

## Stage 0: bugs (0.5.5)
- Lift kits and everything else under the truck work on jack stands
- Redfield garage: the lift goes wild in co-op; the door sound keeps running after buying it
- Traffic stops for no reason (also issue #7)
- Trucks of two players collide; sleeping is shared; other players on the big map; the other one's radio is heard for miles
- Lift kits: too stiff, the truck tips over in ordinary turns (springs get 1+1.6*lift stiffer in `build_truck.py`, no sway bars in the physics)
- 2-post lift: working on a truck turns it bit by bit until it falls off the pads
- Co-op: everybody can buy buildings and whatever else the host can, one owner per building (was task 11 on the board)
- Police: calmer, 1 minute to get away (`HIDE_FOR` in `rigit_police.as` is 300 s)

## Stage 1: the body and the first interior (pictures first)
- Sedan body, cloth interior with moving steering wheel, pedals, gauges. Pictures to Matt before it goes into the game
- Then coupe, wagon, ute, the two better fronts; leather and wood interior; front bench with column shift

## Stage 2: it drives
- Front-wheel drive, struts, rack and tie rods that move with the wheel, 4-speed automatic and 5-speed manual
- Engines: 224P 2.2 I4, 256P 2.5 V6, 306P 3.0 V6, 214D 2.1 I4 diesel, all DOHC, each with a sound of its own
- More than one kind of vehicle in saves, shops, trade, co-op, traffic: the part everything else hangs on

## Stage 3: wrenching
- Cradle stand, the whole subframe drop in the right order
- Both vehicles: rack, steering shaft, tie rod ends; belts and pulleys that turn (drawn only with the hood open); screw-on oil filters; air filters that clog; camshafts, headers, intakes
- Fuel injection: manifold, rail, intake, ECU, all needed to run. ECU tunes itself; adjustable one with redline and two-step
- Diesel injection pumps and turbos, superchargers for petrol
- AWD for the Kumo (coupler, rear differential), 4WD for the U1500 (transfer case, front differential)
- Suspension: standard, comfort, sport, coilovers, towing springs, camber
- Repair manuals written from the same table that decides what blocks what

## Stage 4: looks
- Bumpers, skirts, wings, wheels by category, headlights, chrome; roof racks and boxes, camper shell for the ute (F: the U1500's)
- Interiors of both: seats, headliner, trim, nav, gauges, stickers, CB with antenna and PA

## Stage 5: co-op
- Four players (`GUESTS` in `Coop.cpp`), seen from up to half a mile, a newcomer picks where to start
- Voice by distance, CB and PA through the same path. Needs real microphones to test
- F: Xbox and Steam controller with the right buttons in the prompts

## Stage 6: places and tools
- A showroom for each make, new cars, used car lots with pushy salesmen, auctions all day
- Warehouses with several lifts and storage, body shop for real damage, portable engine hoist
- Generator, wire tool, spotlights, portable computer

## Stage 7: a town that lives
- Parked cars along streets and at businesses, more frames per second in downtown Ashburn (parked cars cost frames, so both together)
- People with homes and errands who get in, start up and drive off; answering people who talk to you

## Stage 8: test and release
- All old saves, frame rate, two- and four-game co-op runs, then Matt and friends play a test build, then 0.6

## Where it stands (Dec 30, morning)
- Done: stages 0 to 4, own lifts, hoist, generator, lights, laptop, body puller, showrooms, used lots, auctions, parked cars, errands, talking, manuals, voice, four players
- Done as well: controller, truck gear (tasks 5 and 12, taken over on Matt's word), two lifts in every warehouse
- Done since: controller, truck gear, cars that come home and park, wipers on the Kumo
- Open: tests with a real controller, real microphones and more than two players
- 0.5.5 comes out as part of 0.6
