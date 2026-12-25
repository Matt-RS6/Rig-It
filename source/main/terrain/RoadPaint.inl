// Rig It: where each kind of road lies on rigit_road.dds. Written by rigit/tools/world/road_sheet.py
static const float ROAD_LONG = 12.0f;
static const float ROAD_PAINT[][2] = {
    { 0.003052f, 0.089722f }, // street
    { 0.095825f, 0.180298f }, // state
    { 0.186401f, 0.270874f }, // state solid
    { 0.276978f, 0.421753f }, // arterial
    { 0.427856f, 0.516724f }, // interstate
    { 0.522827f, 0.611694f }, // interstate exit
    { 0.617798f, 0.680054f }, // ramp
    { 0.686157f, 0.748413f }, // lane
    { 0.754517f, 0.821167f }, // dirt
};
static const float ROAD_S1[2] = { 0.827271f, 0.836792f };
static const float ROAD_S2[2] = { 0.842896f, 0.852417f };
static const float ROAD_S3[2] = { 0.858521f, 0.868042f };
static const float ROAD_S4[2] = { 0.874146f, 0.883667f };
static const float ROAD_CONCRETE[2] = { 0.889771f, 0.938354f };
static const float ROAD_BLOCKS[2] = { 0.944458f, 0.993042f };
