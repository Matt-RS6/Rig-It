// Written by rigit/tools/build_homes.py: the kinds of places you can buy, in their own frame: +x to the road, the front wall at x = 0. All zero: it has none.

const int HK_COTTAGE = 0, HK_HOUSE = 1, HK_GARAGE = 2, HK_WAREHOUSE = 3, HK_ANNEX = 4;
const array<string> HK_ID = {"cottage", "house", "garage", "warehouse", "annex"}, HK_NAME = {"Cottage", "House", "Garage", "Warehouse", "Warehouse behind the garage"};
const array<int> HK_PRICE = {8500, 19500, 2800, 48000, 60000}, HK_ROLLS = {1, 1, 1, 2, 1}, HK_PANELS = {5, 5, 5, 8, 8}, HK_SIDE = {0, 0, 0, 0, 1};
const array<float> HK_ROLLW = {3.10f, 5.40f, 3.40f, 4.60f, 4.60f}, HK_ROLLH = {2.55f, 2.55f, 2.65f, 4.60f, 4.30f};
const array<vector3> HK_DOOR = {vector3(0.10f, 0, -0.90f), vector3(0.10f, 0, -0.90f), vector3(0, 0, 0), vector3(0, 0, 0), vector3(0, 0, 0)};
const array<vector3> HK_SIGN = {vector3(4.60f, 0, -2.60f), vector3(4.60f, 0, -2.60f), vector3(3.20f, 0, 3.30f), vector3(3.20f, 0, 8.50f), vector3(-8.70f, 0, -6.12f)};
const array<vector3> HK_BED = {vector3(-7.25f, 0, -4.25f), vector3(-7.25f, 0, -7.25f), vector3(0, 0, 0), vector3(0, 0, 0), vector3(0, 0, 0)};
const array<vector3> HK_BEDHEAD = {vector3(-8.05f, 0, -5.45f), vector3(-8.05f, 0, -8.45f), vector3(0, 0, 0), vector3(0, 0, 0), vector3(0, 0, 0)};
const array<vector3> HK_WARD = {vector3(-5.95f, 0, -3.55f), vector3(-5.95f, 0, -3.55f), vector3(0, 0, 0), vector3(0, 0, 0), vector3(0, 0, 0)};
const array<vector3> HK_WARDLOOK = {vector3(-5.95f, 0, -2.40f), vector3(-5.95f, 0, -2.40f), vector3(0, 0, 0), vector3(0, 0, 0), vector3(0, 0, 0)};
const array<vector3> HK_STORE = {vector3(-7.05f, 0, 3.32f), vector3(-7.05f, 0, 3.32f), vector3(-7.85f, 0, 2.40f), vector3(-24.65f, 0, 2.75f), vector3(-29.65f, 0, 2.75f)};
const array<vector3> HK_LIGHT = {vector3(-0.35f, 0, 0.36f), vector3(-0.35f, 0, 0.36f), vector3(-0.35f, 0, -2.39f), vector3(-0.35f, 0, -7.59f), vector3(-9.66f, 0, -8.34f)};
const array<vector3> HK_ROLL1 = {vector3(0.08f, 0, 4.85f), vector3(0.08f, 0, 6.10f), vector3(0.08f, 0, 0.00f), vector3(0.08f, 0, -4.60f), vector3(-19.00f, 0, 9.08f)}, HK_ROLL2 = {vector3(0.08f, 0, 4.85f), vector3(0.08f, 0, 6.10f), vector3(0.08f, 0, 0.00f), vector3(0.08f, 0, 4.60f), vector3(-19.00f, 0, 9.08f)};
const array<float> HK_X0 = {-8.60f, -8.60f, -9.40f, -26.20f, -31.20f}, HK_X1 = {0.20f, 0.20f, 0.20f, 0.20f, -9.10f}, HK_Z0 = {-6.80f, -9.80f, -3.90f, -10.20f, -9.20f}, HK_Z1 = {7.30f, 9.80f, 3.90f, 10.20f, 9.20f};
