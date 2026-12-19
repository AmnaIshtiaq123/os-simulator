import os
import datetime

# ==============================================================================
# SECTION 1: SYSTEM MONITORING & LOGGING ENGINE
# ==============================================================================
class OSLogger:
    LOG_FILE = "os_simulator.log"

    @staticmethod
    def log(subsystem, log_type, message):
        """
        Appends system events with formal tracking identifiers into os_simulator.log
        """
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{subsystem}] [{log_type}] → {message}\n"
        
        with open(OSLogger.LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_entry)


# ==============================================================================
# SECTION 2: IDENTITY CONTROL & SECURITY POLICY MODULE
# ==============================================================================
class User:
    def __init__(self, username, role):
        self.username = username
        self.role = role  # "Admin", "Student", or "Guest"

class SecurityManager:
    # Role-Based Access Control (RBAC) Matrix Table
    PERMISSIONS = {
        "Admin": ["READ", "WRITE", "DELETE", "EXECUTE"],
        "Student": ["READ", "WRITE"],
        "Guest": ["READ"]
    }

    @staticmethod
    def authorize(user, file, operation):
        """
        Validates operations against the RBAC table and user isolation properties.
        """
        if user.role == "Admin":
            return True
            
        if operation in SecurityManager.PERMISSIONS.get(user.role, []):
            # Student Isolation Bound (Can only write/delete their own creations)
            if user.role == "Student" and operation in ["WRITE", "DELETE"]:
                return file.owner == user.username
            return True
            
        return False


# ==============================================================================
# SECTION 3: HIERARCHICAL STORAGE & FILE SYSTEM MODULE
# ==============================================================================
class File:
    def __init__(self, name, size_kb, permissions="READ_WRITE", owner="admin"):
        self.name = name
        self.size_kb = size_kb
        self.permissions = permissions
        self.owner = owner
        
        # CONTIGUOUS BLOCK ALLOCATION MECHANISM
        self.start_block = abs(hash(name)) % 1000  # Virtual block disk offset seed
        self.length_blocks = (size_kb + 3) // 4   # Uniform 4 KB rounding ceiling
        self.content = ""                         # Holds active message string buffer

class Directory:
    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.subdirectories = {}  # { "directory_name": DirectoryObject }
        self.files = {}           # { "file_name": FileObject }


# ==============================================================================
# SECTION 4: VIRTUAL MEMORY MANAGER (VMM MODULE)
# ==============================================================================
class VirtualMemoryManager:
    def __init__(self):
        self.MAX_FRAMES = 4   # Constrained boundary for simulation testing
        self.page_table = {}   # Active RAM mapping: { virtual_page: frame_index }
        self.lru_tracker = []  # Temporal lookup queue (Front index 0 = Victim)
        self.page_faults = 0
        self.page_hits = 0

    def access_page(self, page_num):
        """
        Simulates access lookups using the Least Recently Used (LRU) algorithm.
        """
        # CASE 1: Memory Hit
        if page_num in self.page_table:
            self.page_hits += 1
            self.lru_tracker.remove(page_num)
            self.lru_tracker.append(page_num)  # Refresh status to newest end
            return "HIT", None

        # CASE 2: Memory Fault
        self.page_faults += 1
        evicted_page = None

        # Execute replacement if active limits are hit
        if len(self.page_table) >= self.MAX_FRAMES:
            evicted_page = self.lru_tracker.pop(0)  # Extract Least Recently Used
            del self.page_table[evicted_page]       # Invalidate table mapping

        # Allocate slot frame reference indices
        allocated_frame = len(self.page_table)
        self.page_table[page_num] = allocated_frame
        self.lru_tracker.append(page_num)
        
        return "FAULT", evicted_page


# ==============================================================================
# SECTION 5: SECONDARY MECHANICAL DISK SCHEDULER
# ==============================================================================
class DiskScheduler:
    def __init__(self, initial_head_position=100):
        self.current_head = initial_head_position

    def schedule_sstf(self, request_queue):
        """
        Shortest Seek Time First (SSTF) optimization loop.
        """
        if not request_queue:
            return [], 0

        queue = list(request_queue)
        sstf_path = []
        total_seek_distance = 0

        while queue:
            # Reorder paths iteratively based on absolute closeness to the drive arm
            closest_track = min(queue, key=lambda track: abs(track - self.current_head))
            total_seek_distance += abs(closest_track - self.current_head)
            self.current_head = closest_track
            sstf_path.append(closest_track)
            queue.remove(closest_track)

        return sstf_path, total_seek_distance


