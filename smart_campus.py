import heapq
import json
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from collections import deque
from typing import Dict, List

# ---------------- DATA MODELS ----------------

@dataclass
class User:
    user_id: str
    role: str
    priority: int   # Faculty = 0, Student = 1

@dataclass
class Resource:
    resource_id: str
    name: str
    capacity: int | None = None

@dataclass
class Booking:
    booking_id: str
    user_id: str
    resource_id: str
    start: datetime
    end: datetime

@dataclass
class Request:
    user_id: str
    resource_id: str
    start: datetime
    end: datetime
    request_time: datetime


# ---------------- CORE SYSTEM ----------------

class SmartCampusScheduler:

    def __init__(self):
        self.users: Dict[str, User] = {}
        self.resources: Dict[str, Resource] = {}
        self.bookings: Dict[str, List[Booking]] = {}
        self.request_heap = []
        self.waiting = deque()

    # -------- USER MANAGEMENT --------
    def add_user(self, user_id: str, role: str):
        if user_id in self.users:
            raise ValueError("User already exists")

        priority = 0 if role.lower() == "faculty" else 1
        self.users[user_id] = User(user_id, role, priority)

    # -------- RESOURCE MANAGEMENT --------
    def add_resource(self, resource_id: str, name: str, capacity=None):
        if resource_id in self.resources:
            raise ValueError("Resource already exists")

        self.resources[resource_id] = Resource(resource_id, name, capacity)
        self.bookings[resource_id] = []

    # -------- BOOKING REQUEST --------
    def request_booking(self, user_id, resource_id, start, end):
        if user_id not in self.users:
            raise ValueError("Invalid user")
        if resource_id not in self.resources:
            raise ValueError("Invalid resource")
        if start >= end:
            raise ValueError("Invalid time window")

        req = Request(
            user_id=user_id,
            resource_id=resource_id,
            start=start,
            end=end,
            request_time=datetime.now()
        )

        heapq.heappush(
            self.request_heap,
            (
                self.users[user_id].priority,
                req.request_time,
                req.user_id,
                req.resource_id,
                req
            )
        )

        self._attempt_allocation()

    # -------- GREEDY ALLOCATION --------
    def _attempt_allocation(self):
        while self.request_heap:
            _, _, _, _, req = heapq.heappop(self.request_heap)

            if self._is_available(req):
                self.bookings[req.resource_id].append(
                    Booking(
                        booking_id=str(uuid.uuid4()),
                        user_id=req.user_id,
                        resource_id=req.resource_id,
                        start=req.start,
                        end=req.end
                    )
                )
                print("✅ Booking confirmed")
            else:
                self.waiting.append(req)
                print("⏳ Added to waiting list")

    # -------- AVAILABILITY CHECK --------
    def _is_available(self, req: Request):
        for b in self.bookings[req.resource_id]:
            if not (req.end <= b.start or req.start >= b.end):
                return False
        return True

    # -------- CANCELLATION --------
    def cancel_booking(self, booking_id):
        for resource_id, blist in self.bookings.items():
            for b in blist:
                if b.booking_id == booking_id:
                    blist.remove(b)
                    print("❌ Booking cancelled")
                    self._promote_waiting()
                    return True
        return False

    # -------- WAITING PROMOTION (PRIORITY AWARE) --------
    def _promote_waiting(self):
        temp_heap = []

        while self.waiting:
            req = self.waiting.popleft()
            heapq.heappush(
                temp_heap,
                (
                    self.users[req.user_id].priority,
                    req.request_time,
                    req.user_id,
                    req.resource_id,
                    req
                )
            )

        while temp_heap:
            _, _, _, _, req = heapq.heappop(temp_heap)
            if self._is_available(req):
                self.bookings[req.resource_id].append(
                    Booking(
                        booking_id=str(uuid.uuid4()),
                        user_id=req.user_id,
                        resource_id=req.resource_id,
                        start=req.start,
                        end=req.end
                    )
                )
                print("📌 Waiting request allocated")
            else:
                self.waiting.append(req)

    # -------- REPORTING --------
    def list_allocations(self):
        for r, blist in self.bookings.items():
            print(f"\nResource {r}")
            for b in sorted(blist, key=lambda x: x.start):
                print(b)

    def list_waiting(self):
        print("\nWaiting List:")
        for i, r in enumerate(self.waiting, 1):
            print(i, r)

    # -------- JSON PERSISTENCE --------
    def save(self, filename):
        with open(filename, "w") as f:
            json.dump({
                "users": {k: asdict(v) for k, v in self.users.items()},
                "resources": {k: asdict(v) for k, v in self.resources.items()},
                "bookings": {
                    r: [
                        {
                            **asdict(b),
                            "start": b.start.isoformat(),
                            "end": b.end.isoformat()
                        }
                        for b in blist
                    ]
                    for r, blist in self.bookings.items()
                }
            }, f, indent=2)

    def load(self, filename):
        with open(filename) as f:
            data = json.load(f)

        self.users = {k: User(**v) for k, v in data["users"].items()}
        self.resources = {k: Resource(**v) for k, v in data["resources"].items()}

        self.bookings = {}
        for r, blist in data["bookings"].items():
            self.bookings[r] = [
                Booking(
                    b["booking_id"],
                    b["user_id"],
                    b["resource_id"],
                    datetime.fromisoformat(b["start"]),
                    datetime.fromisoformat(b["end"])
                )
                for b in blist
            ]


# ---------------- CLI ----------------

def parse_time(msg):
    return datetime.fromisoformat(input(msg))

def main():
    system = SmartCampusScheduler()

    while True:
        print("\n===== Smart Campus Resource Allocation =====")
        print("1. Add User")
        print("2. Add Resource")
        print("3. Request Booking")
        print("4. Cancel Booking")
        print("5. List Allocations")
        print("6. List Waiting")
        print("7. Save to JSON")
        print("8. Load from JSON")
        print("9. Exit")

        ch = input("Choice: ")

        try:
            if ch == "1":
                system.add_user(input("User ID: "), input("Role (Faculty/Student): "))
            elif ch == "2":
                system.add_resource(input("Resource ID: "), input("Name: "))
            elif ch == "3":
                system.request_booking(
                    input("User ID: "),
                    input("Resource ID: "),
                    parse_time("Start (YYYY-MM-DDTHH:MM): "),
                    parse_time("End   (YYYY-MM-DDTHH:MM): ")
                )
            elif ch == "4":
                print("Cancelled" if system.cancel_booking(input("Booking ID: ")) else "Not found")
            elif ch == "5":
                system.list_allocations()
            elif ch == "6":
                system.list_waiting()
            elif ch == "7":
                system.save(input("Filename: "))
            elif ch == "8":
                system.load(input("Filename: "))
            elif ch == "9":
                break
            else:
                print("Invalid choice")

        except Exception as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
