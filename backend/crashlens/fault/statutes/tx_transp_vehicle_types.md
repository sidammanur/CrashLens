# Texas statutes: provisions that differ by vehicle type (checked for vehicle types, 2026-12-10)

Verbatim text as rendered by the official Texas Legislature statutes site, https://statutes.capitol.texas.gov
(Docs/TN/htm/TN.545.htm and Docs/TN/htm/TN.544.htm), retrieved 2026-12-10.

## What was checked

Every statute a rule in `rules.yaml` encodes: § 544.007 (red light), § 545.051 (left of centre), § 545.060 (lane
change), § 545.062 (following distance), § 545.152 (left turn), § 545.153 (stop/yield sign), § 545.351 (unsafe speed),
and § 545.352 (the prima facie limits behind a posted limit).

Provisions that treat a vehicle differently by its type:

| Provision | Applies to | What it requires | Encoded? |
|---|---|---|---|
| § 545.062(b) | a truck or a motor vehicle drawing another vehicle, following another truck or vehicle drawing another vehicle, on a roadway outside a business or residential district | leave space, if conditions permit, so a passing vehicle can safely enter and occupy it | **No.** It governs space for passing traffic, not the following vehicle's duty to stop without colliding, and a two-vehicle reconstruction can't tell the district or whether "conditions permit". The rear-end rule is § 545.062(a), which applies to every operator the same way. |
| § 545.352(b)(4) | a school bus outside an urban district | prima facie limits of 60 / 50 mph | **No.** The type list has no school bus, and the speed rule uses the posted limit the user gives. |
| § 545.352(c) | a bus or other vehicle carrying passengers for hire, a highway post office vehicle, a light truck, a school activity bus | the same speed limits as a passenger car | Nothing to encode: no difference from a car. |

§ 544.007, § 545.051, § 545.060, § 545.152, § 545.153 and § 545.351 contain no provision that differs by vehicle type
(§ 544.007(h) extends the signal duties to streetcar operators, not a type in this list).

So no vehicle-type-specific rule is encoded. Vehicle types change the physics (size, braking: `vehicle_types.yaml`),
not the duties.

---

Sec. 545.062.  FOLLOWING DISTANCE.  (a)  An operator shall, if following another vehicle, maintain an assured clear distance between the two vehicles so that, considering the speed of the vehicles, traffic, and the conditions of the highway, the operator can safely stop without colliding with the preceding vehicle or veering into another vehicle, object, or person on or near the highway.

(b)  An operator of a truck or of a motor vehicle drawing another vehicle who is on a roadway outside a business or residential district and who is following another truck or motor vehicle drawing another vehicle shall, if conditions permit, leave sufficient space between the vehicles so that a vehicle passing the operator can safely enter and occupy the space.  This subsection does not prohibit a truck or a motor vehicle drawing another vehicle from passing another vehicle.

(c)  An operator on a roadway outside a business or residential district driving in a caravan of other vehicles or a motorcade shall allow sufficient space between the operator and the vehicle preceding the operator so that another vehicle can safely enter and occupy the space.  This subsection does not apply to a funeral procession.

(d)  An operator of a vehicle equipped with a connected braking system that is following another vehicle equipped with that system may be assisted by the system to maintain an assured clear distance or sufficient space as required by this section.  In this subsection, "connected braking system" means a system by which the braking of one vehicle is electronically coordinated with the braking system of a following vehicle.




Acts 1995, 74th Leg., ch. 165, Sec. 1, eff. Sept. 1, 1995.

Amended by: 

Acts 2017, 85th Leg., R.S., Ch. 19 (H.B. 1791), Sec. 1, eff. May 18, 2017.

---

Sec. 545.352.  PRIMA FACIE SPEED LIMITS.  (a)  A speed in excess of the limits established by Subsection (b) or under another provision of this subchapter is prima facie evidence that the speed is not reasonable and prudent and that the speed is unlawful.

(b)  Unless a special hazard exists that requires a slower speed for compliance with Section 545.351(b), the following speeds are lawful:

(1)  30 miles per hour in an urban district on a street other than an alley and 15 miles per hour in an alley;

(2)  except as provided by Subdivision (4), 70 miles per hour on a highway numbered by this state or the United States outside an urban district, including a farm-to-market or ranch-to-market road;

(3)  except as provided by Subdivision (4), 60 miles per hour on a highway that is outside an urban district and not a highway numbered by this state or the United States;

(4)   outside an urban district:

(A)  60 miles per hour if the vehicle is a school bus that has passed a commercial motor vehicle inspection under Section 548.201 and is on a highway numbered by the United States or this state, including a farm-to-market road; or

(B)  50 miles per hour if the vehicle is a school bus that:

(i)  has not passed a commercial motor vehicle inspection under Section 548.201; or

(ii)  is traveling on a highway not numbered by the United States or this state;

(5)  on a beach, 15 miles per hour; or

(6)  on a county road adjacent to a public beach, 15 miles per hour, if declared by the commissioners court of the county.

(c)  The speed limits for a bus or other vehicle engaged in the business of transporting passengers for compensation or hire, for a commercial vehicle used as a highway post office vehicle for highway post office service in the transportation of United States mail, for a light truck, and for a school activity bus are the same as required for a passenger car at the same time and location.

(d)  In this section:

(1)  "Interstate highway" means a segment of the national system of interstate and defense highways that is:

(A)  located in this state;

(B)  officially designated by the Texas Transportation Commission;  and

(C)  approved under Title 23, United States Code.

(2)  "Light truck" means a truck with a manufacturer's rated carrying capacity of not more than 2,000 pounds, including a pick-up truck, panel delivery truck, and carry-all truck.

(3)  "Urban district" means the territory adjacent to and including a highway, if the territory is improved with structures that are used for business, industry, or dwelling houses and are located at intervals of less than 100 feet for a distance of at least one-quarter mile on either side of the highway.

(e)  An entity that establishes or alters a speed limit under this subchapter shall establish the same speed limit for daytime and nighttime.




Acts 1995, 74th Leg., ch. 165, Sec. 1, eff. Sept. 1, 1995.  Amended by Acts 1997, 75th Leg., ch. 165, Sec. 30.110(a), eff. Sept. 1, 1997;  Acts 1997, 75th Leg., ch. 1020, Sec. 2, eff. Sept. 1, 1997;  Acts 1999, 76th Leg., ch. 663, Sec. 2, eff. June 18, 1999;  Acts 1999, 76th Leg., ch. 739, Sec. 1, eff. Sept. 1, 1999;  Acts 1999, 76th Leg., ch. 1346, Sec. 1, eff. Sept. 1, 1999.

Amended by: 

Acts 2011, 82nd Leg., R.S., Ch. 265 (H.B. 1353), Sec. 1, eff. September 1, 2011.

Acts 2011, 82nd Leg., R.S., Ch. 265 (H.B. 1353), Sec. 2, eff. September 1, 2011.