# ==============================================================================
# SECTION 6: THE COMMAND LOOP INTERFACE (SHELL ENGINE)
# ==============================================================================
def main():
    # Initialize persistent modules
    vmm = VirtualMemoryManager()
    scheduler = DiskScheduler(initial_head_position=100)
    root_dir = Directory("root")
    current_dir = root_dir
    
    # Store pending track numbers generated from memory page faults
    pending_disk_requests = []

    print("=========================================================")
    print("      DIGITAL LAB OPERATING SYSTEM SIMULATOR ENGINE      ")
    print("=========================================================")
    OSLogger.log("SYSTEM", "INITIALIZED", "Simulator engine started.")

    # 1. User Setup
    username = input("Enter System Username: ").strip()
    if not username:
        username = "guest_user"
        
    print("\nSelect Role Profile Tier:")
    print("  0 -> Admin")
    print("  1 -> Student")
    print("  2 -> Guest")
    role_choice = input("Enter Choice (0/1/2): ").strip()
    
    role_map = {"0": "Admin", "1": "Student", "2": "Guest"}
    selected_role = role_map.get(role_choice, "Guest")
    
    current_user = User(username, selected_role)
    print(f"\n>>> Identity Authorized. Authenticated as: '{current_user.username}' [{current_user.role}]")
    OSLogger.log("SYSTEM", "AUTH", f"User '{current_user.username}' logged in with role '{current_user.role}'.")
    print("Type 'help' to see available shell utilities.\n")

    # 2. Main Terminal Input Loop
    while True:
        try:
            cmd_input = input(f"{current_user.username}@SimOS:{current_dir.name}$ ").strip()
            if not cmd_input:
                continue
                
            cmd_line = cmd_input.split()
            base_cmd = cmd_line[0].lower()

            # --- SYSTEM HELP UTILITY ---
            if base_cmd == "help":
                print("\nAvailable Console Utilities:")
                print("  mkdir <name>                   - Create a directory node")
                print("  touch <name> <size_kb> <0/1>   - Generate file via Contiguous Allocation (0=R/W, 1=R/O)")
                print("  write <name>                   - Type and save text data content to a file")
                print("  read <name>                    - Read and display file text contents")
                print("  access_mem <page_number>       - Request virtual page data (LRU Page Table test)")
                print("  show_ram                       - Inspect live active RAM framework frames")
                print("  flush_disk                     - Process pending tracks via SSTF Optimization")
                print("  ls                             - View current folder items")
                print("  clear                          - Refresh terminal view")
                print("  exit                           - Shutdown kernel simulator console\n")

            # --- HALT EXECUTION ---
            elif base_cmd == "exit":
                print("Safely shutting down virtual kernel simulator subsystems...")
                OSLogger.log("SYSTEM", "SHUTDOWN", "Simulator engine closed gracefully.")
                break

            # --- SCREEN CLEAR ---
            elif base_cmd == "clear":
                os.system('clear' if os.name == 'posix' else 'cls')

            # --- DIRECTORY VIEWING ---
            elif base_cmd == "ls":
                print(f"\n--- Directory Contents for '{current_dir.name}' ---")
                for d_name in current_dir.subdirectories:
                    print(f" [DIR]  {d_name}/")
                for f_name, f_obj in current_dir.files.items():
                    print(f" [FILE] {f_name}\t({f_obj.size_kb} KB)\tBlocks: {f_obj.start_block}-{f_obj.start_block + f_obj.length_blocks - 1}\tOwner: {f_obj.owner}")
                print("-----------------------------------------\n")

            # --- MAKE DIRECTORY ---
            elif base_cmd == "mkdir":
                if len(cmd_line) < 2:
                    print("Usage Error: mkdir <folder_name>")
                    continue
                dir_name = cmd_line[1]
                current_dir.subdirectories[dir_name] = Directory(dir_name, parent=current_dir)
                print(f"Directory '{dir_name}' created successfully.")
                OSLogger.log("FILE_SYS", "SUCCESS", f"Created directory '{dir_name}'")

            # --- CREATE FILE (TOUCH) ---
            elif base_cmd == "touch":
                if len(cmd_line) < 4:
                    print("Usage Error: touch <filename> <size_kb> <0 for Read/Write or 1 for Read-Only>")
                    continue
                f_name = cmd_line[1]
                f_size = int(cmd_line[2])
                f_perm = "READ_ONLY" if int(cmd_line[3]) == 1 else "READ_WRITE"
                
                new_file = File(f_name, f_size, f_perm, owner=current_user.username)
                current_dir.files[f_name] = new_file
                
                print(f"File '{f_name}' generated via Contiguous Allocation blocks.")
                print(f"  Allocated Blocks: {new_file.start_block} to {new_file.start_block + new_file.length_blocks - 1} ({new_file.length_blocks} blocks total).")
                OSLogger.log("FILE_SYS", "SUCCESS", f"Created file '{f_name}' ({f_size} KB, Contiguous Allocation)")

            # --- REAL WRITE OPERATION ---
            elif base_cmd == "write":
                if len(cmd_line) < 2:
                    print("Usage Error: write <filename>")
                    continue
                f_name = cmd_line[1]
                
                if f_name in current_dir.files:
                    target_file = current_dir.files[f_name]
                    
                    if SecurityManager.authorize(current_user, target_file, "WRITE"):
                        text_input = input("Type text data to write into file: ")
                        target_file.content = text_input  
                        
                        print(f"File '{f_name}' written to successfully.")
                        OSLogger.log("FILE_SYS", "SUCCESS", f"User '{current_user.username}' wrote content into file '{f_name}'")
                    else:
                        print("Access Denied: Inadequate write permissions.")
                        OSLogger.log("SECURITY", "SECURITY_VIOLATION", f"User '{current_user.username}' denied write access to '{f_name}'")
                else:
                    print("Error: Target file not found.")

            # --- REAL READ OPERATION ---
            elif base_cmd == "read":
                if len(cmd_line) < 2:
                    print("Usage Error: read <filename>")
                    continue
                f_name = cmd_line[1]
                
                if f_name in current_dir.files:
                    target_file = current_dir.files[f_name]
                    
                    if SecurityManager.authorize(current_user, target_file, "READ"):
                        print(f"\n--- Reading Content From File: '{f_name}' ---")
                        if target_file.content == "":
                            print("[File is empty]")
                        else:
                            print(target_file.content)
                        print("-----------------------------------------------\n")
                        OSLogger.log("FILE_SYS", "SUCCESS", f"User '{current_user.username}' read contents from '{f_name}'")
                    else:
                        print("Access Denied: Inadequate read permissions.")
                        OSLogger.log("SECURITY", "SECURITY_VIOLATION", f"User '{current_user.username}' denied read access to '{f_name}'")
                else:
                    print("Error: Target file not found.")

            # --- VIRTUAL MEMORY REFERENCE MANAGEMENT ---
            elif base_cmd == "access_mem":
                if len(cmd_line) < 2:
                    print("Usage Error: access_mem <page_number>")
                    continue
                page_number = int(cmd_line[1])
                
                status, evicted = vmm.access_page(page_number)
                
                if status == "HIT":
                    print(f"Memory Success: Page {page_number} is a [HIT] in active RAM.")
                    OSLogger.log("MEMORY", "HIT", f"Page hit on Virtual Page {page_number}")
                else:
                    print(f"Memory Interrupt: Page {page_number} triggers a [FAULT]. Data missing from RAM.")
                    OSLogger.log("MEMORY", "FAULT", f"Page fault at Virtual Page {page_number}")
                    
                    simulated_disk_track = (page_number * 17) % 250
                    pending_disk_requests.append(simulated_disk_track)
                    
                    if evicted is not None:
                        print(f"  -> Physical memory capacity full. Evicting Page {evicted} via LRU Replacement Strategy.")
                        OSLogger.log("MEMORY", "EVICTION", f"Evicted Page {evicted} from RAM pool.")

                # MEMORY-MAPPED FILE PAYLOAD INSPECTION
                if page_number == 5:
                    print("\n💡 [Memory-Mapped File I/O View]")
                    if "project.txt" in current_dir.files:
                        file_data = current_dir.files["project.txt"].content
                        if file_data == "":
                            print("   Data frame payload read from Disk into RAM Page 5: [File is empty]")
                        else:
                            print(f"   Data frame payload read from Disk into RAM Page 5: '{file_data}'")
                    else:
                        print("   No local file named 'project.txt' found to pull payload data from.")
                    print("-" * 40 + "\n")

            # --- INSPECT ACTIVE RAM STATE ---
            elif base_cmd == "show_ram":
                print("\n=== PHYSICAL RAM FRAME REGISTER STATE ===")
                print(f"  Active Loaded Pages inside RAM: {list(vmm.page_table.keys())}")
                print(f"  Page-to-Frame Hardware Map     : {vmm.page_table}")
                print(f"  LRU Eviction Priority Stack    : {vmm.lru_tracker} (Index 0 = Next Victim to Evict)")
                print(f"  Total Session Diagnostics      : Hits={vmm.page_hits}, Faults={vmm.page_faults}")
                print("===========================================\n")

            # --- CLEAR TRACK CACHE QUEUES (DISK PERFORMANCE) ---
            elif base_cmd == "flush_disk":
                print(f"Gathering pending secondary storage requests: {pending_disk_requests}")
                if not pending_disk_requests:
                    print("Disk status idle. No pending I/O track operations found.")
                    continue
                
                print("Running Shortest Seek Time First (SSTF) optimization mapping...")
                optimized_path, total_seek_tracks = scheduler.schedule_sstf(pending_disk_requests)
                
                path_visual = " -> ".join(map(str, optimized_path))
                print(f"\n--- Disk Scheduler Performance Metrics ---")
                print(f"  Optimized Head Execution Path: {path_visual}")
                print(f"  Calculated Total Seek Latency: {total_seek_tracks} tracks traversed.")
                print(f"-----------------------------------------\n")
                
                OSLogger.log("DISK", "PROCESSED", f"SSTF Path: {path_visual} | Total Seek Tracks: {total_seek_tracks}")
                pending_disk_requests.clear()  

            else:
                print("Unknown command. Type 'help' to review console operations.")

        except IndexError:
            print("Syntax Error: Insufficient operational arguments specified for command.")
        except ValueError:
            print("Type Error: Numeric conversion invalid for parameter strings.")
        except Exception as e:
            print(f"Kernel Panic: Unexpected exception context triggered: {e}")

if __name__ == "__main__":
    main()