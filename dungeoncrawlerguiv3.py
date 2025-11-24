import tkinter as tk
from tkinter import messagebox, simpledialog
import random
import json
import os

# --- Configuration ----------------------------------------------------------
SLEEP = 700  # milliseconds
FONT = ("Courier New", 11)
BG = "#001000"
FG = "#33FF33"
LEADERBOARD_FILE = "leaderboard.json"


def load_leaderboard():
    try:
        with open(LEADERBOARD_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return []


def save_leaderboard(board):
    try:
        with open(LEADERBOARD_FILE, "w") as f:
            json.dump(board, f, indent=2)
    except Exception:
        pass


class DungeonGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Dungeon Crawler")
        self.root.configure(bg=BG)

        # State
        self.has_greatsword = False
        self.has_manastone = False
        self.stats = [100, 50, 0]  # HP, MP, GP
        self.current_enemy = None
        self.in_combat = False
        self.scene = None
        self.mid_step = 1
        self.after_id = None

        # UI layout
        menu_frame = tk.Frame(root, bg=BG)
        menu_frame.pack(fill="x", padx=8, pady=(8, 0))
        title = tk.Label(menu_frame, text="DUNGEON CRAWLER", fg=FG, bg=BG, font=("Courier New", 16, "bold"))
        title.pack(side="left")
        menu_buttons = tk.Frame(menu_frame, bg=BG)
        menu_buttons.pack(side="right")
        tk.Button(menu_buttons, text="Start", command=self.menu_start, font=FONT).pack(side="left", padx=2)
        tk.Button(menu_buttons, text="Leaderboard", command=self.menu_leaderboard, font=FONT).pack(side="left", padx=2)
        tk.Button(menu_buttons, text="Quit", command=self.quit_game, font=FONT).pack(side="left", padx=2)

        self.textbox = tk.Text(root, wrap="word", height=22, width=86, bg=BG, fg=FG, font=FONT, bd=2, relief="sunken")
        self.textbox.pack(padx=8, pady=8)
        self.textbox.configure(state="disabled")
        
        # Configure color tags
        self.textbox.tag_config("red", foreground="#FF3333")
        self.textbox.tag_config("gold", foreground="#FFD700")
        self.textbox.tag_config("purple", foreground="#BB88FF")
        self.textbox.tag_config("blue", foreground="#5599FF")
        self.textbox.tag_config("grey", foreground="#AAAAAA")

        actions_frame = tk.Frame(root, bg=BG)
        actions_frame.pack(fill="x", padx=8, pady=(0, 8))
        self.buttons = {}
        btn_specs = [
            ("Attack", lambda: self.player_action(1)),
            ("Fireball (5 MP)", lambda: self.player_action(2)),
            ("Heal (10 MP)", lambda: self.player_action(3)),
            ("Block", lambda: self.player_action(4)),
            ("Stats", self.show_stats),
            ("Continue", self.continue_pressed),
        ]
        for txt, cmd in btn_specs:
            b = tk.Button(actions_frame, text=txt, command=cmd, font=FONT, state="disabled", width=14)
            b.pack(side="left", padx=4)
            self.buttons[txt] = b

        self.restore_action_buttons()
        self.show_main_menu_text()
        # override continue dispatch
        self.buttons["Continue"].configure(command=self.continue_pressed)

    # UI helpers
    def write(self, text, newline=True, color=None):
        self.textbox.configure(state="normal")
        if color:
            if newline:
                self.textbox.insert(tk.END, text + "\n", color)
            else:
                self.textbox.insert(tk.END, text, color)
        else:
            if newline:
                self.textbox.insert(tk.END, text + "\n")
            else:
                self.textbox.insert(tk.END, text)
        self.textbox.see(tk.END)
        self.textbox.configure(state="disabled")

    def write_delayed(self, text, delay=SLEEP):
        self.write(text)
        self.disable_action_buttons()
        if self.after_id:
            self.root.after_cancel(self.after_id)
        self.after_id = self.root.after(delay, self.enable_action_buttons)

    def clear_text(self):
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", tk.END)
        self.textbox.configure(state="disabled")

    def enable_action_buttons(self):
        for b in self.buttons.values():
            b.configure(state="normal")
        self.after_id = None

    def disable_action_buttons(self):
        for b in self.buttons.values():
            b.configure(state="disabled")

    def quit_game(self):
        self.root.destroy()

    # Menu / Leaderboard
    def show_main_menu_text(self):
        self.clear_text()
        self.write("Welcome to the Dungeon Crawler (GUI)")
        self.write("A classic text-adventure brought to a green-on-black terminal.")
        self.write("")
        self.write("Main Menu:")
        self.write(" - Start: begin a new adventure")
        self.write(" - Leaderboard: view top scores")
        self.write(" - Quit: exit")
        self.write("")
        self.write("Click Start to begin.")
        self.disable_action_buttons()

    def menu_start(self):
        # reset state
        self.has_greatsword = False
        self.has_manastone = False
        self.stats = [100, 50, 0]
        self.clear_text()
        self.write("You are a brave warrior diving into the depths of a perilous dungeon. Armed with your sword and spells, face the dungeon and reach the treasure!")
        self.write("")
        self.write("Are you ready? (Click Continue to say 'yes')")
        self.scene = "ask_ready"
        self.disable_action_buttons()
        self.buttons["Continue"].configure(state="normal")

    def menu_leaderboard(self):
        board = load_leaderboard()
        self.clear_text()
        self.write("--- Leaderboard ---")
        if not board:
            self.write("No scores yet.")
        else:
            for i, entry in enumerate(board, 1):
                self.write(f"{i}. {entry['name']} - {entry['score']} points")
        self.write("")
        self.write("Press Continue to return to main menu.")
        self.scene = "menu_after_leaderboard"
        self.disable_action_buttons()
        self.buttons["Continue"].configure(state="normal")

    # Continue pressed dispatcher
    def continue_pressed(self):
        scene = getattr(self, "scene", None)
        if scene == "ask_ready":
            self.write("Onward!")
            self.write(f"Your stats are: {self.stats[0]} HP {self.stats[1]} MP {self.stats[2]} GP (use Stats to view anytime)")
            self.write("------------------------------")
            self.scene = "before_skeleton"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
        elif scene == "before_skeleton":
            self.start_skeleton()
        elif scene == "menu_after_leaderboard":
            self.show_main_menu_text()
        elif scene == "after_skeleton_reward":
            self.write("")
            self.write("You continue down into the depths of the dungeon, battling cobwebs and desperately trying to keep your torch lit. It is your only light.")
            self.write("You finally come to a door, you brace yourself and kick it open, ready to face whatever is on the other side.")
            self.scene = "before_encounter_1"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
        elif scene == "before_encounter_1":
            self.mid_encounter_one()
        elif scene == "after_encounter_1":
            self.write("")
            self.write("You step over your vanquished foe and resume your journey downwards. Eventually you come across yet another door. You, of course, kick it open")
            self.write("and face a fresh enemy.")
            self.scene = "before_encounter_2"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
        elif scene == "before_encounter_2":
            self.mid_encounter_two()
        elif scene == "after_encounter_2":
            self.write("")
            self.write("You fight your way through and down to the next floor where you find a peculiar sight: a man dressed in rags manning a wooden stall. You wander up and are surprised to find the man selling wares.")
            self.write("")
            self.write("'Welcome to The Finest Things, the best dungeon shop this side of the planet! Buy something!'")
            self.write("")
            self.write("Odd fellow, but his wares do catch your interest.")
            self.scene = "before_shop"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
        elif scene == "before_shop":
            self.arrive_shop()
        elif scene == "after_shop":
            self.write('')
            self.write("You finish your shopping and leave. As you go the shopkeeper calls behind you,")
            self.write("'Careful, the big ugly don't like people going down any farther!'")
            self.write('')
            self.write("You ignore him as you continue. You find yourself at a huge door with a skull carved into the cold metal. You take a breath, and prepare yourself for your greatest challenge yet.")
            self.scene = "before_demon"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
        elif scene == "before_demon":
            self.start_demon_battle()
        elif scene == "after_demon_victory":
            self.show_main_menu_text()
        else:
            self.show_main_menu_text()
        # ensure Continue is disabled if menu shown
        if self.scene is None:
            self.disable_action_buttons()

    # Combat setup
    def start_skeleton(self):
        self.write("You kick open the door to the dungeon and are immediately met with a skeleton! Prepare!")
        self.setup_combat("Skeleton", 25, (5, 15), (2, 8))

    def setup_combat(self, enemy_name, enemy_hp, dmg_range, enemy_dmg_range, agile=False, lifesteal=False, demon=False):
        self.current_enemy = {
            "name": enemy_name,
            "hp": enemy_hp,
            "dmg_range": dmg_range,
            "enemy_dmg_range": enemy_dmg_range,
            "agile": agile,
            "lifesteal": lifesteal,
            "demon": demon,
        }
        self.in_combat = True
        self.scene = "combat"
        self.write(f"\n{enemy_name}\nHP: {enemy_hp}")
        if agile:
            self.write("The enemy is agile, causing you to deal less damage!")
        if lifesteal:
            self.write("The enemy drains your life with each attack!")
        self.enable_combat_buttons()

    def enable_combat_buttons(self):
        for name in ("Attack", "Fireball (5 MP)", "Heal (10 MP)", "Block", "Stats"):
            self.buttons[name].configure(state="normal")
        self.buttons["Continue"].configure(state="disabled")

    def restore_action_buttons(self):
        self.buttons["Attack"].configure(text="Attack", command=lambda: self.player_action(1))
        self.buttons["Fireball (5 MP)"].configure(text="Fireball (5 MP)", command=lambda: self.player_action(2))
        self.buttons["Heal (10 MP)"].configure(text="Heal (10 MP)", command=lambda: self.player_action(3))
        self.buttons["Block"].configure(text="Block", command=lambda: self.player_action(4))
        self.buttons["Stats"].configure(text="Stats", command=self.show_stats)
        self.buttons["Continue"].configure(text="Continue", command=self.continue_pressed)

    def show_stats(self):
        self.write(f"Your stats are: {self.stats[0]} HP, {self.stats[1]} MP, {self.stats[2]} GP")

    # Player action (called by buttons)
    def player_action(self, choice):
        if self.scene not in ("combat", "demon"):
            return
        enemy = self.current_enemy
        if not enemy:
            return

        self.disable_action_buttons()

        # Attack
        if choice == 1:
            damage = random.randint(*enemy["dmg_range"])
            if enemy.get("agile"):
                damage = max(damage - 4, 1)
            if self.has_greatsword:
                damage += 5
            enemy["hp"] -= damage
            self.write(f"You swing your sword and deal {damage} damage!", color="red")
            # print inline status (enemy HP and player HP/MP) after attack
            self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
            self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")

        # Fireball
        elif choice == 2:
            if self.stats[1] >= 5:
                damage = random.randint(8, 20)
                if enemy.get("agile"):
                    damage = max(damage - 5, 1)
                if self.has_manastone:
                    damage += 8
                enemy["hp"] -= damage
                self.stats[1] -= 5
                self.write(f"You cast a fireball and deal {damage} damage!", color="red")
                self.write(f"You have {self.stats[1]} MP left!", color="purple")
                # status after fireball
                self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
            else:
                self.write("Not enough MP!")
                self.enable_combat_buttons()
                return

        # Heal
        elif choice == 3:
            if self.stats[1] >= 10:
                heal = random.randint(10, 20)
                if self.has_manastone:
                    heal += 10
                self.stats[0] = min(self.stats[0] + heal, 100)
                self.stats[1] -= 10
                self.write(f"You heal for {heal} HP. Current HP: {self.stats[0]}", color="blue")
                self.write(f"You have {self.stats[1]} MP left!", color="purple")
                # status after heal
                self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
            else:
                self.write("Not enough MP!")
                self.enable_combat_buttons()
                return

        # Block
        elif choice == 4:
            block = random.randint(4, 10)
            enemy["_block"] = block
            self.write("You brace for impact!")

        elif choice == 5:
            self.show_stats()
            self.enable_combat_buttons()
            return

        else:
            self.write("Invalid choice.")
            self.enable_combat_buttons()
            return

        # After player's action, check if enemy died
        if enemy["hp"] <= 0:
            name = enemy["name"]
            self.write(f"You have defeated the {name}!")
            self.in_combat = False
            self.current_enemy = None
            # reward handling
            if name == "Skeleton":
                reward = random.randint(5, 20)
                self.stats[2] += reward
                self.write(f"You have found {reward} gold!", color="gold")
                self.write(f"You now have {self.stats[2]} GP!", color="gold")
                self.scene = "after_skeleton_reward"
                self.disable_action_buttons()
                self.buttons["Continue"].configure(state="normal")
            elif name in ("Troll", "Spider", "Vampire"):
                reward = random.randint(10, 25)
                self.stats[2] += reward
                self.write(f"You have found {reward} gold!", color="gold")
                self.write(f"You now have {self.stats[2]} GP!", color="gold")
                if self.mid_step == 1:
                    self.scene = "after_encounter_1"
                else:
                    self.scene = "after_encounter_2"
                self.disable_action_buttons()
                self.buttons["Continue"].configure(state="normal")
            elif name == "Demon of the Dungeon":
                # handled separately in post_demon_victory
                self.post_demon_victory()
            else:
                self.scene = None
                self.disable_action_buttons()
            return

        # If enemy still alive, resolve their turn (demon and generic handled inside)
        # schedule after delay so UI remains responsive
        self.root.after(SLEEP, lambda: self.resolve_enemy_turn(choice))

    def resolve_enemy_turn(self, player_choice):
        enemy = self.current_enemy
        if not enemy:
            # nothing to do
            return

        # Demon special handling
        if enemy.get("demon"):
            # Demon chooses varied actions
            DemonAction = random.randint(1, 5)
            # Block handling
            block = enemy.get("_block", 0) if player_choice == 4 else 0

            if player_choice == 4 and block:
                # blocked path
                if DemonAction == 1:
                    enemydam = max(random.randint(8, 24) - block, 0)
                    self.write(f"The Demon pummels you with his huge fist for {enemydam} damage! You blocked {block}!", color="grey")
                    self.stats[0] -= enemydam
                    # status after demon attack
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                elif DemonAction == 2:
                    self.write("The demon laughs at you.")
                elif DemonAction == 3:
                    demonheal = random.randint(10, 25)
                    self.write(f"The demon regenerates {demonheal} HP!", color="blue")
                    enemy["hp"] += demonheal
                    # status after demon heal
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                elif DemonAction == 4:
                    enemydam = max(random.randint(15, 26) - block, 0)
                    self.write(f"The Demon launches a fireball at you for {enemydam} damage! You blocked {block}!", color="grey")
                    self.stats[0] -= enemydam
                    # status after demon attack
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                else:
                    manaleach = random.randint(5, 10)
                    self.write(f"The demon drains {manaleach} MP from you!", color="purple")
                    self.stats[1] = max(self.stats[1] - manaleach, 0)
                    # status after demon MP drain
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
            else:
                # not blocking or no block value
                if DemonAction == 1:
                    enemydam = random.randint(8, 24)
                    self.write(f"The Demon pummels you with his huge fist for {enemydam} damage!", color="red")
                    self.stats[0] -= enemydam
                    # status after demon attack
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                elif DemonAction == 2:
                    self.write("The demon laughs at you.")
                elif DemonAction == 3:
                    demonheal = random.randint(10, 25)
                    self.write(f"The demon regenerates {demonheal} HP!", color="blue")
                    enemy["hp"] += demonheal
                    # status after demon heal
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                elif DemonAction == 4:
                    enemydam = random.randint(15, 26)
                    self.write(f"The Demon launches a fireball at you for {enemydam} damage!", color="red")
                    self.stats[0] -= enemydam
                    # status after demon attack
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
                else:
                    manaleach = random.randint(5, 10)
                    self.write(f"The demon drains {manaleach} MP from you!", color="purple")
                    self.stats[1] = max(self.stats[1] - manaleach, 0)
                    # status after demon MP drain
                    self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
                    self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")

            # clean block marker
            if "_block" in enemy:
                del enemy["_block"]

            # show HP and check player death
            if self.stats[0] <= 0:
                self.write("You have fallen in battle...")
                self.disable_action_buttons()
                self.root.after(SLEEP, self.ask_restart)
                return

            # demon still alive: re-enable combat buttons
            self.enable_combat_buttons()
            return

        # Generic enemy path
        if player_choice == 4 and "_block" in enemy:
            damage = max(random.randint(*enemy["enemy_dmg_range"]) - enemy.get("_block", 0), 0)
            blocked = enemy.get("_block", 0)
        else:
            damage = random.randint(*enemy["enemy_dmg_range"])
            blocked = 0

        if enemy.get("lifesteal"):
            self.write(f"The {enemy['name']} drains {damage} HP from you!", color="red")
            self.stats[0] -= damage
            enemy["hp"] = min(enemy["hp"] + damage, 35)
            # status after lifesteal (enemy healed, player damaged)
            self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
            self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")
        else:
            if blocked > 0:
                self.write(f"The {enemy['name']} attacks for {damage} damage! You blocked {blocked}!", color="grey")
            else:
                self.write(f"The {enemy['name']} attacks for {damage} damage!", color="red")
            self.stats[0] -= damage
            # status after enemy attack
            self.write(f"Enemy HP: {max(enemy['hp'], 0)}")
            self.write(f"Your HP: {max(self.stats[0], 0)} | MP: {max(self.stats[1], 0)}")

        if "_block" in enemy:
            del enemy["_block"]

        if self.stats[0] <= 0:
            self.write("You have fallen in battle...")
            self.disable_action_buttons()
            self.root.after(SLEEP, self.ask_restart)
            return

        # re-enable for next player turn
        self.enable_combat_buttons()

    def ask_restart(self):
        res = messagebox.askyesno("Try again?", "Try again? (yes/no)")
        if res:
            self.has_greatsword = False
            self.has_manastone = False
            self.stats = [100, 50, 0]
            self.show_main_menu_text()
        else:
            messagebox.showinfo("Game Over", "Game Over.")
            self.root.quit()

    # Mid encounters and shop
    def mid_encounter_one(self):
        e = random.randint(1, 3)
        self.mid_step = 1
        if e == 1:
            self.setup_combat("Troll", 50, (5, 15), (5, 20))
        elif e == 2:
            self.setup_combat("Spider", 25, (3, 12), (4, 12), agile=True)
        else:
            self.setup_combat("Vampire", 35, (5, 15), (3, 8), lifesteal=True)

    def mid_encounter_two(self):
        e = random.randint(1, 3)
        self.mid_step = 2
        if e == 1:
            self.setup_combat("Troll", 50, (5, 15), (5, 20))
        elif e == 2:
            self.setup_combat("Spider", 25, (3, 12), (4, 12), agile=True)
        else:
            self.setup_combat("Vampire", 35, (5, 15), (3, 8), lifesteal=True)

    def arrive_shop(self):
        self.scene = "shop"
        self.show_shop()

    def show_shop(self):
        self.disable_action_buttons()
        self.buttons["Attack"].configure(text="Buy: Healing Potion (5 GP)", command=lambda: self.shop_buy("1"), state="normal")
        self.buttons["Fireball (5 MP)"].configure(text="Buy: Mana Potion (5 GP)", command=lambda: self.shop_buy("2"), state="normal")
        self.buttons["Heal (10 MP)"].configure(text="Buy: Greatsword (20 GP)", command=lambda: self.shop_buy("3"), state="normal")
        self.buttons["Block"].configure(text="Buy: Mana Stone (40 GP)", command=lambda: self.shop_buy("4"), state="normal")
        self.buttons["Stats"].configure(text="Show Stats", command=lambda: self.shop_buy("5"), state="normal")
        self.buttons["Continue"].configure(text="Leave Shop", command=lambda: self.shop_buy("6"), state="normal")
        self.write("\nWares!")
        self.write("1. Healing Potion (+25 HP) - 5 GP")
        self.write("2. Mana Potion (+15 MP) - 5 GP")
        if not self.has_greatsword:
            self.write("3. Greatsword (+sword damage) - 20 GP")
        if not self.has_manastone:
            self.write("4. Mana Stone (magic boost) - 40 GP")
        self.write("5. Show Stats")
        self.write("6. Leave shop")

    def shop_buy(self, choice):
        if choice == "1":
            if self.stats[2] < 5:
                self.write("Hey this isn't a charity!")
            else:
                self.stats[2] -= 5
                self.stats[0] = min(self.stats[0] + 25, 100)
                self.write(f"You heal for 25 HP! You are now at {self.stats[0]} HP.", color="blue")
        elif choice == "2":
            if self.stats[2] < 5:
                self.write("Hey this isn't a charity!")
            else:
                self.stats[2] -= 5
                self.stats[1] = min(self.stats[1] + 15, 50)
                self.write(f"You regain 15 MP! You are now at {self.stats[1]} MP.", color="purple")
        elif choice == "3":
            if self.has_greatsword:
                self.write("You already have the greatsword!")
            elif self.stats[2] < 20:
                self.write("Hey this isn't a charity!")
            else:
                self.stats[2] -= 20
                self.has_greatsword = True
                self.write("You heft the sword onto your shoulder. You feel more powerful.")
        elif choice == "4":
            if self.has_manastone:
                self.write("You already have the manastone!")
            elif self.stats[2] < 40:
                self.write("Hey this isn't a charity!")
            else:
                self.stats[2] -= 40
                self.has_manastone = True
                self.write("You place the stone into your pocket. You feel the power coursing through you.")
        elif choice == "5":
            self.show_stats()
        elif choice == "6":
            self.restore_action_buttons()
            self.write("'Come back any time!' the shopkeeper calls as you leave.")
            self.scene = "after_shop"
            self.disable_action_buttons()
            self.buttons["Continue"].configure(state="normal")
            return
        self.show_shop()

    # Demon flow
    def start_demon_battle(self):
        self.write("Demon of the Dungeon\nHP: 150")
        self.write("The Demon laughs at you, pitying your weakness.")
        self.setup_combat("Demon of the Dungeon", 150, (5, 15), (8, 22), demon=True)
        self.scene = "demon"

    def post_demon_victory(self):
        score = max(0, self.stats[0]) + self.stats[2]
        self.write(f"You have defeated the Demon and claim the treasure of the dungeon! Your score is {score} !")
        name = simpledialog.askstring("Victory!", "Enter your name:")
        if not name:
            name = "Player"
        board = load_leaderboard()
        board.append({"name": name, "score": score})
        board = sorted(board, key=lambda x: x["score"], reverse=True)[:10]
        save_leaderboard(board)
        self.write("\n--- Leaderboard ---")
        for i, entry in enumerate(board, 1):
            self.write(f"{i}. {entry['name']} - {entry['score']} points")
        self.write("Thanks for playing! Restart the game to try for a higher score.")
        self.scene = "after_demon_victory"
        self.disable_action_buttons()
        self.buttons["Continue"].configure(state="normal")

    # Restart prompt
    def ask_restart(self):
        res = messagebox.askyesno("Try again?", "Try again? (yes/no)")
        if res:
            self.has_greatsword = False
            self.has_manastone = False
            self.stats = [100, 50, 0]
            self.show_main_menu_text()
        else:
            messagebox.showinfo("Game Over", "Game Over.")
            self.root.quit()


def main():
    root = tk.Tk()
    game = DungeonGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
