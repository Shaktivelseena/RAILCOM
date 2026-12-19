from datetime import date, timedelta

from .extensions import db
from .models import Complaint, Contract, Parcel, Revenue, Staff, Vendor


def seed_demo():
    if Vendor.query.count():
        return
    t = date.today()
    vendors = [Vendor(name="Annapurna Catering Services", category="Catering", contact_person="R. Sharma", phone="9800000001", status="Active"),
               Vendor(name="Metro Parking Solutions", category="Parking", contact_person="S. Iyer", phone="9800000002", status="Active"),
               Vendor(name="BrightAds Media", category="Advertising", contact_person="K. Nair", phone="9800000003", status="Active")]
    db.session.add_all(vendors)
    db.session.flush()
    db.session.add_all([
        Contract(vendor_id=vendors[0].id, contract_no="CON-D0001", title="Platform catering licence", station="Central", start_date=t - timedelta(days=300), end_date=t + timedelta(days=20), annual_value=1250000),
        Contract(vendor_id=vendors[1].id, contract_no="CON-D0002", title="Station parking contract", station="Junction", start_date=t - timedelta(days=100), end_date=t + timedelta(days=265), annual_value=840000),
        Contract(vendor_id=vendors[2].id, contract_no="CON-D0003", title="Hoarding advertising rights", station="Central", start_date=t - timedelta(days=30), end_date=t + timedelta(days=335), annual_value=620000),
    ])
    for i, (n, cat, st) in enumerate([("Anil Kumar", "Cleanliness", "Open"), ("Meera Das", "Delay", "In Progress"),
                                      ("Rohit Verma", "Catering", "Resolved")], 1):
        db.session.add(Complaint(ref_no=f"CMP-D{i:04d}", passenger_name=n, category=cat, status=st, priority="Medium",
                                 train_no="12627", description="Sample complaint for demonstration."))
    for i, (s, r, st) in enumerate([("Ravi Traders", "Mehta Stores", "In Transit"), ("Lakshmi", "Suresh", "Booked")], 1):
        db.session.add(Parcel(booking_no=f"PRC-D{i:04d}", sender=s, receiver=r, origin="Bengaluru", destination="Chennai",
                              weight_kg=25 * i, rate_per_kg=12, charges=300 * i, status=st, booked_on=t))
    for m in range(6):
        d = (t.replace(day=1) - timedelta(days=30 * m))
        for src, amt in (("Parcel Booking", 90000 - m * 4000), ("Catering Licence", 104000), ("Parking", 70000), ("Advertising", 51000)):
            db.session.add(Revenue(entry_date=d, source=src, station="Central", amount=amt, mode="Bank Transfer"))
    db.session.add_all([Staff(emp_no="C1001", name="Priya Menon", designation="Commercial Inspector", department="Commercial", status="Active", joining_date=date(2015, 6, 1)),
                        Staff(emp_no="C1002", name="Arjun Rao", designation="Parcel Supervisor", department="Parcel Office", status="Active", joining_date=date(2018, 2, 12))])
    db.session.commit()
