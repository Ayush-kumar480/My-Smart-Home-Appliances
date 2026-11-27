# SmartHome - Home Appliance Energy Scheduler
# CA2 Project - Programming Using Python

import json

FILE_NAME = "appliances.json"

# Sample tariff in rupees per unit (1 unit = 1 kWh)
NORMAL_RATE = 6.0
PEAK_RATE = 9.0

# Peak hours are 6 PM to 10 PM (18, 19, 20, 21)
PEAK_HOURS = [18, 19, 20, 21]

DAYS = 30

# Sample data used when the file does not exist
SAMPLE_DATA = [
    {"name": "Refrigerator", "watts": 150, "start": 0, "hours": 24,
     "flexible": False},
    {"name": "Washing Machine", "watts": 500, "start": 19, "hours": 1,
     "flexible": True},
    {"name": "Water Heater", "watts": 2000, "start": 18, "hours": 2,
     "flexible": True},
    {"name": "Television", "watts": 100, "start": 19, "hours": 4,
     "flexible": False},
    {"name": "Air Conditioner", "watts": 1500, "start": 20, "hours": 6,
     "flexible": True},
]


def is_valid(item):
    # check that one record from the file has correct values
    try:
        return (isinstance(item["name"], str)
                and type(item["watts"]) is int and item["watts"] > 0
                and type(item["start"]) is int and 0 <= item["start"] <= 23
                and type(item["hours"]) is int and 1 <= item["hours"] <= 24
                and type(item["flexible"]) is bool)
    except (KeyError, TypeError):
        return False


