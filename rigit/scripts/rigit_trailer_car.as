// Rig It: a vehicle on the car hauler: ramps, driving up, tying it down. Hangs in rigit_trailers.as. Included by rigit_list_home.as.

class HaulCar : HaulPart
{
}

// Stubs, until the car hauler is here: the number of the vehicle that stands on it, 0 if none; the trailer a vehicle stands on
int haulCarrying(Haul@ h) { return 0; }
Haul@ carOnHaul(int key) { return null; }
