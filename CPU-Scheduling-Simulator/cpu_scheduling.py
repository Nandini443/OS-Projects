# CPU Scheduling Simulator - FCFS (Beginner Friendly)
# Features:
# - Takes process details (Arrival Time + Burst Time)
# - Calculates Waiting Time, Turnaround Time
# - Prints Gantt Chart and averages

def fcfs_scheduling(processes):
    # Sort by Arrival Time (FCFS rule)
    processes.sort(key=lambda x: x["at"])

    n = len(processes)
    time = 0
    total_wt = 0
    total_tat = 0

    gantt = []  # stores (process_name, start_time, end_time)

    for p in processes:
        # If CPU is idle (next process arrives later)
        if time < p["at"]:
            # idle slot
            gantt.append(("IDLE", time, p["at"]))
            time = p["at"]

        start = time
        finish = time + p["bt"]

        p["start"] = start
        p["ct"] = finish                   # Completion Time
        p["tat"] = p["ct"] - p["at"]       # Turnaround Time
        p["wt"] = p["tat"] - p["bt"]       # Waiting Time

        total_wt += p["wt"]
        total_tat += p["tat"]

        gantt.append((p["pid"], start, finish))
        time = finish

    avg_wt = total_wt / n
    avg_tat = total_tat / n

    return processes, gantt, avg_wt, avg_tat


def print_results(processes, gantt, avg_wt, avg_tat):
    print("\n--- FCFS Scheduling Result ---\n")
    print("PID\tAT\tBT\tCT\tTAT\tWT")
    print("-" * 45)
    for p in processes:
        print(f"{p['pid']}\t{p['at']}\t{p['bt']}\t{p['ct']}\t{p['tat']}\t{p['wt']}")
    print("-" * 45)
    print(f"Average Waiting Time   : {avg_wt:.2f}")
    print(f"Average Turnaround Time: {avg_tat:.2f}")

    # Gantt Chart
    print("\nGantt Chart:")
    # Top bar
    for item in gantt:
        print(f"| {item[0]} ", end="")
    print("|")

    # Time line
    print(gantt[0][1], end="")
    for item in gantt:
        print(f"{' ' * (len(str(item[0])) + 3)}{item[2]}", end="")
    print("\n")


def main():
    print("CPU Scheduling Simulator (FCFS)")
    n = int(input("Enter number of processes: "))

    processes = []
    for i in range(n):
        pid = f"P{i+1}"
        at = int(input(f"Enter Arrival Time for {pid}: "))
        bt = int(input(f"Enter Burst Time for {pid}: "))
        processes.append({"pid": pid, "at": at, "bt": bt})

    result, gantt, avg_wt, avg_tat = fcfs_scheduling(processes)
    print_results(result, gantt, avg_wt, avg_tat)


if __name__ == "__main__":
    main()