def load_appliances():
    # read appliances from the file; returns None if the file is damaged
    try:
        with open(FILE_NAME, "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = [item.copy() for item in SAMPLE_DATA]
        save_appliances(data)
        return data
    except (OSError, ValueError):
        return None
    if not isinstance(data, list) or not all(is_valid(i) for i in data):
        return None
    return data


def save_appliances(appliances):
    # write all appliances to the file
    try:
        with open(FILE_NAME, "w") as f:
            json.dump(appliances, f, indent=2)
        return True
    except OSError:
        print("Error: could not save the data.")
        return False


def ask_text(message):
    # keep asking until the user types something
    while True:
        text = input(message).strip()
        if text != "":
            return text
        print("This cannot be empty.")


def ask_number(message, low, high):
    # keep asking until a whole number between low and high is typed
    while True:
        try:
            number = int(input(message))
            if low <= number <= high:
                return number
            print(f"Enter a number between {low} and {high}.")
        except ValueError:
            print("Please enter a whole number.")


def ask_yes_no(message):
    # returns True for y and False for n
    while True:
        answer = input(message).strip().lower()
        if answer in ["y", "n"]:
            return answer == "y"
        print("Please enter y or n.")


def count_peak_hours(start, hours):
    # count how many running hours fall in peak time
    count = 0
    for h in range(start, start + hours):
        if h % 24 in PEAK_HOURS:   # % 24 handles running past midnight
            count += 1
    return count


def daily_units(watts, hours):
    return watts * hours / 1000


def daily_cost(watts, start, hours):
    peak = count_peak_hours(start, hours)
    normal = hours - peak
    return watts / 1000 * (peak * PEAK_RATE + normal * NORMAL_RATE)


def best_start(item):
    # find the cheapest start hour; if equal, pick the nearest to current
    current = item["start"]

    def score(start):
        gap = abs(start - current)
        distance = min(gap, 24 - gap)
        return (daily_cost(item["watts"], start, item["hours"]), distance)

    cheapest = min(range(24), key=score)
    # do not change the time if there is no saving
    if score(cheapest)[0] < score(current)[0]:
        return cheapest
    return current


def view_appliances(appliances):
    if len(appliances) == 0:
        print("No appliances added yet.")
        return
    print("\n--- All Appliances ---")
    for i, a in enumerate(appliances, 1):
        shift = "Yes" if a["flexible"] else "No"
        print(f"{i}. {a['name']} | {a['watts']} W | "
              f"Start: {a['start']:02d}:00 | {a['hours']} hr/day | "
              f"Flexible: {shift}")


def add_appliance(appliances):
    name = ask_text("Enter appliance name: ").title()
    for a in appliances:
        if a["name"].lower() == name.lower():
            print("This appliance already exists.")
            return
    watts = ask_number("Enter power rating in watts (1-10000): ", 1, 10000)
    start = ask_number("Enter start hour (0-23): ", 0, 23)
    hours = ask_number("Enter hours used per day (1-24): ", 1, 24)
    flexible = ask_yes_no("Can its timing be changed? (y/n): ")
    appliances.append({"name": name, "watts": watts, "start": start,
                       "hours": hours, "flexible": flexible})
    if save_appliances(appliances):
        print("Appliance added and saved.")


def show_estimate(appliances):
    if len(appliances) == 0:
        print("No appliances to calculate.")
        return
    print("\n--- Monthly Energy and Cost (30 days) ---")
    total_units = 0
    total_cost = 0
    for a in appliances:
        units = daily_units(a["watts"], a["hours"]) * DAYS
        cost = daily_cost(a["watts"], a["start"], a["hours"]) * DAYS
        total_units += units
        total_cost += cost
        print(f"{a['name']} : {units:.2f} units | Rs. {cost:.2f}")
    print(f"Total : {total_units:.2f} units | Rs. {total_cost:.2f}")
    highest = max(appliances,
                  key=lambda a: daily_units(a["watts"], a["hours"]))
    print("Highest energy user:", highest["name"])


def suggest_schedule(appliances):
    if len(appliances) == 0:
        print("No appliances to schedule.")
        return
    print("\n--- Schedule Suggestions (Peak: 18:00 to 22:00) ---")
    found = False
    for a in appliances:
        if count_peak_hours(a["start"], a["hours"]) == 0:
            continue
        found = True
        new = best_start(a)
        if not a["flexible"]:
            print(f"{a['name']} : timing is fixed, reduce peak use "
                  "if possible.")
        elif new == a["start"]:
            print(f"{a['name']} : no cheaper start time available.")
        else:
            old_cost = daily_cost(a["watts"], a["start"], a["hours"])
            new_cost = daily_cost(a["watts"], new, a["hours"])
            saving = (old_cost - new_cost) * DAYS
            print(f"{a['name']} : move start from {a['start']:02d}:00 to "
                  f"{new:02d}:00, save Rs. {saving:.2f} per month")
    if not found:
        print("No appliance is running in peak hours.")


def scenario_total(appliances, shift, reduce):
    # monthly units, peak units and cost for one scenario
    units = 0
    peak_units = 0
    cost = 0
    for a in appliances:
        item = a.copy()   # copy so that saved data does not change
        if reduce and item["flexible"] and item["hours"] > 1:
            item["hours"] -= 1
        if shift and item["flexible"]:
            item["start"] = best_start(item)
        peak = count_peak_hours(item["start"], item["hours"])
        units += daily_units(item["watts"], item["hours"]) * DAYS
        peak_units += daily_units(item["watts"], peak) * DAYS
        cost += daily_cost(item["watts"], item["start"], item["hours"]) * DAYS
    return units, peak_units, cost


def compare_scenarios(appliances):
    if len(appliances) == 0:
        print("No appliances to compare.")
        return
    scenarios = [
        ("A. Current usage", False, False),
        ("B. Shifted timing", True, False),
        ("C. Shifted + 1 hour less", True, True),
    ]
    print("\n--- Scenario Comparison (per month) ---")
    current_cost = scenario_total(appliances, False, False)[2]
    for title, shift, reduce in scenarios:
        units, peak_units, cost = scenario_total(appliances, shift, reduce)
        print(title)
        print(f"   Units: {units:.2f} | Peak units: {peak_units:.2f}")
        print(f"   Cost: Rs. {cost:.2f} | "
              f"Saving: Rs. {current_cost - cost:.2f}")


def main(appliances):
    while True:
        print("\n===== SmartHome =====")
        print("1. View Appliances")
        print("2. Add Appliance")
        print("3. Energy and Cost Estimate")
        print("4. Suggest Off-Peak Schedule")
        print("5. Compare Scenarios")
        print("6. Exit")
        choice = input("Enter your choice (1-6): ").strip()

        if choice == "1":
            view_appliances(appliances)
        elif choice == "2":
            add_appliance(appliances)
        elif choice == "3":
            show_estimate(appliances)
        elif choice == "4":
            suggest_schedule(appliances)
        elif choice == "5":
            compare_scenarios(appliances)
        elif choice == "6":
            print("Thank you for using SmartHome.")
            break
        else:
            print("Invalid choice. Please enter 1 to 6.")


if __name__ == "__main__":
    data = load_appliances()
    if data is None:
        print("appliances.json is damaged. Please fix or delete it "
              "and run again.")
    else:
        main(data)
