import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import requests
import json

# --- CONFIGURATION ---
API_KEY = "PASTE_YOUR_API_KEY_HERE"

HEADER = {
    "Authorization": f"Bearer {API_KEY}",
    "Accept": "application/vnd.api+json"
}

# --- GUI COLORS ---
BG_COLOR = "#121212"
FG_COLOR = "#00FF41"  # Green for stats
TEXT_COLOR = "#FFFFFF"
FONT_MAIN = ("Consolas", 10)
FONT_HEADER = ("Consolas", 12, "bold")
FONT_STAT_LABEL = ("Arial", 8, "bold")
FONT_STAT_VAL = ("Arial", 12, "bold")

class SaltMineApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SALT MINE TRACKER - [ALL MODES]")
        self.root.geometry("1100x750")
        self.root.configure(bg=BG_COLOR)
        
        self.current_player_id = None
        self.season_map = {} 

        # --- LAYOUT FRAMES ---
        self.frame_left = tk.Frame(root, bg=BG_COLOR, padx=15, pady=15, width=250)
        self.frame_left.pack(side="left", fill="y")
        
        self.frame_center = tk.Frame(root, bg="#1e1e1e", padx=20, pady=20)
        self.frame_center.pack(side="left", fill="both", expand=True)

        self.frame_right = tk.Frame(root, bg=BG_COLOR, padx=10, pady=10, width=250)
        self.frame_right.pack(side="right", fill="y")

        self.setup_left_panel()
        self.setup_center_panel()
        self.setup_right_panel()

        # STARTUP: Get seasons
        self.root.after(1000, self.fetch_official_seasons)

    def setup_left_panel(self):
        lbl = tk.Label(self.frame_left, text="SEARCH SETTINGS", bg=BG_COLOR, fg=FG_COLOR, font=FONT_HEADER)
        lbl.pack(pady=(0, 15))

        tk.Label(self.frame_left, text="Target Username:", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_MAIN).pack(anchor="w")
        self.entry_user = tk.Entry(self.frame_left, bg="#333", fg="white", insertbackground="white")
        self.entry_user.pack(fill="x", pady=(5, 15))

        tk.Label(self.frame_left, text="Platform:", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_MAIN).pack(anchor="w")
        lbl_plat = tk.Label(self.frame_left, text="STEAM (Locked)", bg="#333", fg="gray", relief="sunken")
        lbl_plat.pack(fill="x", pady=(2, 15))

        # --- DROPDOWNS ---
        # 1. Perspective
        tk.Label(self.frame_left, text="Perspective:", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_MAIN).pack(anchor="w")
        self.combo_perspective = ttk.Combobox(self.frame_left, values=["FPP (First Person)", "TPP (Third Person)"], state="readonly")
        self.combo_perspective.current(0) 
        self.combo_perspective.pack(fill="x", pady=(2, 15))

        # 2. Match Type
        tk.Label(self.frame_left, text="Match Type:", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_MAIN).pack(anchor="w")
        self.combo_type = ttk.Combobox(self.frame_left, values=["Normal", "Ranked"], state="readonly")
        self.combo_type.current(0) 
        self.combo_type.pack(fill="x", pady=(2, 15))

        # 3. Season
        tk.Label(self.frame_left, text="Season:", bg=BG_COLOR, fg=TEXT_COLOR, font=FONT_MAIN).pack(anchor="w")
        self.combo_season = ttk.Combobox(self.frame_left, values=["Lifetime", "Loading Seasons..."], state="readonly")
        self.combo_season.current(0) 
        self.combo_season.pack(fill="x", pady=(2, 25))
        
        btn = tk.Button(self.frame_left, text="SEARCH TARGET", bg=FG_COLOR, fg="black", font=FONT_HEADER, command=self.run_search)
        btn.pack(fill="x", pady=10)

    def setup_center_panel(self):
        # Header
        self.lbl_name = tk.Label(self.frame_center, text="[Waiting for Search]", bg="#1e1e1e", fg="white", font=("Consolas", 18, "bold"))
        self.lbl_name.pack(pady=(0, 5))
        
        self.lbl_season_info = tk.Label(self.frame_center, text="Season Info Will Appear Here", bg="#1e1e1e", fg="gray", font=("Consolas", 10))
        self.lbl_season_info.pack(pady=(0, 20))

        # --- THE 3-COLUMN GRID ---
        self.grid_frame = tk.Frame(self.frame_center, bg="#1e1e1e")
        self.grid_frame.pack(fill="both", expand=True)

        self.stats_labels = {
            'solo': {},
            'duo': {},
            'squad': {}
        }

        modes = ["SOLO", "DUO", "SQUAD"]
        mode_keys = ["solo", "duo", "squad"]

        # Create Column Headers
        for i, mode in enumerate(modes):
            # Header Frame
            f = tk.Frame(self.grid_frame, bg="#333", pady=5)
            f.grid(row=0, column=i, padx=5, sticky="ew")
            tk.Label(f, text=mode, bg="#333", fg="white", font=("Consolas", 14, "bold")).pack()
            
            self.grid_frame.grid_columnconfigure(i, weight=1)

            # Create Rows
            self.create_stat_row(i, 1, "K/D RATIO", "kd", mode_keys[i])
            self.create_stat_row(i, 2, "WIN %", "win_rate", mode_keys[i])
            self.create_stat_row(i, 3, "ADR (Dmg)", "adr", mode_keys[i])
            self.create_stat_row(i, 4, "LONGEST KILL", "long_kill", mode_keys[i])
            # CHANGED "ROUNDS" TO "MATCHES" HERE
            self.create_stat_row(i, 5, "MATCHES", "rounds", mode_keys[i])

        # Verdict Section
        tk.Label(self.frame_center, text="VERDICT:", bg="#1e1e1e", fg="white", font=FONT_HEADER).pack(pady=(30,5))
        self.lbl_verdict = tk.Label(self.frame_center, text="...", bg="#1e1e1e", fg="red", font=("Consolas", 14, "italic"))
        self.lbl_verdict.pack()

    def create_stat_row(self, col_idx, row_idx, label_text, key, mode_key):
        # Container for the stat box
        frame = tk.Frame(self.grid_frame, bg="#252525", pady=10, padx=5, relief="flat")
        frame.grid(row=row_idx, column=col_idx, padx=5, pady=5, sticky="ew")
        
        # Label
        tk.Label(frame, text=label_text, bg="#252525", fg="#888", font=FONT_STAT_LABEL).pack()
        
        # Value
        lbl_val = tk.Label(frame, text="-", bg="#252525", fg=FG_COLOR, font=FONT_STAT_VAL)
        lbl_val.pack()
        
        self.stats_labels[mode_key][key] = lbl_val

    def setup_right_panel(self):
        tk.Label(self.frame_right, text="RECENT 50 MATCHES", bg=BG_COLOR, fg=FG_COLOR, font=FONT_HEADER).pack(pady=(0, 5))
        
        self.frame_recent_kd = tk.Frame(self.frame_right, bg="#333", padx=5, pady=5, relief="raised")
        self.frame_recent_kd.pack(fill="x", pady=(0, 10))
        
        tk.Label(self.frame_recent_kd, text="Recent Avg K/D", bg="#333", fg="gray", font=("Arial", 8)).pack()
        self.lbl_recent_kd = tk.Label(self.frame_recent_kd, text="0.00", bg="#333", fg=FG_COLOR, font=("Arial", 14, "bold"))
        self.lbl_recent_kd.pack()

        scrollbar = tk.Scrollbar(self.frame_right)
        scrollbar.pack(side="right", fill="y")
        
        self.match_list = tk.Listbox(self.frame_right, yscrollcommand=scrollbar.set, bg="#333", fg="#aaa", height=30)
        self.match_list.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.match_list.yview)
        self.match_list.insert(tk.END, "Waiting for Search...")

    # --- API LOGIC ---
    def fetch_official_seasons(self):
        try:
            url = "https://api.pubg.com/shards/steam/seasons"
            resp = requests.get(url, headers=HEADER)
            if resp.status_code == 200:
                data = resp.json()['data']
                seasons_desc = sorted(data, key=lambda x: x['attributes']['isCurrentSeason'], reverse=True)
                
                display_values = ["Lifetime"]
                self.season_map = {}

                for s in seasons_desc:
                    sid = s['id']
                    if "pc-2018" in sid:
                        parts = sid.split("-")
                        s_num = parts[-1]
                        if s['attributes']['isCurrentSeason']:
                            label = f"Season {s_num} (Current)"
                        else:
                            label = f"Season {s_num}"
                        
                        display_values.append(label)
                        self.season_map[label] = sid
                
                self.combo_season['values'] = display_values
                self.combo_season.current(1)
        except:
            pass

    def run_search(self):
        username = self.entry_user.get()
        if not username:
            messagebox.showwarning("Error", "Enter a username first!")
            return
            
        self.lbl_verdict.config(text="Searching...", fg="yellow")
        self.root.update()

        # 1. Get ID
        url_player = f"https://api.pubg.com/shards/steam/players?filter[playerNames]={username}"
        try:
            response = requests.get(url_player, headers=HEADER)
            if response.status_code != 200:
                self.lbl_verdict.config(text="NOT FOUND", fg="red")
                return

            data = response.json()
            self.current_player_id = data['data'][0]['id']
            self.lbl_name.config(text=f"{username.upper()}")

            self.get_stats()

        except Exception as e:
            self.lbl_verdict.config(text="ERROR", fg="red")
            print(e)

    def get_stats(self):
        # 1. Construct URL
        s_val = self.combo_season.get()
        
        if s_val == "Lifetime":
             url_stats = f"https://api.pubg.com/shards/steam/players/{self.current_player_id}/seasons/lifetime"
             is_season = False
        else:
             season_id = self.season_map.get(s_val)
             if not season_id: return
             url_stats = f"https://api.pubg.com/shards/steam/players/{self.current_player_id}/seasons/{season_id}"
             is_season = True

        # 2. Fetch Data
        self.lbl_verdict.config(text="Fetching Stats...", fg="yellow")
        self.root.update()
        
        resp = requests.get(url_stats, headers=HEADER)
        if resp.status_code != 200:
             self.lbl_verdict.config(text="Stats Failed", fg="red")
             return
             
        data = resp.json()
        
        # 3. Determine Suffix based on FPP/TPP
        p_val = self.combo_perspective.get()
        suffix = "-fpp" if "FPP" in p_val else ""
        
        # 4. Loop through 3 modes
        modes = ["solo", "duo", "squad"]
        
        total_kd = 0
        count = 0
        
        for m in modes:
            full_key = m + suffix
            
            try:
                stats = data['data']['attributes']['gameModeStats'][full_key]
                
                # Extract Data
                kills = stats.get('kills', 0)
                wins = stats.get('wins', 0)
                losses = stats.get('losses', 0)
                rounds = stats.get('roundsPlayed', 0)
                damage = stats.get('damageDealt', 0)
                long_kill = stats.get('longestKill', 0)

                if losses == 0: kd = kills
                else: kd = round(kills / losses, 2)
                
                if rounds == 0: 
                    adr = 0
                    win_rate = "0%"
                else: 
                    adr = int(damage / rounds)
                    win_rate = f"{int((wins/rounds)*100)}%"

                # Update UI
                self.stats_labels[m]['kd'].config(text=str(kd))
                self.stats_labels[m]['win_rate'].config(text=win_rate)
                self.stats_labels[m]['adr'].config(text=str(adr))
                self.stats_labels[m]['long_kill'].config(text=f"{int(long_kill)}m")
                self.stats_labels[m]['rounds'].config(text=str(rounds))

                if rounds > 5:
                    total_kd += kd
                    count += 1

            except KeyError:
                self.stats_labels[m]['kd'].config(text="-")
                self.stats_labels[m]['win_rate'].config(text="-")
                self.stats_labels[m]['adr'].config(text="-")
                self.stats_labels[m]['long_kill'].config(text="-")
                self.stats_labels[m]['rounds'].config(text="-")

        # 5. Verdict
        self.lbl_season_info.config(text=f"{p_val} | {s_val}")
        
        if count == 0:
            self.lbl_verdict.config(text="NO DATA FOUND", fg="gray")
        else:
            avg_kd = total_kd / count
            if avg_kd < 1.0: self.lbl_verdict.config(text=">> VERDICT: TRASH (Bot?)", fg="red")
            elif avg_kd < 2.0: self.lbl_verdict.config(text=">> VERDICT: AVERAGE", fg="yellow")
            elif avg_kd < 4.0: self.lbl_verdict.config(text=">> VERDICT: SWEATY", fg="#00FF41")
            else: self.lbl_verdict.config(text=">> VERDICT: HACKER DETECTED", fg="#00FFFF")

if __name__ == "__main__":
    root = tk.Tk()
    app = SaltMineApp(root)
    root.mainloop()