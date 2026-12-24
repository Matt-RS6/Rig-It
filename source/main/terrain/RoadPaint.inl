// Rig It: where each kind of road lies on rigit_road.dds. Written by rigit/tools/world/road_sheet.py
static const float ROAD_LONG = 12.0f;
static const float ROAD_PAINT[][2] = {
    { 0.003052f, 0.098022f }, // street
    { 0.104126f, 0.196655f }, // state
    { 0.202759f, 0.295288f }, // state solid
    { 0.301392f, 0.459839f }, // arterial
    { 0.465942f, 0.563354f }, // interstate
    { 0.569458f, 0.666870f }, // interstate exit
    { 0.672974f, 0.741089f }, // ramp
    { 0.747192f, 0.815308f }, // lane
};
static const float ROAD_S1[2] = { 0.821411f, 0.830933f };
static const float ROAD_S2[2] = { 0.837036f, 0.846558f };
static const float ROAD_S3[2] = { 0.852661f, 0.862183f };
static const float ROAD_S4[2] = { 0.868286f, 0.877808f };
static const float ROAD_CONCRETE[2] = { 0.883911f, 0.932495f };
static const float ROAD_BLOCKS[2] = { 0.938599f, 0.987183f };
